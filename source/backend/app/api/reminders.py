"""提醒模块【04分册2.6】：列表/增量同步、未读角标、标记已读、提醒配置。"""
import datetime

from flask import Blueprint, g, request

from app.common.auth import login_required
from app.common.response import BizError, ok, paginate_query
from app.extensions import db
from app.models import Reminder, ReminderConfig

bp = Blueprint("reminders", __name__)


def _derive_level(reminder, now=None):
    """按 remind_at 派生 upcoming/overdue【04分册1.6-2】（列表展示层）"""
    now = now or datetime.datetime.now()
    reference = reminder.next_remind_at or reminder.remind_at
    if reminder.status in ("PENDING", "SENT") and reference < now:
        return "OVERDUE"
    return "UPCOMING"


def _serialize(reminder):
    data = reminder.to_dict()
    data["level"] = _derive_level(reminder)
    return data


@bp.get("")
@login_required
def list_reminders():
    """提醒列表/增量同步（since=Unix秒，返回 updated_at > since 的记录）"""
    args = request.args
    query = Reminder.query.filter(Reminder.family_id == g.family_id,
                                  Reminder.deleted_at.is_(None))
    if args.get("status"):
        query = query.filter(Reminder.status == args["status"])
    if args.get("type"):
        query = query.filter(Reminder.reminder_type == args["type"])
    if args.get("level"):
        # level 为派生字段：先粗筛状态再在内存过滤由 paginate 外层处理成本高，
        # 简化：OVERDUE 用 remind_at < now，UPCOMING 用 remind_at >= now
        now = datetime.datetime.now()
        if args["level"] == "OVERDUE":
            query = query.filter(Reminder.remind_at < now,
                                 Reminder.status.in_(["PENDING", "SENT"]))
        else:
            query = query.filter(Reminder.remind_at >= now)
    if args.get("since"):
        try:
            since = datetime.datetime.fromtimestamp(int(args["since"]))
        except (ValueError, OSError):
            raise BizError("VALIDATION_FAILED", "since 参数不合法")
        query = query.filter(Reminder.updated_at > since)

    query = query.order_by(Reminder.remind_at.asc())
    page_data = paginate_query(query, args, _serialize)
    page_data["server_time"] = int(datetime.datetime.now().timestamp())
    return ok(page_data)


@bp.get("/unread-count")
@login_required
def unread_count():
    """未读数量（角标）：SENT = 已生成未读【04分册1.6-5】"""
    count = Reminder.query.filter(
        Reminder.family_id == g.family_id, Reminder.deleted_at.is_(None),
        Reminder.status == "SENT").count()
    overdue = Reminder.query.filter(
        Reminder.family_id == g.family_id, Reminder.deleted_at.is_(None),
        Reminder.status == "SENT", Reminder.remind_at < datetime.datetime.now()).count()
    return ok({"unread_count": count, "overdue_count": overdue})


@bp.patch("/<int:reminder_id>/read")
@login_required
def mark_read(reminder_id):
    """标记已读：SENT → DONE【04分册1.6-5】"""
    reminder = db.session.get(Reminder, reminder_id)
    if reminder is None or reminder.family_id != g.family_id or reminder.deleted_at is not None:
        raise BizError("NOT_FOUND")
    data = request.get_json(silent=True) or {}
    if data.get("action") == "cancel":
        reminder.status = "CANCELLED"
    else:
        reminder.status = "DONE"
        reminder.last_sent_at = datetime.datetime.now()
    db.session.commit()
    return ok(_serialize(reminder), message="操作成功")


@bp.get("/config")
@login_required
def get_config():
    rows = ReminderConfig.query.filter_by(family_id=g.family_id, deleted_at=None).all()
    return ok({"list": [r.to_dict() for r in rows]})


@bp.patch("/config")
@login_required
def update_config():
    """更新提醒配置（lead_days / enabled）"""
    data = request.get_json(silent=True) or {}
    items = data.get("items")
    if not isinstance(items, list):
        raise BizError("VALIDATION_FAILED", "items 需为数组")
    for entry in items:
        rtype = entry.get("reminder_type")
        if rtype not in ("TODO_DUE", "ITEM_EXPIRY", "WARRANTY_EXPIRY", "CONSUMABLE_REPLACE"):
            raise BizError("VALIDATION_FAILED", f"reminder_type 不合法: {rtype}")
        cfg = ReminderConfig.query.filter_by(family_id=g.family_id, reminder_type=rtype,
                                             deleted_at=None).first()
        if cfg is None:
            cfg = ReminderConfig(family_id=g.family_id, reminder_type=rtype)
            db.session.add(cfg)
        if "lead_days" in entry:
            try:
                cfg.lead_days = max(0, int(entry["lead_days"]))
            except (TypeError, ValueError):
                raise BizError("VALIDATION_FAILED", "lead_days 必须为非负整数")
        if "enabled" in entry:
            cfg.enabled = bool(entry["enabled"])
        cfg.updated_by = g.current_user.id
    db.session.commit()
    rows = ReminderConfig.query.filter_by(family_id=g.family_id, deleted_at=None).all()
    return ok({"list": [r.to_dict() for r in rows]}, message="更新成功")
