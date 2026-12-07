"""物品分类模块【04分册2.4】：用户端只读；管理员增删改见 admin 模块。"""
from flask import Blueprint, g, request

from app.common.auth import login_required
from app.common.response import ok
from app.extensions import db
from app.models import Item, ItemCategory

bp = Blueprint("categories", __name__)


@bp.get("")
@login_required
def list_categories():
    """分类列表（全局预设 + 本空间自定义），含物品计数，供筛选栏与表单下拉"""
    args = request.args
    query = (ItemCategory.query
             .filter(ItemCategory.deleted_at.is_(None),
                     db.or_(ItemCategory.family_id.is_(None),
                            ItemCategory.family_id == g.family_id)))
    if args.get("include_disabled") != "1":
        query = query.filter(ItemCategory.status == "ACTIVE")

    cats = query.order_by(ItemCategory.sort_order.asc(), ItemCategory.id.asc()).all()
    # 物品计数
    counts = dict(
        db.session.query(Item.category_id, db.func.count(Item.id))
        .filter(Item.family_id == g.family_id, Item.deleted_at.is_(None),
                Item.category_id.isnot(None))
        .group_by(Item.category_id).all())

    result = [cat.to_dict(item_count=counts.get(cat.id, 0)) for cat in cats]
    return ok({"list": result, "total": len(result)})
