#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对 gpt-image 生成原始图做透明底、裁切、淡出与尺寸压缩，输出到前端 static/illustrations。
原始生成图保留在 raw/，不被覆盖。
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageFilter

BASE = Path(__file__).resolve().parent
RAW = BASE / "raw"
FINAL = BASE / "final"
DST = BASE.parents[1] / "source/frontend/app/src/static/illustrations"
FINAL.mkdir(exist_ok=True)
DST.mkdir(exist_ok=True)


def raw(prefix):
    files = sorted(RAW.glob(prefix + "_*.png"))
    if not files:
        raise FileNotFoundError(prefix)
    return files[-1]


def to_rgba_remove_white_flood(img, tol=16, erode=1, blur=0.6):
    """仅将连通到图像边缘的近纯白区域变透明，保留被主体包围的白色（窗户/镜片等）。"""
    rgb = np.array(img.convert("RGB"))
    near = (np.abs(rgb.astype(np.int16) - 255).max(axis=2) <= tol).astype(np.uint8)
    num, labels = cv2.connectedComponents(near, connectivity=4)
    border = set(labels[0, :]) | set(labels[-1, :]) | set(labels[:, 0]) | set(labels[:, -1])
    border.discard(0)
    bg = np.isin(labels, list(border))
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    if erode:
        alpha = cv2.erode(alpha, np.ones((3, 3), np.uint8), iterations=erode)
    if blur:
        alpha = cv2.GaussianBlur(alpha, (0, 0), blur)
    out = Image.fromarray(rgb).convert("RGBA")
    out.putalpha(Image.fromarray(alpha, "L"))
    return out


def to_rgba_white_soft(img, lo=2.0, span=55.0, min_alpha=0.004):
    """白底柔和插画/线稿：保留原 RGB 颜色，按与纯白的距离生成平滑 alpha，
    避免反向混合造成低透明区 RGB 过饱和，同时白底处完全透明。"""
    rgb = np.array(img.convert("RGB")).astype(np.float32)
    mn = rgb.min(axis=2)
    alpha = np.clip((255.0 - mn - lo) / span, 0.0, 1.0)
    rgba = np.dstack([rgb, alpha * 255.0]).astype(np.uint8)
    rgba[alpha < min_alpha, 3] = 0
    return Image.fromarray(rgba)


def crop_alpha(img, pad=4, threshold=8):
    a = np.array(img)
    mask = a[:, :, 3] > threshold
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return img
    x1, x2 = max(0, xs.min() - pad), min(a.shape[1], xs.max() + 1 + pad)
    y1, y2 = max(0, ys.min() - pad), min(a.shape[0], ys.max() + 1 + pad)
    return img.crop((x1, y1, x2, y2))


def resize_max(img, max_side):
    if max(img.size) <= max_side:
        return img
    w, h = img.size
    if w >= h:
        return img.resize((max_side, round(h * max_side / w)), Image.Resampling.LANCZOS)
    return img.resize((round(w * max_side / h), max_side), Image.Resampling.LANCZOS)


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def save_png(img, name, quantize=None):
    if quantize:
        img = img.quantize(colors=quantize, method=Image.Quantize.FASTOCTREE,
                           dither=Image.Dither.NONE)
    outs = []
    for folder in (FINAL, DST):
        p = folder / name
        img.save(p, format="PNG", optimize=True)
        outs.append(p)
    print(f"{name}: size={img.size} bytes={os_size(DST / name)}")
    return outs


def os_size(p):
    return p.stat().st_size


def main():
    # 1) 登录/注册页左下叶片 —— 实心对象，白底连通去背
    im = Image.open(raw("leaf-sprig-bottom")).convert("RGB")
    out = crop_alpha(to_rgba_remove_white_flood(im, tol=14, erode=1, blur=0.6), pad=6)
    out = resize_max(out, 512)
    save_png(out, "leaf-sprig-bottom.png")

    # 2) 我的页头像上方小叶片 —— 实心 3D 对象
    im = Image.open(raw("profile-leaf-sprig")).convert("RGB")
    out = crop_alpha(to_rgba_remove_white_flood(im, tol=14, erode=1, blur=0.6), pad=6)
    out = resize_max(out, 128)
    save_png(out, "profile-leaf-sprig.png")

    # 3) 家庭空间手绘房子图标 —— 保留内部白色窗/门
    im = Image.open(raw("space-house-icon")).convert("RGB")
    out = crop_alpha(to_rgba_remove_white_flood(im, tol=18, erode=0, blur=0.5), pad=4)
    out = resize_max(out, 256)
    save_png(out, "space-house-icon.png")

    # 4) 备份导入文件夹+放大镜线稿 —— 保留灰绿线稿原色，白底/镜片区域透明
    im = Image.open(raw("backup-import-folder")).convert("RGB")
    out = crop_alpha(to_rgba_white_soft(im, lo=12.0, span=35.0), pad=4)
    out = resize_max(out, 256)
    save_png(out, "backup-import-folder.png")

    # 5) 管理后台立体数据库图标 —— 实心 3D 对象
    im = Image.open(raw("admin-database-3d")).convert("RGB")
    out = crop_alpha(to_rgba_remove_white_flood(im, tol=16, erode=1, blur=0.6), pad=6)
    out = resize_max(out, 300)
    save_png(out, "admin-database-3d.png")

    # 6) 待办概览卡右侧淡色房屋树木 —— 白底柔和插画（保留原色，白底透明）
    im = Image.open(raw("todos-overview-decor")).convert("RGB")
    out = crop_alpha(to_rgba_white_soft(im, lo=2.0, span=55.0, min_alpha=0.012), pad=2)
    r, g, b, a = out.split()
    a = a.filter(ImageFilter.GaussianBlur(0.6))
    out = Image.merge("RGBA", (r, g, b, a))
    out = resize_max(out, 640)
    save_png(out, "todos-overview-decor.png")

    # 7) 管理控制台顶部浅绿弧形背景 —— 白底柔和渐变（保留原色，白底透明）
    im = Image.open(raw("admin-dashboard-top-arc")).convert("RGB")
    out = to_rgba_white_soft(im, lo=2.0, span=70.0, min_alpha=0.008)
    r, g, b, a = out.split()
    a = a.filter(ImageFilter.GaussianBlur(1.0))
    out = Image.merge("RGBA", (r, g, b, a))
    im_w, im_h = out.size
    a = np.array(out)
    alpha = a[:, :, 3].astype(np.float32) / 255.0
    yy, xx = np.mgrid[0:im_h, 0:im_w]
    # 左缘与下缘再做一次柔和淡出，避免与页面底色出现硬边
    fade_left = smoothstep(xx / (im_w * 0.10))
    fade_bottom = smoothstep((im_h - 1 - yy) / (im_h * 0.16))
    a[:, :, 3] = (alpha * fade_left * fade_bottom * 255.0).astype(np.uint8)
    out = resize_max(Image.fromarray(a, "RGBA"), 768)
    save_png(out, "admin-dashboard-top-arc.png")

    # 8) 我的页顶部房屋+盆栽背景 —— 裁成 2:1，仅左/下缘透明淡出，右侧与顶部保持完整
    im = Image.open(raw("profile-top-bg")).convert("RGB")
    im = im.crop((0, 80, 1536, 848))  # 1536x768
    rgba = im.convert("RGBA")
    w, h = rgba.size
    a = np.array(rgba)
    yy, xx = np.mgrid[0:h, 0:w]
    fade_left = smoothstep((xx - w * 0.02) / (w * 0.38))
    fade_bottom = smoothstep((h - 1 - yy) / (h * 0.16))
    a[:, :, 3] = (fade_left * fade_bottom * 255.0).astype(np.uint8)
    out = resize_max(Image.fromarray(a, "RGBA"), 768)
    save_png(out, "profile-top-bg.png")

    # 9) 管理员登录页整页背景 —— 512x768 不透明真彩（柔和渐变不做调色板量化，避免色带）
    im = Image.open(raw("admin-login-bg")).convert("RGB")
    im = im.resize((512, 768), Image.Resampling.LANCZOS)
    # 轻微平滑，消除渐变带纹
    im = im.filter(ImageFilter.GaussianBlur(0.4))
    save_png(im, "admin-login-bg.png")


if __name__ == "__main__":
    main()
