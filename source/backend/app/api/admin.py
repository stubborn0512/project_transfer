"""管理员模块【04分册2.4/2.12/2.13/2.11】：用户管理、分类管理、公告管理、
全库备份与清理、管理端概览。全部限 ADMIN 角色。"""
import datetime
import json
import os

from flask import Blueprint, current_app, g, request

from app.common.auth import admin_required
from app.common.response import BizError, ok, paginate_query, parse_integer
from app.extensions import db
from app.models import (Announcement, BackupRecord, HistoryRecord, Item, ItemCategory,
                        OperationLog, Reminder, Todo, TodoCategory, User)
from app.common.auth import issue_tokens
from werkzeug.security import generate_password_hash

bp = Blueprint("admin", __name__)


def _log_action(module, action, target_type=None, target_id=None,
                before=None, after=None, result="SUCCESS", error=None):
    db.session.add(OperationLog(
        operator_id=g.current_user.id, module=module, action=action,
        target_type=target_type, target_id=target_id,
        before_data_json=before, after_data_json=after, result=result,
        error_message=error, ip=request.remote_addr,
        user_agent=request.headers.get("User-Agent", "")[:512],
        request_id=g.get("trace_id")))


def _serialize_user(u):
    data = u.to_dict(include_private=True)
    # 关联空间统计
    data["item_count"] = None
    return data


# ==================== A03 用户管理【F10】 ====================

@bp.get("/users")
@admin_required
def list_users():
    args = request.args
    query = User.query.filter(User.deleted_at.is_(None))
    keyword = (args.get("keyword") or "").strip()
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(db.or_(User.username.like(like), User.nickname.like(like),
                                    User.phone.like(like), User.email.like(like)))
    if args.get("status"):
        query = query.filter(User.status == args["status"])
    if args.get("role"):
        query = query.filter(User.role == args["role"])
    query = query.order_by(User.created_at.desc())
    return ok(paginate_query(query, args, _serialize_user))


@bp.patch("/users/<int:user_id>/status")
@admin_required
def change_user_status(user_id):
    """启用/禁用用户：禁用即时递增 token_version 使旧令牌失效【C3】"""
    user = db.session.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise BizError("NOT_FOUND")
    if user.role == "ADMIN":
        raise BizError("VALIDATION_FAILED", "管理员账号不可通过用户管理禁用或启用")
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BizError("BAD_REQUEST", "请求体必须为 JSON 对象")
    status = data.get("status")
    if status not in ("ACTIVE", "DISABLED"):
        raise BizError("VALIDATION_FAILED", "status 仅支持 ACTIVE|DISABLED")
    before = {"status": user.status}
    user.status = status
    user.token_version += 1  # 强制下线
    _log_action("USER", f"{status.lower()}_user", "USER", user.id, before,
                {"status": status, "reason": data.get("reason")})
    db.session.commit()
    return ok(_serialize_user(user), message="操作成功")


@bp.post("/users/<int:user_id>/reset-password")
@admin_required
def reset_password(user_id):
    """重置密码：返回临时密码（要求用户首次登录后修改）"""
    user = db.session.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise BizError("NOT_FOUND")
    if user.role == "ADMIN":
        raise BizError("VALIDATION_FAILED", "管理员账号不可在此重置密码")
    # 设计裁决：临时密码固定为 123456（不随机生成，避免真机弹窗中转抄出错），
    # must_change 提示用户首次登录后自行修改
    temp_password = "123456"
    user.password_hash = generate_password_hash(temp_password)
    user.password_updated_at = datetime.datetime.now()
    user.token_version += 1
    _log_action("USER", "reset_password", "USER", user.id)
    db.session.commit()
    return ok({"username": user.username, "temp_password": temp_password,
               "must_change": True}, message="密码已重置")


# ==================== A04 分类管理【F11，全局预设】 ====================

@bp.get("/categories")
@admin_required
def list_categories():
    query = ItemCategory.query.filter(ItemCategory.deleted_at.is_(None),
                                      ItemCategory.family_id.is_(None))
    cats = query.order_by(ItemCategory.sort_order.asc()).all()
    counts = dict(db.session.query(Item.category_id, db.func.count(Item.id))
                  .filter(Item.deleted_at.is_(None), Item.category_id.isnot(None))
                  .group_by(Item.category_id).all())
    return ok({"list": [c.to_dict(item_count=counts.get(c.id, 0)) for c in cats],
               "total": len(cats)})


@bp.post("/categories")
@admin_required
def create_category():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BizError("BAD_REQUEST", "请求体必须为 JSON 对象")
    raw_name = data.get("name")
    name = raw_name.strip() if isinstance(raw_name, str) else ""
    if not name or len(name) > 64:
        raise BizError("VALIDATION_FAILED", "分类名称长度需为 1-64 字符")
    exists = ItemCategory.query.filter(ItemCategory.name == name,
                                       ItemCategory.family_id.is_(None),
                                       ItemCategory.deleted_at.is_(None)).first()
    if exists:
        raise BizError("DUPLICATE", "同名分类已存在")
    icon = data.get("icon")
    if icon is not None and (not isinstance(icon, str) or len(icon) > 128):
        raise BizError("VALIDATION_FAILED", "icon 需为不超过 128 字符的文本")
    sort_order = parse_integer(data.get("sort_order", 0) if data.get("sort_order") is not None else 0,
                               "sort_order", -1000000, 1000000)
    cat = ItemCategory(family_id=None, name=name, parent_id=0,
                       icon=icon, sort_order=sort_order)
    db.session.add(cat)
    db.session.flush()
    _log_action("CATEGORY", "create", "ITEM_CATEGORY", cat.id, after={"name": name})
    db.session.commit()
    return ok(cat.to_dict(item_count=0), message="创建成功", http_status=201)


@bp.patch("/categories/<int:cat_id>")
@admin_required
def update_category(cat_id):
    cat = db.session.get(ItemCategory, cat_id)
    if cat is None or cat.deleted_at is not None or cat.family_id is not None:
        raise BizError("NOT_FOUND")
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BizError("BAD_REQUEST", "请求体必须为 JSON 对象")
    before = {"name": cat.name, "status": cat.status, "sort_order": cat.sort_order}
    if "name" in data:
        raw_name = data["name"]
        name = raw_name.strip() if isinstance(raw_name, str) else ""
        if not name or len(name) > 64:
            raise BizError("VALIDATION_FAILED", "分类名称长度需为 1-64 字符")
        exists = ItemCategory.query.filter(ItemCategory.name == name,
                                           ItemCategory.family_id.is_(None),
                                           ItemCategory.deleted_at.is_(None),
                                           ItemCategory.id != cat_id).first()
        if exists:
            raise BizError("DUPLICATE", "同名分类已存在")
        cat.name = name
    if "sort_order" in data:
        cat.sort_order = parse_integer(data["sort_order"], "sort_order", -1000000, 1000000)
    if "status" in data:
        if data["status"] not in ("ACTIVE", "DISABLED"):
            raise BizError("VALIDATION_FAILED", "status 取值不合法")
        cat.status = data["status"]
    if "icon" in data:
        icon = data["icon"]
        if icon is not None and (not isinstance(icon, str) or len(icon) > 128):
            raise BizError("VALIDATION_FAILED", "icon 需为不超过 128 字符的文本")
        cat.icon = icon
    _log_action("CATEGORY", "update", "ITEM_CATEGORY", cat_id, before,
                {"name": cat.name, "status": cat.status, "sort_order": cat.sort_order})
    db.session.commit()
    return ok(cat.to_dict(), message="更新成功")


@bp.delete("/categories/<int:cat_id>")
@admin_required
def delete_category(cat_id):
    """删除分类：引用物品置为未分类（category_id=NULL），历史保留分类名快照【C1】"""
    cat = db.session.get(ItemCategory, cat_id)
    if cat is None or cat.deleted_at is not None or cat.family_id is not None:
        raise BizError("NOT_FOUND")
    ref_count = Item.query.filter(Item.category_id == cat_id,
                                  Item.deleted_at.is_(None)).count()
    before = {"name": cat.name, "ref_count": ref_count}
    cat.deleted_at = datetime.datetime.now()
    if ref_count:
        Item.query.filter(Item.category_id == cat_id).update({"category_id": None})
    _log_action("CATEGORY", "delete", "ITEM_CATEGORY", cat_id, before,
                {"items_reset": ref_count})
    db.session.commit()
    return ok({"items_reset_to_uncategorized": ref_count}, message="删除成功")


# ==================== A06 公告管理【F12，Q9 全局】 ====================

@bp.get("/notices")
@admin_required
def list_notices():
    query = Announcement.query.filter(Announcement.deleted_at.is_(None))
    if request.args.get("status"):
        query = query.filter(Announcement.status == request.args["status"])
    query = query.order_by(Announcement.created_at.desc())
    return ok(paginate_query(query, request.args,
                             lambda a: a.to_dict(publisher_name=g.current_user.nickname)))


@bp.post("/notices")
@admin_required
def create_notice():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BizError("BAD_REQUEST", "请求体必须为 JSON 对象")
    raw_title = data.get("title")
    raw_content = data.get("content")
    title = raw_title.strip() if isinstance(raw_title, str) else ""
    content = raw_content.strip() if isinstance(raw_content, str) else ""
    if not title or not content:
        raise BizError("VALIDATION_FAILED", "标题与正文不能为空")
    if len(title) > 200:
        raise BizError("VALIDATION_FAILED", "公告标题不能超过 200 字")
    if len(content) > 10000:
        raise BizError("VALIDATION_FAILED", "公告正文不能超过 10000 字")
    level = data.get("level", "NORMAL")
    if level not in ("NORMAL", "IMPORTANT"):
        raise BizError("VALIDATION_FAILED", "level 取值不合法")
    status = data.get("status", "DRAFT")
    if status not in ("DRAFT", "PUBLISHED", "OFFLINE"):
        raise BizError("VALIDATION_FAILED", "status 取值不合法")
    ann = Announcement(publisher_id=g.current_user.id, title=title[:200],
                       content=content, level=level, status=status,
                       published_at=datetime.datetime.now() if status == "PUBLISHED" else None)
    db.session.add(ann)
    _log_action("NOTICE", "create", "ANNOUNCEMENT", None, after={"title": title})
    db.session.commit()
    return ok(ann.to_dict(publisher_name=g.current_user.nickname),
              message="创建成功", http_status=201)


@bp.patch("/notices/<int:notice_id>")
@admin_required
def update_notice(notice_id):
    ann = db.session.get(Announcement, notice_id)
    if ann is None or ann.deleted_at is not None:
        raise BizError("NOT_FOUND")
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BizError("BAD_REQUEST", "请求体必须为 JSON 对象")
    before = {"title": ann.title, "status": ann.status}
    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            raise BizError("VALIDATION_FAILED", "公告标题不能为空")
        if len(data["title"].strip()) > 200:
            raise BizError("VALIDATION_FAILED", "公告标题不能超过 200 字")
        ann.title = data["title"].strip()
    if "content" in data:
        if not isinstance(data["content"], str) or not data["content"].strip():
            raise BizError("VALIDATION_FAILED", "公告正文不能为空")
        if len(data["content"].strip()) > 10000:
            raise BizError("VALIDATION_FAILED", "公告正文不能超过 10000 字")
        ann.content = data["content"].strip()
    if "level" in data:
        if data["level"] not in ("NORMAL", "IMPORTANT"):
            raise BizError("VALIDATION_FAILED", "level 取值不合法")
        ann.level = data["level"]
    if "status" in data:
        if data["status"] not in ("DRAFT", "PUBLISHED", "OFFLINE"):
            raise BizError("VALIDATION_FAILED", "status 取值不合法")
        ann.status = data["status"]
        if data["status"] == "PUBLISHED" and ann.published_at is None:
            ann.published_at = datetime.datetime.now()
    _log_action("NOTICE", "update", "ANNOUNCEMENT", notice_id, before,
                {"title": ann.title, "status": ann.status})
    db.session.commit()
    return ok(ann.to_dict(publisher_name=g.current_user.nickname), message="更新成功")


@bp.delete("/notices/<int:notice_id>")
@admin_required
def delete_notice(notice_id):
    """删除公告：置 OFFLINE 保留记录【04分册2.12】"""
    ann = db.session.get(Announcement, notice_id)
    if ann is None or ann.deleted_at is not None:
        raise BizError("NOT_FOUND")
    ann.status = "OFFLINE"
    ann.deleted_at = datetime.datetime.now()
    _log_action("NOTICE", "delete", "ANNOUNCEMENT", notice_id, {"title": ann.title})
    db.session.commit()
    return ok(message="删除成功")


# ==================== A05 系统数据管理【F12，全库备份/清理】 ====================

@bp.post("/backup/full")
@admin_required
def full_backup():
    """全库备份（JSON），写审计日志，一次性下载链接"""
    tables = {
        "sys_user": [{"id": u.id, "username": u.username, "role": u.role, "status": u.status}
                     for u in User.query.filter(User.deleted_at.is_(None)).all()],
        "item_category": [c.to_dict() for c in ItemCategory.query.filter(
            ItemCategory.family_id.is_(None), ItemCategory.deleted_at.is_(None)).all()],
        "item": [{"id": i.id, "family_id": i.family_id, "name": i.name,
                  "quantity": i.quantity, "purchase_amount": float(i.purchase_amount)
                  if i.purchase_amount is not None else None}
                 for i in Item.query.filter(Item.deleted_at.is_(None)).all()],
        "todo": [{"id": t.id, "family_id": t.family_id, "title": t.title,
                  "status": t.status} for t in Todo.query.filter(Todo.deleted_at.is_(None)).all()],
        "reminder": [r.to_dict() for r in Reminder.query.filter(Reminder.deleted_at.is_(None)).all()],
        "history_record": [h.to_dict() for h in HistoryRecord.query.filter(
            HistoryRecord.deleted_at.is_(None)).all()],
        "announcement": [a.to_dict() for a in Announcement.query.filter(
            Announcement.deleted_at.is_(None)).all()],
    }
    content = json.dumps({"version": "v1", "scope": "FULL",
                          "exported_at": datetime.datetime.now().isoformat(),
                          "tables": tables}, ensure_ascii=False, indent=2, default=str)

    backup_dir = current_app.config["BACKUP_DIR"]
    os.makedirs(backup_dir, exist_ok=True)
    filename = f"full_backup_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    file_path = os.path.join(backup_dir, filename)
    with open(file_path, "w", encoding="utf-8") as fh:
        fh.write(content)

    import hashlib
    record = BackupRecord(family_id=None, operator_id=g.current_user.id,
                          operation_type="EXPORT", scope="FULL", file_name=filename,
                          file_path=file_path, file_size=len(content.encode("utf-8")),
                          checksum=hashlib.sha256(content.encode("utf-8")).hexdigest(),
                          format="JSON", status="SUCCESS", progress=100,
                          row_counts_json={k: len(v) for k, v in tables.items()},
                          started_at=datetime.datetime.now(),
                          finished_at=datetime.datetime.now())
    db.session.add(record)
    _log_action("BACKUP", "full_backup", "SYSTEM", None,
                after={"row_counts": {k: len(v) for k, v in tables.items()}})
    db.session.commit()

    token = uuid_hex()
    _admin_download_tokens[token] = {"record_id": record.id, "user_id": g.current_user.id,
                                     "expires": datetime.datetime.now()
                                     + datetime.timedelta(minutes=10)}
    return ok({"record": record.to_dict(), "download_token": token},
              message="全库备份完成", http_status=201)


def uuid_hex():
    import uuid
    return uuid.uuid4().hex


_admin_download_tokens = {}


@bp.get("/backup/download/<token>")
@admin_required
def download_full_backup(token):
    info = _admin_download_tokens.get(token)
    if not info or info["expires"] < datetime.datetime.now():
        _admin_download_tokens.pop(token, None)
        raise BizError("NOT_FOUND", "下载链接无效或已过期")
    if info.get("user_id") != g.current_user.id:
        raise BizError("NOT_FOUND", "下载链接无效或已过期")
    _admin_download_tokens.pop(token, None)
    record = db.session.get(BackupRecord, info["record_id"])
    if record is None or not record.file_path:
        raise BizError("NOT_FOUND")
    from flask import send_from_directory
    return send_from_directory(os.path.dirname(record.file_path),
                               os.path.basename(record.file_path),
                               as_attachment=True, download_name=record.file_name)


@bp.post("/backup/cleanup")
@admin_required
def cleanup():
    """系统级清理：target=draft|log|deleted|expired_token，需 confirm=true"""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BizError("BAD_REQUEST", "请求体必须为 JSON 对象")
    target = data.get("target")
    if target not in ("draft", "log", "deleted", "expired_token"):
        raise BizError("VALIDATION_FAILED",
                       "target 仅支持 draft|log|deleted|expired_token")
    if data.get("confirm") is not True:
        raise BizError("VALIDATION_FAILED", "清理操作必须显式 confirm=true（不可逆）")
    days = parse_integer(data["days"] if "days" in data and data["days"] is not None else 30,
                         "days", 1, 3650)
    cutoff = datetime.datetime.now() - datetime.timedelta(days=days)

    removed = 0
    if target == "draft":
        from app.models import AiCaptureDraft
        removed = (AiCaptureDraft.query
                   .filter(AiCaptureDraft.deleted_at.is_(None),
                           AiCaptureDraft.created_at < cutoff)
                   .update({"deleted_at": datetime.datetime.now()}))
    elif target == "log":
        removed = (OperationLog.query
                   .filter(OperationLog.created_at < cutoff)
                   .delete())
    elif target == "deleted":
        # 物理清除超过 days 天的软删除业务数据
        for model in (Item, Todo):
            removed += (model.query.filter(model.deleted_at.is_not(None),
                                           model.deleted_at < cutoff).delete())
        removed += (HistoryRecord.query.filter(HistoryRecord.deleted_at.is_not(None),
                                               HistoryRecord.deleted_at < cutoff).delete())
    elif target == "expired_token":
        removed = 0  # 进程内黑名单会自动淘汰；预留扩展
    else:
        raise BizError("VALIDATION_FAILED",
                       "target 仅支持 draft|log|deleted|expired_token")

    _log_action("BACKUP", "cleanup", "SYSTEM", None,
                after={"target": target, "days": days, "removed": removed})
    db.session.commit()
    return ok({"target": target, "days": days, "removed": removed}, message="清理完成")


# ==================== A02 管理端概览 ====================

@bp.get("/overview")
@admin_required
def admin_overview():
    return ok({
        "user_total": User.query.filter(User.deleted_at.is_(None)).count(),
        "user_active": User.query.filter(User.deleted_at.is_(None),
                                         User.status == "ACTIVE").count(),
        "user_disabled": User.query.filter(User.deleted_at.is_(None),
                                           User.status == "DISABLED").count(),
        "item_total": Item.query.filter(Item.deleted_at.is_(None)).count(),
        "todo_total": Todo.query.filter(Todo.deleted_at.is_(None)).count(),
        "reminder_total": Reminder.query.filter(Reminder.deleted_at.is_(None)).count(),
        "history_total": HistoryRecord.query.filter(HistoryRecord.deleted_at.is_(None)).count(),
        "category_total": ItemCategory.query.filter(ItemCategory.family_id.is_(None),
                                                    ItemCategory.deleted_at.is_(None)).count(),
        "announcement_total": Announcement.query.filter(Announcement.deleted_at.is_(None),
                                                        Announcement.status == "PUBLISHED").count(),
    })


@bp.get("/logs")
@admin_required
def list_logs():
    query = OperationLog.query.order_by(OperationLog.created_at.desc())
    if request.args.get("module"):
        query = query.filter(OperationLog.module == request.args["module"])
    return ok(paginate_query(query, request.args, lambda l: l.to_dict()))
