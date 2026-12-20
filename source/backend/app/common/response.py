"""统一响应封装、错误码与业务异常【04分册1.4】"""
import time
import uuid

from decimal import Decimal, InvalidOperation

from flask import g, has_request_context, request


def make_trace_id():
    return uuid.uuid4().hex[:32]


def request_trace_id():
    """请求内统一 trace_id：响应体、响应头与日志必须一致。"""
    if has_request_context():
        tid = getattr(g, "trace_id", None)
        if tid:
            return tid
    return make_trace_id()


def ok(data=None, message="ok", http_status=200):
    """成功响应：{code:0, message, data, trace_id, timestamp}"""
    body = {
        "code": 0,
        "message": message,
        "data": data,
        "trace_id": request_trace_id(),
        "timestamp": int(time.time()),
    }
    return body, http_status


# 错误码表【04分册1.4】
ERROR_CODES = {
    "BAD_REQUEST": (1001, 400, "请求参数格式错误"),
    "VALIDATION_FAILED": (1002, 422, "参数校验失败"),
    "UNAUTHORIZED": (2001, 401, "未登录或令牌无效"),
    "TOKEN_EXPIRED": (2002, 401, "登录已过期，请重新登录"),
    "FORBIDDEN": (2003, 403, "没有操作权限"),
    "BAD_CREDENTIALS": (2004, 401, "用户名或密码错误"),
    "USER_DISABLED": (2005, 403, "账号已被禁用，请联系管理员"),
    "NOT_FOUND": (3001, 404, "资源不存在或已删除"),
    "DUPLICATE": (3002, 409, "资源重复"),
    "AI_UNAVAILABLE": (4001, 503, "AI 服务暂不可用，请稍后重试或手动录入"),
    "AI_PARSE_FAILED": (4002, 422, "AI 解析失败，请手动录入"),
    "AI_FORBIDDEN": (4003, 403, "AI 请求被安全策略拒绝"),
    "AI_RATE_LIMITED": (4004, 429, "AI 请求过于频繁，请稍后重试"),
    "INTERNAL_ERROR": (5001, 500, "服务器内部错误"),
    "BACKUP_INVALID": (5002, 400, "备份文件校验失败或导入失败"),
    "IMPORT_CONFLICT": (5003, 409, "导入冲突未确认覆盖"),
}


class BizError(Exception):
    """业务异常：由全局错误处理器统一转换为响应信封。"""

    def __init__(self, key, message=None, data=None, http_status=None):
        code, default_status, default_msg = ERROR_CODES[key]
        self.code = code
        self.message = message or default_msg
        self.data = data
        self.http_status = http_status or default_status
        super().__init__(self.message)


def fail(key, message=None, data=None):
    raise BizError(key, message, data)


def json_object():
    """仅接受 JSON 对象，避免数组/标量穿透业务边界。"""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BizError("BAD_REQUEST", "请求体必须为 JSON 对象")
    return dict(data)


def parse_integer(value, field, minimum=0, maximum=2147483647):
    """整数转换不截断小数，不接受布尔、无穷大或超出存储范围的值。"""
    try:
        if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
            raise ValueError
        number = Decimal(str(value))
        if not number.is_finite() or number != number.to_integral_value():
            raise ValueError
        if number < minimum or number > maximum:
            raise ValueError
        return int(number)
    except (InvalidOperation, TypeError, ValueError, OverflowError):
        raise BizError("VALIDATION_FAILED", f"{field} 必须为 {minimum}-{maximum} 范围内的整数")


def parse_boolean(value, field):
    if isinstance(value, bool):
        return value
    if isinstance(value, (str, int)):
        normalized = str(value).strip().lower()
        if normalized in ("true", "1"):
            return True
        if normalized in ("false", "0"):
            return False
    raise BizError("VALIDATION_FAILED", f"{field} 必须为布尔值")


def paginate_query(query, args, serializer):
    """分页封装【04分册1.4】：page/page_size/sort"""
    try:
        page = max(1, int(args.get("page", 1)))
        page_size = min(100, max(1, int(args.get("page_size", 20))))
    except (TypeError, ValueError):
        page, page_size = 1, 20

    sort = args.get("sort")  # 形如 created_at:desc
    if sort and ":" in sort:
        field, direction = sort.split(":", 1)
        entity = query.column_descriptions[0]["entity"]
        # 仅允许真实表字段，避免 getattr 命中方法/关系导致 500 或越权排序
        col = entity.__table__.columns.get(field) if hasattr(entity, "__table__") else None
        if col is not None:
            query = query.order_by(col.desc() if direction == "desc" else col.asc())

    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    return {
        "list": [serializer(row) for row in pagination.items],
        "total": pagination.total,
        "page": page,
        "page_size": page_size,
        "total_pages": pagination.pages or 1,
    }
