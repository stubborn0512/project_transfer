"""空间备份预检与恢复：只处理当前空间，所有写入由调用方统一提交。"""
import datetime as dt

from app.common.response import BizError, parse_boolean, parse_integer
from app.extensions import db
from app.models import HistoryRecord, Item, ItemCategory, Reminder, ReminderConfig, Todo, TodoCategory
from app.services.reminder_service import generate_item_reminders, generate_todo_reminder

MODELS = {"item_categories": ItemCategory, "todo_categories": TodoCategory,
          "items": Item, "todos": Todo, "history": HistoryRecord,
          "reminders": Reminder, "reminder_configs": ReminderConfig}


def _datetime(value, field):
    if value in (None, ""):
        return None
    try:
        return dt.datetime.fromisoformat(value).replace(tzinfo=None)
    except (TypeError, ValueError):
        raise BizError("BACKUP_INVALID", f"{field} 时间格式不正确")


def _text(value, field, length=None, required=False):
    if value is None and not required:
        return None
    if not isinstance(value, str) or (required and not value.strip()):
        raise BizError("BACKUP_INVALID", f"{field} 必须为有效文本")
    if length and len(value) > length:
        raise BizError("BACKUP_INVALID", f"{field} 长度不能超过 {length}")
    return value


def _enum(value, choices, field):
    if value not in choices:
        raise BizError("BACKUP_INVALID", f"{field} 取值不合法")
    return value


def _id(value, field, optional=False):
    if optional and value in (None, "", 0, "0") and not isinstance(value, bool):
        return None
    return parse_integer(value, field, 1, 9223372036854775807)


def validate_backup(data, family_id):
    """预检所有行与关联，不写库；也在 apply 重做，防暂存内容变化。"""
    from app.api.items import ALLOWED_FIELDS as ITEM_FIELDS, _apply_fields as apply_item, _parse_amount
    from app.api.todos import ALLOWED_FIELDS as TODO_FIELDS, _apply_fields as apply_todo
    if not isinstance(data, dict) or data.get("version") != "v1":
        raise BizError("BACKUP_INVALID", "备份文件版本不兼容")
    normalized = {"same_space": data.get("family_id") == family_id}
    try:
        for section, model in MODELS.items():
            rows = data.get(section, [])
            if not isinstance(rows, list):
                raise BizError("BACKUP_INVALID", f"{section} 必须为数组")
            normalized[section] = []
            seen = set()
            for index, row in enumerate(rows):
                label = f"{section}[{index}]"
                if not isinstance(row, dict):
                    raise BizError("BACKUP_INVALID", f"{label} 必须为对象")
                rid = _id(row.get("id"), f"{label}.id")
                if rid in seen:
                    raise BizError("BACKUP_INVALID", f"{section} 包含重复 ID")
                seen.add(rid)
                result = {"id": rid}
                if section in ("items", "todos"):
                    fields = ITEM_FIELDS if section == "items" else TODO_FIELDS
                    required = "name" if section == "items" else "title"
                    _text(row.get(required), required, 120 if section == "items" else 200, True)
                    obj = model()
                    (apply_item if section == "items" else apply_todo)(obj, row)
                    for field in fields:
                        if field in row:
                            result[field] = getattr(obj, field)
                    result["category_id"] = _id(row.get("category_id"), "category_id", True)
                    result["source"] = _enum(row.get("source", "IMPORT"),
                                             ("MANUAL", "AI", "IMPORT"), "source")
                    if section == "todos":
                        result["completed_at"] = _datetime(row.get("completed_at"), "completed_at")
                elif section.endswith("categories"):
                    result.update(name=_text(row.get("name"), "name", 64, True),
                                  sort_order=parse_integer(row.get("sort_order", 0), "sort_order"),
                                  status=_enum(row.get("status", "ACTIVE"), ("ACTIVE", "DISABLED"), "status"))
                    if section == "item_categories":
                        result["parent_id"] = _id(row.get("parent_id"), "parent_id", True)
                        result["icon"] = _text(row.get("icon"), "icon", 128)
                        result["global"] = row.get("family_id") is None
                elif section == "history":
                    result.update(title=_text(row.get("title"), "title", 200, True),
                                  detail=_text(row.get("detail"), "detail"),
                                  category_name=_text(row.get("category_name"), "category_name", 64),
                                  record_type=_enum(row.get("record_type"),
                                                    ("PURCHASE", "REPAIR", "REPLACEMENT", "TODO_COMPLETE"), "record_type"),
                                  target_type=row.get("target_type"),
                                  target_id=_id(row.get("target_id"), "target_id", True),
                                  item_id=_id(row.get("item_id"), "item_id", True),
                                  todo_id=_id(row.get("todo_id"), "todo_id", True),
                                  amount=_parse_amount(row.get("amount"), "amount"),
                                  occurred_at=_datetime(row.get("occurred_at"), "occurred_at"),
                                  source=_enum(row.get("source", "IMPORT"),
                                               ("MANUAL", "AI", "SYSTEM", "IMPORT"), "source"))
                    if not result["occurred_at"]:
                        raise BizError("BACKUP_INVALID", "历史记录缺少 occurred_at")
                    if result["target_type"] is not None:
                        _enum(result["target_type"], ("ITEM", "TODO"), "target_type")
                    for field in ("before_snapshot_json", "after_snapshot_json"):
                        if row.get(field) is not None and not isinstance(row[field], (dict, list)):
                            raise BizError("BACKUP_INVALID", f"{field} 结构不正确")
                        result[field] = row.get(field)
                elif section == "reminders":
                    for field in ("business_type", "reminder_type", "status", "level"):
                        column = model.__table__.columns[field]
                        result[field] = _enum(row.get(field), column.type.enums, field)
                    result.update(business_id=_id(row.get("business_id"), "business_id"),
                                  title=_text(row.get("title"), "title", 200, True),
                                  advance_minutes=parse_integer(row.get("advance_minutes", 0), "advance_minutes"),
                                  repeat_rule=_text(row.get("repeat_rule"), "repeat_rule", 64), channel="IN_APP",
                                  source=_enum(row.get("source", "SYSTEM"), ("MANUAL", "AI", "SYSTEM"), "source"))
                    for field in ("remind_at", "next_remind_at", "last_sent_at"):
                        result[field] = _datetime(row.get(field), field)
                    if not result["remind_at"]:
                        raise BizError("BACKUP_INVALID", "提醒缺少 remind_at")
                else:
                    result.update(reminder_type=_enum(row.get("reminder_type"),
                                  ReminderConfig.__table__.columns["reminder_type"].type.enums, "reminder_type"),
                                  lead_days=parse_integer(row.get("lead_days", 1), "lead_days", 0, 36500),
                                  enabled=parse_boolean(row.get("enabled", True), "enabled"))
                for field in ("created_at", "updated_at"):
                    if row.get(field) is not None:
                        result[field] = _datetime(row[field], field)
                normalized[section].append(result)
        _validate_references(normalized, family_id)
    except BizError as error:
        if error.code == 5002:
            raise
        raise BizError("BACKUP_INVALID", error.message)
    return normalized


def _validate_references(data, family_id):
    ids = {section: {row["id"] for row in data[section]} for section in MODELS}

    def exists(section, rid):
        if rid is None or rid in ids[section]:
            return True
        if data["same_space"]:
            obj = db.session.get(MODELS[section], rid)
            return (obj is not None and obj.deleted_at is None
                    and (obj.family_id == family_id or
                         (section == "item_categories" and obj.family_id is None)))
        return False

    def require(section, rid):
        if not exists(section, rid):
            raise BizError("BACKUP_INVALID", f"{section} 关联 {rid} 缺失，请导出包含关联数据的完整备份")

    for row in data["item_categories"]:
        require("item_categories", row["parent_id"])
        if row["parent_id"] == row["id"]:
            raise BizError("BACKUP_INVALID", "分类不能以自身为父分类")
    for section, categories in (("items", "item_categories"), ("todos", "todo_categories")):
        for row in data[section]:
            require(categories, row["category_id"])
    for row in data["history"]:
        require("items", row["item_id"])
        require("todos", row["todo_id"])
        if row["target_type"]:
            require("items" if row["target_type"] == "ITEM" else "todos", row["target_id"])
    for row in data["reminders"]:
        require("items" if row["business_type"] == "ITEM" else "todos", row["business_id"])


def restore_backup(data, family_id, user_id, strategy):
    """依赖顺序恢复，并返回源 ID→新 ID 映射；不自行提交事务。"""
    imported = dict.fromkeys(MODELS, 0)
    skipped = dict.fromkeys(MODELS, 0)
    maps = {section: {} for section in MODELS}
    changed_items, changed_todos = [], []
    changed_categories = set()

    def mapped(section, rid):
        if rid is None:
            return None
        if rid in maps[section]:
            return maps[section][rid]
        obj = db.session.get(MODELS[section], rid) if data["same_space"] else None
        if (obj is not None and obj.deleted_at is None
                and (obj.family_id == family_id or
                     (section == "item_categories" and obj.family_id is None))):
            return obj.id
        raise BizError("BACKUP_INVALID", f"{section} 关联 {rid} 无法恢复")

    for section, model in MODELS.items():
        for row in data[section]:
            rid = row["id"]
            obj = None
            protected = False
            if section.endswith("categories"):
                # 分类按名称复用，跨空间绝不直接套用导出 ID；全局字典只读。
                query = model.query.filter(model.name == row["name"], model.deleted_at.is_(None))
                if section == "item_categories":
                    obj = query.filter(model.family_id.is_(None)).first()
                    protected = obj is not None
                if obj is None:
                    obj = query.filter(model.family_id == family_id).first()
            elif section == "reminder_configs":
                obj = model.query.filter_by(family_id=family_id, reminder_type=row["reminder_type"], deleted_at=None).first()
            elif data["same_space"]:
                existing = db.session.get(model, rid)
                if existing is not None and existing.family_id == family_id:
                    obj = existing
            if section == "items" and row.get("barcode"):
                duplicate = Item.query.filter_by(family_id=family_id, barcode=row["barcode"], deleted_at=None).first()
                if duplicate is not None and (obj is None or duplicate.id != obj.id):
                    obj = duplicate
            if obj is not None and (strategy == "skip" or protected):
                maps[section][rid] = obj.id
                skipped[section] += 1
                continue
            if obj is None:
                obj = model(family_id=family_id)
                db.session.add(obj)
                if hasattr(obj, "created_by"):
                    obj.created_by = user_id
            for field, value in row.items():
                if field in ("id", "global", "parent_id", "category_id", "target_id", "item_id", "todo_id", "business_id"):
                    continue
                setattr(obj, field, value)
            obj.deleted_at = None
            if hasattr(obj, "updated_by"):
                obj.updated_by = user_id
            if section in ("items", "todos"):
                obj.category_id = mapped("item_categories" if section == "items" else "todo_categories", row["category_id"])
                (changed_items if section == "items" else changed_todos).append(obj)
            elif section == "history":
                obj.item_id = mapped("items", row["item_id"])
                obj.todo_id = mapped("todos", row["todo_id"])
                obj.target_id = mapped("items" if row["target_type"] == "ITEM" else "todos", row["target_id"]) if row["target_type"] else None
                obj.operator_id = user_id
            elif section == "reminders":
                obj.business_id = mapped("items" if row["business_type"] == "ITEM" else "todos", row["business_id"])
            elif section == "item_categories":
                obj.parent_id = 0  # 所有分类取得 ID 后再映射父分类。
            db.session.flush()
            maps[section][rid] = obj.id
            imported[section] += 1
            if section == "item_categories":
                changed_categories.add(rid)
        if section == "item_categories":
            for row in data[section]:
                if row["id"] in changed_categories:
                    obj = db.session.get(ItemCategory, maps[section][row["id"]])
                    obj.parent_id = mapped(section, row["parent_id"]) or 0
    # 旧范围备份没有提醒快照时，从恢复后的业务对象生成提醒。
    if not data["reminders"]:
        for obj in changed_items:
            generate_item_reminders(obj, created_by=user_id)
        for obj in changed_todos:
            if obj.status not in ("COMPLETED", "CANCELLED"):
                generate_todo_reminder(obj, created_by=user_id)
    return imported, skipped, maps
