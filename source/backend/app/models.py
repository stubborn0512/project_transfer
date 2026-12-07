"""数据模型层：与《05-MySQL数据库设计》15张表一一对应【开题报告+技术设计】。

命名规范：字段与数据库一致（snake_case），软删除 deleted_at，时间戳 DATETIME(3)。
所有业务表以 family_id 作为数据隔离键（Q1 单人家庭空间）。
"""
from datetime import datetime

from app.extensions import db


def now():
    return datetime.now()


class TimestampMixin:
    """通用时间戳/软删除字段【技术设计1.3/1.4】"""
    created_at = db.Column(db.DateTime(3), nullable=False, default=now)
    updated_at = db.Column(db.DateTime(3), nullable=False, default=now, onupdate=now)
    deleted_at = db.Column(db.DateTime(3), nullable=True)


# ---------- 1. sys_user 用户表【开题报告】 ----------
class User(db.Model, TimestampMixin):
    __tablename__ = "sys_user"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    username = db.Column(db.String(64), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum("USER", "ADMIN", name="user_role"), nullable=False, default="USER")
    nickname = db.Column(db.String(64))
    real_name = db.Column(db.String(64))
    phone = db.Column(db.String(20), unique=True)
    email = db.Column(db.String(128), unique=True)
    avatar_url = db.Column(db.String(512))
    status = db.Column(db.Enum("ACTIVE", "DISABLED", "PENDING", name="user_status"),
                       nullable=False, default="ACTIVE")
    token_version = db.Column(db.Integer, nullable=False, default=1)
    last_login_at = db.Column(db.DateTime(3))
    password_updated_at = db.Column(db.DateTime(3))

    def to_dict(self, include_private=False):
        data = {
            "id": self.id,
            "username": self.username,
            "role": self.role,
            "nickname": self.nickname,
            "avatar_url": self.avatar_url,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_private:
            data.update({
                "real_name": self.real_name,
                "phone": self.phone,
                "email": self.email,
                "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            })
        return data


# ---------- 2. family_space 家庭空间表【技术设计，Q1 1:1】 ----------
class FamilySpace(db.Model, TimestampMixin):
    __tablename__ = "family_space"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    owner_user_id = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="RESTRICT"),
                              nullable=False, unique=True)
    description = db.Column(db.String(500))
    status = db.Column(db.Enum("ACTIVE", "ARCHIVED", name="space_status"),
                       nullable=False, default="ACTIVE")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "owner_user_id": self.owner_user_id,
            "description": self.description,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ---------- 3. item_category 物品分类表【开题报告】 ----------
class ItemCategory(db.Model, TimestampMixin):
    __tablename__ = "item_category"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="CASCADE"))
    name = db.Column(db.String(64), nullable=False)
    parent_id = db.Column(db.BigInteger, nullable=False, default=0)
    icon = db.Column(db.String(128))
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.Enum("ACTIVE", "DISABLED", name="category_status"),
                       nullable=False, default="ACTIVE")

    def to_dict(self, item_count=None):
        data = {
            "id": self.id,
            "family_id": self.family_id,
            "name": self.name,
            "parent_id": self.parent_id,
            "icon": self.icon,
            "sort_order": self.sort_order,
            "status": self.status,
        }
        if item_count is not None:
            data["item_count"] = item_count
        return data


# ---------- 4. todo_category 待办分类表【技术设计】 ----------
class TodoCategory(db.Model, TimestampMixin):
    __tablename__ = "todo_category"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="CASCADE"),
                          nullable=False)
    name = db.Column(db.String(64), nullable=False)
    parent_id = db.Column(db.BigInteger, nullable=False, default=0)
    icon = db.Column(db.String(128))
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.Enum("ACTIVE", "DISABLED", name="todo_category_status"),
                       nullable=False, default="ACTIVE")

    def to_dict(self, item_count=None):
        data = {
            "id": self.id,
            "family_id": self.family_id,
            "name": self.name,
            "parent_id": self.parent_id,
            "icon": self.icon,
            "sort_order": self.sort_order,
            "status": self.status,
        }
        if item_count is not None:
            data["item_count"] = item_count
        return data


# ---------- 5. item 物品表【开题报告】 ----------
class Item(db.Model, TimestampMixin):
    __tablename__ = "item"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="CASCADE"),
                          nullable=False, index=True)
    category_id = db.Column(db.BigInteger, db.ForeignKey("item_category.id", ondelete="SET NULL"))
    name = db.Column(db.String(120), nullable=False)
    spec_model = db.Column(db.String(120))
    barcode = db.Column(db.String(64))
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit = db.Column(db.String(20), default="件")
    location = db.Column(db.String(120))
    purchase_date = db.Column(db.Date)
    purchase_channel = db.Column(db.String(80))
    purchase_amount = db.Column(db.Numeric(12, 2))
    purchase_info = db.Column(db.String(255))
    warranty_start_date = db.Column(db.Date)
    warranty_end_date = db.Column(db.Date)
    expiry_date = db.Column(db.Date)
    is_consumable = db.Column(db.Boolean, nullable=False, default=False)
    replacement_cycle_days = db.Column(db.Integer)
    last_replaced_date = db.Column(db.Date)
    next_replace_date = db.Column(db.Date)
    status = db.Column(
        db.Enum("IN_USE", "IDLE", "REPAIRING", "EXPIRED", "DISCARDED", "LOST", name="item_status"),
        nullable=False, default="IN_USE")
    image_url = db.Column(db.String(512))
    remark = db.Column(db.String(500))
    source = db.Column(db.Enum("MANUAL", "AI", "IMPORT", name="item_source"),
                       nullable=False, default="MANUAL")
    created_by = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))
    updated_by = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))

    def to_dict(self, category_name=None):
        return {
            "id": self.id,
            "family_id": self.family_id,
            "category_id": self.category_id,
            "category_name": category_name,
            "name": self.name,
            "spec_model": self.spec_model,
            "barcode": self.barcode,
            "quantity": self.quantity,
            "unit": self.unit,
            "location": self.location,
            "purchase_date": self.purchase_date.isoformat() if self.purchase_date else None,
            "purchase_channel": self.purchase_channel,
            "purchase_amount": float(self.purchase_amount) if self.purchase_amount is not None else None,
            "purchase_info": self.purchase_info,
            "warranty_start_date": self.warranty_start_date.isoformat() if self.warranty_start_date else None,
            "warranty_end_date": self.warranty_end_date.isoformat() if self.warranty_end_date else None,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "is_consumable": bool(self.is_consumable),
            "replacement_cycle_days": self.replacement_cycle_days,
            "last_replaced_date": self.last_replaced_date.isoformat() if self.last_replaced_date else None,
            "next_replace_date": self.next_replace_date.isoformat() if self.next_replace_date else None,
            "status": self.status,
            "image_url": self.image_url,
            "remark": self.remark,
            "source": self.source,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ---------- 6. todo 待办表【开题报告】 ----------
class Todo(db.Model, TimestampMixin):
    __tablename__ = "todo"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="CASCADE"),
                          nullable=False, index=True)
    category_id = db.Column(db.BigInteger, db.ForeignKey("todo_category.id", ondelete="SET NULL"))
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(
        db.Enum("PENDING", "IN_PROGRESS", "COMPLETED", "CANCELLED", name="todo_status"),
        nullable=False, default="PENDING")
    priority = db.Column(db.Enum("LOW", "MEDIUM", "HIGH", "URGENT", name="todo_priority"),
                         nullable=False, default="MEDIUM")
    due_at = db.Column(db.DateTime(3))
    completed_at = db.Column(db.DateTime(3))
    assignee_id = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))
    is_all_day = db.Column(db.Boolean, nullable=False, default=False)
    source = db.Column(db.Enum("MANUAL", "AI", "IMPORT", name="todo_source"),
                       nullable=False, default="MANUAL")
    created_by = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))
    updated_by = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))

    def to_dict(self, category_name=None):
        return {
            "id": self.id,
            "family_id": self.family_id,
            "category_id": self.category_id,
            "category_name": category_name,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "due_at": self.due_at.isoformat() if self.due_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "is_all_day": bool(self.is_all_day),
            "source": self.source,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ---------- 7. reminder 提醒表【开题报告，Q7 仅站内】 ----------
class Reminder(db.Model, TimestampMixin):
    __tablename__ = "reminder"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="CASCADE"),
                          nullable=False, index=True)
    business_type = db.Column(db.Enum("TODO", "ITEM", name="reminder_business_type"), nullable=False)
    business_id = db.Column(db.BigInteger, nullable=False)
    reminder_type = db.Column(
        db.Enum("TODO_DUE", "ITEM_EXPIRY", "WARRANTY_EXPIRY", "CONSUMABLE_REPLACE",
                name="reminder_type"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    remind_at = db.Column(db.DateTime(3), nullable=False)
    advance_minutes = db.Column(db.Integer, nullable=False, default=0)
    repeat_rule = db.Column(db.String(64))
    next_remind_at = db.Column(db.DateTime(3))
    channel = db.Column(db.Enum("IN_APP", name="reminder_channel"), nullable=False, default="IN_APP")
    status = db.Column(db.Enum("PENDING", "SENT", "DONE", "CANCELLED", name="reminder_status"),
                       nullable=False, default="PENDING")
    level = db.Column(db.Enum("UPCOMING", "OVERDUE", name="reminder_level"),
                      nullable=False, default="UPCOMING")
    last_sent_at = db.Column(db.DateTime(3))
    source = db.Column(db.Enum("MANUAL", "AI", "SYSTEM", name="reminder_source"),
                       nullable=False, default="MANUAL")
    created_by = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))

    def to_dict(self):
        return {
            "id": self.id,
            "family_id": self.family_id,
            "business_type": self.business_type,
            "business_id": self.business_id,
            "reminder_type": self.reminder_type,
            "title": self.title,
            "remind_at": self.remind_at.isoformat() if self.remind_at else None,
            "next_remind_at": self.next_remind_at.isoformat() if self.next_remind_at else None,
            "channel": self.channel,
            "status": self.status,
            "level": self.level,
            "last_sent_at": self.last_sent_at.isoformat() if self.last_sent_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ---------- 8. reminder_config 提醒配置表【技术设计】 ----------
class ReminderConfig(db.Model, TimestampMixin):
    __tablename__ = "reminder_config"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="CASCADE"),
                          nullable=False)
    reminder_type = db.Column(
        db.Enum("TODO_DUE", "ITEM_EXPIRY", "WARRANTY_EXPIRY", "CONSUMABLE_REPLACE",
                name="reminder_config_type"), nullable=False)
    lead_days = db.Column(db.Integer, nullable=False, default=1)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    updated_by = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))

    __table_args__ = (db.UniqueConstraint("family_id", "reminder_type",
                                          name="uk_reminder_config_family_type"),)

    def to_dict(self):
        return {
            "id": self.id,
            "reminder_type": self.reminder_type,
            "lead_days": self.lead_days,
            "enabled": bool(self.enabled),
        }


# ---------- 9. history_record 历史记录表【开题报告，Q11 软删除】 ----------
class HistoryRecord(db.Model, TimestampMixin):
    __tablename__ = "history_record"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="CASCADE"),
                          nullable=False, index=True)
    record_type = db.Column(
        db.Enum("PURCHASE", "REPAIR", "REPLACEMENT", "TODO_COMPLETE", name="history_type"),
        nullable=False)
    target_type = db.Column(db.Enum("ITEM", "TODO", name="history_target_type"))
    target_id = db.Column(db.BigInteger)
    item_id = db.Column(db.BigInteger, db.ForeignKey("item.id", ondelete="SET NULL"), index=True)
    todo_id = db.Column(db.BigInteger, db.ForeignKey("todo.id", ondelete="SET NULL"), index=True)
    title = db.Column(db.String(200), nullable=False)
    detail = db.Column(db.Text)
    category_name = db.Column(db.String(64))
    amount = db.Column(db.Numeric(12, 2))
    occurred_at = db.Column(db.DateTime(3), nullable=False, default=now)
    operator_id = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))
    source = db.Column(db.Enum("MANUAL", "AI", "SYSTEM", "IMPORT", name="history_source"),
                       nullable=False, default="MANUAL")
    before_snapshot_json = db.Column(db.JSON)
    after_snapshot_json = db.Column(db.JSON)

    def to_dict(self):
        return {
            "id": self.id,
            "family_id": self.family_id,
            "record_type": self.record_type,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "item_id": self.item_id,
            "todo_id": self.todo_id,
            "title": self.title,
            "detail": self.detail,
            "category_name": self.category_name,
            "amount": float(self.amount) if self.amount is not None else None,
            "occurred_at": self.occurred_at.isoformat() if self.occurred_at else None,
            "source": self.source,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ---------- 10. announcement 公告表【技术设计，Q9 全局】 ----------
class Announcement(db.Model, TimestampMixin):
    __tablename__ = "announcement"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    publisher_id = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    level = db.Column(db.Enum("NORMAL", "IMPORTANT", name="announcement_level"),
                      nullable=False, default="NORMAL")
    status = db.Column(db.Enum("DRAFT", "PUBLISHED", "OFFLINE", name="announcement_status"),
                       nullable=False, default="DRAFT")
    published_at = db.Column(db.DateTime(3))
    expires_at = db.Column(db.DateTime(3))

    def to_dict(self, publisher_name=None):
        return {
            "id": self.id,
            "publisher_id": self.publisher_id,
            "publisher_name": publisher_name,
            "title": self.title,
            "content": self.content,
            "level": self.level,
            "status": self.status,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ---------- 11. ai_chat_session AI问答会话表【技术设计，Q12 按用户隔离】 ----------
class AiChatSession(db.Model, TimestampMixin):
    __tablename__ = "ai_chat_session"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="CASCADE"),
                          nullable=False)
    user_id = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="CASCADE"),
                        nullable=False, index=True)
    title = db.Column(db.String(200))
    model = db.Column(db.String(64))
    status = db.Column(db.Enum("ACTIVE", "ARCHIVED", "DELETED", name="ai_session_status"),
                       nullable=False, default="ACTIVE")
    context_json = db.Column(db.JSON)
    last_message_at = db.Column(db.DateTime(3))

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title or "新会话",
            "model": self.model,
            "status": self.status,
            "last_message_at": self.last_message_at.isoformat() if self.last_message_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ---------- 12. ai_chat_message AI问答消息表【技术设计】 ----------
class AiChatMessage(db.Model, TimestampMixin):
    __tablename__ = "ai_chat_message"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    session_id = db.Column(db.BigInteger, db.ForeignKey("ai_chat_session.id", ondelete="CASCADE"),
                           nullable=False, index=True)
    role = db.Column(db.Enum("USER", "ASSISTANT", "SYSTEM", name="ai_message_role"), nullable=False)
    content = db.Column(db.Text, nullable=False)
    token_count = db.Column(db.Integer)
    latency_ms = db.Column(db.Integer)
    reference_json = db.Column(db.JSON)
    trace_id = db.Column(db.String(64), index=True)
    prompt_version = db.Column(db.String(32))
    feedback = db.Column(db.Enum("GOOD", "BAD", name="ai_feedback"))

    def to_dict(self):
        return {
            "id": self.id,
            "session_id": self.session_id,
            "role": self.role,
            "content": self.content,
            "reference_json": self.reference_json,
            "latency_ms": self.latency_ms,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ---------- 13. ai_capture_draft AI辅助录入待确认表【技术设计，Q2 两阶段】 ----------
class AiCaptureDraft(db.Model, TimestampMixin):
    __tablename__ = "ai_capture_draft"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="CASCADE"),
                          nullable=False)
    user_id = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))
    source_message_id = db.Column(db.BigInteger,
                                  db.ForeignKey("ai_chat_message.id", ondelete="SET NULL"))
    target_type = db.Column(db.Enum("ITEM", "TODO", "REMINDER", name="draft_target_type"),
                            nullable=False)
    form_type = db.Column(db.String(64), nullable=False)
    raw_text = db.Column(db.Text)
    suggested_json = db.Column(db.JSON, nullable=False)
    confidence = db.Column(db.Numeric(5, 4))
    status = db.Column(db.Enum("PENDING", "CONFIRMED", "DISCARDED", "EXPIRED", name="draft_status"),
                       nullable=False, default="PENDING")
    confirmed_payload_json = db.Column(db.JSON)
    related_item_id = db.Column(db.BigInteger, db.ForeignKey("item.id", ondelete="SET NULL"))
    related_todo_id = db.Column(db.BigInteger, db.ForeignKey("todo.id", ondelete="SET NULL"))
    confirmed_by = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))
    confirmed_at = db.Column(db.DateTime(3))
    expires_at = db.Column(db.DateTime(3))

    def to_dict(self):
        return {
            "id": self.id,
            "target_type": self.target_type,
            "form_type": self.form_type,
            "raw_text": self.raw_text,
            "suggested_json": self.suggested_json,
            "confidence": float(self.confidence) if self.confidence is not None else None,
            "status": self.status,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ---------- 14. operation_log 操作日志表【技术设计】 ----------
class OperationLog(db.Model):
    __tablename__ = "operation_log"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="SET NULL"))
    operator_id = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))
    module = db.Column(db.String(64), nullable=False)
    action = db.Column(db.String(64), nullable=False)
    target_type = db.Column(db.String(64))
    target_id = db.Column(db.BigInteger)
    before_data_json = db.Column(db.JSON)
    after_data_json = db.Column(db.JSON)
    ip = db.Column(db.String(64))
    user_agent = db.Column(db.String(512))
    request_id = db.Column(db.String(64))
    result = db.Column(db.Enum("SUCCESS", "FAILED", name="log_result"), nullable=False,
                       default="SUCCESS")
    error_message = db.Column(db.String(500))
    created_at = db.Column(db.DateTime(3), nullable=False, default=now)

    def to_dict(self, operator_name=None):
        return {
            "id": self.id,
            "module": self.module,
            "action": self.action,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "operator_id": self.operator_id,
            "operator_name": operator_name,
            "ip": self.ip,
            "result": self.result,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ---------- 15. backup_record 备份恢复记录表【技术设计，Q3/Q10】 ----------
class BackupRecord(db.Model, TimestampMixin):
    __tablename__ = "backup_record"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    family_id = db.Column(db.BigInteger, db.ForeignKey("family_space.id", ondelete="SET NULL"))
    owner_user_id = db.Column(db.BigInteger, index=True)
    operator_id = db.Column(db.BigInteger, db.ForeignKey("sys_user.id", ondelete="SET NULL"))
    operation_type = db.Column(db.Enum("EXPORT", "IMPORT", "RESTORE", name="backup_op_type"),
                               nullable=False)
    scope = db.Column(db.Enum("FULL", "SPACE", name="backup_scope"), nullable=False)
    file_name = db.Column(db.String(255))
    file_path = db.Column(db.String(512))
    file_size = db.Column(db.BigInteger)
    checksum = db.Column(db.String(128))
    format = db.Column(db.Enum("SQL", "JSON", "XLSX", name="backup_format"),
                       nullable=False, default="JSON")
    status = db.Column(db.Enum("RUNNING", "SUCCESS", "FAILED", name="backup_status"),
                       nullable=False, default="RUNNING")
    progress = db.Column(db.SmallInteger, nullable=False, default=0)
    row_counts_json = db.Column(db.JSON)
    restored_from_id = db.Column(db.BigInteger, db.ForeignKey("backup_record.id", ondelete="SET NULL"))
    started_at = db.Column(db.DateTime(3), nullable=False, default=now)
    finished_at = db.Column(db.DateTime(3))
    error_message = db.Column(db.String(500))

    def to_dict(self):
        return {
            "id": self.id,
            "operation_type": self.operation_type,
            "scope": self.scope,
            "file_name": self.file_name,
            "file_size": self.file_size,
            "format": self.format,
            "status": self.status,
            "row_counts_json": self.row_counts_json,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
        }
