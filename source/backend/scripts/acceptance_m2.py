# -*- coding: utf-8 -*-
"""M2 备份恢复与数据安全验收（真实接口 + 真实数据库核对）。

用法（仅限隔离环境）：
    DB_NAME=family_assistant_test BASE_URL=http://127.0.0.1:5001/api/v1 \
    ADMIN_USERNAME=admin ADMIN_PASSWORD=<隔离库管理员密码> \
    python scripts/acceptance_m2.py
- 数据库连接从 backend/.env 与进程环境变量读取，脚本不保存任何口令
- 安全守卫：DB_NAME 必须包含 test，BASE_URL 不可指向 5000 端口（正式后端）
- 用户空间导出/下载/导入预览/冲突识别/skip/overwrite/确认门禁/失败中止
- 管理员全库备份/下载/清理
- 安全项：上传限制、路径穿越、密码哈希、JWT 失效、refresh 一次性、令牌越权
- 测试数据落在独立测试账号，结束后清理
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
    autocommit=True,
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


def sect(t):
    results.append((f"── {t} ──", None, ""))


def dbq(sql, args=None):
    conn = pymysql.connect(**DB_CONF)
    try:
        cur = conn.cursor()
        cur.execute(sql, args or ())
        return cur.fetchall()
    finally:
        conn.close()


def main():
    ts = str(int(time.time()))[-7:]
    UA, PA = f"m2user_a_{ts}", "Passw0rd6"
    UB, PB = f"m2user_b_{ts}", "Passw0rd6"
    created = []

    # ===== 测试账号与基础数据 =====
    r = requests.post(f"{BASE}/auth/register", json={"username": UA, "password": PA}, timeout=10)
    d = r.json()["data"]
    tok_a, uid_a, fid_a = d["access_token"], d["user"]["id"], d["space"]["id"]
    created.append(uid_a)
    cA = {"Authorization": f"Bearer {tok_a}"}
    r = requests.post(f"{BASE}/auth/register", json={"username": UB, "password": PB}, timeout=10)
    d = r.json()["data"]
    tok_b, uid_b, fid_b = d["access_token"], d["user"]["id"], d["space"]["id"]
    created.append(uid_b)
    cB = {"Authorization": f"Bearer {tok_b}"}
    ra = requests.post(f"{BASE}/auth/login", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD}, timeout=10)
    cAdm = {"Authorization": f"Bearer {ra.json()['data']['access_token']}"}

    # A 建数据：2 物品 1 待办
    requests.post(f"{BASE}/items", json={"name": "M2备份物品1", "quantity": 5, "purchase_amount": 100},
                  headers=cA, timeout=10)
    requests.post(f"{BASE}/items", json={"name": "M2备份物品2", "quantity": 2, "barcode": f"M2{ts}"},
                  headers=cA, timeout=10)
    requests.post(f"{BASE}/todos", json={"title": "M2备份待办"}, headers=cA, timeout=10)

    # ===== 用户空间导出 =====
    sect("用户空间导出")
    r = requests.post(f"{BASE}/backup/export", json={"scope": "all"}, headers=cA, timeout=30)
    check("导出 201", r.status_code == 201, r.json().get("message"))
    rec = r.json()["data"]["record"]
    check("导出行数核对", r.json()["data"]["row_counts"]["items"] == 2
          and r.json()["data"]["row_counts"]["todos"] == 1, r.json()["data"]["row_counts"])
    rows = dbq("SELECT file_name,checksum,status FROM backup_record WHERE id=%s", (rec["id"],))
    check("导出-BackupRecord落库", rows and rows[0][2] == "SUCCESS", rows)
    tok_dl = r.json()["data"]["download_token"]
    r = requests.get(f"{BASE}/backup/download/{tok_dl}", timeout=30)
    check("下载文件 200", r.status_code == 200, r.headers.get("Content-Type"))
    backup_json = r.content.decode("utf-8")
    data = json.loads(backup_json)
    check("导出JSON结构与行数", data["version"] == "v1" and len(data["items"]) == 2
          and len(data["todos"]) == 1, {k: len(v) for k, v in data.items() if isinstance(v, list)})
    check("导出-不含他人数据", all(i["family_id"] == fid_a for i in data["items"]))
    r = requests.get(f"{BASE}/backup/download/{tok_dl}", timeout=30)
    check("下载token一次性(二次404)", r.status_code == 404, r.json().get("message"))
    r = requests.post(f"{BASE}/backup/export", json={"scope": "bogus"}, headers=cA, timeout=10)
    check("导出-非法scope 422", r.status_code == 422)
    r = requests.post(f"{BASE}/backup/export", json={"scope": "all"}, headers=cB, timeout=30)
    r2 = requests.get(f"{BASE}/backup/download/{r.json()['data']['download_token']}", timeout=30)
    data_b = json.loads(r2.content.decode("utf-8"))
    check("B导出不含A数据", len(data_b["items"]) == 0, data_b["items"])

    # ===== 导入预检 =====
    sect("导入预检与冲突识别")
    # 非法文件
    r = requests.post(f"{BASE}/backup/import/preview", files={"file": ("v.txt", io.BytesIO(b"not json"), "text/plain")},
                      headers=cA, timeout=10)
    check("预检-非JSON扩展名拒绝", r.status_code == 400 and r.json()["code"] == 5002, r.json().get("message"))
    r = requests.post(f"{BASE}/backup/import/preview", files={"file": ("v.json", io.BytesIO(b'{"version":"v9"}'), "application/json")},
                      headers=cA, timeout=10)
    check("预检-版本不兼容拒绝", r.status_code == 400, r.json().get("message"))
    big = b'{"version":"v1","items":[]' + b' "' + b"x" * (10 * 1024 * 1024) + b'"}'
    r = requests.post(f"{BASE}/backup/import/preview", files={"file": ("big.json", io.BytesIO(big), "application/json")},
                      headers=cA, timeout=30)
    check("预检-超10MB拒绝", r.status_code == 400, r.json().get("message"))
    # 正常预检（A 导入自己的备份 → 全部冲突）
    r = requests.post(f"{BASE}/backup/import/preview", files={"file": ("backup.json", io.BytesIO(backup_json.encode()), "application/json")},
                      headers=cA, timeout=10)
    pv = r.json()["data"]
    check("预检-摘要行数", pv["summary"]["items"] == 2 and pv["summary"]["todos"] == 1, pv["summary"])
    check("预检-冲突识别2物品1待办", pv["conflicts"]["items"] and len(pv["conflicts"]["items"]) == 2
          and len(pv["conflicts"]["todos"]) == 1, pv["conflicts"])
    check("预检-默认策略skip", pv["conflict_strategy_default"] == "skip")
    t_a = pv["upload_token"]
    # B 导入 A 的备份（无冲突，全新数据）
    r = requests.post(f"{BASE}/backup/import/preview", files={"file": ("backup.json", io.BytesIO(backup_json.encode()), "application/json")},
                      headers=cB, timeout=10)
    t_b = r.json()["data"]["upload_token"]
    conflicts_b = r.json()["data"]["conflicts"]
    # 全新用户 B 仍有注册时预置的同名待办分类/提醒配置与全局分类，这些按同名/同类型计为冲突（skip 时复用既有）；
    # 业务数据（物品/待办/历史）在 B 空间不应出现冲突。
    check("预检-B空间业务数据无冲突", conflicts_b["items"] == [] and conflicts_b["todos"] == []
          and conflicts_b["history"] == [], conflicts_b)

    # ===== 导入应用：确认门禁/策略/越权 =====
    sect("导入应用")
    r = requests.post(f"{BASE}/backup/import/apply", json={"upload_token": t_b, "confirm": False}, headers=cB, timeout=10)
    check("应用-未确认拒绝 409", r.status_code == 409 and r.json()["code"] == 5003, r.json().get("message"))
    r = requests.post(f"{BASE}/backup/import/apply", json={"upload_token": t_b, "confirm": True,
                                                           "conflict_strategy": "overwrite"}, headers=cB, timeout=10)
    check("应用-overwrite需二次确认", r.status_code == 409, r.json().get("message"))
    r = requests.post(f"{BASE}/backup/import/apply", json={"upload_token": t_a, "confirm": True}, headers=cB, timeout=10)
    check("应用-他人token 403", r.status_code == 403, r.json().get("code"))
    r = requests.post(f"{BASE}/backup/import/apply", json={"upload_token": t_b, "confirm": True}, headers=cB, timeout=30)
    check("应用-skip导入成功", r.status_code == 200 and r.json()["data"]["imported"]["items"] == 2,
          r.json()["data"] if r.status_code == 200 else r.json().get("message"))
    rows = dbq("SELECT COUNT(*) FROM item WHERE family_id=%s", (fid_b,))
    check("应用-B空间物品=2", rows[0][0] == 2, rows)
    rows = dbq("SELECT name,quantity FROM item WHERE family_id=%s AND name='M2备份物品1'", (fid_b,))
    check("应用-DB数据核对", rows and rows[0][1] == 5, rows)
    r = requests.post(f"{BASE}/backup/import/apply", json={"upload_token": t_b, "confirm": True}, headers=cB, timeout=10)
    check("应用-token一次性(复用拒绝)", r.status_code == 400, r.json().get("message"))

    # ===== 恶意/损坏备份文件 → 预检即拒绝，不产生脏数据 =====
    sect("损坏备份中止与事务安全")
    evil = {"version": "v1", "items": [{"id": None, "name": "恶意物品", "quantity": -999},
                                       {"id": None, "name": "", "quantity": 1},
                                       {"id": None, "name": "状态非法", "status": "HACKED"}],
            "todos": [{"id": None, "title": "恶意待办", "priority": "P0"}]}
    before = dbq("SELECT COUNT(*) FROM item WHERE family_id=%s", (fid_a,))[0][0]
    r = requests.post(f"{BASE}/backup/import/preview", files={"file": ("evil.json", io.BytesIO(json.dumps(evil).encode()), "application/json")},
                      headers=cA, timeout=10)
    check("恶意备份-预检拒绝 400", r.status_code == 400 and r.json()["code"] == 5002, r.json().get("message"))
    after = dbq("SELECT COUNT(*) FROM item WHERE family_id=%s", (fid_a,))[0][0]
    check("恶意备份-零脏数据落库", before == after, f"before={before} after={after}")
    rows = dbq("SELECT COUNT(*) FROM item WHERE quantity<0")
    check("全库无负数量数据", rows[0][0] == 0, rows)

    # ===== skip/overwrite 到自己空间 =====
    sect("冲突策略")
    requests.post(f"{BASE}/items", json={"name": "M2修改物品1", "quantity": 5}, headers=cA, timeout=10)
    r = requests.post(f"{BASE}/backup/import/preview", files={"file": ("backup.json", io.BytesIO(backup_json.encode()), "application/json")},
                      headers=cA, timeout=10)
    t_skip = r.json()["data"]["upload_token"]
    r = requests.post(f"{BASE}/backup/import/apply", json={"upload_token": t_skip, "confirm": True,
                                                           "conflict_strategy": "skip"}, headers=cA, timeout=30)
    check("skip-冲突全部跳过", r.status_code == 200 and r.json()["data"]["skipped"]["items"] == 2,
          r.json()["data"] if r.status_code == 200 else r.json().get("message"))
    rows = dbq("SELECT COUNT(*) FROM item WHERE family_id=%s", (fid_a,))
    check("skip-不产生重复行", rows[0][0] == 3, rows)
    r = requests.post(f"{BASE}/backup/import/preview", files={"file": ("backup.json", io.BytesIO(backup_json.encode()), "application/json")},
                      headers=cA, timeout=10)
    t_ov = r.json()["data"]["upload_token"]
    r = requests.post(f"{BASE}/backup/import/apply", json={"upload_token": t_ov, "confirm": True,
                                                           "conflict_strategy": "overwrite",
                                                           "overwrite_confirmed": True}, headers=cA, timeout=30)
    check("overwrite-确认后覆盖", r.status_code == 200 and r.json()["data"]["imported"]["items"] == 2,
          r.json()["data"] if r.status_code == 200 else r.json().get("message"))
    rows = dbq("SELECT quantity FROM item WHERE family_id=%s AND name='M2备份物品1'", (fid_a,))
    check("overwrite-DB内容核对", rows and rows[0][0] == 5, rows)
    rows = dbq("SELECT COUNT(*) FROM item WHERE family_id=%s", (fid_a,))
    check("overwrite-不重复建行", rows[0][0] == 3, rows)

    # ===== 管理员全库备份/清理 =====
    sect("管理员全库备份与清理")
    r = requests.post(f"{BASE}/admin/backup/full", headers=cAdm, timeout=60)
    check("全库备份 201", r.status_code == 201, r.json().get("message"))
    tk = r.json()["data"]["download_token"]
    r = requests.get(f"{BASE}/admin/backup/download/{tk}", headers=cAdm, timeout=60)
    full = json.loads(r.content.decode("utf-8"))
    check("全库JSON-表清单", all(k in full["tables"] for k in
          ("sys_user", "item", "todo", "reminder", "history_record", "announcement")), list(full["tables"].keys()))
    rows = dbq("SELECT COUNT(*) FROM item WHERE deleted_at IS NULL")
    check("全库JSON-item数=DB", len(full["tables"]["item"]) == rows[0][0], f"json={len(full['tables']['item'])} db={rows[0][0]}")
    rows = dbq("SELECT COUNT(*) FROM sys_user WHERE deleted_at IS NULL")
    check("全库JSON-用户数=DB", len(full["tables"]["sys_user"]) == rows[0][0])
    r = requests.get(f"{BASE}/admin/backup/download/{tk}", headers=cAdm, timeout=10)
    check("全库下载token一次性", r.status_code == 404)
    r = requests.post(f"{BASE}/admin/backup/cleanup", json={"target": "log", "days": 1}, headers=cAdm, timeout=10)
    check("清理-无confirm拒绝 422", r.status_code == 422, r.json().get("message"))
    r = requests.post(f"{BASE}/admin/backup/cleanup", json={"target": "log", "days": 1, "confirm": True},
                      headers=cAdm, timeout=10)
    check("清理-执行成功", r.status_code == 200, r.json().get("data"))
    r = requests.post(f"{BASE}/admin/backup/cleanup", json={"target": "bogus", "confirm": True}, headers=cAdm, timeout=10)
    check("清理-非法target 422", r.status_code == 422)

    # ===== 安全检查 =====
    sect("安全检查")
    # 上传：非法扩展名/伪图片头/超限
    r = requests.post(f"{BASE}/uploads/image", files={"file": ("evil.exe", io.BytesIO(b"MZ9090"), "application/octet-stream")},
                      headers=cA, timeout=10)
    check("上传-可执行文件拒绝 422", r.status_code == 422)
    r = requests.post(f"{BASE}/uploads/image", files={"file": ("fake.png", io.BytesIO(b"PK\x03\x04notpng"), "image/png")},
                      headers=cA, timeout=10)
    check("上传-伪PNG文件头拒绝 422", r.status_code == 422)
    r = requests.post(f"{BASE}/uploads/image", files={"file": ("big.png", io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024 + 1)), "image/png")},
                      headers=cA, timeout=30)
    check("上传-超5MB拒绝 422", r.status_code == 422, r.json().get("message"))
    # 路径穿越
    r = requests.get(f"{BASE}/uploads/..%2f..%2fconfig.py", timeout=10)
    check("上传-路径穿越拒绝", r.status_code in (404, 400), f"http={r.status_code}")
    r = requests.get(f"{BASE}/uploads/..\\..\\.env", timeout=10)
    check("上传-反斜杠穿越拒绝", r.status_code in (404, 400), f"http={r.status_code}")
    # 密码哈希
    rows = dbq("SELECT password_hash FROM sys_user WHERE username=%s", (UA,))
    check("密码为强哈希存储", rows[0][0].startswith(("scrypt", "pbkdf2:")), rows[0][0][:12])
    # refresh 一次性
    r = requests.post(f"{BASE}/auth/login", json={"username": UA, "password": PA}, timeout=10)
    rt = r.json()["data"]["refresh_token"]
    r1 = requests.post(f"{BASE}/auth/refresh", json={"refresh_token": rt}, timeout=10)
    r2 = requests.post(f"{BASE}/auth/refresh", json={"refresh_token": rt}, timeout=10)
    check("refresh一次性(首次200)", r1.status_code == 200)
    check("refresh一次性(二次401)", r2.status_code == 401, r2.json().get("code"))
    # 登出后 access token 即时失效
    at = r1.json()["data"]["access_token"]
    r = requests.post(f"{BASE}/auth/logout", headers={"Authorization": f"Bearer {at}"}, timeout=10)
    check("登出 200", r.status_code == 200)
    r = requests.get(f"{BASE}/items", headers={"Authorization": f"Bearer {at}"}, timeout=10)
    check("登出后旧access失效 401", r.status_code == 401, r.json().get("code"))
    # 敏感配置不入库
    import subprocess
    tracked = subprocess.run(["git", "ls-files", "source/backend/.env"],
                             cwd="G:/work_buddy/项目设计", capture_output=True, text=True).stdout.strip()
    check(".env未提交到git", tracked == "", tracked)

    # ===== 清理 =====
    sect("清理")
    for uid in created:
        for (fid,) in dbq("SELECT id FROM family_space WHERE owner_user_id=%s", (uid,)):
            for t in ("item", "todo", "reminder", "ai_chat_session", "ai_capture_draft",
                      "history_record", "todo_category", "reminder_config", "backup_record",
                      "operation_log"):
                dbq(f"DELETE FROM {t} WHERE family_id=%s", (fid,))
            dbq("DELETE FROM family_space WHERE id=%s", (fid,))
        dbq("DELETE FROM sys_user WHERE id=%s", (uid,))
    left = dbq("SELECT username FROM sys_user WHERE username LIKE 'm2user%%'")
    check("测试数据清理完成", not left, left)

    fails = [r for r in results if r[1] is False]
    for name, ok_, detail in results:
        if ok_ is None:
            print(f"\n{name}")
        else:
            print(f"[{'PASS' if ok_ else 'FAIL'}] {name}  {detail}")
    total = sum(1 for r in results if r[1] is not None)
    print(f"\n==== {total - len(fails)}/{total} PASS ====")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
