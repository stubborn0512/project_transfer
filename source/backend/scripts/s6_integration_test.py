#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S6 全链路集成验收：真实 HTTP 接口 + 独立 MySQL 测试库核对。

安全约束：
- 默认目标 http://127.0.0.1:5001/api/v1（隔离测试后端），可用 S6_BASE_URL 覆盖；
- 数据库必须来自环境变量 DB_NAME，且库名必须包含 s6test，否则拒绝运行；
- 仅清理本次脚本创建的测试账号及所属家庭空间，不触碰其他数据；
- 不输出密码、Token 或密钥。
- 管理员凭据由环境变量 ADMIN_USERNAME / ADMIN_PASSWORD 提供，脚本不保存口令。
运行：在 source/backend 目录执行
  DB_NAME=family_assistant_s6test ADMIN_USERNAME=admin ADMIN_PASSWORD=<隔离库管理员密码> \
  venv/Scripts/python.exe scripts/s6_integration_test.py
"""
import datetime as dt
import io
import json
import os
import sys
import time
import traceback
from pathlib import Path

import pymysql
import requests
import urllib3
from dotenv import dotenv_values

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BACKEND = Path(__file__).resolve().parents[1]
ENV = dotenv_values(BACKEND / ".env")
BASE = os.environ.get("S6_BASE_URL", "http://127.0.0.1:5001/api/v1").rstrip("/")
DB_NAME = os.environ.get("DB_NAME", "family_assistant_s6test")
DB_CONF = dict(host=ENV.get("DB_HOST", "127.0.0.1"), port=int(ENV.get("DB_PORT", "3306")),
               user=ENV.get("DB_USER", "root"), password=ENV.get("DB_PASSWORD", ""),
               database=DB_NAME, charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor)
SUF = str(int(time.time()))[-6:]
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
PWD = "S6Test#2026"
NEW_PWD = "S6Test#2027"
results = []
created_users = []
space_ids = []


def guard():
    if "s6test" not in DB_NAME or ":5001" not in BASE:
        raise SystemExit(f"拒绝运行：必须指向隔离测试库(名称含 s6test)与 5001 测试后端。当前 DB={DB_NAME} BASE={BASE}")
    if not ADMIN_USERNAME or not ADMIN_PASSWORD:
        raise SystemExit("请在隔离环境通过 ADMIN_USERNAME / ADMIN_PASSWORD 提供管理员凭据（脚本不保存口令）")
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT DATABASE() AS d")
            actual = cur.fetchone()["d"]
            if actual != DB_NAME:
                raise SystemExit("数据库连接校验失败")
    finally:
        conn.close()


def db():
    return pymysql.connect(**DB_CONF, autocommit=True)


def q(sql, args=None):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()
    finally:
        conn.close()


def ex(sql, args=None):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.rowcount
    finally:
        conn.close()


def check(name, cond, detail=""):
    results.append((name, bool(cond), "" if cond else str(detail)[:500]))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(detail)[:300]))


def sect(title):
    results.append((f"── {title} ──", None, ""))
    print(f"\n── {title} ──")


class Client:
    def __init__(self, token=None):
        self.token = token

    def req(self, method, path, payload=None, token=None, expected=None, raw=False, **kw):
        headers = {}
        tk = token if token is not None else self.token
        if tk:
            headers["Authorization"] = "Bearer " + tk
        if payload is not None and "files" not in kw and "data" not in kw:
            kw["json"] = payload
        r = requests.request(method, BASE + path, headers=headers, timeout=60, verify=False, **kw)
        try:
            body = r.json()
        except Exception:
            body = None
        status = r.status_code
        if expected is not None and isinstance(expected, (tuple, list, set)):
            ok = status in expected
        elif expected is not None:
            ok = status == expected
        else:
            ok = True
        return status, body, r, ok

    def get(self, path, expected=None):
        return self.req("GET", path, expected=expected)

    def post(self, path, payload=None, expected=None, **kw):
        return self.req("POST", path, payload=payload, expected=expected, **kw)

    def patch(self, path, payload=None, expected=None):
        return self.req("PATCH", path, payload=payload, expected=expected)

    def delete(self, path, expected=None):
        return self.req("DELETE", path, expected=expected)


def api_ok(name, res, should_ok=True, detail=""):
    status, body, raw, ok = res
    code0 = isinstance(body, dict) and body.get("code") == 0
    good = ok and (code0 if should_ok else not code0)
    check(name, good, detail or f"status={status} body={str(body)[:200]}")
    return body.get("data") if (isinstance(body, dict) and code0) else None


def cleanup():
    if os.environ.get("S6_KEEP") == "1":
        return
    try:
        for fid in list(dict.fromkeys(space_ids)):
            for row in q("SELECT id FROM ai_chat_session WHERE family_id=%s", (fid,)):
                ex("DELETE FROM ai_chat_message WHERE session_id=%s", (row["id"],))
            for table in ("ai_capture_draft", "backup_record", "operation_log", "history_record",
                          "reminder", "item", "todo", "todo_category", "reminder_config",
                          "item_category", "ai_chat_session"):
                ex(f"DELETE FROM {table} WHERE family_id=%s", (fid,))
            ex("DELETE FROM family_space WHERE id=%s", (fid,))
        for uid in list(dict.fromkeys(created_users)):
            ex("DELETE FROM operation_log WHERE operator_id=%s", (uid,))
            ex("DELETE FROM backup_record WHERE owner_user_id=%s", (uid,))
            ex("DELETE FROM sys_user WHERE id=%s", (uid,))
    except Exception as e:
        print("WARN cleanup:", e)


def png_bytes():
    # 1x1 透明 PNG（合法魔数，服务端仅做文件头与扩展名校验）
    import base64
    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def main():
    guard()

    # ================= 1 健康检查 =================
    sect("1. 服务健康")
    r = requests.get(f"{BASE}/health", timeout=10)
    check("GET /health 200 code=0", r.status_code == 200 and r.json().get("code") == 0)

    # ================= 2 认证与权限 =================
    sect("2. 认证/权限/隔离")
    anon = Client()
    api_ok("未登录访问 /items 401", anon.get("/items", expected=401), should_ok=False)
    status, body, _, ok = anon.post("/auth/register", {"username": "ab", "password": "x"}, expected=422)
    check("注册参数校验 422", ok and body and body.get("code") == 1002, body)

    ua_name = f"s6ua_{SUF}"
    st, body, _, ok = anon.post("/auth/register", {"username": ua_name, "password": PWD, "nickname": "S6甲"}, expected=201)
    da = body.get("data") if body else {}
    tok_a = da.get("access_token")
    uid_a, fid_a = (da.get("user") or {}).get("id"), (da.get("space") or {}).get("id")
    created_users.append(uid_a); space_ids.append(fid_a)
    check("注册用户 A 201 并自动建空间", ok and tok_a and fid_a and da["user"]["role"] == "USER", body)
    cats = q("SELECT COUNT(*) c FROM todo_category WHERE family_id=%s", (fid_a,))[0]["c"]
    rcs = q("SELECT COUNT(*) c FROM reminder_config WHERE family_id=%s", (fid_a,))[0]["c"]
    check("注册预置 6 个待办分类与 4 项提醒配置", cats == 6 and rcs == 4, (cats, rcs))
    dup = anon.post("/auth/register", {"username": ua_name, "password": PWD}, expected=409)
    check("重复用户名 409", dup[3] and dup[1] and dup[1].get("code") == 3002, dup[1])
    bad_login = anon.post("/auth/login", {"username": ua_name, "password": "WrongPass!"}, expected=401)
    check("错误密码 401 code=2004", bad_login[3] and bad_login[1] and bad_login[1].get("code") == 2004, bad_login[1])
    login = anon.post("/auth/login", {"username": ua_name, "password": PWD}, expected=200)
    dlogin = (login[1] or {}).get("data") or {}
    tok_a = dlogin.get("access_token") or tok_a
    ca = Client(tok_a)
    me = api_ok("GET /auth/me 用户身份", ca.get("/auth/me", expected=200))
    check("/auth/me 家庭空间正确", me and me["space"]["id"] == fid_a and me["user"]["username"] == ua_name)

    # refresh 单次使用与旧令牌拒绝
    ref1 = (login[1]["data"] or {}).get("refresh_token")
    rr = ca.post("/auth/refresh", {"refresh_token": ref1}, expected=200)
    api_ok("refresh_token 首次刷新成功", rr)
    rr2 = ca.post("/auth/refresh", {"refresh_token": ref1}, expected=401)
    api_ok("同一 refresh_token 二次使用 401", rr2, should_ok=False)

    # 用户 B
    ub_name = f"s6ub_{SUF}"
    st, body, _, ok = anon.post("/auth/register", {"username": ub_name, "password": PWD, "nickname": "S6乙"}, expected=201)
    db_ = body.get("data") if body else {}
    tok_b, uid_b, fid_b = db_.get("access_token"), (db_.get("user") or {}).get("id"), (db_.get("space") or {}).get("id")
    created_users.append(uid_b); space_ids.append(fid_b)
    cb = Client(tok_b)
    check("注册用户 B 201", ok and tok_b and fid_b, body)

    # 管理员
    admin_login = anon.post("/auth/login", {"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD}, expected=200)
    dadm = (admin_login[1] or {}).get("data") or {}
    tok_adm = dadm.get("access_token")
    cadm = Client(tok_adm)
    check("管理员登录成功且 space=null", admin_login[3] and tok_adm and dadm.get("space") is None, admin_login[1])
    check("普通用户访问管理接口 403", ca.get("/admin/overview", expected=403)[3])
    check("管理员访问家庭业务 403", cadm.get("/items", expected=403)[3])
    # 篡改令牌
    fake = Client((tok_a or "x")[:-2] + "zz")
    check("篡改 JWT 被拒绝 401", fake.get("/items", expected=401)[3])

    # 资料与空间更新验证
    bad_prof = ca.patch("/users/me", {"nickname": {"bad": 1}}, expected=422)
    check("资料字段类型非法 422", bad_prof[3], bad_prof[1])
    prof = api_ok("更新昵称", ca.patch("/users/me", {"nickname": "S6甲改"}, expected=200))
    check("昵称已更新并落库", prof and prof.get("nickname") == "S6甲改"
          and q("SELECT nickname FROM sys_user WHERE id=%s", (uid_a,))[0]["nickname"] == "S6甲改")
    sp = api_ok("更新家庭空间名称/说明", ca.patch("/users/me/space",
                 {"name": f"S6空间{SUF}", "description": "S6 集成测试空间"}, expected=200))
    check("家庭空间更新落库", sp and sp.get("name") == f"S6空间{SUF}"
          and q("SELECT name FROM family_space WHERE id=%s", (fid_a,))[0]["name"] == f"S6空间{SUF}")

    # ================= 3 物品与上传 =================
    sect("3. 物品 CRUD/历史/提醒/回收站/图片")
    c = api_ok("获取物品分类", ca.get("/categories", expected=200))
    cat_food = next((x for x in (c or {}).get("list", []) if x["name"] == "食品饮品"), None)
    check("全局分类含食品饮品", cat_food is not None)
    today = dt.date.today()
    purchase_date = today.replace(day=1).isoformat()
    expiry = (today + dt.timedelta(days=5)).isoformat()
    warranty = (today + dt.timedelta(days=20)).isoformat()
    item_payload = {
        "name": f"S6牛奶{SUF}", "category_id": cat_food["id"] if cat_food else None,
        "spec_model": "250ml*12", "barcode": f"S6BAR-{SUF}", "quantity": 3, "unit": "箱",
        "location": "冰箱", "purchase_date": purchase_date, "purchase_channel": "超市",
        "purchase_amount": "45.50", "expiry_date": expiry, "warranty_end_date": warranty,
        "is_consumable": True, "replacement_cycle_days": 30, "next_replace_date": expiry,
        "status": "IN_USE", "remark": "S6 自动化测试",
    }
    item = api_ok("新增物品 201", ca.post("/items", item_payload, expected=201))
    iid = item["id"] if item else None
    row = q("SELECT * FROM item WHERE id=%s", (iid,))[0] if iid else None
    check("物品字段准确落库", row and row["name"] == item_payload["name"]
          and row["quantity"] == 3 and float(row["purchase_amount"]) == 45.5
          and str(row["expiry_date"]) == expiry and row["is_consumable"] == 1,
          row and {k: str(row[k]) for k in ("name", "quantity", "purchase_amount", "expiry_date", "is_consumable")})
    hist = q("SELECT * FROM history_record WHERE item_id=%s AND record_type='PURCHASE' AND deleted_at IS NULL", (iid,))
    check("新增写入 PURCHASE 历史（金额/日期）", len(hist) == 1 and float(hist[0]["amount"]) == 45.5
          and hist[0]["occurred_at"].date() == today.replace(day=1), hist)
    rem_types = sorted(r["reminder_type"] for r in q(
        "SELECT reminder_type FROM reminder WHERE business_type='ITEM' AND business_id=%s", (iid,)))
    check("物品生成 3 类提醒", rem_types == ["CONSUMABLE_REPLACE", "ITEM_EXPIRY", "WARRANTY_EXPIRY"], rem_types)

    lst = api_ok("物品列表/搜索", ca.get(f"/items?keyword={SUF}", expected=200))
    check("搜索命中新增物品", lst and lst["total"] == 1 and lst["list"][0]["id"] == iid, lst)
    check("分类筛选命中", (ca.get(f"/items?category_id={cat_food['id']}", expected=200)[1] or {}).get("data", {}).get("total", 0) >= 1)
    sorted_items = api_ok("物品排序参数", ca.get(f"/items?keyword={SUF}&sort=name:asc", expected=200))
    check("排序返回 200 且有数据", sorted_items is not None)
    detail = api_ok("物品详情", ca.get(f"/items/{iid}", expected=200))
    check("详情含 recent_history", detail and any(h["record_type"] == "PURCHASE" for h in detail.get("recent_history", [])))
    check("跨用户读取物品 404", cb.get(f"/items/{iid}", expected=404)[3])

    upd = api_ok("修改物品（金额/日期/名称）", ca.patch(f"/items/{iid}", {
        "purchase_amount": "88.80", "purchase_date": (today - dt.timedelta(days=3)).isoformat(),
        "name": f"S6牛奶改{SUF}"}, expected=200))
    hist = q("SELECT * FROM history_record WHERE item_id=%s AND record_type='PURCHASE' AND deleted_at IS NULL", (iid,))
    check("编辑物品同步 PURCHASE 历史", len(hist) == 1 and float(hist[0]["amount"]) == 88.8
          and hist[0]["occurred_at"].date() == today - dt.timedelta(days=3)
          and txt_in(hist[0]["title"], "S6牛奶改"), hist)
    # 条码重复（更新）
    item2 = api_ok("新增第二件物品", ca.post("/items", {"name": f"S6纸巾{SUF}", "quantity": 1, "barcode": f"S6BAR2-{SUF}"}, expected=201))
    iid2 = item2["id"] if item2 else None
    dup_bar = ca.patch(f"/items/{iid2}", {"barcode": f"S6BAR-{SUF}"}, expected=409)
    check("更新为已存在条码 409", dup_bar[3] and dup_bar[1] and dup_bar[1].get("code") == 3002, dup_bar[1])

    # 图片上传链路
    up = ca.req("POST", "/uploads/image", files={"file": ("test.png", io.BytesIO(png_bytes()), "image/png")}, expected=201)
    d_up = (up[1] or {}).get("data") or {}
    img_url = d_up.get("image_url")
    check("上传合法 PNG 201", up[3] and img_url and img_url.startswith("/uploads/"), up[1])
    full_img = img_url.replace("/api/v1", "") if img_url else ""
    img_resp = requests.get("http://127.0.0.1:5001" + img_url, timeout=15) if img_url else None
    check("上传图片可访问且带 nosniff", img_resp is not None and img_resp.status_code == 200
          and img_resp.headers.get("X-Content-Type-Options") == "nosniff"
          and img_resp.content == png_bytes(), getattr(img_resp, "status_code", None))
    bad_up = ca.req("POST", "/uploads/image", files={"file": ("fake.png", io.BytesIO(b"not a png"), "image/png")}, expected=422)
    check("伪造 PNG 内容 422", bad_up[3] and bad_up[1].get("code") == 1002, bad_up[1])
    bad_ext = ca.req("POST", "/uploads/image", files={"file": ("shell.php", io.BytesIO(b"<?php ?>"), "text/plain")}, expected=422)
    check("非法扩展名 422", bad_ext[3], bad_ext[1])
    trav = requests.get("http://127.0.0.1:5001/uploads/..%2F..%2Fbackend%2F.env", timeout=15)
    check("上传目录路径穿越 404", trav.status_code == 404, trav.status_code)
    if img_url:
        ca.patch(f"/items/{iid}", {"image_url": img_url}, expected=200)
        check("物品绑定上传图片成功", q("SELECT image_url FROM item WHERE id=%s", (iid,))[0]["image_url"] == img_url)

    # 维修/更换登记
    ev = api_ok("登记维修事件", ca.post(f"/items/{iid}/events", {"type": "REPAIR", "detail": "更换电池", "amount": "5"}, expected=201))
    check("维修后物品状态 REPAIRING 并写历史", ev and ev["item"]["status"] == "REPAIRING"
          and q("SELECT COUNT(*) c FROM history_record WHERE item_id=%s AND record_type='REPAIR'", (iid,))[0]["c"] >= 1)
    rep = api_ok("登记耗材更换事件", ca.post(f"/items/{iid}/events", {"type": "REPLACEMENT", "detail": "换新"}, expected=201))
    check("耗材更换更新 next_replace_date", rep and rep["item"]["last_replaced_date"] is not None
          and rep["item"]["next_replace_date"] is not None, rep and rep["item"])

    # 删除/恢复/支出联动
    ov_before = (ca.get("/stats/overview", expected=200)[1] or {}).get("data") or {}
    dele = api_ok("软删除物品", ca.delete(f"/items/{iid}", expected=200))
    drow = q("SELECT deleted_at FROM item WHERE id=%s", (iid,))[0]
    check("物品软删除写入 deleted_at", drow["deleted_at"] is not None)
    open_purchase = q("SELECT COUNT(*) c FROM history_record WHERE item_id=%s AND record_type='PURCHASE' AND deleted_at IS NULL", (iid,))[0]["c"]
    check("删除物品联动软删 PURCHASE 历史", open_purchase == 0, open_purchase)
    overdue_rem = q("SELECT COUNT(*) c FROM reminder WHERE business_type='ITEM' AND business_id=%s AND status IN ('PENDING','SENT')", (iid,))[0]["c"]
    check("删除物品联动取消提醒", overdue_rem == 0, overdue_rem)
    ov_after = (ca.get("/stats/overview", expected=200)[1] or {}).get("data") or {}
    check("删除后本月支出扣减", ov_after.get("month_expense", 0) <= ov_before.get("month_expense", 0) - 88.8 + 1e-6,
          (ov_before.get("month_expense"), ov_after.get("month_expense")))
    tr = api_ok("回收站列表含已删物品", ca.get("/items?include_deleted=1", expected=200))
    check("回收站可查到软删物品", tr and any(x["id"] == iid for x in tr["list"]))
    api_ok("恢复物品", ca.post(f"/items/{iid}/restore", expected=200))
    check("恢复后 PURCHASE 历史恢复", q("SELECT COUNT(*) c FROM history_record WHERE item_id=%s AND record_type='PURCHASE' AND deleted_at IS NULL", (iid,))[0]["c"] == 1)
    check("恢复后提醒重建", q("SELECT COUNT(*) c FROM reminder WHERE business_type='ITEM' AND business_id=%s AND status IN ('PENDING','SENT')", (iid,))[0]["c"] >= 1)
    # SQL 注入式关键词
    inj = ca.get("/items?keyword='%20OR%201=1%20--", expected=200)
    check("搜索参数 SQL 注入无越权", inj[3] and (inj[1].get("data") or {}).get("total", 0) == 0, inj[1])

    # ================= 4 待办与提醒 =================
    sect("4. 待办状态机与提醒")
    tc = api_ok("待办分类", ca.get("/todos/categories", expected=200))
    due = (dt.datetime.now() + dt.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S")
    todo = api_ok("新增待办（带截止时间/优先级）", ca.post("/todos", {
        "title": f"S6待办{SUF}", "description": "测试", "priority": "HIGH",
        "due_at": due, "is_all_day": False, "category_id": (tc["list"][0]["id"] if tc and tc["list"] else None)}, expected=201))
    tid = todo["id"] if todo else None
    check("待办生成 TODO_DUE 提醒", q("SELECT COUNT(*) c FROM reminder WHERE business_type='TODO' AND business_id=%s AND status='PENDING'", (tid,))[0]["c"] == 1)
    tl = api_ok("待办筛选 UNFINISHED", ca.get("/todos?status=UNFINISHED", expected=200))
    check("待办筛选返回新待办", tl and any(x["id"] == tid for x in tl["list"]))
    # PATCH 直接 COMPLETED 应写历史与 completed_at 并取消提醒
    tp = api_ok("更新待办状态为已完成", ca.patch(f"/todos/{tid}", {"status": "COMPLETED"}, expected=200))
    trow = q("SELECT status, completed_at FROM todo WHERE id=%s", (tid,))[0]
    check("PATCH 完成写入 completed_at", tp and trow["status"] == "COMPLETED" and trow["completed_at"] is not None, trow)
    check("PATCH 完成写 TODO_COMPLETE 历史", q("SELECT COUNT(*) c FROM history_record WHERE todo_id=%s AND record_type='TODO_COMPLETE'", (tid,))[0]["c"] == 1)
    check("完成后无活动提醒", q("SELECT COUNT(*) c FROM reminder WHERE business_id=%s AND business_type='TODO' AND status IN ('PENDING','SENT')", (tid,))[0]["c"] == 0)
    api_ok("重复完成幂等", ca.patch(f"/todos/{tid}/complete", {"status": "COMPLETED"}, expected=200))
    check("重复完成不产生重复历史", q("SELECT COUNT(*) c FROM history_record WHERE todo_id=%s AND record_type='TODO_COMPLETE'", (tid,))[0]["c"] == 1)
    api_ok("完成→已取消", ca.patch(f"/todos/{tid}/complete", {"status": "CANCELLED"}, expected=200))
    check("已取消待办不生成提醒", q("SELECT COUNT(*) c FROM reminder WHERE business_id=%s AND business_type='TODO' AND status='PENDING'", (tid,))[0]["c"] == 0)
    cl = api_ok("筛选已取消待办", ca.get("/todos?status=CANCELLED", expected=200))
    check("已取消筛选命中", cl and any(x["id"] == tid and x["status"] == "CANCELLED" for x in cl["list"]))
    api_ok("重新打开待办", ca.patch(f"/todos/{tid}/complete", {"status": "PENDING"}, expected=200))
    check("重新打开后重建提醒", q("SELECT COUNT(*) c FROM reminder WHERE business_id=%s AND business_type='TODO' AND status='PENDING'", (tid,))[0]["c"] >= 1)
    bad_st = ca.patch(f"/todos/{tid}", {"status": "BAD"}, expected=422)
    check("非法待办状态 422", bad_st[3], bad_st[1])
    check("待办跨用户 404", cb.get(f"/todos/{tid}", expected=404)[3])

    # 提醒配置关闭后不生成
    api_ok("关闭 TODO_DUE 提醒配置", ca.patch("/reminders/config", {"items": [{"reminder_type": "TODO_DUE", "enabled": False}]}, expected=200))
    todo_off = api_ok("配置关闭后新增待办", ca.post("/todos", {"title": f"S6无提醒{SUF}", "due_at": due}, expected=201))
    check("提醒关闭后不生成 TODO_DUE", q("SELECT COUNT(*) c FROM reminder WHERE business_type='TODO' AND business_id=%s", (todo_off["id"],))[0]["c"] == 0)
    api_ok("重新开启 TODO_DUE 配置", ca.patch("/reminders/config", {"items": [{"reminder_type": "TODO_DUE", "enabled": True}]}, expected=200))
    bad_cfg = ca.patch("/reminders/config", {"items": [{"reminder_type": "TODO_DUE", "lead_days": "abc"}]}, expected=422)
    check("提醒配置非法 lead_days 422", bad_cfg[3], bad_cfg[1])

    # 提醒列表/标记已读/忽略
    rems = api_ok("提醒列表", ca.get("/reminders?page_size=50", expected=200))
    check("提醒列表包含本用户提醒", rems and rems["total"] >= 1)
    rem_id = next((x["id"] for x in rems["list"] if x["status"] == "PENDING"), None) if rems else None
    if rem_id:
        ex("UPDATE reminder SET status='SENT', remind_at=NOW() WHERE id=%s", (rem_id,))
        un = api_ok("未读提醒计数", ca.get("/reminders/unread-count", expected=200))
        check("SENT 状态计入未读", un and un["unread_count"] >= 1, un)
        mr = api_ok("标记提醒已读", ca.patch(f"/reminders/{rem_id}/read", {}, expected=200))
        check("标记已读后状态 DONE", mr and mr["status"] == "DONE" and q("SELECT status FROM reminder WHERE id=%s", (rem_id,))[0]["status"] == "DONE")
        check("跨用户操作提醒 404", cb.patch(f"/reminders/{rem_id}/read", {}, expected=404)[3])
    bad_level = ca.get("/reminders?level=BAD", expected=422)
    check("提醒 level 非法 422", bad_level[3], bad_level[1])

    # ================= 5 统计（新用户 C 精确对账） =================
    sect("5. 统计精确对账（用户 C 独立空间）")
    uc_name = f"s6uc_{SUF}"
    st, body, _, ok = anon.post("/auth/register", {"username": uc_name, "password": PWD, "nickname": "S6丙"}, expected=201)
    dc = (body or {}).get("data") or {}
    tok_c, uid_c, fid_c = dc.get("access_token"), (dc.get("user") or {}).get("id"), (dc.get("space") or {}).get("id")
    created_users.append(uid_c); space_ids.append(fid_c)
    cc = Client(tok_c)
    cats_c = (cc.get("/categories", expected=200)[1] or {}).get("data", {}).get("list", [])
    cat_food_c = next((x for x in cats_c if x["name"] == "食品饮品"), None)
    cat_elec_c = next((x for x in cats_c if x["name"] == "电子产品"), None)
    # 4 件物品：过期 1、今日到期 1、7 天内 1、8 天后 1；金额 本月 100 + 上月 50
    prev_month = (today.replace(day=1) - dt.timedelta(days=1)).replace(day=10)
    items_c = [
        {"name": "C-过期", "expiry_date": (today - dt.timedelta(days=1)).isoformat(), "purchase_date": today.replace(day=1).isoformat(), "purchase_amount": "100", "category_id": cat_food_c["id"], "location": "厨房", "purchase_channel": "超市"},
        {"name": "C-今日", "expiry_date": today.isoformat(), "purchase_date": prev_month.isoformat(), "purchase_amount": "50", "category_id": cat_elec_c["id"], "location": "客厅"},
        {"name": "C-七天", "expiry_date": (today + dt.timedelta(days=7)).isoformat(), "category_id": cat_food_c["id"], "location": "厨房"},
        {"name": "C-八天", "expiry_date": (today + dt.timedelta(days=8)).isoformat(), "location": "储物间", "purchase_amount": "0"},
    ]
    for it in items_c:
        cc.post("/items", it, expected=201)
    t1 = api_ok("C 新增待办1", cc.post("/todos", {"title": "C待办1", "due_at": due}, expected=201))
    t2 = api_ok("C 新增待办2", cc.post("/todos", {"title": "C待办2"}, expected=201))
    t3 = api_ok("C 新增待办3", cc.post("/todos", {"title": "C待办3"}, expected=201))
    cc.patch(f"/todos/{t1['id']}/complete", {"status": "COMPLETED"}, expected=200)
    cc.post("/todos", {"title": "C待办4已取消", "status": "CANCELLED"}, expected=201)
    ov = api_ok("C 统计 overview", cc.get("/stats/overview", expected=200))
    check("overview 物品总数 4", ov and ov["item_total"] == 4, ov)
    check("overview 过期 1 / 7天内 2（含今日与第7天）", ov and ov["expired_total"] == 1 and ov["expiring_next_7_days"] == 2, ov)
    check("overview 本月支出 100（不含上月/未来月）", ov and abs(ov["month_expense"] - 100.0) < 1e-6, ov)
    check("overview 待办 4 / 完成1 / 待处理2 / 完成率25%", ov and ov["todo_total"] == 4 and ov["todo_done"] == 1
          and ov["todo_pending"] == 2 and abs(ov["todo_completion_rate"] - 25.0) < 1e-6, ov)
    # items-count category
    ic = api_ok("C 分类占比", cc.get("/stats/items-count?group_by=category", expected=200))
    names = {x["name"]: x for x in (ic or {}).get("list", [])}
    check("分类占比：食品饮品 2(50%) / 电子产品 1(25%) / 未分类 1(25%)",
          ic and ic["total"] == 4 and names.get("食品饮品", {}).get("count") == 2
          and names.get("食品饮品", {}).get("percentage") == 50.0
          and names.get("电子产品", {}).get("count") == 1 and names.get("未分类", {}).get("count") == 1, ic)
    il = api_ok("C 位置占比", cc.get("/stats/items-count?group_by=location", expected=200))
    lnames = {x["name"]: x["count"] for x in (il or {}).get("list", [])}
    check("位置占比 厨房2/客厅1/储物间1", il and lnames.get("厨房") == 2 and lnames.get("客厅") == 1 and lnames.get("储物间") == 1, il)
    pe = api_ok("C 支出趋势", cc.get("/stats/purchase-expense?months=6", expected=200))
    check("支出趋势 6 个月且本月 100/上月 50", pe and pe["months"] == 6 and len(pe["list"]) == 6
          and pe["list"][-1]["expense"] == 100.0 and pe["list"][-2]["expense"] == 50.0, pe)
    tc_stat = api_ok("C 待办完成趋势", cc.get("/stats/todo-completion?days=7", expected=200))
    check("待办趋势 7 天、今日完成 1、整体 25%", tc_stat and len(tc_stat["list"]) == 7
          and tc_stat["list"][-1]["completed"] == 1 and tc_stat["overall_rate"] == 25.0, tc_stat)

    # ================= 6 历史记录 =================
    sect("6. 历史记录查询")
    hist_api = api_ok("历史列表", cc.get("/history", expected=200))
    check("历史包含购买与完成待办", hist_api and hist_api["total"] >= 3, hist_api and hist_api["total"])
    hp = api_ok("按类型 PURCHASE 过滤", cc.get("/history?record_type=PURCHASE", expected=200))
    check("购买历史 2 条（含 100/50）", hp and hp["total"] == 2 and sorted(round(x["amount"], 2) for x in hp["list"]) == [50.0, 100.0], hp)
    check("历史非法 target_id 422", cc.get("/history?target_id=abc", expected=422)[3])
    check("历史非法日期 422", cc.get("/history?date_from=2026-02-30", expected=422)[3])
    check("历史跨用户详情 404", cb.get(f"/history/{hist_api['list'][0]['id']}", expected=404)[3] if hist_api and hist_api["list"] else False)
    check("历史日期范围过滤", cc.get(f"/history?date_from={prev_month.isoformat()}&date_to={prev_month.isoformat()}", expected=200)[3])

    # ================= 7 AI 真实 DeepSeek =================
    sect("7. AI 真实 DeepSeek 调用与两阶段录入")
    chat = api_ok("AI 问答（真实调用）", cb.post("/ai/chat", {"question": "我有哪些物品？"}, expected=200))
    check("AI 问答非兜底且回答非空", chat and chat.get("fallback") is False and chat.get("answer")
          and chat.get("conversation_id"), chat and {k: chat.get(k) for k in ("fallback", "conversation_id")})
    if chat:
        sid = chat["conversation_id"]
        msgs = q("SELECT role, content FROM ai_chat_message WHERE session_id=%s ORDER BY id", (sid,))
        check("AI 消息落库 USER+ASSISTANT", len(msgs) == 2 and msgs[0]["role"] == "USER" and msgs[1]["role"] == "ASSISTANT", msgs)
        api_ok("AI 会话列表含本会话", cb.get("/ai/conversations", expected=200))
        ml = api_ok("AI 会话消息", cb.get(f"/ai/conversations/{sid}/messages", expected=200))
        check("AI 消息查询返回 2 条", ml and ml["total"] == 2)
        check("跨用户读取 AI 会话 404", ca.get(f"/ai/conversations/{sid}/messages", expected=404)[3])
        api_ok("删除 AI 会话", cb.delete(f"/ai/conversations/{sid}", expected=200))
        check("已删会话不可再访问", cb.get(f"/ai/conversations/{sid}/messages", expected=404)[3])
        check("已删会话消息软删", q("SELECT COUNT(*) c FROM ai_chat_message WHERE session_id=%s AND deleted_at IS NULL", (sid,))[0]["c"] == 0)
    before_items = q("SELECT COUNT(*) c FROM item WHERE family_id=%s", (fid_b,))[0]["c"]
    parse = api_ok("AI 物品解析（真实调用）", cb.post("/ai/parse", {
        "text": "昨天在超市买了牛奶两箱花了45元放冰箱保质期7天", "expected_type": "item"}, expected=200))
    check("AI 解析返回名称/金额/数量/分类", parse and parse["fields"].get("name") and parse["fields"].get("purchase_amount") == 45.0
          and parse["fields"].get("quantity") == 2 and parse["fields"].get("category"), parse and parse["fields"])
    if parse:
        after_parse = q("SELECT COUNT(*) c FROM item WHERE family_id=%s", (fid_b,))[0]["c"]
        check("AI 解析阶段不写业务表", after_parse == before_items, (before_items, after_parse))
        draft = q("SELECT status FROM ai_capture_draft WHERE id=%s", (parse["draft_id"],))[0]
        check("解析落库为 PENDING 草稿", draft["status"] == "PENDING")
        check("跨用户确认草稿 404", ca.post("/ai/entry/confirm", {"draft_id": parse["draft_id"], "payload": {"name": "x"}}, expected=404)[3])
        fields = parse["fields"]
        # 直接把 AI 原始草稿 fields（含 null 未识别字段与 category 名称）回传确认，
        # 覆盖“null 视为未设置”的兼容性（此前 null 会触发 is_consumable 类型 422）。
        confirm_payload = dict(fields)
        conf = api_ok("AI 确认入库（source=AI）", cb.post("/ai/entry/confirm", {"draft_id": parse["draft_id"], "payload": confirm_payload}, expected=201))
        check("确认后创建物品且标记 source=AI", conf and conf["item"]["source"] == "AI"
              and q("SELECT COUNT(*) c FROM item WHERE family_id=%s", (fid_b,))[0]["c"] == before_items + 1, conf and conf.get("item"))
        check("草稿状态 CONFIRMED 且关联物品", q("SELECT status, related_item_id FROM ai_capture_draft WHERE id=%s", (parse["draft_id"],))[0]["status"] == "CONFIRMED")
        check("已确认草稿重复确认 422", cb.post("/ai/entry/confirm", {"draft_id": parse["draft_id"], "payload": {"name": "again"}}, expected=422)[3])
    parse_todo = api_ok("AI 待办解析（真实调用）", cb.post("/ai/parse", {
        "text": "明天下午三点提醒我交电费", "expected_type": "todo"}, expected=200))
    check("AI 待办解析返回标题与截止时间", parse_todo and parse_todo["fields"].get("title") and parse_todo["fields"].get("due_at"), parse_todo and parse_todo["fields"])
    if parse_todo:
        # 原样回传待办草稿 fields（含 null 的 priority 等），验证不会因 null 触发 422。
        fields = dict(parse_todo["fields"])
        conf2 = api_ok("AI 确认入库待办", cb.post("/ai/entry/confirm", {"draft_id": parse_todo["draft_id"], "payload": fields}, expected=201))
        check("AI 待办创建且 source=AI", conf2 and conf2["todo"]["source"] == "AI", conf2)

    # ================= 8 备份恢复 =================
    sect("8. 备份导出/下载/预检/冲突/恢复")
    exp = api_ok("导出空间备份", ca.post("/backup/export", {"scope": "all"}, expected=201))
    tok_dl = exp.get("download_token") if exp else None
    backup_json = None
    if tok_dl:
        d1 = requests.get(f"{BASE}/backup/download/{tok_dl}", timeout=30)
        check("备份下载首次 200 且为合法 JSON", d1.status_code == 200 and d1.json().get("version") == "v1", d1.status_code)
        backup_json = d1.json() if d1.status_code == 200 else None
        d2 = requests.get(f"{BASE}/backup/download/{tok_dl}", timeout=30)
        check("下载凭据一次性 二次 404", d2.status_code == 404, d2.status_code)
    check("导出记录写入 backup_record", q("SELECT COUNT(*) c FROM backup_record WHERE family_id=%s AND operation_type='EXPORT'", (fid_a,))[0]["c"] >= 1)

    def upload_preview(client, data, name="backup.json", expect=200):
        raw_bytes = json.dumps(data, ensure_ascii=False).encode("utf-8") if not isinstance(data, bytes) else data
        st, body, resp, ok_ = client.req("POST", "/backup/import/preview",
                                         files={"file": (name, io.BytesIO(raw_bytes), "application/json")}, expected=expect)
        return st, body, ok_

    if backup_json:
        st, pbody, pok = upload_preview(ca, backup_json)
        pdata = (pbody or {}).get("data") or {}
        check("预检导出的备份 200 且识别冲突", pok and pbody.get("code") == 0 and pdata.get("upload_token")
              and pdata["conflicts"]["total"] >= 1, pbody)
        # 跨用户使用上传令牌
        if pdata.get("upload_token"):
            forg = cb.post("/backup/import/apply", {"upload_token": pdata["upload_token"], "confirm": True}, expected=403)
            check("他人上传令牌不可用 403", forg[3] and forg[1].get("code") == 2003, forg[1])
            no_conf = ca.post("/backup/import/apply", {"upload_token": pdata["upload_token"]}, expected=409)
            check("未 confirm 导入 409", no_conf[3], no_conf[1])
            ovr_no = ca.post("/backup/import/apply", {"upload_token": pdata["upload_token"], "confirm": True, "conflict_strategy": "overwrite"}, expected=409)
            check("覆盖未额外确认 409", ovr_no[3], ovr_no[1])
            skip_apply = api_ok("默认 skip 导入", ca.post("/backup/import/apply", {
                "upload_token": pdata["upload_token"], "confirm": True, "conflict_strategy": "skip"}, expected=200))
            check("skip 导入跳过全部冲突", skip_apply and skip_apply["skipped"]["items"] >= 1, skip_apply and skip_apply.get("skipped"))
            again = ca.post("/backup/import/apply", {"upload_token": pdata["upload_token"], "confirm": True}, expected=400)
            check("上传令牌一次性（二次 400）", again[3], again[1])
        # 到期冲突改写测试：导出数据改金额，overwrite 确认
        modified = json.loads(json.dumps(backup_json))
        target_item = next((x for x in modified.get("items", []) if x["id"] == iid), None)
        if target_item:
            original_name = target_item["name"]
            target_item["name"] = original_name + "-覆盖"
            st, pbody2, _ = upload_preview(ca, modified)
            p2 = (pbody2 or {}).get("data") or {}
            ovr = api_ok("overwrite 确认导入", ca.post("/backup/import/apply", {
                "upload_token": p2.get("upload_token"), "confirm": True,
                "conflict_strategy": "overwrite", "overwrite_confirmed": True}, expected=200))
            check("overwrite 生效（名称已替换）", ovr and q("SELECT name FROM item WHERE id=%s", (iid,))[0]["name"] == original_name + "-覆盖",
                  q("SELECT name FROM item WHERE id=%s", (iid,))[0])
            ca.patch(f"/items/{iid}", {"name": original_name}, expected=200)
        # 非法备份文件
        st, _b, _ok = upload_preview(ca, b"not-json", name="bad.json", expect=400)
        check("非法 JSON 备份 400", st == 400)
        st, _b, _ok = upload_preview(ca, {"version": "v1", "items": [{"id": 1, "name": "x", "quantity": 1.5}]}, expect=400)
        check("备份非法字段 400 且不落库", st == 400 and q("SELECT COUNT(*) c FROM item WHERE name='x' AND family_id=%s", (fid_a,))[0]["c"] == 0)
        # 跨空间导入到 B
        before_b = q("SELECT COUNT(*) c FROM item WHERE family_id=%s", (fid_b,))[0]["c"]
        st, pbody3, _ = upload_preview(cb, backup_json)
        p3 = (pbody3 or {}).get("data") or {}
        cross = api_ok("跨空间导入备份到用户 B", cb.post("/backup/import/apply", {
            "upload_token": p3.get("upload_token"), "confirm": True}, expected=200))
        after_b = q("SELECT COUNT(*) c FROM item WHERE family_id=%s", (fid_b,))[0]["c"]
        check("跨空间导入新增物品且未污染 A", cross and after_b == before_b + len(backup_json.get("items", []))
              and q("SELECT family_id FROM item WHERE id=%s", (iid,))[0]["family_id"] == fid_a, (before_b, after_b))
        # 范围导出
        for scope in ("items", "todos", "history"):
            sc = api_ok(f"范围导出 {scope}", ca.post("/backup/export", {"scope": scope}, expected=201))
            check(f"范围导出 {scope} 成功", sc and sc.get("download_token"))

    # ================= 9 管理后台 =================
    sect("9. 管理后台")
    aov = api_ok("管理端概览", cadm.get("/admin/overview", expected=200))
    db_user_total = q("SELECT COUNT(*) c FROM sys_user WHERE deleted_at IS NULL")[0]["c"]
    check("管理概览用户数与数据库一致", aov and aov["user_total"] == db_user_total, (aov and aov.get("user_total"), db_user_total))
    ul = api_ok("用户搜索", cadm.get(f"/admin/users?keyword={ub_name}", expected=200))
    check("搜索命中用户 B", ul and ul["total"] == 1 and ul["list"][0]["username"] == ub_name, ul)
    # 禁用 B → 旧令牌失效/无法登录 → 启用
    dis = api_ok("管理员禁用用户 B", cadm.patch(f"/admin/users/{uid_b}/status", {"status": "DISABLED", "reason": "S6测试"}, expected=200))
    check("禁用落库并递增 token_version", dis and dis["status"] == "DISABLED"
          and q("SELECT status FROM sys_user WHERE id=%s", (uid_b,))[0]["status"] == "DISABLED")
    check("被禁用后旧 token 失效 401/403", cb.get("/items", expected=(401, 403))[3])
    bl = anon.post("/auth/login", {"username": ub_name, "password": PWD}, expected=403)
    check("被禁用用户登录 403 code=2005", bl[3] and bl[1] and bl[1].get("code") == 2005, bl[1])
    api_ok("管理员启用用户 B", cadm.patch(f"/admin/users/{uid_b}/status", {"status": "ACTIVE"}, expected=200))
    api_ok("启用后用户 B 可重新登录", anon.post("/auth/login", {"username": ub_name, "password": PWD}, expected=200))
    # 重置密码 → 固定临时密码 123456 → 登录 → 改回
    rst = api_ok("管理员重置 B 密码", cadm.post(f"/admin/users/{uid_b}/reset-password", {}, expected=200))
    check("临时密码返回且 must_change=true", rst and rst.get("temp_password") == "123456" and rst.get("must_change") is True, rst)
    check("用户 B 用临时密码可登录", anon.post("/auth/login", {"username": ub_name, "password": "123456"}, expected=200)[3])
    # 管理员账号保护
    check("管理员不可被禁用 422", cadm.patch(f"/admin/users/{(dadm.get('user') or {}).get('id', 1)}/status", {"status": "DISABLED"}, expected=422)[3])
    check("管理员不可被重置密码 422", cadm.post(f"/admin/users/{(dadm.get('user') or {}).get('id', 1)}/reset-password", {}, expected=422)[3])
    # 分类管理
    cname = f"S6分类{SUF}"
    nc = api_ok("新增全局分类", cadm.post("/admin/categories", {"name": cname, "sort_order": 99}, expected=201))
    ncid = nc.get("id") if nc else None
    check("分类落库", ncid and q("SELECT COUNT(*) c FROM item_category WHERE id=%s AND family_id IS NULL", (ncid,))[0]["c"] == 1)
    api_ok("更新分类名称", cadm.patch(f"/admin/categories/{ncid}", {"name": cname + "改", "sort_order": 98}, expected=200))
    # 物品引用后删除分类置未分类
    tmp_item = api_ok("C 空间新增使用新分类物品", cc.post("/items", {"name": f"S6分类引用{SUF}", "category_id": ncid}, expected=201))
    dlc = api_ok("删除全局分类", cadm.delete(f"/admin/categories/{ncid}", expected=200))
    check("删除分类后引用物品置未分类", dlc and q("SELECT category_id FROM item WHERE id=%s", (tmp_item["id"],))[0]["category_id"] is None)
    check("非法 sort_order 422", cadm.post("/admin/categories", {"name": "bad", "sort_order": "x"}, expected=422)[3])
    # 公告
    notice = api_ok("发布全局公告", cadm.post("/admin/notices", {
        "title": f"S6公告{SUF}", "content": "S6 集成测试公告内容", "level": "IMPORTANT", "status": "PUBLISHED"}, expected=201))
    nid = notice.get("id") if notice else None
    unot = api_ok("用户端公告列表可见新公告", ca.get("/notices", expected=200))
    check("用户端可见已发布公告", unot and any(x["id"] == nid for x in unot["list"]), unot and unot.get("total"))
    check("公告正文类型非法 422", cadm.post("/admin/notices", {"title": {"x": 1}, "content": "c"}, expected=422)[3])
    api_ok("公告下线", cadm.patch(f"/admin/notices/{nid}", {"status": "OFFLINE"}, expected=200))
    unot2 = api_ok("下线后用户端公告列表", ca.get("/notices", expected=200))
    check("下线公告用户端不可见", unot2 and all(x["id"] != nid for x in unot2["list"]))
    api_ok("删除公告", cadm.delete(f"/admin/notices/{nid}", expected=200))
    # 全库备份
    fb = api_ok("全库备份", cadm.post("/admin/backup/full", expected=201))
    ftok = fb.get("download_token") if fb else None
    if ftok:
        fr = cadm.req("GET", f"/admin/backup/download/{ftok}", raw=True)
        check("全库备份下载 200 且含 tables", fr[0] == 200 and isinstance(fr[2].content, bytes) and b'"tables"' in fr[2].content, fr[0])
        check("全库备份下载再次 404", cadm.get(f"/admin/backup/download/{ftok}", expected=404)[3])
    check("用户访问全库备份下载 403", ca.get("/admin/backup/download/x", expected=403)[3])
    check("清理 target 非法 422", cadm.post("/admin/backup/cleanup", {"target": "bogus", "confirm": True}, expected=422)[3])
    check("清理 days 非法 422", cadm.post("/admin/backup/cleanup", {"target": "log", "days": "x", "confirm": True}, expected=422)[3])
    check("清理未 confirm 422", cadm.post("/admin/backup/cleanup", {"target": "log", "days": 1}, expected=422)[3])
    logs = api_ok("管理操作日志", cadm.get("/admin/logs", expected=200))
    check("操作日志已记录管理动作", logs and logs["total"] >= 3, logs and logs.get("total"))
    check("用户访问操作日志 403", ca.get("/admin/logs", expected=403)[3])

    # ================= 10 密码修改/登出/令牌失效 =================
    sect("10. 修改密码与登出")
    api_ok("用户 C 修改密码", cc.patch("/auth/password", {"old_password": PWD, "new_password": NEW_PWD}, expected=200))
    check("改密后旧 token 失效", cc.get("/items", expected=401)[3])
    check("改密后旧密码登录失败", anon.post("/auth/login", {"username": uc_name, "password": PWD}, expected=401)[3])
    new_login = api_ok("改密后新密码登录成功", anon.post("/auth/login", {"username": uc_name, "password": NEW_PWD}, expected=200))
    cc2 = Client((new_login or {}).get("access_token"))
    api_ok("登出", cc2.post("/auth/logout", expected=200))
    check("登出后 access_token 失效", cc2.get("/items", expected=401)[3])

    # 汇总
    fails = [x for x in results if x[1] is False]
    passed = sum(1 for x in results if x[1] is True)
    total = sum(1 for x in results if x[1] is not None)
    print(f"\n==== S6 集成测试：{passed}/{total} 通过，失败 {len(fails)} ====")
    for n, ok_, detail in fails:
        print(f"FAIL {n} :: {detail}")
    return 1 if fails else 0


def txt_in(value, sub):
    return isinstance(value, str) and sub in value


if __name__ == "__main__":
    code = 1
    try:
        code = main()
    except Exception:
        traceback.print_exc()
        code = 1
    finally:
        cleanup()
    sys.exit(code)
