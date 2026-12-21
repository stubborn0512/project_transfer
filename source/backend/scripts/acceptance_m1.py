# -*- coding: utf-8 -*-
"""M1 全站业务功能验收脚本（真实接口 + 真实数据库核对）。

用法（仅限隔离环境）：
    DB_NAME=family_assistant_test BASE_URL=http://127.0.0.1:5001/api/v1 \
    ADMIN_USERNAME=admin ADMIN_PASSWORD=<隔离库管理员密码> \
    python scripts/acceptance_m1.py
- 数据库连接从 backend/.env 与进程环境变量读取，脚本不保存任何口令
- 安全守卫：DB_NAME 必须包含 test，BASE_URL 不可指向 5000 端口（正式后端）
- 通过 HTTP 调用后端接口；注册独立测试账号，测试数据落在测试账号的独立家庭空间
- 结束时清理本脚本创建的全部测试数据
- 退出码：0=全部通过，1=存在失败
"""
import io
import json
import os
import sys
import time
from pathlib import Path

import pymysql
import requests

BASE = (os.environ.get("BASE_URL") or "http://127.0.0.1:5001/api/v1").rstrip("/")
_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def _load_env_file():
    data = {}
    if _ENV_FILE.exists():
        for raw in _ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            data[k.strip()] = v.strip().strip('"').strip("'")
    return data


_ENV = {**_load_env_file(), **os.environ}
DB_CONF = dict(
    host=_ENV.get("DB_HOST", "127.0.0.1"),
    port=int(_ENV.get("DB_PORT", "3306")),
    user=_ENV.get("DB_USER", "root"),
    password=_ENV.get("DB_PASSWORD", ""),
    database=_ENV.get("DB_NAME", ""),
    charset="utf8mb4",
)
ADMIN_USERNAME = _ENV.get("ADMIN_USERNAME", "")
ADMIN_PASSWORD = _ENV.get("ADMIN_PASSWORD", "")
if "test" not in DB_CONF["database"].lower():
    raise SystemExit("拒绝执行：DB_NAME 必须指向隔离测试库（名称包含 test），当前=%r" % DB_CONF["database"])
if ":5000" in BASE:
    raise SystemExit("拒绝执行：BASE_URL 不可指向正式后端 5000 端口，当前=%r" % BASE)
if not ADMIN_USERNAME or not ADMIN_PASSWORD:
    raise SystemExit("请在隔离环境通过 ADMIN_USERNAME / ADMIN_PASSWORD 提供管理员凭据（脚本不保存口令）")

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), str(detail)))


def sect(title):
    results.append((f"── {title} ──", None, ""))


class Client:
    def __init__(self, token=None):
        self.h = {"Authorization": f"Bearer {token}"} if token else {}

    def get(self, url, **kw):
        return requests.get(BASE + url, headers=self.h, timeout=60, **kw)

    def post(self, url, json=None, timeout=120, **kw):
        return requests.post(BASE + url, json=json, headers=self.h, timeout=timeout, **kw)

    def patch(self, url, json=None, **kw):
        return requests.patch(BASE + url, json=json, headers=self.h, timeout=60, **kw)

    def delete(self, url, **kw):
        return requests.delete(BASE + url, headers=self.h, timeout=60, **kw)


def dbq(sql, args=None):
    conn = pymysql.connect(**DB_CONF, autocommit=True)
    try:
        cur = conn.cursor()
        cur.execute(sql, args or ())
        return cur.fetchall()
    finally:
        conn.close()


def run():
    ts = str(int(time.time()))[-7:]
    UA, PA = f"m1user_a_{ts}", "Passw0rd6"
    UB, PB = f"m1user_b_{ts}", "Passw0rd6"
    created_users = []  # (uid, [space_ids]) for cleanup

    # ========== 注册与校验 ==========
    sect("注册/登录/身份")
    r = requests.post(f"{BASE}/auth/register", json={"username": "ab", "password": "x"}, timeout=10)
    check("注册-用户名过短 422", r.status_code == 422 and r.json()["code"] == 1002, r.json().get("message"))
    r = requests.post(f"{BASE}/auth/register", json={"username": UA + "$", "password": "Passw0rd6"}, timeout=10)
    check("注册-非法字符 422", r.status_code == 422, r.json().get("message"))
    r = requests.post(f"{BASE}/auth/register", json={"username": UA, "password": "123"}, timeout=10)
    check("注册-密码过短 422", r.status_code == 422, r.json().get("message"))
    r = requests.post(f"{BASE}/auth/register", json={"username": UA, "password": PA, "nickname": "M1甲"}, timeout=10)
    check("注册成功 201", r.status_code == 201, r.json().get("message"))
    d = r.json()["data"]
    uid_a, fid_a, tok_a = d["user"]["id"], d["space"]["id"], d["access_token"]
    created_users.append(uid_a)
    rows = dbq("SELECT id FROM family_space WHERE owner_user_id=%s", (uid_a,))
    check("注册-DB仅建1个空间", len(rows) == 1 and rows[0][0] == fid_a, rows)
    rows = dbq("SELECT COUNT(*) FROM todo_category WHERE family_id=%s", (fid_a,))
    check("注册-预置6个待办分类", rows[0][0] == 6, rows)
    r = requests.post(f"{BASE}/auth/register", json={"username": UA, "password": PA}, timeout=10)
    check("注册-重名 409", r.status_code == 409 and r.json()["code"] == 3002, r.json().get("message"))
    r = requests.post(f"{BASE}/auth/login", json={"username": UA, "password": "wrong!"}, timeout=10)
    check("登录-密码错误 401", r.status_code == 401 and r.json()["code"] == 2004)
    r = requests.post(f"{BASE}/auth/login", json={"username": UA, "password": PA}, timeout=10)
    check("登录成功", r.status_code == 200, "")
    cA = Client(r.json()["data"]["access_token"])
    r = requests.post(f"{BASE}/auth/register", json={"username": UB, "password": PB, "nickname": "M1乙"}, timeout=10)
    d = r.json()["data"]
    uid_b, tok_b = d["user"]["id"], d["access_token"]
    created_users.append(uid_b)
    cB = Client(tok_b)

    # ========== 物品模块 ==========
    sect("物品：新增/校验/详情/编辑/删除/恢复/登记")
    r = cA.post("/items", json={"name": "  "})
    check("物品-空名称 422", r.status_code == 422, r.json().get("message"))
    r = cA.post("/items", json={"name": "校验物品", "quantity": "abc"})
    check("物品-数量非法 422", r.status_code == 422, r.json().get("message"))
    r = cA.post("/items", json={"name": "校验物品", "purchase_amount": -5})
    check("物品-负金额 422", r.status_code == 422, r.json().get("message"))
    r = cA.post("/items", json={"name": "校验物品", "purchase_date": "2026/01/01"})
    check("物品-日期格式 422", r.status_code == 422, r.json().get("message"))
    r = cA.post("/items", json={"name": "校验物品", "status": "NOT_A_STATUS"})
    check("物品-非法状态 422", r.status_code == 422, r.json().get("message"))
    r = cA.post("/items", json={"name": "电动牙刷", "quantity": 2, "location": "卫生间",
                                "purchase_date": "2026-01-10", "purchase_amount": 199.5,
                                "barcode": "6900000000011"})
    check("物品-创建 201", r.status_code == 201, r.json().get("message"))
    it = r.json()["data"]
    rows = dbq("SELECT name,quantity,location,barcode,family_id FROM item WHERE id=%s", (it["id"],))
    check("物品-DB核对", rows[0] == ("电动牙刷", 2, "卫生间", "6900000000011", fid_a), rows)
    rows = dbq("SELECT record_type,amount FROM history_record WHERE family_id=%s AND item_id=%s AND record_type='PURCHASE'", (fid_a, it["id"]))
    check("物品-购买历史落库", len(rows) == 1 and float(rows[0][1]) == 199.5, rows)
    r = cA.post("/items", json={"name": "重复条码", "barcode": "6900000000011"})
    check("物品-重复条码 409", r.status_code == 409 and r.json()["code"] == 3002, r.json().get("message"))
    r = cA.get("/items?keyword=牙刷")
    check("物品-关键词检索", r.status_code == 200 and len(r.json()["data"]["list"]) == 1, r.json()["data"]["total"])
    r = cA.get("/items?keyword=不存在的关键词xyz")
    check("物品-检索空结果", r.status_code == 200 and r.json()["data"]["total"] == 0)
    r = cA.get(f"/items/{it['id']}")
    check("物品-详情含历史", r.status_code == 200 and isinstance(r.json()["data"]["recent_history"], list))
    r = cB.get(f"/items/{it['id']}")
    check("物品-跨家庭访问404", r.status_code == 404, r.json().get("code"))
    r = cA.patch(f"/items/{it['id']}", json={"quantity": 3, "status": "IDLE"})
    check("物品-编辑", r.status_code == 200 and r.json()["data"]["quantity"] == 3)
    rows = dbq("SELECT quantity,status FROM item WHERE id=%s", (it["id"],))
    check("物品-编辑DB核对", rows[0] == (3, "IDLE"), rows)
    r = cA.patch(f"/items/{it['id']}", json={"quantity": 1, "purchase_amount": "abc"})
    check("物品-编辑非法金额 422", r.status_code == 422)
    r = cA.post(f"/items/{it['id']}/events", json={"type": "NOT_A_TYPE"})
    check("物品-登记类型非法 422", r.status_code == 422)
    r = cA.post(f"/items/{it['id']}/events", json={"type": "REPAIR", "detail": "换刷头底座", "amount": 30})
    check("物品-维修登记 201", r.status_code == 201, r.json().get("message"))
    rows = dbq("SELECT status FROM item WHERE id=%s", (it["id"],))
    check("物品-维修后状态REPAIRING", rows[0][0] == "REPAIRING", rows)
    r = cA.post(f"/items/{it['id']}/events", json={"type": "REPLACEMENT", "detail": "更换滤芯", "amount": 45.8})
    check("物品-更换登记 201", r.status_code == 201)
    rows = dbq("SELECT amount FROM history_record WHERE family_id=%s AND record_type='REPLACEMENT' AND item_id=%s", (fid_a, it["id"]))
    check("物品-更换DB金额核对", len(rows) == 1 and float(rows[0][0]) == 45.8, rows)
    r = cA.delete(f"/items/{it['id']}")
    check("物品-软删除", r.status_code == 200)
    rows = dbq("SELECT deleted_at IS NOT NULL FROM item WHERE id=%s", (it["id"],))
    check("物品-DB软删标记", rows[0][0] == 1, rows)
    r = cA.get(f"/items/{it['id']}")
    check("物品-删除后详情404", r.status_code == 404)
    r = cA.get("/items?include_deleted=1")
    check("物品-回收站可见", r.status_code == 200 and r.json()["data"]["total"] == 1, r.json()["data"]["total"])
    r = cA.post(f"/items/{it['id']}/restore")
    check("物品-恢复", r.status_code == 200)
    rows = dbq("SELECT deleted_at IS NULL FROM item WHERE id=%s", (it["id"],))
    check("物品-恢复DB核对", rows[0][0] == 1, rows)
    r = cA.post(f"/items/{it['id']}/restore")
    check("物品-重复恢复 422", r.status_code == 422)

    # ========== 待办模块 ==========
    sect("待办：新增/校验/完成/筛选/删除")
    r = cA.get("/todos/categories")
    cats = r.json()["data"]["list"]
    check("待办-预置分类6个", len(cats) == 6, len(cats))
    r = cA.post("/todos", json={"title": ""})
    check("待办-空标题 422", r.status_code == 422)
    r = cA.post("/todos", json={"title": "缴费", "priority": "SUPER"})
    check("待办-非法优先级 422", r.status_code == 422)
    r = cA.post("/todos", json={"title": "缴电费", "priority": "HIGH", "due_at": "2026-12-10T18:00:00",
                                "category_id": cats[0]["id"]})
    check("待办-创建 201", r.status_code == 201, r.json().get("message"))
    td = r.json()["data"]
    rows = dbq("SELECT title,priority,family_id FROM todo WHERE id=%s", (td["id"],))
    check("待办-DB核对", rows[0] == ("缴电费", "HIGH", fid_a), rows)
    r = cA.patch(f"/todos/{td['id']}", json={"status": "COMPLETED"})
    check("待办-完成", r.status_code == 200 and r.json()["data"]["status"] == "COMPLETED")
    r = cA.get("/todos?status=PENDING")
    check("待办-按状态筛选", all(t["status"] == "PENDING" for t in r.json()["data"]["list"]))
    r = cA.get("/todos?keyword=不存在的待办xyz")
    check("待办-检索空结果", r.json()["data"]["total"] == 0)
    r = cB.get(f"/todos/{td['id']}")
    check("待办-跨家庭404", r.status_code == 404)
    r = cA.delete(f"/todos/{td['id']}")
    check("待办-删除", r.status_code == 200)
    rows = dbq("SELECT deleted_at IS NOT NULL FROM todo WHERE id=%s", (td["id"],))
    check("待办-DB软删核对", rows[0][0] == 1)

    # ========== AI 模块（真实调用） ==========
    sect("AI：真实问答/解析草稿/确认入库")
    r = cA.get("/ai/conversations")
    check("AI-会话列表 200", r.status_code == 200)
    r = cA.post("/ai/chat", json={"question": "家用冰箱一般多久清洁一次？一句话回答。"}, timeout=90)
    ok_chat = r.status_code == 200 and r.json()["code"] == 0 and bool(str(r.json()["data"].get("reply") or r.json()["data"].get("content") or r.json()["data"].get("answer") or "").strip())
    check("AI-真实问答 200", ok_chat, f"http={r.status_code} keys={list(r.json()['data'].keys()) if r.status_code==200 else r.json().get('message')}")
    r = cA.post("/ai/parse", json={"text": ""})
    check("AI-解析空输入 422", r.status_code == 422)
    r = cA.post("/ai/parse", json={"text": "x" * 301})
    check("AI-解析超长 422", r.status_code == 422)
    r = cA.post("/ai/parse", json={"text": "昨天花399买了个空气炸锅，放厨房，保质期一年", "expected_type": "item"}, timeout=90)
    ok_parse = r.status_code == 200 and r.json()["code"] == 0
    check("AI-真实解析生成草稿", ok_parse, f"http={r.status_code} {r.json().get('message') if not ok_parse else ''}")
    if ok_parse:
        data = r.json()["data"]
        draft_id = data.get("draft_id")
        fields = data.get("fields") or {}
        rows = dbq("SELECT family_id,user_id,status,target_type FROM ai_capture_draft WHERE id=%s", (draft_id,))
        check("AI-草稿DB核对(PENDING/归属)", rows and rows[0][0] == fid_a and rows[0][1] == uid_a and rows[0][2] == "PENDING", rows)
        rows = dbq("SELECT COUNT(*) FROM item WHERE name LIKE '%%空气炸锅%%' AND family_id=%s", (fid_a,))
        check("AI-解析阶段不写业务表", rows[0][0] == 0, rows)
        # 越权确认：他人草稿
        r = cB.post("/ai/entry/confirm", json={"draft_id": draft_id, "target": "item", "payload": {"name": "越权"}})
        check("AI-他人草稿确认被拒", r.status_code == 404, f"http={r.status_code}")
        # 缺必填字段
        r = cA.post("/ai/entry/confirm", json={"draft_id": draft_id, "target": "item", "payload": {"name": ""}})
        check("AI-确认缺名称 422", r.status_code == 422, f"http={r.status_code}")
        payload = dict(fields)
        payload.update({"name": "空气炸锅", "purchase_amount": 399, "location": "厨房",
                        "expiry_date": "2027-01-10"})
        r = cA.post("/ai/entry/confirm", json={"draft_id": draft_id, "target": "item", "payload": payload})
        check("AI-确认入库 201", r.status_code == 201, r.json().get("message"))
        rows = dbq("SELECT name,location,family_id,source FROM item WHERE name='空气炸锅' AND family_id=%s", (fid_a,))
        check("AI-入库DB核对(source=AI)", rows and rows[0][1] == "厨房" and rows[0][3] == "AI", rows)
        rows = dbq("SELECT status FROM ai_capture_draft WHERE id=%s", (draft_id,))
        check("AI-草稿状态CONFIRMED", rows and rows[0][0] == "CONFIRMED", rows)
        r = cA.post("/ai/entry/confirm", json={"draft_id": draft_id, "target": "item", "payload": {"name": "重复确认"}})
        check("AI-已确认草稿不可再确认", r.status_code == 422, r.json().get("message"))
    r = cA.post("/ai/parse", json={"text": "记得明天下午3点交物业费"}, timeout=90)
    ok_parse2 = r.status_code == 200 and r.json()["code"] == 0
    check("AI-待办解析", ok_parse2, f"http={r.status_code}")
    if ok_parse2:
        data2 = r.json()["data"]
        r = cA.post("/ai/entry/confirm", json={"draft_id": data2.get("draft_id"), "target": "todo",
                                               "payload": data2.get("fields") or {"title": "交物业费"}})
        check("AI-待办草稿确认入库", r.status_code in (200, 201), f"http={r.status_code} {r.json().get('message')}")
        rows = dbq("SELECT title,source FROM todo WHERE family_id=%s AND source='AI' ORDER BY id DESC LIMIT 1", (fid_a,))
        check("AI-待办DB核对(source=AI)", rows and "物业费" in rows[0][0], rows)

    # ========== 提醒/历史/统计 ==========
    sect("提醒/历史/统计")
    r = cA.get("/reminders")
    check("提醒-列表 200", r.status_code == 200)
    r = cA.get("/reminders/unread-count")
    check("提醒-未读数 200", r.status_code == 200)
    rem_list = cA.get("/reminders").json()["data"]["list"]
    if rem_list:
        rid = rem_list[0]["id"]
        r = cA.patch(f"/reminders/{rid}/read")
        check("提醒-标记已读", r.status_code == 200, f"http={r.status_code}")
    r = cA.get("/reminders/config")
    check("提醒-配置 200", r.status_code == 200 and len(r.json()["data"]["list"]) >= 4, r.json()["data"]["list"][:1])
    r = cA.patch("/reminders/config", json={"items": [{"reminder_type": "TODO_DUE", "lead_days": 2}]})
    check("提醒-修改配置", r.status_code == 200, f"http={r.status_code} {r.json().get('message')}")
    rows = dbq("SELECT lead_days FROM reminder_config WHERE family_id=%s AND reminder_type='TODO_DUE'", (fid_a,))
    check("提醒-配置DB核对", rows[0][0] == 2, rows)
    r = cA.get("/history")
    check("历史-列表 200", r.status_code == 200 and r.json()["data"]["total"] >= 3, r.json()["data"]["total"])
    r = cA.get("/stats/overview")
    check("统计-overview 200", r.status_code == 200)
    r = cA.get("/stats/purchase-expense")
    check("统计-支出 200", r.status_code == 200)
    r = cA.get("/stats/todo-completion")
    check("统计-待办完成率 200", r.status_code == 200)

    # ========== 个人资料/密码 ==========
    sect("个人资料与密码")
    r = cA.patch("/users/me", json={"nickname": "M1甲改", "phone": "13800001111"})
    check("资料-更新", r.status_code == 200 and r.json()["data"]["nickname"] == "M1甲改")
    r = cB.patch("/users/me", json={"phone": "13800001111"})
    check("资料-手机号撞唯一 409", r.status_code == 409, r.json().get("message"))
    r = cA.patch("/auth/password", json={"old_password": "wrong", "new_password": "NewPass77"})
    check("改密-旧密码错误 401", r.status_code == 401)
    r = cA.patch("/auth/password", json={"old_password": PA, "new_password": "NewPass77"})
    check("改密-成功", r.status_code == 200)
    r = cA.get("/items")
    check("改密-旧Token失效 401", r.status_code == 401 and r.json()["code"] == 2002, f"http={r.status_code}")
    r = requests.post(f"{BASE}/auth/login", json={"username": UA, "password": "NewPass77"}, timeout=10)
    check("改密-新密码可登录", r.status_code == 200)
    cA = Client(r.json()["data"]["access_token"])

    # ========== 管理端 ==========
    sect("管理端")
    r = requests.post(f"{BASE}/auth/login", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD}, timeout=10)
    check("管理员登录 space=null", r.json()["data"]["space"] is None)
    cAdm = Client(r.json()["data"]["access_token"])
    r = requests.post(f"{BASE}/auth/login", json={"username": "admin", "password": "bad"}, timeout=10)
    check("管理员-密码错 401", r.status_code == 401)
    r = cAdm.get("/admin/overview")
    check("控制台-overview 200", r.status_code == 200)
    r = cAdm.get("/admin/users?keyword=m1user")
    check("用户管理-搜索", r.status_code == 200 and r.json()["data"]["total"] >= 2, r.json()["data"]["total"])
    r = cAdm.patch(f"/admin/users/{uid_b}/status", json={"status": "DISABLED"})
    check("用户管理-禁用", r.status_code == 200, f"http={r.status_code}")
    r = requests.post(f"{BASE}/auth/login", json={"username": UB, "password": PB}, timeout=10)
    check("禁用后登录被拦 403", r.status_code == 403 and r.json()["code"] == 2005, f"http={r.status_code}")
    r = requests.post(f"{BASE}/auth/refresh", json={"refresh_token": tok_b + "x"}, timeout=10)
    check("refresh-非法token 401", r.status_code == 401)
    r = cAdm.patch(f"/admin/users/{uid_b}/status", json={"status": "ACTIVE"})
    check("用户管理-启用", r.status_code == 200)
    r = requests.post(f"{BASE}/auth/login", json={"username": UB, "password": PB}, timeout=10)
    check("启用后可登录", r.status_code == 200)
    r = cAdm.post(f"/admin/users/{uid_b}/reset-password", json={"new_password": "Reset8888"})
    check("用户管理-重置密码", r.status_code == 200, f"http={r.status_code}")
    temp_pwd = r.json()["data"]["temp_password"]
    r = requests.post(f"{BASE}/auth/login", json={"username": UB, "password": temp_pwd}, timeout=10)
    check("重置后临时密码可登录", r.status_code == 200, f"http={r.status_code}")
    r = requests.post(f"{BASE}/auth/login", json={"username": UB, "password": "Reset8888"}, timeout=10)
    check("重置后旧密码失效", r.status_code == 401)
    r = cAdm.get("/admin/categories")
    check("全局分类-列表", r.status_code == 200)
    r = cAdm.post("/admin/categories", json={"name": f"M1临时分类{ts}"})
    check("全局分类-新增", r.status_code in (200, 201), f"http={r.status_code}")
    cat_id = r.json()["data"]["id"]
    r = cAdm.patch(f"/admin/categories/{cat_id}", json={"name": f"M1改名分类{ts}"})
    check("全局分类-改名", r.status_code == 200)
    r = cAdm.delete(f"/admin/categories/{cat_id}")
    check("全局分类-删除", r.status_code == 200)
    r = cA.get("/categories")
    check("用户端分类不暴露已删分类", all(c["name"] != f"M1改名分类{ts}" for c in r.json()["data"]["list"]))
    r = cAdm.post("/admin/notices", json={"title": f"M1公告{ts}", "content": "M1验收公告内容", "status": "PUBLISHED"})
    check("公告-新增发布", r.status_code in (200, 201), f"http={r.status_code} {r.json().get('message')}")
    nid = r.json()["data"]["id"]
    r = cA.get("/notices")
    check("公告-用户端可见", any(n["id"] == nid for n in r.json()["data"]["list"]), r.json()["data"]["total"])
    r = cAdm.patch(f"/admin/notices/{nid}", json={"status": "OFFLINE"})
    check("公告-下线", r.status_code == 200)
    r = cA.get("/notices")
    check("公告-下线后用户端不可见", all(n["id"] != nid for n in r.json()["data"]["list"]))
    r = cAdm.delete(f"/admin/notices/{nid}")
    check("公告-删除", r.status_code == 200)
    r = cAdm.get("/admin/logs")
    check("操作日志 200", r.status_code == 200 and r.json()["data"]["total"] > 0, r.json()["data"]["total"])
    rows = dbq("SELECT COUNT(*) FROM operation_log WHERE family_id IS NULL")
    check("管理操作日志落库", rows[0][0] > 0, rows)

    # ========== 清理测试数据 ==========
    sect("清理")
    for uid in created_users:
        for (fid,) in dbq("SELECT id FROM family_space WHERE owner_user_id=%s", (uid,)):
            for (sid,) in dbq("SELECT id FROM ai_chat_session WHERE family_id=%s", (fid,)):
                dbq("DELETE FROM ai_chat_message WHERE session_id=%s", (sid,))
            for t in ("item", "todo", "reminder", "ai_chat_session", "ai_capture_draft",
                      "history_record", "todo_category", "reminder_config"):
                dbq(f"DELETE FROM {t} WHERE family_id=%s", (fid,))
            dbq("DELETE FROM family_space WHERE id=%s", (fid,))
        dbq("DELETE FROM sys_user WHERE id=%s", (uid,))
    left = dbq("SELECT COUNT(*) FROM sys_user WHERE username LIKE 'm1user%%'")
    check("测试数据清理完成", left[0][0] == 0, left)


def main():
    run()
    fails = [r for r in results if r[1] is False]
    for name, ok_, detail in results:
        if ok_ is None:
            print(f"\n{name}")
        else:
            print(f"[{'PASS' if ok_ else 'FAIL'}] {name}  {detail}")
    print(f"\n==== {len(results) - sum(1 for r in results if r[1] is None) - len(fails)}/"
          f"{sum(1 for r in results if r[1] is not None)} PASS ====")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
