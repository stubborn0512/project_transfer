"""公告模块【04分册2.12，Q9 全局公告】：用户端只读，管理员维护见 admin 模块。"""
from flask import Blueprint, g, request

from app.common.auth import login_required
from app.common.response import BizError, ok, paginate_query
from app.extensions import db
from app.models import Announcement, User

bp = Blueprint("notices", __name__)


def _publisher_name(ann):
    if ann.publisher_id:
        u = db.session.get(User, ann.publisher_id)
        return u.nickname or u.username if u else None
    return None


def _serialize(ann):
    return ann.to_dict(publisher_name=_publisher_name(ann))


@bp.get("")
@login_required
def list_notices():
    """全局公告列表：默认仅 PUBLISHED 且未过期"""
    args = request.args
    now = datetime_now()
    query = Announcement.query.filter(Announcement.deleted_at.is_(None),
                                      Announcement.status == "PUBLISHED")
    query = query.filter(db.or_(Announcement.expires_at.is_(None),
                                Announcement.expires_at > now))
    query = query.order_by(Announcement.published_at.desc())
    return ok(paginate_query(query, args, _serialize))


@bp.get("/<int:notice_id>")
@login_required
def get_notice(notice_id):
    ann = db.session.get(Announcement, notice_id)
    if (ann is None or ann.deleted_at is not None or ann.status != "PUBLISHED"
            or (ann.expires_at is not None and ann.expires_at <= datetime_now())):
        raise BizError("NOT_FOUND")
    return ok(_serialize(ann))


def datetime_now():
    import datetime
    return datetime.datetime.now()
