"""历史记录模块【04分册2.7】：列表与详情（只读，Q11 软删除保留追溯）。"""
import datetime

from flask import Blueprint, g, request

from app.common.auth import user_required
from app.common.response import BizError, ok, paginate_query, parse_integer
from app.extensions import db
from app.models import HistoryRecord

bp = Blueprint("history", __name__)


def _optional_positive_int(args, name):
    raw = args.get(name)
    if raw in (None, ""):
        return None
    return parse_integer(raw, name, 1)


def _optional_date(args, name):
    raw = args.get(name)
    if raw in (None, ""):
        return None
    try:
        return datetime.date.fromisoformat(str(raw))
    except ValueError:
        raise BizError("VALIDATION_FAILED", f"{name} 格式应为 YYYY-MM-DD")


@bp.get("")
@user_required
def list_history():
    args = request.args
    query = HistoryRecord.query.filter(HistoryRecord.family_id == g.family_id,
                                       HistoryRecord.deleted_at.is_(None))
    record_type = args.get("record_type")
    if record_type:
        if record_type not in ("PURCHASE", "REPAIR", "REPLACEMENT", "TODO_COMPLETE"):
            raise BizError("VALIDATION_FAILED", "record_type 取值不合法")
        query = query.filter(HistoryRecord.record_type == record_type)
    target_id = _optional_positive_int(args, "target_id")
    if target_id is not None:
        query = query.filter(HistoryRecord.target_id == target_id)
    item_id = _optional_positive_int(args, "item_id")
    if item_id is not None:
        query = query.filter(HistoryRecord.item_id == item_id)
    todo_id = _optional_positive_int(args, "todo_id")
    if todo_id is not None:
        query = query.filter(HistoryRecord.todo_id == todo_id)
    date_from = _optional_date(args, "date_from")
    date_to = _optional_date(args, "date_to")
    if date_from is not None:
        query = query.filter(HistoryRecord.occurred_at >= datetime.datetime.combine(
            date_from, datetime.time.min))
    if date_to is not None:
        query = query.filter(HistoryRecord.occurred_at <= datetime.datetime.combine(
            date_to, datetime.time.max))
    if date_from is not None and date_to is not None and date_from > date_to:
        raise BizError("VALIDATION_FAILED", "date_from 不能晚于 date_to")
    if args.get("keyword"):
        query = query.filter(HistoryRecord.title.like(f"%{args['keyword']}%"))

    query = query.order_by(HistoryRecord.occurred_at.desc())
    return ok(paginate_query(query, args, lambda h: h.to_dict()))


@bp.get("/<int:history_id>")
@user_required
def get_history(history_id):
    record = db.session.get(HistoryRecord, history_id)
    if record is None or record.family_id != g.family_id or record.deleted_at is not None:
        raise BizError("NOT_FOUND")
    return ok(record.to_dict())
