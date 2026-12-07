"""数据库初始化与种子数据脚本：python seed.py

创建数据库、建表（15 张，与 05 分册 DDL 对应）、写入管理员账号与全局物品分类预设。
- 管理员：admin / admin123（首次登录后请修改密码）
- 全局分类：管理员端维护，用户端只读（C1）
"""
import datetime
import os

import pymysql
from werkzeug.security import generate_password_hash

from app import create_app
from app.extensions import db
from app.models import ItemCategory, User

DEFAULT_CATEGORIES = [
    ("食品饮品", 1), ("电子产品", 2), ("家用电器", 3), ("厨房用具", 4),
    ("清洁用品", 5), ("日用品", 6), ("服饰鞋帽", 7), ("文具书籍", 8),
    ("工具耗材", 9), ("母婴用品", 10), ("其他", 99),
]


def ensure_database():
    """先连接 MySQL 服务器创建库（utf8mb4）"""
    conn = pymysql.connect(host=os.getenv("DB_HOST", "127.0.0.1"),
                           port=int(os.getenv("DB_PORT", "3306")),
                           user=os.getenv("DB_USER", "root"),
                           password=os.getenv("DB_PASSWORD", "123456"),
                           charset="utf8mb4")
    try:
        db_name = os.getenv("DB_NAME", "family_assistant")
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
        conn.commit()
        print(f"[OK] 数据库 {db_name} 已就绪")
    finally:
        conn.close()


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()
        print("[OK] 15 张业务表已创建")

        # 管理员账号
        admin = User.query.filter_by(username="admin", deleted_at=None).first()
        if admin is None:
            admin = User(username="admin",
                         password_hash=generate_password_hash("admin123"),
                         role="ADMIN", nickname="系统管理员", status="ACTIVE")
            db.session.add(admin)
            print("[OK] 管理员账号已创建: admin / admin123")
        else:
            print("[SKIP] 管理员账号已存在")

        # 全局物品分类预设
        if ItemCategory.query.filter(ItemCategory.family_id.is_(None),
                                     ItemCategory.deleted_at.is_(None)).count() == 0:
            for name, sort in DEFAULT_CATEGORIES:
                db.session.add(ItemCategory(family_id=None, name=name, sort_order=sort))
            print(f"[OK] 全局物品分类已写入 {len(DEFAULT_CATEGORIES)} 条")
        else:
            print("[SKIP] 全局分类已存在")

        # 公告欢迎示例
        from app.models import Announcement
        if Announcement.query.count() == 0:
            db.session.add(Announcement(
                publisher_id=admin.id if admin else None,
                title="欢迎使用家庭生活助手系统",
                content="本系统支持家庭物品管理、日常待办、生活提醒、历史记录、数据统计与 AI 智能问答/辅助录入。祝您使用愉快！",
                level="NORMAL", status="PUBLISHED",
                published_at=datetime.datetime.now()))
            print("[OK] 欢迎公告已发布")

        db.session.commit()
        print("[DONE] 种子数据初始化完成")


if __name__ == "__main__":
    ensure_database()
    seed()
