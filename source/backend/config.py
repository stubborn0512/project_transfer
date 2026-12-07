"""应用配置：开发/测试统一从环境变量读取，真实密钥不入库。"""
import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # backend 根目录

_DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"

# 生产环境（FLASK_DEBUG=0）强制校验：禁止使用默认密码/密钥，缺失即拒绝启动【本轮安全加固】
if not _DEBUG:
    _production_required = {
        "SECRET_KEY": "dev-secret-key-change-in-production",
        "JWT_SECRET_KEY": "dev-jwt-secret-change-in-production",
        "DB_PASSWORD": "123456",
    }
    unsafe = [k for k, dev_value in _production_required.items()
              if os.getenv(k, "") in ("", dev_value)]
    if unsafe:
        raise RuntimeError(
            f"生产环境(FLASK_DEBUG=0)必须通过环境变量配置以下项，且不得使用开发默认值: {', '.join(unsafe)}")


class Config:
    """基础配置（【技术设计】环境变量注入，禁止硬编码密钥）"""

    APP_NAME = "家庭生活助手系统"

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-change-in-production")

    # 数据库：MySQL 8.x【开题报告】
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "123456")
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_NAME = os.getenv("DB_NAME", "family_assistant")
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        "?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_recycle": 3600, "pool_pre_ping": True}

    # JWT 双令牌【技术设计】
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)

    # AI（DeepSeek）【开题报告】
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    AI_CHAT_TIMEOUT = int(os.getenv("AI_CHAT_TIMEOUT", "20"))
    AI_MAX_CONTEXT_ITEMS = 50   # 上下文物品上限【04分册3.1.3】
    AI_MAX_CONTEXT_TODOS = 30
    AI_MAX_CONTEXT_HISTORY = 20
    AI_MAX_CONTEXT_REMINDERS = 20

    # 上传（Q5 物品单图，≤5MB）
    UPLOAD_DIR = os.getenv("UPLOAD_DIR", os.path.join(BASE_DIR, "uploads"))
    UPLOAD_MAX_SIZE = 5 * 1024 * 1024
    UPLOAD_ALLOWED_EXT = {"jpg", "jpeg", "png", "webp"}

    # 备份文件目录
    BACKUP_DIR = os.getenv("BACKUP_DIR", os.path.join(BASE_DIR, "backups"))

    # 提醒扫描【04分册1.6】
    REMINDER_SCAN_INTERVAL_MINUTES = int(os.getenv("REMINDER_SCAN_INTERVAL_MINUTES", "10"))
    REMINDER_FULL_SCAN_HOUR = int(os.getenv("REMINDER_FULL_SCAN_HOUR", "2"))

    DEBUG = _DEBUG
    HOST = os.getenv("HOST", "0.0.0.0")  # 真机/局域网访问：监听所有网卡
    PORT = int(os.getenv("PORT", "5000"))
