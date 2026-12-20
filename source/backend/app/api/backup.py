"""空间 JSON 备份：预检→确认→单事务恢复；不是数据库/上传文件灾备。"""
import datetime
import hashlib
import json
import os
import uuid

from flask import Blueprint, current_app, g, request, send_from_directory

from app.common.auth import user_required
from app.common.response import BizError, json_object, ok
from app.extensions import db
from app.models import (BackupRecord, HistoryRecord, Item, ItemCategory, OperationLog,
                        Reminder, ReminderConfig, Todo, TodoCategory)
from app.services.backup_service import MODELS, restore_backup, validate_backup

bp = Blueprint("backup", __name__)
_download_tokens = {}
_import_tokens = {}


def _export_space_data(family_id, scope="all"):
    data = {"version": "v1", "exported_at": datetime.datetime.now().isoformat(),
            "family_id": family_id, "scope": scope}
    # 历史恢复需要业务对象及分类；范围备份自动携带必要关联。
    include = {
        "all": list(MODELS),
        "items": ["item_categories", "items"],
        "todos": ["todo_categories", "todos"],
        "history": ["item_categories", "todo_categories", "items", "todos", "history"],
    }[scope]
    for section in include:
        model = MODELS[section]
        query = model.query.filter(model.deleted_at.is_(None))
        if section == "item_categories":
            query = query.filter(db.or_(model.family_id.is_(None), model.family_id == family_id))
        else:
            query = query.filter(model.family_id == family_id)
        rows = []
        for obj in query.order_by(model.id).all():
            row = obj.to_dict()
            if section == "history":
                row.update(before_snapshot_json=obj.before_snapshot_json,
                           after_snapshot_json=obj.after_snapshot_json)
            elif section == "reminders":
                row.update(advance_minutes=obj.advance_minutes, repeat_rule=obj.repeat_rule,
                           source=obj.source)
            for field in ("created_at", "updated_at"):
                value = getattr(obj, field, None)
                if value is not None:
                    row[field] = value.isoformat()
            rows.append(row)
        data[section] = rows
    return data


def _cleanup_expired(tokens, staged=False):
    now = datetime.datetime.now()
    for token, info in list(tokens.items()):
        if info["expires"] < now:
            tokens.pop(token, None)
            if staged:
                try:
                    os.remove(info["path"])
                except OSError:
                    current_app.logger.warning("过期备份暂存清理失败")


@bp.post("/export")
@user_required
def export_backup():
    scope = json_object().get("scope", "all")
    if scope not in ("all", "items", "todos", "history"):
        raise BizError("VALIDATION_FAILED", "scope 仅支持 all|items|todos|history")
    export_data = _export_space_data(g.family_id, scope)
    content = json.dumps(export_data, ensure_ascii=False, indent=2, allow_nan=False)
    backup_dir = current_app.config["BACKUP_DIR"]
    os.makedirs(backup_dir, exist_ok=True)
    filename = f"space_{g.family_id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.json"
    path = os.path.join(backup_dir, filename)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    counts = {key: len(value) for key, value in export_data.items() if isinstance(value, list)}
    record = BackupRecord(family_id=g.family_id, owner_user_id=g.current_user.id,
                          operator_id=g.current_user.id, operation_type="EXPORT", scope="SPACE",
                          file_name=filename, file_path=path, file_size=len(content.encode("utf-8")),
                          checksum=hashlib.sha256(content.encode("utf-8")).hexdigest(),
                          format="JSON", status="SUCCESS", progress=100, row_counts_json=counts,
                          finished_at=datetime.datetime.now())
    try:
        db.session.add(record)
        db.session.add(OperationLog(family_id=g.family_id, operator_id=g.current_user.id,
                                    module="BACKUP", action="EXPORT", target_type="SPACE",
                                    target_id=g.family_id, after_data_json=counts))
        db.session.commit()
    except Exception:
        db.session.rollback()
        try:
            os.remove(path)
        except OSError:
            current_app.logger.warning("失败导出文件清理失败")
        raise
    return ok({"record": record.to_dict(), "download_token": _sign_download(record.id),
               "row_counts": counts}, message="导出成功", http_status=201)


def _sign_download(record_id):
    _cleanup_expired(_download_tokens)
    token = uuid.uuid4().hex
    _download_tokens[token] = {"record_id": record_id, "user_id": g.current_user.id,
                               "expires": datetime.datetime.now() + datetime.timedelta(minutes=10)}
    return token


@bp.get("/download/<token>")
def download_backup(token):
    _cleanup_expired(_download_tokens)
    info = _download_tokens.get(token)
    if not info:
        raise BizError("NOT_FOUND", "下载链接无效或已过期")
    record = db.session.get(BackupRecord, info["record_id"])
    if record is None or record.owner_user_id != info["user_id"] or not record.file_path:
        raise BizError("NOT_FOUND")
    response = send_from_directory(os.path.dirname(record.file_path), os.path.basename(record.file_path),
                                   as_attachment=True, download_name=record.file_name)
    _download_tokens.pop(token, None)
    return response


def _conflicts(validated, family_id):
    result = {}
    for section, model in MODELS.items():
        conflict_ids = []
        for row in validated[section]:
            obj = None
            if section.endswith("categories"):
                query = model.query.filter(model.name == row["name"], model.deleted_at.is_(None))
                if section == "item_categories":
                    obj = query.filter(db.or_(model.family_id.is_(None), model.family_id == family_id)).first()
                else:
                    obj = query.filter(model.family_id == family_id).first()
            elif section == "reminder_configs":
                obj = model.query.filter_by(family_id=family_id, reminder_type=row["reminder_type"], deleted_at=None).first()
            elif validated["same_space"]:
                existing = db.session.get(model, row["id"])
                if existing is not None and existing.family_id == family_id:
                    obj = existing
            if obj is None and section == "items" and row.get("barcode"):
                obj = Item.query.filter_by(family_id=family_id, barcode=row["barcode"], deleted_at=None).first()
            if obj is not None:
                conflict_ids.append(row["id"])
        result[section] = conflict_ids
    result["total"] = sum(len(ids) for ids in result.values())
    return result


@bp.post("/import/preview")
@user_required
def import_preview():
    file = request.files.get("file")
    if file is None or not file.filename:
        raise BizError("VALIDATION_FAILED", "缺少文件字段 file")
    if not file.filename.lower().endswith(".json"):
        raise BizError("BACKUP_INVALID", "仅支持 JSON 格式备份文件")
    raw = file.read(10 * 1024 * 1024 + 1)
    if len(raw) > 10 * 1024 * 1024:
        raise BizError("BACKUP_INVALID", "备份文件不能超过 10MB")
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        raise BizError("BACKUP_INVALID", "备份文件内容不是合法 JSON")
    validated = validate_backup(data, g.family_id)
    conflicts = _conflicts(validated, g.family_id)
    backup_dir = current_app.config["BACKUP_DIR"]
    os.makedirs(backup_dir, exist_ok=True)
    _cleanup_expired(_import_tokens, staged=True)
    token = uuid.uuid4().hex
    path = os.path.join(backup_dir, f"staged_{token}.json")
    with open(path, "wb") as handle:
        handle.write(raw)
    _import_tokens[token] = {"user_id": g.current_user.id, "family_id": g.family_id,
                             "path": path, "checksum": hashlib.sha256(raw).hexdigest(),
                             "expires": datetime.datetime.now() + datetime.timedelta(minutes=15)}
    return ok({"upload_token": token, "summary": {key: len(validated[key]) for key in MODELS},
               "conflicts": conflicts, "conflict_strategy_default": "skip"}, message="预检完成")


@bp.post("/import/apply")
@user_required
def import_apply():
    data = json_object()
    token = data.get("upload_token")
    if not isinstance(token, str):
        raise BizError("BACKUP_INVALID", "缺少有效的 upload_token")
    _cleanup_expired(_import_tokens, staged=True)
    info = _import_tokens.get(token)
    if not info:
        raise BizError("BACKUP_INVALID", "导入会话无效或已过期，请重新预检")
    if info["user_id"] != g.current_user.id or info["family_id"] != g.family_id:
        raise BizError("FORBIDDEN")
    if data.get("confirm") is not True:
        raise BizError("IMPORT_CONFLICT", "必须显式 confirm=true 才能应用导入")
    strategy = data.get("conflict_strategy", "skip")
    if strategy not in ("skip", "overwrite"):
        raise BizError("VALIDATION_FAILED", "conflict_strategy 仅支持 skip|overwrite")
    if strategy == "overwrite" and data.get("overwrite_confirmed") is not True:
        raise BizError("IMPORT_CONFLICT", "覆盖冲突必须额外确认 overwrite_confirmed=true")
    try:
        with open(info["path"], "rb") as handle:
            raw = handle.read()
        if hashlib.sha256(raw).hexdigest() != info["checksum"]:
            raise BizError("BACKUP_INVALID", "预检后的文件发生变化，请重新上传")
        validated = validate_backup(json.loads(raw.decode("utf-8-sig")), g.family_id)
        imported, skipped, maps = restore_backup(validated, g.family_id, g.current_user.id, strategy)
        record = BackupRecord(family_id=g.family_id, owner_user_id=g.current_user.id,
                              operator_id=g.current_user.id, operation_type="IMPORT", scope="SPACE",
                              format="JSON", status="SUCCESS", progress=100,
                              row_counts_json={"imported": imported, "skipped": skipped},
                              checksum=info["checksum"], finished_at=datetime.datetime.now())
        db.session.add(record)
        db.session.add(OperationLog(family_id=g.family_id, operator_id=g.current_user.id,
                                    module="BACKUP", action="IMPORT", target_type="SPACE",
                                    target_id=g.family_id, after_data_json={"imported": imported,
                                    "skipped": skipped, "strategy": strategy}))
        # 业务数据、成功记录、审计日志一起提交；任何失败均回滚。
        db.session.commit()
    except (OSError, ValueError, UnicodeDecodeError):
        db.session.rollback()
        raise BizError("BACKUP_INVALID", "暂存备份不可读，请重新预检")
    except Exception:
        db.session.rollback()
        raise
    _import_tokens.pop(token, None)
    try:
        os.remove(info["path"])
    except OSError:
        # 文件清理失败不能把已成功提交的恢复误报为失败。
        current_app.logger.warning("已提交备份的暂存文件清理失败")
    return ok({"imported": imported, "skipped": skipped, "id_map": maps,
               "record": record.to_dict()}, message="导入完成")
