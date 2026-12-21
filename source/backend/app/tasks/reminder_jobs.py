"""提醒扫描任务【04分册1.6】：APScheduler 定时扫描，幂等生成站内提醒。

- 每 10 分钟增量扫描未来 24 小时内到期项
- 每日 02:00 全量扫描（覆盖所有未删除记录）
- 将到期的 PENDING 提醒置 SENT（供前端拉取与角标）
"""
import datetime
import logging

from app.extensions import db
from app.models import Item, Reminder, Todo
from app.services.reminder_service import (generate_item_reminders, generate_todo_reminder)

logger = logging.getLogger("reminder_jobs")


def _mark_due_pending_as_sent():
    """将 remind_at 已到且仍为 PENDING 的提醒置为 SENT（用户可拉取）"""
    now = datetime.datetime.now()
    rows = Reminder.query.filter(Reminder.status == "PENDING",
                                 Reminder.remind_at <= now,
                                 Reminder.deleted_at.is_(None)).all()
    for r in rows:
        r.status = "SENT"
        r.last_sent_at = now
    if rows:
        db.session.commit()
    return len(rows)


def scan_and_generate(full=False):
    """扫描物品/待办，幂等生成提醒；返回统计"""
    stats = {"items": 0, "todos": 0, "sent": 0}
    try:
        now = datetime.datetime.now()
        with db.session.no_autoflush:
            if full:
                items = Item.query.filter(Item.deleted_at.is_(None)).all()
                todos = Todo.query.filter(Todo.deleted_at.is_(None),
                                          Todo.status.in_(["PENDING", "IN_PROGRESS"])).all()
            else:
                horizon = (now + datetime.timedelta(hours=24)).date()
                from sqlalchemy import and_, or_
                items = Item.query.filter(
                    Item.deleted_at.is_(None),
                    or_(and_(Item.expiry_date.is_not(None), Item.expiry_date <= horizon),
                        and_(Item.warranty_end_date.is_not(None),
                             Item.warranty_end_date <= horizon),
                        and_(Item.next_replace_date.is_not(None),
                             Item.next_replace_date <= horizon))
                ).all()
                todos = Todo.query.filter(
                    Todo.deleted_at.is_(None),
                    Todo.status.in_(["PENDING", "IN_PROGRESS"]),
                    Todo.due_at.is_not(None),
                    Todo.due_at <= now + datetime.timedelta(hours=24)).all()

            for item in items:
                generate_item_reminders(item, source="SYSTEM")
                stats["items"] += 1
            for todo in todos:
                generate_todo_reminder(todo, source="SYSTEM")
                stats["todos"] += 1
        db.session.commit()
        stats["sent"] = _mark_due_pending_as_sent()
    except Exception as e:
        db.session.rollback()
        logger.exception("提醒扫描失败: %s", e)
    logger.info("提醒扫描完成(full=%s): %s", full, stats)
    return stats


def init_scheduler(app):
    from apscheduler.schedulers.background import BackgroundScheduler

    scheduler = BackgroundScheduler(daemon=True)
    interval = app.config["REMINDER_SCAN_INTERVAL_MINUTES"]

    def incremental_job():
        with app.app_context():
            scan_and_generate(full=False)

    def full_job():
        with app.app_context():
            scan_and_generate(full=True)

    scheduler.add_job(incremental_job, "interval", minutes=interval, id="reminder_incremental")
    scheduler.add_job(full_job, "cron", hour=app.config["REMINDER_FULL_SCAN_HOUR"],
                      id="reminder_daily_full")
    scheduler.start()
    app.extensions["reminder_scheduler"] = scheduler

    # 启动时立即执行一次增量扫描，保证演示时提醒即时可见
    with app.app_context():
        scan_and_generate(full=False)

    import atexit
    atexit.register(lambda: scheduler.shutdown(wait=False) if scheduler.running else None)
