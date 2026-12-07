"""历史记录模块【04分册2.7】：列表与详情（只读，Q11 软删除保留追溯）。"""
from flask import Blueprint, g, request

from app.common.auth import login_required
from app.common.response import BizError, ok, paginate_query
from app.extensions import db
from app.models import HistoryRecord

bp = Blueprint("history", __name__)


@bp.get("")
@login_required
def list_history():
    args = request.args
    query = HistoryRecord.query.filter(HistoryRecord.family_id == g.family_id,
                                       HistoryRecord.deleted_at.is_(None))
    if args.get("record_type"):
        query = query.filter(HistoryRecord.record_type == args["record_type"])
    if args.get("target_id"):
        query = query.filter(HistoryRecord.target_id == int(args["target_id"]))
    if args.get("item_id"):
        query = query.filter(HistoryRecord.item_id == int(args["item_id"]))
    if args.get("todo_id"):
        query = query.filter(HistoryRecord.todo_id == int(args["todo_id"]))
    if args.get("date_from"):
        query = query.filter(HistoryRecord.occurred_at >= f"{args['date_from']} 00:00:00")
    if args.get("date_to"):
        query = query.filter(HistoryRecord.occurred_at <= f"{args['date_to']} 23:59:59")
    if args.get("keyword"):
        query = query.filter(HistoryRecord.title.like(f"%{args['keyword']}%"))

    query = query.order_by(HistoryRecord.occurred_at.desc())
    return ok(paginate_query(query, args, lambda h: h.to_dict()))


@bp.get("/<int:history_id>")
@login_required
def get_history(history_id):
    record = db.session.get(HistoryRecord, history_id)
    if record is None or record.family_id != g.family_id or record.deleted_at is not None:
        raise BizError("NOT_FOUND")
    return ok(record.to_dict())
