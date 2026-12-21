"""数据统计模块【04分册2.8，P1-1 统一为 4 条】：
overview / items-count / purchase-expense / todo-completion。
购买支出统计口径：history_record(record_type='PURCHASE')【R1 裁决】。
"""
import datetime

from flask import Blueprint, g, request

from app.common.auth import user_required
from app.common.response import BizError, ok, parse_integer
from app.extensions import db
from app.models import HistoryRecord, Item, ItemCategory, Reminder, Todo

bp = Blueprint("stats", __name__)


@bp.get("/overview")
@user_required
def overview():
    """首页聚合：物品数、临期数、本月支出、待办数、完成率"""
    now = datetime.datetime.now()
    today = datetime.date.today()
    month_start = today.replace(day=1)

    item_total = Item.query.filter(Item.family_id == g.family_id,
                                   Item.deleted_at.is_(None)).count()
    expiring_soon = Item.query.filter(
        Item.family_id == g.family_id, Item.deleted_at.is_(None),
        Item.expiry_date.is_not(None),
        Item.expiry_date <= today + datetime.timedelta(days=7)).count()

    # 第二次物品页三卡使用精确日期口径；保留 expiring_soon 兼容首页。
    active_items = Item.query.filter(Item.family_id == g.family_id,
                                     Item.deleted_at.is_(None))
    expired_total = active_items.filter(Item.expiry_date < today).count()
    expiring_next_7_days = active_items.filter(
        Item.expiry_date >= today,
        Item.expiry_date <= today + datetime.timedelta(days=7)).count()

    next_month_start = (month_start.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    month_expense = db.session.query(db.func.coalesce(
        db.func.sum(HistoryRecord.amount), 0)).filter(
        HistoryRecord.family_id == g.family_id,
        HistoryRecord.record_type == "PURCHASE",
        HistoryRecord.deleted_at.is_(None),
        HistoryRecord.occurred_at >= datetime.datetime.combine(month_start, datetime.time.min),
        HistoryRecord.occurred_at < datetime.datetime.combine(next_month_start, datetime.time.min)
    ).scalar()

    todo_total = Todo.query.filter(Todo.family_id == g.family_id,
                                   Todo.deleted_at.is_(None)).count()
    todo_done = Todo.query.filter(Todo.family_id == g.family_id, Todo.deleted_at.is_(None),
                                  Todo.status == "COMPLETED").count()
    todo_pending = Todo.query.filter(Todo.family_id == g.family_id, Todo.deleted_at.is_(None),
                                     Todo.status.in_(["PENDING", "IN_PROGRESS"])).count()
    unread_reminders = Reminder.query.filter(
        Reminder.family_id == g.family_id, Reminder.deleted_at.is_(None),
        Reminder.status == "SENT").count()

    return ok({
        "item_total": item_total,
        "expiring_soon": expiring_soon,
        "expired_total": expired_total,
        "expiring_next_7_days": expiring_next_7_days,
        "month_expense": float(month_expense or 0),
        "todo_total": todo_total,
        "todo_pending": todo_pending,
        "todo_done": todo_done,
        "todo_completion_rate": round(todo_done / todo_total * 100, 1) if todo_total else 0,
        "unread_reminders": unread_reminders,
    })


@bp.get("/items-count")
@user_required
def items_count():
    """物品数量与分类/位置占比（group_by=category|location）"""
    group_by = request.args.get("group_by", "category")
    base = Item.query.filter(Item.family_id == g.family_id, Item.deleted_at.is_(None))

    if group_by == "location":
        rows = (db.session.query(db.func.coalesce(Item.location, "未指定"),
                                 db.func.count(Item.id))
                .filter(Item.family_id == g.family_id, Item.deleted_at.is_(None))
                .group_by(db.func.coalesce(Item.location, "未指定")).all())
        result = [{"name": name, "count": count} for name, count in rows]
    elif group_by == "status":
        rows = (db.session.query(Item.status, db.func.count(Item.id))
                .filter(Item.family_id == g.family_id, Item.deleted_at.is_(None))
                .group_by(Item.status).all())
        result = [{"name": name, "count": count} for name, count in rows]
    elif group_by == "category":
        rows = (db.session.query(
                    db.func.coalesce(ItemCategory.name, "未分类"),
                    db.func.count(Item.id))
                .outerjoin(ItemCategory, Item.category_id == ItemCategory.id)
                .filter(Item.family_id == g.family_id, Item.deleted_at.is_(None))
                .group_by(db.func.coalesce(ItemCategory.name, "未分类")).all())
        result = [{"name": name, "count": count} for name, count in rows]
    else:
        raise BizError("VALIDATION_FAILED", "group_by 仅支持 category|location|status")

    total = sum(r["count"] for r in result)
    for r in result:
        r["percentage"] = round(r["count"] / total * 100, 1) if total else 0
    result.sort(key=lambda r: -r["count"])
    return ok({"group_by": group_by, "total": total, "list": result})


@bp.get("/purchase-expense")
@user_required
def purchase_expense():
    """按月支出汇总（基于 history_record PURCHASE 事实源，人民币）"""
    months = parse_integer(request.args.get("months", 6), "months", 1, 24)
    start_date = datetime.date.today().replace(day=1)
    # 回退 months-1 个月
    for _ in range(months - 1):
        start_date = (start_date - datetime.timedelta(days=1)).replace(day=1)

    rows = (db.session.query(
                db.func.date_format(HistoryRecord.occurred_at, "%Y-%m").label("month"),
                db.func.coalesce(db.func.sum(HistoryRecord.amount), 0))
            .filter(HistoryRecord.family_id == g.family_id,
                    HistoryRecord.record_type == "PURCHASE",
                    HistoryRecord.deleted_at.is_(None),
                    HistoryRecord.occurred_at >= datetime.datetime.combine(start_date, datetime.time.min))
            .group_by("month").all())

    month_map = {m: float(total) for m, total in rows}
    # 补齐无数据的月份
    result = []
    cursor = start_date
    while cursor <= datetime.date.today():
        key = cursor.strftime("%Y-%m")
        result.append({"month": key, "expense": month_map.get(key, 0.0)})
        cursor = (cursor.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)

    total = round(sum(r["expense"] for r in result), 2)
    return ok({"months": months, "total": total, "list": result})


@bp.get("/todo-completion")
@user_required
def todo_completion():
    """完成率趋势（近 N 天：新增/完成/累计完成率）"""
    days = parse_integer(request.args.get("days", 7), "days", 1, 90)
    start = datetime.date.today() - datetime.timedelta(days=days - 1)

    completed_rows = (db.session.query(
        db.func.date(HistoryRecord.occurred_at),
        db.func.count(HistoryRecord.id))
        .filter(HistoryRecord.family_id == g.family_id,
                HistoryRecord.record_type == "TODO_COMPLETE",
                HistoryRecord.deleted_at.is_(None),
                HistoryRecord.occurred_at >= datetime.datetime.combine(start, datetime.time.min))
        .group_by(db.func.date(HistoryRecord.occurred_at)).all())
    completed_map = {d.isoformat(): c for d, c in completed_rows}

    todo_total = Todo.query.filter(Todo.family_id == g.family_id,
                                   Todo.deleted_at.is_(None)).count()
    todo_done = Todo.query.filter(Todo.family_id == g.family_id, Todo.deleted_at.is_(None),
                                  Todo.status == "COMPLETED").count()
    overall_rate = round(todo_done / todo_total * 100, 1) if todo_total else 0

    result = []
    for i in range(days):
        day = start + datetime.timedelta(days=i)
        key = day.isoformat()
        result.append({"date": key, "completed": completed_map.get(key, 0)})

    return ok({"days": days, "overall_rate": overall_rate,
               "todo_total": todo_total, "todo_done": todo_done, "list": result})
