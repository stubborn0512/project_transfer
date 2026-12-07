"""Gunicorn 生产入口：gunicorn -w 2 -b 0.0.0.0:5000 wsgi:app（注意调度器单进程）"""
from app import create_app

app = create_app()
