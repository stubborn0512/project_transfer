"""待办模块【04分册2.5】：完成/取消完成写历史，提醒走 reminder 表。"""
import datetime

from flask import Blueprint, g, request

from app.common.auth import login_required
from app.common.response import BizError, ok, paginate_query
from app.extensions import db
from app.models import HistoryRecord, Todo, TodoCategory
from app.services.reminder_service import (cancel_reminders, generate_todo_reminder,
                                           write_history)

bp = Blueprint("todos", __name__)

ALLOWED_FIELDS = ["title", "description", "status", "priority", "due_at", "is_all_day"]


def _parse_due(value):
    if value in (None, ""):
        return None
    try:
        dt = datetime.datetime.fromisoformat(value)
        return dt if dt.tzinfo is None else dt.replace(tzinfo=None)
    except ValueError:
        raise BizError("VALIDATION_FAILED", "due_at 格式应为 ISO8601")


def _apply_fields(todo, data):
    for field in ALLOWED_FIELDS:
        if field not in data:
            continue
        value = data[field]
        if field == "due_at":
            value = _parse_due(value)
        elif field == "title":
            if not value or not str(value).strip():
                raise BizError("VALIDATION_FAILED", "待办标题不能为空")
            value = str(value).strip()[:200]
        elif field == "priority":
            if value not in ("LOW", "MEDIUM", "HIGH", "URGENT"):
                raise BizError("VALIDATION_FAILED", "优先级取值不合法")
        elif field == "status":
            if value not in ("PENDING", "IN_PROGRESS", "COMPLETED", "CANCELLED"):
                raise BizError("VALIDATION_FAILED", "待办状态取值不合法")
        todo.__setattr__(field, value)


def _category_name(category_id):
    if not category_id:
        return None
    cat = db.session.get(TodoCategory, category_id)
    return cat.name if cat else None


def _serialize(todo):
    return todo.to_dict(category_name=_category_name(todo.category_id))


def get_own_todo_or_404(todo_id):
    todo = db.session.get(Todo, todo_id)
    if todo is None or todo.family_id != g.family_id or todo.deleted_at is not None:
        raise BizError("NOT_FOUND")
    return todo


@bp.get("/categories")
@login_required
def list_todo_categories():
    """待办分类列表（R3：注册时预置字典，用户端只读）"""
    rows = (TodoCategory.query
            .filter(TodoCategory.family_id == g.family_id, TodoCategory.deleted_at.is_(None))
            .order_by(TodoCategory.sort_order.asc(), TodoCategory.id.asc()).all())
    return ok({"list": [c.to_dict() for c in rows], "total": len(rows)})


@bp.get("")
@login_required
def list_todos():
    args = request.args
    query = Todo.query.filter(Todo.family_id == g.family_id, Todo.deleted_at.is_(None))
    if args.get("status"):
        query = query.filter(Todo.status == args["status"])
    if args.get("priority"):
        query = query.filter(Todo.priority == args["priority"])
    if args.get("category_id"):
        query = query.filter(Todo.category_id == int(args["category_id"]))
    keyword = (args.get("keyword") or "").strip()
    if keyword:
        query = query.filter(Todo.title.like(f"%{keyword}%"))
    if args.get("due_from"):
        d = _parse_due(args["due_from"])
        query = query.filter(Todo.due_at >= d)
    if args.get("due_to"):
        d = _parse_due(args["due_to"])
        query = query.filter(Todo.due_at <= d)

    # 按时间顺序展示【开题报告】：未完成在前按截止时间，已完成按完成时间倒序
    query = query.order_by(Todo.status.asc(), Todo.due_at.asc().nullslast(),
                           Todo.created_at.desc())
    return ok(paginate_query(query, args, _serialize))


@bp.post("")
@login_required
def create_todo():
    data = request.get_json(silent=True) or {}
    source = data.pop("source", "MANUAL")
    if source not in ("MANUAL", "AI", "IMPORT"):
        source = "MANUAL"
    todo = Todo(family_id=g.family_id, source=source)

    cat_id = data.pop("category_id", None)
    if cat_id:
        cat = db.session.get(TodoCategory, int(cat_id))
        if cat is None or cat.family_id != g.family_id:
            raise BizError("VALIDATION_FAILED", "待办分类不存在")
        todo.category_id = cat.id

    _apply_fields(todo, data)
    if not todo.title:
        raise BizError("VALIDATION_FAILED", "待办标题不能为空")
    todo.created_by = g.current_user.id
    todo.updated_by = g.current_user.id
    db.session.add(todo)
    db.session.flush()

    generate_todo_reminder(todo, source=source, created_by=g.current_user.id)
    db.session.commit()
    return ok(_serialize(todo), message="创建成功", http_status=201)


@bp.get("/<int:todo_id>")
@login_required
def get_todo(todo_id):
    return ok(_serialize(get_own_todo_or_404(todo_id)))


@bp.patch("/<int:todo_id>")
@login_required
def update_todo(todo_id):
    todo = get_own_todo_or_404(todo_id)
    data = request.get_json(silent=True) or {}
    raw = request.get_json(silent=True) or {}
    if "category_id" in raw:
        cat_id = raw["category_id"]
        if cat_id in (None, "", 0):
            todo.category_id = None
        else:
            cat = db.session.get(TodoCategory, int(cat_id))
            if cat is None or cat.family_id != g.family_id:
                raise BizError("VALIDATION_FAILED", "待办分类不存在")
            todo.category_id = cat.id

    _apply_fields(todo, data)
    todo.updated_by = g.current_user.id
    from app.services.reminder_service import cancel_reminders
    if "due_at" in data or "title" in data:
        cancel_reminders(g.family_id, "TODO", todo.id)
        if todo.status != "COMPLETED":
            generate_todo_reminder(todo)
    db.session.commit()
    return ok(_serialize(todo), message="更新成功")


@bp.delete("/<int:todo_id>")
@login_required
def delete_todo(todo_id):
    todo = get_own_todo_or_404(todo_id)
    todo.deleted_at = datetime.datetime.now()
    cancel_reminders(g.family_id, "TODO", todo.id)
    db.session.commit()
    return ok(message="删除成功")


@bp.patch("/<int:todo_id>/complete")
@login_required
def complete_todo(todo_id):
    """完成/取消完成；完成写历史【04分册2.5】"""
    todo = get_own_todo_or_404(todo_id)
    data = request.get_json(silent=True) or {}
    target_status = data.get("status")
    if target_status not in ("COMPLETED", "PENDING", "IN_PROGRESS", "CANCELLED"):
        raise BizError("VALIDATION_FAILED", "status 仅支持 COMPLETED/PENDING/IN_PROGRESS/CANCELLED")

    before = {"status": todo.status}
    if target_status == "COMPLETED" and todo.status != "COMPLETED":
        todo.status = "COMPLETED"
        todo.completed_at = datetime.datetime.now()
        history = write_history(g.family_id, "TODO_COMPLETE",
                                f"完成待办「{todo.title}」",
                                target_type="TODO", target_id=todo.id, todo_id=todo.id,
                                category_name=_category_name(todo.category_id),
                                operator_id=g.current_user.id, source="MANUAL",
                                before_snapshot=before, after_snapshot={"status": "COMPLETED"})
        cancel_reminders(g.family_id, "TODO", todo.id)
    elif target_status != "COMPLETED" and todo.status == "COMPLETED":
        todo.status = target_status
        todo.completed_at = None
        generate_todo_reminder(todo)
    else:
        todo.status = target_status
    todo.updated_by = g.current_user.id
    db.session.commit()
    return ok(_serialize(todo), message="操作成功")
