"""鉴权与权限工具：JWT 双令牌（PyJWT）+ 装饰器【04分册1.5】。

- access_token 2 小时、refresh_token 7 天
- payload 携带 uid/role/token_version；禁用用户/令牌版本变更即时失效
- 登出撤销采用进程内黑名单（单人演示部署足够；多实例部署可换 Redis）
"""
import datetime
import uuid

import jwt
from flask import current_app, g, request

from app.common.response import BizError
from app.extensions import db
from app.models import FamilySpace, User

# 进程内令牌撤销黑名单（jti 集合）
_revoked_jtis = set()


def _encode(payload):
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def issue_tokens(user):
    # 统一使用 UTC（PyJWT 按 UTC 解释 naive datetime，本地时区会导致 iat/exp 偏移）
    now = datetime.datetime.now(datetime.timezone.utc)
    base = {
        "uid": user.id,
        "role": user.role,
        "tv": user.token_version,
        "iat": now,
    }
    access_exp = now + current_app.config["JWT_ACCESS_TOKEN_EXPIRES"]
    refresh_exp = now + current_app.config["JWT_REFRESH_TOKEN_EXPIRES"]

    # access 与 refresh 必须使用各自独立的 jti：刷新时只撤销旧 refresh，
    # 不能连带把当前 access_token 加入黑名单（否则刷新后原会话立即 401）。
    access = _encode({**base, "type": "access", "jti": uuid.uuid4().hex, "exp": access_exp})
    refresh = _encode({**base, "type": "refresh", "jti": uuid.uuid4().hex, "exp": refresh_exp})
    return {
        "access_token": access,
        "refresh_token": refresh,
        "expires_in": int(current_app.config["JWT_ACCESS_TOKEN_EXPIRES"].total_seconds()),
        "refresh_expires_in": int(current_app.config["JWT_REFRESH_TOKEN_EXPIRES"].total_seconds()),
    }


def revoke_jti(jti):
    if jti:
        _revoked_jtis.add(jti)


def decode_token(token, expected_type="access"):
    try:
        payload = jwt.decode(token, current_app.config["JWT_SECRET_KEY"], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise BizError("TOKEN_EXPIRED")
    except jwt.InvalidTokenError:
        raise BizError("UNAUTHORIZED")
    if payload.get("type") != expected_type:
        raise BizError("UNAUTHORIZED")
    if payload.get("jti") in _revoked_jtis:
        raise BizError("UNAUTHORIZED")
    return payload


def _authenticate(expected_type="access"):
    """从请求头解析 Bearer Token 并加载当前用户与空间。"""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise BizError("UNAUTHORIZED")
    payload = decode_token(auth[7:].strip(), expected_type)

    user = db.session.get(User, payload.get("uid"))
    if user is None or user.deleted_at is not None:
        raise BizError("UNAUTHORIZED")
    if user.status == "DISABLED":
        raise BizError("USER_DISABLED")
    # token_version 不匹配：旧令牌已失效（改密/禁用后）
    if user.token_version != payload.get("tv"):
        raise BizError("TOKEN_EXPIRED")

    g.current_user = user
    g.jwt_payload = payload
    # 设计裁决：家庭空间仅属于 USER。ADMIN 的 g.family_id 恒为 None，
    # 即使库中残留 admin 的历史空间记录也不进入鉴权上下文
    g.family_id = None
    if user.role == "USER":
        space = FamilySpace.query.filter_by(owner_user_id=user.id, deleted_at=None).first()
        g.family_id = space.id if space else None
    return user


def login_required(fn):
    """用户权限：仅要求登录【04分册1.5】"""
    from functools import wraps

    @wraps(fn)
    def wrapper(*args, **kwargs):
        _authenticate("access")
        return fn(*args, **kwargs)

    return wrapper


def user_required(fn):
    """家庭业务权限：仅 USER 角色可访问【设计裁决】。

    ADMIN 没有家庭空间（family_id=None），访问物品/待办/提醒/AI 等家庭业务
    接口时必须返回明确的权限错误（403 FORBIDDEN），而不是因 family_id
    为空出现 404/500 或写入 family_id=NULL 的脏数据。
    """
    from functools import wraps

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = _authenticate("access")
        if user.role != "USER":
            raise BizError("FORBIDDEN", "管理员账号不可访问家庭业务功能")
        if g.family_id is None:
            raise BizError("FORBIDDEN", "家庭空间不存在，请联系管理员")
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    """管理员权限：role=ADMIN 才可访问【04分册1.5】"""
    from functools import wraps

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = _authenticate("access")
        if user.role != "ADMIN":
            raise BizError("FORBIDDEN", "需要管理员权限")
        return fn(*args, **kwargs)

    return wrapper
