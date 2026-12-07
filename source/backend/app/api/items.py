"""物品管理模块【04分册2.3】+ 物品维修/更换登记（P1-4）。"""
import datetime

from flask import Blueprint, g, request

from app.common.auth import user_required
from app.common.response import BizError, ok, paginate_query
from app.extensions import db
from app.models import HistoryRecord, Item, ItemCategory
from app.services.reminder_service import (cancel_reminders, generate_item_reminders,
                                           write_history)

bp = Blueprint("items", __name__)

ALLOWED_FIELDS = [
    "name", "spec_model", "barcode", "quantity", "unit", "location",
    "purchase_date", "purchase_channel", "purchase_amount", "purchase_info",
    "warranty_start_date", "warranty_end_date", "expiry_date",
    "is_consumable", "replacement_cycle_days", "last_replaced_date", "next_replace_date",
    "status", "image_url", "remark",
]


def _parse_date(value, field):
    if value in (None, ""):
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        raise BizError("VALIDATION_FAILED", f"{field} 格式应为 YYYY-MM-DD")


def _parse_amount(value, field):
    if value in (None, ""):
        return None
    try:
        amount = round(float(value), 2)
    except (TypeError, ValueError):
        raise BizError("VALIDATION_FAILED", f"{field} 必须为数字（人民币元）")
    if amount < 0:
        raise BizError("VALIDATION_FAILED", f"{field} 不能为负数")
    return amount


def _apply_fields(item, data):
    for field in ALLOWED_FIELDS:
        if field not in data:
            continue
        value = data[field]
        if field in ("purchase_date", "warranty_start_date", "warranty_end_date",
                     "expiry_date", "last_replaced_date", "next_replace_date"):
            value = _parse_date(value, field)
        elif field == "purchase_amount":
            value = _parse_amount(value, field)
        elif field == "quantity":
            try:
                value = int(value)
                if value < 0:
                    raise ValueError
            except (TypeError, ValueError):
                raise BizError("VALIDATION_FAILED", "数量必须为非负整数")
        elif field == "status":
            if value not in ("IN_USE", "IDLE", "REPAIRING", "EXPIRED", "DISCARDED", "LOST"):
                raise BizError("VALIDATION_FAILED", "物品状态取值不合法")
        elif field in ("name",):
            if not value or not str(value).strip():
                raise BizError("VALIDATION_FAILED", "物品名称不能为空")
            value = str(value).strip()[:120]
        item.__setattr__(field, value)


def _category_name(category_id):
    if not category_id:
        return None
    cat = db.session.get(ItemCategory, category_id)
    return cat.name if cat else None


def _serialize(item, deleted=False):
    data = item.to_dict(category_name=_category_name(item.category_id))
    if deleted:
        data["deleted_at"] = item.deleted_at.isoformat() if item.deleted_at else None
    return data


def get_own_item_or_404(item_id, include_deleted=False):
    item = db.session.get(Item, item_id)
    if item is None or item.family_id != g.family_id:
        raise BizError("NOT_FOUND")
    if not include_deleted and item.deleted_at is not None:
        raise BizError("NOT_FOUND")
    return item


@bp.get("")
@user_required
def list_items():
    """物品列表/检索：keyword/category_id/location/status/expiry_soon_days + 分页"""
    args = request.args
    query = Item.query.filter(Item.family_id == g.family_id)

    include_deleted = args.get("include_deleted") == "1"  # 回收站筛选态（P2-6）
    if not include_deleted:
        query = query.filter(Item.deleted_at.is_(None))
    else:
        query = query.filter(Item.deleted_at.is_not(None))

    keyword = (args.get("keyword") or "").strip()
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(db.or_(Item.name.like(like), Item.spec_model.like(like),
                                    Item.remark.like(like), Item.location.like(like)))
    if args.get("category_id"):
        query = query.filter(Item.category_id == int(args["category_id"]))
    if args.get("location"):
        query = query.filter(Item.location == args["location"])
    if args.get("status"):
        query = query.filter(Item.status == args["status"])
    if args.get("expiry_soon_days"):
        try:
            days = int(args["expiry_soon_days"])
        except ValueError:
            days = 7
        limit_date = datetime.date.today() + datetime.timedelta(days=days)
        query = query.filter(Item.expiry_date.is_not(None), Item.expiry_date <= limit_date)

    query = query.order_by(Item.updated_at.desc())
    return ok(paginate_query(query, args, _serialize))


@bp.post("")
@user_required
def create_item():
    """新增物品：同事务写入购买历史（R1：支出统计口径为 history_record）"""
    data = request.get_json(silent=True) or {}
    source = data.pop("source", "MANUAL")
    if source not in ("MANUAL", "AI", "IMPORT"):
        source = "MANUAL"
    item = Item(family_id=g.family_id, source=source)

    if data.get("category_id"):
        cat = db.session.get(ItemCategory, int(data["category_id"]))
        if cat is None or cat.status != "ACTIVE":
            raise BizError("VALIDATION_FAILED", "分类不存在或已停用")
        item.category_id = cat.id

    _apply_fields(item, data)
    if not item.name:
        raise BizError("VALIDATION_FAILED", "物品名称不能为空")
    if item.barcode and Item.query.filter_by(family_id=g.family_id, barcode=item.barcode,
                                             deleted_at=None).first():
        raise BizError("DUPLICATE", "同条码物品已存在")

    item.created_by = g.current_user.id
    item.updated_by = g.current_user.id
    db.session.add(item)
    db.session.flush()

    if item.purchase_date or item.purchase_amount:
        write_history(g.family_id, "PURCHASE", f"购入物品「{item.name}」",
                      target_type="ITEM", target_id=item.id, item_id=item.id,
                      detail=item.purchase_info,
                      category_name=_category_name(item.category_id),
                      amount=item.purchase_amount, operator_id=g.current_user.id,
                      source=item.source,
                      after_snapshot={"quantity": item.quantity,
                                      "purchase_amount": float(item.purchase_amount)
                                      if item.purchase_amount else None})
    generate_item_reminders(item, source=item.source, created_by=g.current_user.id)
    db.session.commit()
    return ok(_serialize(item), message="创建成功", http_status=201)


@bp.get("/<int:item_id>")
@user_required
def get_item(item_id):
    item = get_own_item_or_404(item_id)
    data = _serialize(item)
    # 最近历史摘要【04分册2.3】
    recent = (HistoryRecord.query.filter_by(family_id=g.family_id, item_id=item.id,
                                            deleted_at=None)
              .order_by(HistoryRecord.occurred_at.desc()).limit(10).all())
    data["recent_history"] = [h.to_dict() for h in recent]
    return ok(data)


@bp.patch("/<int:item_id>")
@user_required
def update_item(item_id):
    item = get_own_item_or_404(item_id)
    data = request.get_json(silent=True) or {}
    before = {"quantity": item.quantity, "status": item.status}

    raw = request.get_json(silent=True) or {}
    if "category_id" in raw:
        cat_id = raw["category_id"]
        if cat_id in (None, "", 0):
            item.category_id = None
        else:
            cat = db.session.get(ItemCategory, int(cat_id))
            if cat is None:
                raise BizError("VALIDATION_FAILED", "分类不存在")
            item.category_id = cat.id

    old_image = item.image_url  # 换图前旧 URL
    _apply_fields(item, data)
    item.updated_by = g.current_user.id
    from app.services.reminder_service import refresh_item_reminders
    refresh_item_reminders(item)
    # 仅当本次请求确实更换/清空了图片时才需清理旧文件
    image_replaced = bool(old_image) and "image_url" in data and data["image_url"] != old_image
    db.session.commit()
    # 更换图片：旧文件清理（在事务提交成功后执行，避免回滚后文件已丢失）
    if image_replaced:
        from app.api.uploads import remove_upload_file
        remove_upload_file(old_image, exclude_item_id=item.id)
    return ok(_serialize(item), message="更新成功")


@bp.delete("/<int:item_id>")
@user_required
def delete_item(item_id):
    """软删除【Q11】；联动取消提醒；联动软删购买历史（支出统计口径随之扣减，
    记录仍保留在库可随物品恢复还原）；历史保留可追溯"""
    item = get_own_item_or_404(item_id)
    item.deleted_at = datetime.datetime.now()
    cancel_reminders(g.family_id, "ITEM", item.id)
    # 联动软删该物品的购买历史（deleted_at 与物品删除时刻一致，供恢复时精确还原）
    (HistoryRecord.query
     .filter_by(family_id=g.family_id, item_id=item.id, record_type="PURCHASE",
                deleted_at=None)
     .update({"deleted_at": item.deleted_at},
             synchronize_session=False))
    write_history(g.family_id, "REPLACEMENT" if item.is_consumable else "REPAIR",
                  f"删除物品「{item.name}」", target_type="ITEM", target_id=item.id,
                  item_id=item.id, detail="用户删除物品（软删除，历史保留追溯）",
                  category_name=_category_name(item.category_id),
                  operator_id=g.current_user.id, source="MANUAL",
                  before_snapshot={"quantity": item.quantity})
    db.session.commit()
    return ok(message="删除成功")


@bp.post("/<int:item_id>/restore")
@user_required
def restore_item(item_id):
    """恢复已删除物品（P2-6 回收站配套）；联动还原随删除一并软删的购买历史"""
    item = get_own_item_or_404(item_id, include_deleted=True)
    if item.deleted_at is None:
        raise BizError("VALIDATION_FAILED", "该物品未处于删除状态")
    deleted_ts = item.deleted_at
    item.deleted_at = None
    # 仅还原物品删除时刻被联动漫删的购买历史（deleted_at==deleted_ts），
    # 不触碰用户此后单独删除的历史记录
    (HistoryRecord.query
     .filter_by(family_id=g.family_id, item_id=item.id, record_type="PURCHASE",
                deleted_at=deleted_ts)
     .update({"deleted_at": None}, synchronize_session=False))
    generate_item_reminders(item)
    db.session.commit()
    return ok(_serialize(item), message="恢复成功")


@bp.post("/<int:item_id>/events")
@user_required
def register_item_event(item_id):
    """登记维修/更换（P1-4：功能清单第4项落实）。REPLACEMENT 且耗材时联动更新更换日期。"""
    item = get_own_item_or_404(item_id)
    data = request.get_json(silent=True) or {}
    event_type = data.get("type")
    if event_type not in ("REPAIR", "REPLACEMENT"):
        raise BizError("VALIDATION_FAILED", "type 仅支持 REPAIR 或 REPLACEMENT")
    detail = data.get("detail")
    amount = _parse_amount(data.get("amount"), "amount")
    occurred_at = None
    if data.get("occurred_at"):
        try:
            occurred_at = datetime.datetime.fromisoformat(data["occurred_at"])
        except ValueError:
            raise BizError("VALIDATION_FAILED", "occurred_at 格式应为 ISO8601")

    history = write_history(g.family_id, event_type,
                            f"{'维修' if event_type == 'REPAIR' else '更换'}物品「{item.name}」",
                            target_type="ITEM", target_id=item.id, item_id=item.id,
                            detail=detail, category_name=_category_name(item.category_id),
                            amount=amount, operator_id=g.current_user.id,
                            occurred_at=occurred_at)

    if event_type == "REPLACEMENT" and item.is_consumable:
        item.last_replaced_date = occurred_at.date() if occurred_at else datetime.date.today()
        if item.replacement_cycle_days:
            item.next_replace_date = item.last_replaced_date + datetime.timedelta(
                days=item.replacement_cycle_days)
        from app.services.reminder_service import refresh_item_reminders
        refresh_item_reminders(item)
    elif event_type == "REPAIR":
        item.status = "REPAIRING"

    db.session.commit()
    return ok({"history": history.to_dict(), "item": _serialize(item)},
              message="登记成功", http_status=201)
