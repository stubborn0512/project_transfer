# -*- coding: utf-8 -*-
"""
纯 Python SVG path 渲染器（无 cairo 依赖）：
解析 M/m L/l H/h V/v C/c S/s Q/q T/t A/a Z 命令 -> 采样为折线 ->
Pillow 4x 超采样绘制（圆头圆角），LANCZOS 缩小抗锯齿。
输出 Lucide 风格线性图标 PNG。
"""
import math
import re
from PIL import Image, ImageDraw

SS = 4  # 超采样倍数

_NUM = r"-?\d*\.?\d+(?:e[-+]?\d+)?"
_TOKEN = re.compile(rf"([MmLlHhVvCcSsQqTtAaZz])|({_NUM})")


def _cubic(x0, y0, x1, y1, x2, y2, x3, y3, n=24):
    pts = []
    for k in range(1, n + 1):
        t = k / n
        mt = 1 - t
        x = mt**3 * x0 + 3 * mt * mt * t * x1 + 3 * mt * t * t * x2 + t**3 * x3
        y = mt**3 * y0 + 3 * mt * mt * t * y1 + 3 * mt * t * t * y2 + t**3 * y3
        pts.append((x, y))
    return pts


def _quad(x0, y0, x1, y1, x2, y2, n=24):
    pts = []
    for k in range(1, n + 1):
        t = k / n
        mt = 1 - t
        x = mt * mt * x0 + 2 * mt * t * x1 + t * t * x2
        y = mt * mt * y0 + 2 * mt * t * y1 + t * t * y2
        pts.append((x, y))
    return pts


def _arc(x0, y0, rx, ry, phi_deg, laf, sf, x1, y1, n=48):
    """endpoint -> center 参数化（W3C SVG 规范算法）。"""
    if rx == 0 or ry == 0:
        return [(x1, y1)]
    phi = math.radians(phi_deg % 360)
    dx2, dy2 = (x0 - x1) / 2, (y0 - y1) / 2
    cosp, sinp = math.cos(phi), math.sin(phi)
    x1p = cosp * dx2 + sinp * dy2
    y1p = -sinp * dx2 + cosp * dy2
    rx, ry = abs(rx), abs(ry)
    lam = (x1p / rx) ** 2 + (y1p / ry) ** 2
    if lam > 1:
        s = math.sqrt(lam)
        rx, ry = rx * s, ry * s
    num = rx**2 * ry**2 - rx**2 * y1p**2 - ry**2 * x1p**2
    den = rx**2 * y1p**2 + ry**2 * x1p**2
    cf = math.sqrt(max(0.0, num / den)) if den else 0.0
    if laf == sf:
        cf = -cf
    cxp = cf * rx * y1p / ry
    cyp = -cf * ry * x1p / rx
    cx = cosp * cxp - sinp * cyp + (x0 + x1) / 2
    cy = sinp * cxp + cosp * cyp + (y0 + y1) / 2

    def ang(ux, uy, vx, vy):
        dot = ux * vx + uy * vy
        nu, nv = math.hypot(ux, uy), math.hypot(vx, vy)
        c = max(-1.0, min(1.0, dot / (nu * nv or 1e-9)))
        return math.copysign(math.acos(c), ux * vy - uy * vx)

    th1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dth = ang((x1p - cxp) / rx, (y1p - cyp) / ry,
              (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sf and dth > 0:
        dth -= 2 * math.pi
    elif sf and dth < 0:
        dth += 2 * math.pi
    pts = []
    for k in range(1, n + 1):
        t = th1 + dth * k / n
        px = cx + rx * math.cos(t) * cosp - ry * math.sin(t) * sinp
        py = cy + rx * math.cos(t) * sinp + ry * math.sin(t) * cosp
        pts.append((px, py))
    return pts


def parse_path(path):
    """返回 [(points, closed), ...]。"""
    subs = []
    cur = []
    start = (0.0, 0.0)
    cx = cy = 0.0
    prev_ctrl = None      # 上一控制点（S/T 反射用）
    prev_type = None      # 'C' | 'Q'
    toks = _TOKEN.findall(path)
    i = 0
    cmd = None

    def read(n):
        nonlocal i
        vals = []
        while len(vals) < n:
            if i >= len(toks):
                raise ValueError(f"bad path: ran out at cmd={cmd}")
            name, num = toks[i]
            if name:
                raise ValueError(f"bad path: expected number got {name}")
            vals.append(float(num))
            i += 1
        return vals

    while i < len(toks):
        name, num = toks[i]
        if name:
            i += 1
            cmd = name
        elif cmd is None:
            raise ValueError("bad path: number before command")

        rel = cmd.islower()
        c = cmd.upper()

        if c == "Z":
            if cur:
                cur.append(cur[0])
                subs.append((cur, True))
                cur = []
            cx, cy = start
            continue

        if c == "M":
            x, y = read(2)
            if rel:
                x += cx; y += cy
            if cur:
                subs.append((cur, False))
            cur = [(x, y)]
            cx, cy = x, y
            start = (x, y)
            cmd = "l" if rel else "L"
            continue

        if c == "L":
            x, y = read(2)
            if rel:
                x += cx; y += cy
            cur.append((x, y)); cx, cy = x, y
        elif c == "H":
            x, = read(1)
            if rel:
                x += cx
            cur.append((x, cy)); cx = x
        elif c == "V":
            y, = read(1)
            if rel:
                y += cy
            cur.append((cx, y)); cy = y
        elif c == "C":
            x1, y1, x2, y2, x, y = read(6)
            if rel:
                x1 += cx; y1 += cy; x2 += cx; y2 += cy; x += cx; y += cy
            cur.extend(_cubic(cx, cy, x1, y1, x2, y2, x, y))
            prev_ctrl, prev_type = (x2, y2), "C"
            cx, cy = x, y
        elif c == "S":
            x2, y2, x, y = read(4)
            if rel:
                x2 += cx; y2 += cy; x += cx; y += cy
            if prev_type == "C" and prev_ctrl:
                x1, y1 = 2 * cx - prev_ctrl[0], 2 * cy - prev_ctrl[1]
            else:
                x1, y1 = cx, cy
            cur.extend(_cubic(cx, cy, x1, y1, x2, y2, x, y))
            prev_ctrl, prev_type = (x2, y2), "C"
            cx, cy = x, y
        elif c == "Q":
            x1, y1, x, y = read(4)
            if rel:
                x1 += cx; y1 += cy; x += cx; y += cy
            cur.extend(_quad(cx, cy, x1, y1, x, y))
            prev_ctrl, prev_type = (x1, y1), "Q"
            cx, cy = x, y
        elif c == "T":
            x, y = read(2)
            if rel:
                x += cx; y += cy
            if prev_type == "Q" and prev_ctrl:
                x1, y1 = 2 * cx - prev_ctrl[0], 2 * cy - prev_ctrl[1]
            else:
                x1, y1 = cx, cy
            cur.extend(_quad(cx, cy, x1, y1, x, y))
            prev_ctrl, prev_type = (x1, y1), "Q"
            cx, cy = x, y
        elif c == "A":
            rx, ry, rot, laf, sf, x, y = read(7)
            if rel:
                x += cx; y += cy
            cur.extend(_arc(cx, cy, rx, ry, rot, laf, sf, x, y))
            prev_type = None
            cx, cy = x, y
        else:
            raise ValueError(f"bad path cmd: {cmd}")
    if cur:
        subs.append((cur, False))
    return subs


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def draw_path(path, color, size, stroke=2.0):
    """渲染单条 path 为 RGBA PNG（Pillow Image）。"""
    big = size * SS
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    subs = parse_path(path)
    w = stroke / 24 * big
    col = _hex(color) + (255,)
    scale = big / 24.0
    for pts, closed in subs:
        pix = [(x * scale, y * scale) for x, y in pts]
        if closed:
            pix.append(pix[0])
        d.line(pix, fill=col, width=int(round(w)), joint="curve")
        r = w / 2
        for p in (pix[0], pix[-1]):
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)
    return img.resize((size, size), Image.LANCZOS)
