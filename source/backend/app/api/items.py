"""物品管理模块【04分册2.3】+ 物品维修/更换登记（P1-4）。"""
import datetime
from decimal import Decimal, InvalidOperation

from flask import Blueprint, g, request

from app.common.auth import user_required
from app.common.response import (BizError, json_object, ok, paginate_query,
                                 parse_boolean, parse_integer)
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
    except (TypeError, ValueError):
        raise BizError("VALIDATION_FAILED", f"{field} 格式应为 YYYY-MM-DD")


def _parse_amount(value, field):
    if value in (None, ""):
        return None
    try:
        if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
            raise ValueError
        amount = Decimal(str(value))
        if not amount.is_finite() or amount < 0 or amount > Decimal("9999999999.99"):
            raise ValueError
        return amount.quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        raise BizError("VALIDATION_FAILED", f"{field} 必须为有效的非负金额（人民币元）")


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
            value = parse_integer(value, "数量")
        elif field == "is_consumable":
            value = parse_boolean(value, field)
        elif field == "replacement_cycle_days":
            value = None if value in (None, "") else parse_integer(value, field, 1, 36500)
        elif field == "status":
            if value not in ("IN_USE", "IDLE", "REPAIRING", "EXPIRED", "DISCARDED", "LOST"):
                raise BizError("VALIDATION_FAILED", "物品状态取值不合法")
        elif field in ("name",):
            if not isinstance(value, str) or not value.strip():
                raise BizError("VALIDATION_FAILED", "物品名称不能为空")
            value = str(value).strip()[:120]
        elif value is not None and not isinstance(value, str):
            raise BizError("VALIDATION_FAILED", f"{field} 必须为文本")
        if isinstance(value, str):
            length = getattr(Item.__table__.columns[field].type, "length", None)
            if length and len(value) > length:
                raise BizError("VALIDATION_FAILED", f"{field} 长度不能超过 {length}")
        item.__setattr__(field, value)


def validate_category(category_id):
    if category_id in (None, "", 0, "0") and not isinstance(category_id, bool):
        return None
    cat = db.session.get(ItemCategory, parse_integer(category_id, "category_id", 1))
    if (cat is None or cat.family_id not in (None, g.family_id)
            or cat.deleted_at is not None or cat.status != "ACTIVE"):
        raise BizError("VALIDATION_FAILED", "分类不存在或不可用")
    return cat.id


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


def _sync_replace_schedule(item, explicit_next=False):
    """耗材更换计划：未显式指定 next_replace_date 时，由基准日 + 更换周期推导，
    使表单只填"耗材属性 + 更换周期"也能生成真实的更换提醒。"""
    if not item.is_consumable:
        if not explicit_next:
            item.next_replace_date = None
        return
    if explicit_next:
        return
    if item.replacement_cycle_days:
        base = item.last_replaced_date or item.purchase_date or datetime.date.today()
        item.next_replace_date = base + datetime.timedelta(days=item.replacement_cycle_days)


def _sync_purchase_history(item):
    """物品编辑后同步 PURCHASE 历史（支出统计事实源）：新增/更新/清空三态一致。"""
    record = (HistoryRecord.query
              .filter_by(family_id=item.family_id, item_id=item.id, record_type="PURCHASE")
              .filter(HistoryRecord.deleted_at.is_(None))
              .order_by(HistoryRecord.id.desc()).first())
    has_purchase = bool(item.purchase_date) or bool(item.purchase_amount)
    if not has_purchase:
        if record is not None:
            record.deleted_at = datetime.datetime.now()
        return
    occurred = (datetime.datetime.combine(item.purchase_date, datetime.time.min)
                if item.purchase_date else (record.occurred_at if record else datetime.datetime.now()))
    snapshot = {"quantity": item.quantity,
                "purchase_amount": float(item.purchase_amount) if item.purchase_amount else None}
    if record is None:
        write_history(item.family_id, "PURCHASE", f"购入物品「{item.name}」",
                      target_type="ITEM", target_id=item.id, item_id=item.id,
                      detail=item.purchase_info, category_name=_category_name(item.category_id),
                      amount=item.purchase_amount, operator_id=g.current_user.id,
                      occurred_at=occurred, source=item.source,
                      after_snapshot=snapshot)
        return
    record.title = f"购入物品「{item.name}」"
    record.detail = item.purchase_info
    record.category_name = _category_name(item.category_id)
    record.amount = item.purchase_amount
    record.occurred_at = occurred
    record.after_snapshot_json = snapshot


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
        query = query.filter(Item.category_id == parse_integer(args["category_id"], "category_id", 1))
    if args.get("location"):
        query = query.filter(Item.location == args["location"])
    if args.get("status"):
        if args["status"] not in ("IN_USE", "IDLE", "REPAIRING", "EXPIRED", "DISCARDED", "LOST"):
            raise BizError("VALIDATION_FAILED", "物品状态取值不合法")
        query = query.filter(Item.status == args["status"])
    if args.get("expiry_soon_days"):
        days = parse_integer(args["expiry_soon_days"], "expiry_soon_days", 0, 36500)
        limit_date = datetime.date.today() + datetime.timedelta(days=days)
        query = query.filter(Item.expiry_date.is_not(None), Item.expiry_date <= limit_date)

    # 排序：默认按最近更新；白名单字段排序（第二次效果图排序入口），非法值回退默认。
    sort = args.get("sort") or ""
    sortable = {"updated_at", "created_at", "name", "purchase_date", "purchase_amount",
                "quantity", "expiry_date"}
    field, _, direction = sort.partition(":")
    if field in sortable and direction in ("asc", "desc"):
        column = getattr(Item, field)
        query = query.order_by(column.is_(None), column.desc() if direction == "desc" else column.asc(),
                               Item.id.desc())
    else:
        query = query.order_by(Item.updated_at.desc())
    return ok(paginate_query(query, args, _serialize))


@bp.post("")
@user_required
def create_item():
    """新增物品：同事务写入购买历史（R1：支出统计口径为 history_record）"""
    data = json_object()
    source = data.pop("source", "MANUAL")
    if source not in ("MANUAL", "AI", "IMPORT"):
        source = "MANUAL"
    item = Item(family_id=g.family_id, source=source)

    item.category_id = validate_category(data.get("category_id"))

    _apply_fields(item, data)
    _sync_replace_schedule(item, explicit_next=bool(data.get("next_replace_date")))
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
                      occurred_at=(datetime.datetime.combine(item.purchase_date, datetime.time.min)
                                   if item.purchase_date else None),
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
    data = json_object()
    before = {"quantity": item.quantity, "status": item.status}

    if "category_id" in data:
        item.category_id = validate_category(data["category_id"])

    old_image = item.image_url  # 换图前旧 URL
    _apply_fields(item, data)
    if any(k in data for k in ("is_consumable", "replacement_cycle_days", "last_replaced_date",
                               "purchase_date", "next_replace_date")):
        _sync_replace_schedule(item, explicit_next=bool(data.get("next_replace_date")))
    if "barcode" in data and item.barcode:
        duplicate = Item.query.filter(
            Item.family_id == g.family_id, Item.barcode == item.barcode,
            Item.deleted_at.is_(None), Item.id != item.id).first()
        if duplicate:
            raise BizError("DUPLICATE", "同条码物品已存在")
    item.updated_by = g.current_user.id
    if any(k in data for k in ("name", "category_id", "purchase_date", "purchase_amount",
                               "purchase_info")):
        _sync_purchase_history(item)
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
    data = json_object()
    event_type = data.get("type")
    if event_type not in ("REPAIR", "REPLACEMENT"):
        raise BizError("VALIDATION_FAILED", "type 仅支持 REPAIR 或 REPLACEMENT")
    detail = data.get("detail")
    amount = _parse_amount(data.get("amount"), "amount")
    occurred_at = None
    if data.get("occurred_at"):
        try:
            occurred_at = datetime.datetime.fromisoformat(data["occurred_at"])
        except (TypeError, ValueError):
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
