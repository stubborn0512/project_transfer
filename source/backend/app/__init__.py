"""应用工厂 create_app()【04分册1.2/1.3】：注册扩展、蓝图、全局错误处理、提醒调度器。"""
import logging
from datetime import datetime

from flask import Flask, g, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from app.common.auth import decode_token
from app.common.response import BizError, make_trace_id
from app.extensions import db


def create_app(config_object="config.Config"):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_object)

    # 扩展初始化
    db.init_app(app)
    CORS(app, supports_credentials=True)

    # 请求上下文：trace_id + 可选身份预解析（供日志使用）
    @app.before_request
    def _inject_trace():
        g.trace_id = request.headers.get("X-Trace-Id") or make_trace_id()

    # 统一响应信封与错误处理【04分册1.4】
    @app.errorhandler(BizError)
    def _handle_biz(e):
        return jsonify({
            "code": e.code,
            "message": e.message,
            "data": e.data,
            "trace_id": getattr(g, "trace_id", make_trace_id()),
            "timestamp": int(datetime.now().timestamp()),
        }), e.http_status

    @app.errorhandler(HTTPException)
    def _handle_http(e):
        code_map = {404: "NOT_FOUND", 405: "BAD_REQUEST", 400: "BAD_REQUEST"}
        key = code_map.get(e.code, "INTERNAL_ERROR")
        biz = BizError(key, e.description if e.code == 404 else None)
        return _handle_biz(biz)

    @app.errorhandler(Exception)
    def _handle_unexpected(e):
        app.logger.exception("未处理异常: %s", e)
        biz = BizError("INTERNAL_ERROR")
        return _handle_biz(biz)

    # 健康检查
    @app.get("/api/v1/health")
    def health():
        return jsonify({"code": 0, "message": "ok", "data": {
            "app": app.config["APP_NAME"], "time": datetime.now().isoformat()}})

    # 上传/备份静态文件服务（受控目录）
    from flask import send_from_directory
    import os

    @app.get("/uploads/<path:filename>")
    def serve_upload(filename):
        return send_from_directory(app.config["UPLOAD_DIR"], filename)

    # 注册业务蓝图【04分册第二部分】
    from app.api.auth import bp as auth_bp
    from app.api.users import bp as users_bp
    from app.api.items import bp as items_bp
    from app.api.categories import bp as categories_bp
    from app.api.todos import bp as todos_bp
    from app.api.reminders import bp as reminders_bp
    from app.api.history import bp as history_bp
    from app.api.stats import bp as stats_bp
    from app.api.ai import bp as ai_bp
    from app.api.backup import bp as backup_bp
    from app.api.notices import bp as notices_bp
    from app.api.admin import bp as admin_bp
    from app.api.uploads import bp as uploads_bp

    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")
    app.register_blueprint(users_bp, url_prefix="/api/v1/users")
    app.register_blueprint(items_bp, url_prefix="/api/v1/items")
    app.register_blueprint(categories_bp, url_prefix="/api/v1/categories")
    app.register_blueprint(todos_bp, url_prefix="/api/v1/todos")
    app.register_blueprint(reminders_bp, url_prefix="/api/v1/reminders")
    app.register_blueprint(history_bp, url_prefix="/api/v1/history")
    app.register_blueprint(stats_bp, url_prefix="/api/v1/stats")
    app.register_blueprint(ai_bp, url_prefix="/api/v1/ai")
    app.register_blueprint(backup_bp, url_prefix="/api/v1/backup")
    app.register_blueprint(notices_bp, url_prefix="/api/v1/notices")
    app.register_blueprint(admin_bp, url_prefix="/api/v1/admin")
    app.register_blueprint(uploads_bp, url_prefix="/api/v1/uploads")

    # 提醒扫描调度器【04分册1.6，P2-5 不使用 Redis】
    if os.getenv("DISABLE_SCHEDULER", "0") != "1":
        from app.tasks.reminder_jobs import init_scheduler
        init_scheduler(app)

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    return app
