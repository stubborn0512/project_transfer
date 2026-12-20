"""认证模块【04分册2.1】：注册（自动创建唯一家庭空间 Q1）、登录、刷新、登出、
当前身份、修改密码（P3-4 采用 PATCH 语义）。"""
import datetime

from flask import Blueprint, g, request
from werkzeug.security import check_password_hash, generate_password_hash

from app.common.auth import issue_tokens, login_required, revoke_jti
from app.common.response import BizError, fail, json_object, ok, paginate_query
from app.extensions import db
from app.models import FamilySpace, ReminderConfig, TodoCategory, User

bp = Blueprint("auth", __name__)

# 注册时预置的待办分类字典（R3 裁决：待办分类预置）
DEFAULT_TODO_CATEGORIES = ["家务", "购物", "缴费", "出行", "工作学习", "其他"]
# 各提醒类型的默认提前天数【04分册1.6】
DEFAULT_REMINDER_CONFIG = {
    "TODO_DUE": 1, "ITEM_EXPIRY": 7, "WARRANTY_EXPIRY": 30, "CONSUMABLE_REPLACE": 3,
}


def _validate_username(username):
    if not isinstance(username, str) or not (3 <= len(username) <= 32):
        raise BizError("VALIDATION_FAILED", "用户名长度需为 3-32 个字符",
                       data={"errors": {"username": "长度 3-32"}})
    if not all(c.isalnum() or c in "_-" for c in username):
        raise BizError("VALIDATION_FAILED", "用户名仅支持字母、数字、下划线和连字符")


def _validate_password(password):
    if not isinstance(password, str) or len(password) < 6 or len(password) > 64:
        raise BizError("VALIDATION_FAILED", "密码长度需为 6-64 位",
                       data={"errors": {"password": "长度 6-64"}})


def _provision_space(user, display_name=None):
    """为普通用户创建唯一家庭空间及预置字典（调用方统一提交事务）【Q1/R3】"""
    space = FamilySpace(name=f"{display_name or user.nickname or user.username}的家庭空间",
                        owner_user_id=user.id, status="ACTIVE")
    db.session.add(space)
    db.session.flush()
    for idx, name in enumerate(DEFAULT_TODO_CATEGORIES):
        db.session.add(TodoCategory(family_id=space.id, name=name, sort_order=idx))
    for rtype, lead in DEFAULT_REMINDER_CONFIG.items():
        db.session.add(ReminderConfig(family_id=space.id, reminder_type=rtype, lead_days=lead))
    return space


def register_user(username, password, nickname=None):
    """注册：用户 + 唯一家庭空间 + 待办分类字典 + 提醒配置，同一事务【Q1/R3】"""
    _validate_username(username)
    _validate_password(password)

    if User.query.filter_by(username=username, deleted_at=None).first():
        raise BizError("DUPLICATE", "用户名已存在")

    user = User(username=username,
                password_hash=generate_password_hash(password),
                role="USER", nickname=nickname or username, status="ACTIVE")
    db.session.add(user)
    db.session.flush()  # 取得 user.id
    space = _provision_space(user, nickname)
    return user, space


@bp.post("/register")
def register():
    data = json_object()
    username = data.get("username") or ""
    if not isinstance(username, str):
        raise BizError("VALIDATION_FAILED", "用户名必须为文本")
    username = username.strip()
    password = data.get("password") or ""
    nickname = data.get("nickname") or ""
    if not isinstance(nickname, str) or len(nickname) > 64:
        raise BizError("VALIDATION_FAILED", "昵称必须为不超过 64 字的文本")
    nickname = nickname.strip() or None

    user, space = register_user(username, password, nickname)
    db.session.commit()

    tokens = issue_tokens(user)
    return ok({"user": user.to_dict(include_private=True),
               "space": space.to_dict(), **tokens},
              message="注册成功", http_status=201)


@bp.post("/login")
def login():
    data = json_object()
    username = data.get("username") or ""
    if not isinstance(username, str):
        raise BizError("VALIDATION_FAILED", "用户名必须为文本")
    username = username.strip()
    password = data.get("password") or ""
    if not isinstance(password, str):
        raise BizError("VALIDATION_FAILED", "密码必须为文本")

    user = User.query.filter_by(username=username, deleted_at=None).first()
    # 统一文案，不暴露账号是否存在【04分册1.4 错误码2004】
    if user is None or not check_password_hash(user.password_hash, password):
        raise BizError("BAD_CREDENTIALS")
    if user.status == "DISABLED":
        raise BizError("USER_DISABLED")  # C3 禁用登录拦截

    space = None
    # 设计裁决：家庭空间仅属于普通用户 USER。ADMIN 不查询、不创建家庭空间，
    # 登录响应 space 恒为 null——即使库中残留 admin 的历史空间记录也不返回
    if user.role == "USER":
        space = FamilySpace.query.filter_by(owner_user_id=user.id, deleted_at=None).first()
        # 旧账号/异常数据自愈：仅普通用户缺失空间时补建
        if space is None:
            space = _provision_space(user)
    user.last_login_at = datetime.datetime.now()
    db.session.commit()

    tokens = issue_tokens(user)
    return ok({"user": user.to_dict(include_private=True),
               "space": space.to_dict() if space else None, **tokens},
              message="登录成功")


@bp.post("/refresh")
def refresh():
    from app.common.auth import decode_token
    data = json_object()
    token = data.get("refresh_token") or ""
    if not isinstance(token, str) or not token:
        raise BizError("VALIDATION_FAILED", "缺少有效的 refresh_token")
    payload = decode_token(token, expected_type="refresh")
    user = db.session.get(User, payload.get("uid"))
    if user is None or user.status == "DISABLED" or user.deleted_at is not None:
        raise BizError("UNAUTHORIZED")
    if user.token_version != payload.get("tv"):
        raise BizError("TOKEN_EXPIRED")
    revoke_jti(payload.get("jti"))  # 旧 refresh 一次性使用
    tokens = issue_tokens(user)
    return ok(tokens, message="刷新成功")


@bp.post("/logout")
@login_required
def logout():
    revoke_jti(g.jwt_payload.get("jti"))
    return ok(message="已退出登录")


@bp.get("/me")
@login_required
def me():
    user = g.current_user
    # ADMIN 没有家庭空间：恒返回 space=null（忽略库中历史遗留记录）
    space = None
    if user.role == "USER":
        space = FamilySpace.query.filter_by(owner_user_id=user.id, deleted_at=None).first()
    return ok({"user": user.to_dict(include_private=True),
               "space": space.to_dict() if space else None})


@bp.route("/password", methods=["PATCH"])
@login_required
def change_password():
    """修改密码：校验旧密码；成功后 token_version+1 使旧令牌失效【04分册1.5】"""
    data = json_object()
    old_password = data.get("old_password") or ""
    if not isinstance(old_password, str):
        raise BizError("VALIDATION_FAILED", "原密码必须为文本")
    new_password = data.get("new_password") or ""
    _validate_password(new_password)

    user = g.current_user
    if not check_password_hash(user.password_hash, old_password):
        raise BizError("BAD_CREDENTIALS", "原密码错误")
    user.password_hash = generate_password_hash(new_password)
    user.password_updated_at = datetime.datetime.now()
    user.token_version += 1
    db.session.commit()
    return ok(message="密码修改成功，请重新登录")
