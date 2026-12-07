"""用户与空间模块【04分册2.2】：查看空间、更新个人资料。"""
from flask import Blueprint, g, request

from app.common.auth import login_required, user_required
from app.common.response import BizError, ok
from app.extensions import db
from app.models import FamilySpace, User

bp = Blueprint("users", __name__)


@bp.get("/me/space")
@user_required
def my_space():
    space = FamilySpace.query.filter_by(owner_user_id=g.current_user.id,
                                        deleted_at=None).first()
    if space is None:
        raise BizError("NOT_FOUND", "家庭空间不存在")
    data = space.to_dict()
    # 统计快照
    from app.models import Item, Todo
    data["item_count"] = Item.query.filter(Item.family_id == space.id,
                                           Item.deleted_at.is_(None)).count()
    data["todo_count"] = Todo.query.filter(Todo.family_id == space.id,
                                           Todo.deleted_at.is_(None)).count()
    return ok(data)


@bp.route("/me", methods=["PATCH"])
@login_required
def update_profile():
    user = g.current_user
    data = request.get_json(silent=True) or {}
    allowed = ["nickname", "real_name", "phone", "email", "avatar_url"]
    for field in allowed:
        if field in data:
            value = data[field]
            if value is not None and field in ("phone", "email"):
                # 唯一性校验（排除本人）
                exists = User.query.filter(
                    getattr(User, field) == value,
                    User.id != user.id, User.deleted_at.is_(None)).first()
                if exists:
                    raise BizError("DUPLICATE", f"该{field}已被其他账号使用")
            user.__setattr__(field, (str(value).strip() if value else None))
    db.session.commit()
    return ok(user.to_dict(include_private=True), message="更新成功")
