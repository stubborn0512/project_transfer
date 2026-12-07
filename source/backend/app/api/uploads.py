"""图片上传模块（P1-3：POST /uploads/image，Q5 物品单图，≤5MB）。"""
import os
import uuid

from flask import Blueprint, current_app, g, request

from app.common.auth import user_required
from app.common.response import BizError, ok

bp = Blueprint("uploads", __name__)


@bp.post("/image")
@user_required
def upload_image():
    f = request.files.get("file")
    if f is None or not f.filename:
        raise BizError("VALIDATION_FAILED", "缺少文件字段 file")
    ext = os.path.splitext(f.filename)[1].lstrip(".").lower()
    if ext not in current_app.config["UPLOAD_ALLOWED_EXT"]:
        raise BizError("VALIDATION_FAILED", "仅支持 jpg/png/webp 图片")

    f.seek(0, os.SEEK_END)
    size = f.tell()
    f.seek(0)
    if size > current_app.config["UPLOAD_MAX_SIZE"]:
        raise BizError("VALIDATION_FAILED", "图片不能超过 5MB")
    # 校验文件头，防止改扩展名上传任意文件（jpg/png/webp）
    head = f.read(12)
    f.seek(0)
    valid = {
        "jpg": head.startswith(b"\xff\xd8\xff"),
        "jpeg": head.startswith(b"\xff\xd8\xff"),
        "png": head.startswith(b"\x89PNG\r\n\x1a\n"),
        "webp": head[:4] == b"RIFF" and head[8:12] == b"WEBP",
    }.get(ext, False)
    if not valid:
        raise BizError("VALIDATION_FAILED", "图片内容与扩展名不匹配")

    upload_dir = current_app.config["UPLOAD_DIR"]
    os.makedirs(upload_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex[:16]}.{ext}"
    f.save(os.path.join(upload_dir, filename))

    # 前端可直接访问的相对 URL（Flask 静态服务）
    image_url = f"/uploads/{filename}"
    return ok({"image_url": image_url, "file_size": size}, message="上传成功", http_status=201)


def remove_upload_file(image_url, exclude_item_id=None):
    """清理旧上传文件（更换图片时调用）。

    安全约束：仅接受 /uploads/<纯文件名> 形式（防路径穿越）；
    文件仍被其他物品引用时跳过删除（备份导入可能复用同一 URL）。
    删除失败仅告警不阻断业务（文件缺失不影响接口流程）。
    """
    if not image_url or not image_url.startswith("/uploads/"):
        return
    filename = image_url[len("/uploads/"):]
    if not filename or os.path.basename(filename) != filename:
        return
    from app.models import Item
    query = Item.query.filter(Item.image_url == image_url)
    if exclude_item_id:
        query = query.filter(Item.id != exclude_item_id)
    if query.count() > 0:
        return
    path = os.path.join(current_app.config["UPLOAD_DIR"], filename)
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        current_app.logger.warning("清理旧图片失败: %s", image_url)
