"""备份恢复模块【04分册2.11，Q3/Q10】：用户仅本人空间；导出 JSON（R2 裁决）；
导入 preview → apply，默认 skip，未确认禁止覆盖。管理员全库备份见 admin 模块。
"""
import datetime
import hashlib
import json
import os
import uuid

from flask import Blueprint, current_app, g, request, send_from_directory

from app.common.auth import user_required
from app.common.response import BizError, ok
from app.extensions import db
from app.models import (BackupRecord, HistoryRecord, Item, ItemCategory, Reminder,
                        ReminderConfig, Todo, TodoCategory)

bp = Blueprint("backup", __name__)


def _export_space_data(family_id, scope="all"):
    """导出本人空间业务数据（JSON）【R2：备份导入仅 JSON】"""
    data = {
        "version": "v1",
        "exported_at": datetime.datetime.now().isoformat(),
        "family_id": family_id,
        "scope": scope,
    }
    include = {
        "all": ["items", "todos", "history", "reminders", "categories", "configs"],
        "items": ["items", "categories"],
        "todos": ["todos"],
        "history": ["history"],
    }.get(scope, ["items", "todos", "history"])

    if "categories" in include:
        data["item_categories"] = [c.to_dict() for c in ItemCategory.query.filter(
            ItemCategory.family_id == family_id, ItemCategory.deleted_at.is_(None)).all()]
        data["todo_categories"] = [c.to_dict() for c in TodoCategory.query.filter(
            TodoCategory.family_id == family_id, TodoCategory.deleted_at.is_(None)).all()]
    if "items" in include:
        data["items"] = [i.to_dict() for i in Item.query.filter(
            Item.family_id == family_id, Item.deleted_at.is_(None)).all()]
    if "todos" in include:
        data["todos"] = [t.to_dict() for t in Todo.query.filter(
            Todo.family_id == family_id, Todo.deleted_at.is_(None)).all()]
    if "history" in include:
        data["history"] = [h.to_dict() for h in HistoryRecord.query.filter(
            HistoryRecord.family_id == family_id, HistoryRecord.deleted_at.is_(None)).all()]
    if "reminders" in include:
        data["reminders"] = [r.to_dict() for r in Reminder.query.filter(
            Reminder.family_id == family_id, Reminder.deleted_at.is_(None)).all()]
    if "configs" in include:
        data["reminder_configs"] = [c.to_dict() for c in ReminderConfig.query.filter(
            ReminderConfig.family_id == family_id, ReminderConfig.deleted_at.is_(None)).all()]
    return data


@bp.post("/export")
@user_required
def export_backup():
    """导出本人空间数据（scope=all|items|todos|history, format=json）"""
    data = request.get_json(silent=True) or {}
    scope = data.get("scope", "all")
    if scope not in ("all", "items", "todos", "history"):
        raise BizError("VALIDATION_FAILED", "scope 仅支持 all|items|todos|history")

    export_data = _export_space_data(g.family_id, scope)
    content = json.dumps(export_data, ensure_ascii=False, indent=2, default=str)

    backup_dir = current_app.config["BACKUP_DIR"]
    os.makedirs(backup_dir, exist_ok=True)
    filename = f"space_{g.family_id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    file_path = os.path.join(backup_dir, filename)
    with open(file_path, "w", encoding="utf-8") as fh:
        fh.write(content)

    checksum = hashlib.sha256(content.encode("utf-8")).hexdigest()
    row_counts = {k: len(v) for k, v in export_data.items() if isinstance(v, list)}

    record = BackupRecord(family_id=g.family_id, owner_user_id=g.current_user.id,
                          operator_id=g.current_user.id, operation_type="EXPORT",
                          scope="SPACE", file_name=filename, file_path=file_path,
                          file_size=len(content.encode("utf-8")), checksum=checksum,
                          format="JSON", status="SUCCESS", progress=100,
                          row_counts_json=row_counts,
                          started_at=datetime.datetime.now(),
                          finished_at=datetime.datetime.now())
    db.session.add(record)
    db.session.commit()

    from app.models import OperationLog
    db.session.add(OperationLog(family_id=g.family_id, operator_id=g.current_user.id,
                                module="BACKUP", action="EXPORT", target_type="SPACE",
                                target_id=g.family_id, after_data_json=row_counts))
    db.session.commit()

    return ok({"record": record.to_dict(),
               "download_token": _sign_download(record.id),
               "row_counts": row_counts}, message="导出成功", http_status=201)


def _sign_download(record_id):
    """一次性签名 token（短时有效）【04分册2.11】"""
    token = uuid.uuid4().hex
    _download_tokens[token] = {"record_id": record_id,
                               "user_id": g.current_user.id,
                               "expires": datetime.datetime.now() + datetime.timedelta(minutes=10)}
    return token


_download_tokens = {}


@bp.get("/download/<token>")
def download_backup(token):
    info = _download_tokens.get(token)
    if not info or info["expires"] < datetime.datetime.now():
        _download_tokens.pop(token, None)
        raise BizError("NOT_FOUND", "下载链接无效或已过期")
    _download_tokens.pop(token, None)  # 一次性使用

    record = db.session.get(BackupRecord, info["record_id"])
    if record is None or record.owner_user_id != info["user_id"] or not record.file_path:
        raise BizError("NOT_FOUND")
    return send_from_directory(os.path.dirname(record.file_path),
                               os.path.basename(record.file_path),
                               as_attachment=True, download_name=record.file_name)


@bp.post("/import/preview")
@user_required
def import_preview():
    """上传备份文件并预检：返回冲突清单与 upload_token，不写业务表【Q10】"""
    f = request.files.get("file")
    if f is None or not f.filename:
        raise BizError("VALIDATION_FAILED", "缺少文件字段 file")
    if not f.filename.lower().endswith(".json"):
        raise BizError("BACKUP_INVALID", "仅支持 JSON 格式备份文件（R2）")

    raw = f.read()
    if len(raw) > 10 * 1024 * 1024:
        raise BizError("BACKUP_INVALID", "备份文件不能超过 10MB")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise BizError("BACKUP_INVALID", "备份文件内容不是合法 JSON")
    if not isinstance(data, dict) or data.get("version") != "v1":
        raise BizError("BACKUP_INVALID", "备份文件版本不兼容")

    items = data.get("items") or []
    todos = data.get("todos") or []
    # 冲突检测：同 ID 已存在
    existing_item_ids = {i.id for i in Item.query.filter(Item.family_id == g.family_id).all()}
    existing_todo_ids = {t.id for t in Todo.query.filter(Todo.family_id == g.family_id).all()}
    item_conflicts = [i.get("id") for i in items if i.get("id") in existing_item_ids]
    todo_conflicts = [t.get("id") for t in todos if t.get("id") in existing_todo_ids]

    # 暂存文件等待 apply
    backup_dir = current_app.config["BACKUP_DIR"]
    os.makedirs(backup_dir, exist_ok=True)
    upload_token = uuid.uuid4().hex
    staged_name = f"staged_{upload_token}.json"
    staged_path = os.path.join(backup_dir, staged_name)
    with open(staged_path, "w", encoding="utf-8") as fh:
        fh.write(raw.decode("utf-8"))
    _import_tokens[upload_token] = {"user_id": g.current_user.id, "family_id": g.family_id,
                                    "path": staged_path,
                                    "expires": datetime.datetime.now() + datetime.timedelta(minutes=15)}

    return ok({
        "upload_token": upload_token,
        "summary": {
            "items": len(items), "todos": len(todos),
            "history": len(data.get("history") or []),
            "item_categories": len(data.get("item_categories") or []),
            "todo_categories": len(data.get("todo_categories") or []),
        },
        "conflicts": {"items": item_conflicts, "todos": todo_conflicts,
                      "total": len(item_conflicts) + len(todo_conflicts)},
        "conflict_strategy_default": "skip",
    }, message="预检完成")


_import_tokens = {}


@bp.post("/import/apply")
@user_required
def import_apply():
    """按预览结果应用导入：conflict_strategy=skip|overwrite；overwrite 需显式确认【Q10】"""
    data = request.get_json(silent=True) or {}
    upload_token = data.get("upload_token")
    confirm = data.get("confirm") is True
    strategy = data.get("conflict_strategy", "skip")
    overwrite_confirmed = data.get("overwrite_confirmed") is True

    info = _import_tokens.get(upload_token)
    if not info or info["expires"] < datetime.datetime.now():
        raise BizError("BACKUP_INVALID", "导入会话无效或已过期，请重新 preview")
    if info["user_id"] != g.current_user.id or info["family_id"] != g.family_id:
        raise BizError("FORBIDDEN")
    if not confirm:
        raise BizError("IMPORT_CONFLICT", "必须显式 confirm=true 才能应用导入")
    if strategy not in ("skip", "overwrite"):
        raise BizError("VALIDATION_FAILED", "conflict_strategy 仅支持 skip|overwrite")
    if strategy == "overwrite" and not overwrite_confirmed:
        raise BizError("IMPORT_CONFLICT", "覆盖冲突必须额外传 overwrite_confirmed=true")

    with open(info["path"], "r", encoding="utf-8") as fh:
        backup_data = json.load(fh)

    # 导入字段值校验（与手工录入同一标准）：空名称/负数量/非法状态直接拒绝整个导入
    ITEM_STATUSES = ("IN_USE", "IDLE", "REPAIRING", "EXPIRED", "DISCARDED", "LOST")
    TODO_STATUSES = ("PENDING", "IN_PROGRESS", "COMPLETED", "CANCELLED")
    PRIORITIES = ("LOW", "MEDIUM", "HIGH", "URGENT")
    for row in backup_data.get("items") or []:
        if not (row.get("name") or "").strip():
            raise BizError("BACKUP_INVALID", f"备份文件存在无名称物品（id={row.get('id')}），已中止导入")
        if row.get("quantity") is not None:
            try:
                if int(row["quantity"]) < 0:
                    raise ValueError
            except (TypeError, ValueError):
                raise BizError("BACKUP_INVALID", f"备份文件物品数量非法（id={row.get('id')}），已中止导入")
        if row.get("status") is not None and row["status"] not in ITEM_STATUSES:
            raise BizError("BACKUP_INVALID", f"备份文件物品状态非法（id={row.get('id')}），已中止导入")
        if row.get("purchase_amount") is not None:
            try:
                if float(row["purchase_amount"]) < 0:
                    raise ValueError
            except (TypeError, ValueError):
                raise BizError("BACKUP_INVALID", f"备份文件物品金额非法（id={row.get('id')}），已中止导入")
    for row in backup_data.get("todos") or []:
        if not (row.get("title") or "").strip():
            raise BizError("BACKUP_INVALID", f"备份文件存在无标题待办（id={row.get('id')}），已中止导入")
        if row.get("status") is not None and row["status"] not in TODO_STATUSES:
            raise BizError("BACKUP_INVALID", f"备份文件待办状态非法（id={row.get('id')}），已中止导入")
        if row.get("priority") is not None and row["priority"] not in PRIORITIES:
            raise BizError("BACKUP_INVALID", f"备份文件待办优先级非法（id={row.get('id')}），已中止导入")

    imported, skipped = {"items": 0, "todos": 0, "history": 0}, {"items": 0, "todos": 0}
    existing_item_ids = {i.id for i in Item.query.filter(Item.family_id == g.family_id).all()}
    existing_todo_ids = {t.id for t in Todo.query.filter(Todo.family_id == g.family_id).all()}

    def _parse_date(value):
        if not value:
            return None
        try:
            return datetime.datetime.fromisoformat(str(value)).date()
        except ValueError:
            return None

    for row in backup_data.get("items") or []:
        rid = row.get("id")
        if rid and rid in existing_item_ids:
            if strategy == "skip":
                skipped["items"] += 1
                continue
            obj = db.session.get(Item, rid)
            skipped["items"] += 0  # overwrite 覆盖计入导入
        else:
            obj = Item(family_id=g.family_id)
            db.session.add(obj)
        obj.name = row.get("name") or obj.name
        obj.quantity = row.get("quantity") or 1
        obj.unit = row.get("unit") or "件"
        for key in ("spec_model", "barcode", "location", "purchase_channel", "purchase_info",
                    "warranty_start_date", "warranty_end_date", "expiry_date", "remark",
                    "last_replaced_date", "next_replace_date", "image_url", "status", "source"):
            if key in row and row[key]:
                if key.endswith("_date"):
                    obj.__setattr__(key, _parse_date(row[key]))
                else:
                    obj.__setattr__(key, row[key])
        if row.get("purchase_amount") is not None:
            try:
                obj.purchase_amount = round(float(row["purchase_amount"]), 2)
            except (TypeError, ValueError):
                pass
        obj.is_consumable = bool(row.get("is_consumable"))
        if row.get("replacement_cycle_days"):
            obj.replacement_cycle_days = int(row["replacement_cycle_days"])
        obj.updated_by = g.current_user.id
        imported["items"] += 1

    for row in backup_data.get("todos") or []:
        rid = row.get("id")
        if rid and rid in existing_todo_ids:
            if strategy == "skip":
                skipped["todos"] += 1
                continue
            obj = db.session.get(Todo, rid)
        else:
            obj = Todo(family_id=g.family_id)
            db.session.add(obj)
        obj.title = row.get("title") or obj.title
        obj.description = row.get("description")
        obj.status = row.get("status") or obj.status
        obj.priority = row.get("priority") or obj.priority
        if row.get("due_at"):
            try:
                dt = datetime.datetime.fromisoformat(row["due_at"])
                obj.due_at = dt.replace(tzinfo=None) if dt.tzinfo else dt
            except ValueError:
                pass
        obj.updated_by = g.current_user.id
        imported["todos"] += 1

    db.session.commit()
    os.remove(info["path"])
    _import_tokens.pop(upload_token, None)

    record = BackupRecord(family_id=g.family_id, owner_user_id=g.current_user.id,
                          operator_id=g.current_user.id, operation_type="IMPORT",
                          scope="SPACE", format="JSON", status="SUCCESS", progress=100,
                          row_counts_json={"imported": imported, "skipped": skipped},
                          started_at=datetime.datetime.now(),
                          finished_at=datetime.datetime.now())
    db.session.add(record)
    from app.models import OperationLog
    db.session.add(OperationLog(family_id=g.family_id, operator_id=g.current_user.id,
                                module="BACKUP", action="IMPORT", target_type="SPACE",
                                target_id=g.family_id,
                                after_data_json={"imported": imported, "skipped": skipped,
                                                 "strategy": strategy}))
    db.session.commit()

    return ok({"imported": imported, "skipped": skipped, "record": record.to_dict()},
              message="导入完成")
