"""业务服务层：提醒生成与历史记录写入（被 item/todo/ai 模块复用）【04分册1.6/2.3】。"""
import datetime

from flask import current_app

from app.extensions import db
from app.models import HistoryRecord, Item, Reminder, ReminderConfig, Todo


def _config_lead_days(family_id, reminder_type, default=1):
    cfg = ReminderConfig.query.filter_by(family_id=family_id, reminder_type=reminder_type,
                                         deleted_at=None, enabled=True).first()
    return cfg.lead_days if cfg else default


def _type_enabled(family_id, reminder_type):
    """尊重提醒配置：显式 enabled=False 时不再生成该类型提醒。"""
    cfg = ReminderConfig.query.filter_by(family_id=family_id, reminder_type=reminder_type,
                                         deleted_at=None).first()
    return True if cfg is None else bool(cfg.enabled)


def generate_reminder(family_id, business_type, business_id, reminder_type, title,
                      remind_at, source="MANUAL", created_by=None, commit=False,
                      cycle_at=None):
    """幂等生成站内提醒【04分册1.6-4】。

    去重键使用业务周期时间 cycle_at（如到期日/截止日），不能用被夹到"当前时刻"的
    remind_at —— 否则每次扫描都会生成一条新提醒。
    """
    if cycle_at is None:
        cycle_at = remind_at
    exists = Reminder.query.filter_by(family_id=family_id, business_type=business_type,
                                      business_id=business_id, reminder_type=reminder_type,
                                      next_remind_at=cycle_at, deleted_at=None).filter(
        Reminder.status.in_(["PENDING", "SENT", "DONE"])).first()
    if exists:
        return exists
    reminder = Reminder(family_id=family_id, business_type=business_type,
                        business_id=business_id, reminder_type=reminder_type,
                        title=title, remind_at=remind_at, next_remind_at=cycle_at,
                        channel="IN_APP", source=source, created_by=created_by)
    db.session.add(reminder)
    if commit:
        db.session.commit()
    return reminder


def generate_item_reminders(item, source="MANUAL", created_by=None, commit=False):
    """依据物品字段生成有效期/保修/耗材更换提醒【04分册1.6-2】"""
    if item.deleted_at is not None:
        return
    base = datetime.datetime.now()
    # 有效期提醒
    if item.expiry_date and _type_enabled(item.family_id, "ITEM_EXPIRY"):
        lead = _config_lead_days(item.family_id, "ITEM_EXPIRY", 7)
        cycle_at = datetime.datetime.combine(
            item.expiry_date - datetime.timedelta(days=lead), datetime.time.min)
        remind_at = max(cycle_at, base)
        generate_reminder(item.family_id, "ITEM", item.id, "ITEM_EXPIRY",
                          f"物品「{item.name}」有效期将至", remind_at, source, created_by, commit,
                          cycle_at=cycle_at)
    # 保修到期提醒
    if item.warranty_end_date and _type_enabled(item.family_id, "WARRANTY_EXPIRY"):
        lead = _config_lead_days(item.family_id, "WARRANTY_EXPIRY", 30)
        cycle_at = datetime.datetime.combine(
            item.warranty_end_date - datetime.timedelta(days=lead), datetime.time.min)
        remind_at = max(cycle_at, base)
        generate_reminder(item.family_id, "ITEM", item.id, "WARRANTY_EXPIRY",
                          f"物品「{item.name}」保修即将到期", remind_at, source, created_by, commit,
                          cycle_at=cycle_at)
    # 耗材更换提醒（Q6 耗材为物品属性）
    if item.is_consumable and item.next_replace_date and _type_enabled(
            item.family_id, "CONSUMABLE_REPLACE"):
        lead = _config_lead_days(item.family_id, "CONSUMABLE_REPLACE", 3)
        cycle_at = datetime.datetime.combine(
            item.next_replace_date - datetime.timedelta(days=lead), datetime.time.min)
        remind_at = max(cycle_at, base)
        generate_reminder(item.family_id, "ITEM", item.id, "CONSUMABLE_REPLACE",
                          f"耗材「{item.name}」建议更换", remind_at, source, created_by, commit,
                          cycle_at=cycle_at)


def generate_todo_reminder(todo, source="MANUAL", created_by=None, commit=False):
    """待办截止提醒：remind_at = due_at - lead_days【04分册1.6-2】"""
    if (todo.deleted_at is not None or not todo.due_at
            or todo.status not in ("PENDING", "IN_PROGRESS")):
        return
    if not _type_enabled(todo.family_id, "TODO_DUE"):
        return
    lead = _config_lead_days(todo.family_id, "TODO_DUE", 1)
    cycle_at = todo.due_at - datetime.timedelta(days=lead)
    remind_at = max(cycle_at, datetime.datetime.now())
    generate_reminder(todo.family_id, "TODO", todo.id, "TODO_DUE",
                      f"待办「{todo.title}」即将到期", remind_at, source, created_by, commit,
                      cycle_at=cycle_at)


def cancel_reminders(family_id, business_type, business_id, commit=False):
    """业务对象软删除时联动取消提醒【05分册6.2-4】"""
    rows = db.session.query(Reminder).filter(
        Reminder.family_id == family_id,
        Reminder.business_type == business_type,
        Reminder.business_id == business_id,
        Reminder.deleted_at.is_(None),
        Reminder.status.in_(["PENDING", "SENT"]),
    ).all()
    for r in rows:
        r.status = "CANCELLED"
    if commit:
        db.session.commit()


def write_history(family_id, record_type, title, *, target_type=None, target_id=None,
                  item_id=None, todo_id=None, detail=None, category_name=None, amount=None,
                  operator_id=None, source="MANUAL", before_snapshot=None,
                  after_snapshot=None, occurred_at=None, commit=False):
    """统一历史记录写入【05分册4.3】；购买支出统计以 history_record 为事实源【R1】"""
    record = HistoryRecord(
        family_id=family_id, record_type=record_type, target_type=target_type,
        target_id=target_id, item_id=item_id, todo_id=todo_id, title=title,
        detail=detail, category_name=category_name,
        amount=amount, occurred_at=occurred_at or datetime.datetime.now(),
        operator_id=operator_id, source=source,
        before_snapshot_json=before_snapshot, after_snapshot_json=after_snapshot)
    db.session.add(record)
    if commit:
        db.session.commit()
    return record


def refresh_item_reminders(item):
    """物品修改后重建其提醒（先取消旧的，再按最新字段生成）"""
    cancel_reminders(item.family_id, "ITEM", item.id)
    generate_item_reminders(item)
