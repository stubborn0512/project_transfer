# -*- coding: utf-8 -*-
"""家庭生活助手系统 · 环境自检（只读，不修改任何数据）。

用法（建议使用后端虚拟环境 Python，确保可导入 pymysql）：
    source\\backend\\venv\\Scripts\\python.exe deploy\\check_env.py
    source\\backend\\venv\\Scripts\\python.exe deploy\\check_env.py --preflight

--preflight：仅检查依赖、配置与数据库连通（供 start_all.bat 启动前预检）。
完整模式额外检查 5000 后端健康接口、5173 H5 开发服务与微信小程序构建产物。
退出码：0=无 ERROR（可有 WARN）；1=存在 ERROR。
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "source" / "backend"
FRONTEND = ROOT / "source" / "frontend" / "app"
MINIPROGRAM = ROOT / "source" / "miniprogram-1"

PREFLIGHT = "--preflight" in sys.argv


def _wait_seconds():
    for i, arg in enumerate(sys.argv):
        if arg == "--wait" and i + 1 < len(sys.argv):
            try:
                return max(0, int(sys.argv[i + 1]))
            except ValueError:
                return 0
    return 0


WAIT_SECONDS = _wait_seconds()

RESULTS = []


def report(level, item, detail=""):
    RESULTS.append((level, item, str(detail)))
    tag = {"PASS": "[PASS]", "WARN": "[WARN]", "FAIL": "[FAIL]", "INFO": "[INFO]"}[level]
    print(f"{tag} {item}" + (f"  ->  {detail}" if detail else ""))


def load_env(path):
    data = {}
    if not path.exists():
        return data
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data


def tcp_open(host, port, timeout=0.8):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def http_get(url, timeout=4):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status, resp.read(4096)
    except Exception as exc:  # noqa: BLE001
        return None, str(exc)


def which_version(cmd):
    exe = shutil.which(cmd)
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=15)
        return (out.stdout or out.stderr).strip().splitlines()[0]
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def main():
    print("=" * 70)
    print(" 家庭生活助手系统 · 环境自检" + ("（启动前预检）" if PREFLIGHT else "（完整检查）"))
    print(" 项目根目录:", ROOT)
    print("=" * 70)

    # 0. 可选等待服务就绪（供 start_all.bat 在启动新窗口后调用，不依赖 cmd 的 timeout）
    if WAIT_SECONDS > 0 and not PREFLIGHT:
        env_preview = load_env(BACKEND / ".env")
        try:
            port_preview = int(env_preview.get("PORT", "5000") or 5000)
        except ValueError:
            port_preview = 5000
        deadline = time.time() + WAIT_SECONDS
        ready = False
        print(f"等待服务就绪（最多 {WAIT_SECONDS} 秒）：后端 :{port_preview} 与 H5 :5173 ...")
        while time.time() < deadline:
            api_up = tcp_open("127.0.0.1", port_preview)
            h5_up = tcp_open("localhost", 5173) or tcp_open("::1", 5173) or tcp_open("127.0.0.1", 5173)
            if api_up and h5_up:
                status, body = http_get(f"http://127.0.0.1:{port_preview}/api/v1/health")
                good = False
                if status == 200 and isinstance(body, bytes):
                    try:
                        good = json.loads(body.decode("utf-8", "replace")).get("code") == 0
                    except Exception:  # noqa: BLE001
                        good = b'"code":0' in body.replace(b" ", b"")
                if good:
                    ready = True
                    break
            time.sleep(0.8)
        print("服务已就绪，开始完整检查。" if ready else "等待超时，仍继续执行检查（可查看新打开窗口中的启动日志）。")
        print("-" * 70)

    # 1. Python 与虚拟环境
    report("INFO", "Python", f"{sys.version.split()[0]}  ({sys.executable})")
    venv_py = BACKEND / "venv" / "Scripts" / "python.exe"
    report("PASS" if venv_py.exists() else "FAIL", "后端虚拟环境 venv",
           str(venv_py) if venv_py.exists() else "未找到 venv，请按 docs/系统部署手册.md 创建并安装 requirements.txt")

    # 2. 后端依赖导入
    missing = []
    for mod in ("flask", "flask_cors", "sqlalchemy", "pymysql", "jwt", "dotenv", "apscheduler", "requests"):
        try:
            __import__(mod)
        except Exception:  # noqa: BLE001
            missing.append(mod)
    if missing:
        report("FAIL", "后端依赖导入", "缺少模块: " + ", ".join(missing) + "（请在 venv 中 pip install -r requirements.txt）")
    else:
        report("PASS", "后端依赖导入", "flask/sqlalchemy/pymysql/jwt/apscheduler/requests 均可用")

    # 3. Node / npm 与前端依赖
    node_v = which_version("node")
    npm_v = which_version("npm")
    report("PASS" if node_v else "FAIL", "Node.js", node_v or "未找到 node，请安装 Node.js 18+")
    report("PASS" if npm_v else "FAIL", "npm", npm_v or "未找到 npm")
    report("PASS" if (FRONTEND / "node_modules").exists() else "FAIL", "前端 node_modules",
           str(FRONTEND / "node_modules") if (FRONTEND / "node_modules").exists() else "请先在 source/frontend/app 执行 npm install")

    # 4. .env 配置（不打印任何密钥值）
    env_file = BACKEND / ".env"
    env = load_env(env_file)
    if not env_file.exists():
        report("FAIL", "后端 .env", "缺少 source/backend/.env，请复制 .env.example 并填写")
        env = {}
    else:
        report("PASS", "后端 .env", f"已找到（{len(env)} 项配置）")
    debug = env.get("FLASK_DEBUG", "1")
    host = env.get("HOST", "0.0.0.0")
    port = int(env.get("PORT", "5000") or 5000)
    report("INFO", "后端监听配置", f"HOST={host} PORT={port} FLASK_DEBUG={debug}")
    placeholders = {"your_password_here", "change-me", "your_key_here", ""}
    if env.get("DB_PASSWORD", "") in placeholders:
        report("FAIL" if debug != "1" else "WARN", "DB_PASSWORD", "仍为占位/空值：请填写真实 MySQL 密码")
    if env.get("SECRET_KEY", "") in placeholders or env.get("JWT_SECRET_KEY", "") in placeholders:
        report("FAIL" if debug != "1" else "WARN", "JWT / SECRET_KEY", "仍为默认/占位值：生产模式(FLASK_DEBUG=0)会拒绝启动，请更换为长随机串")
    if env.get("DEEPSEEK_API_KEY", "") in placeholders:
        report("WARN", "DEEPSEEK_API_KEY", "未配置：AI 问答与解析会返回降级提示（其余功能可用）")
    else:
        report("PASS", "DEEPSEEK_API_KEY", "已配置（值不显示）")

    # 5. MySQL 连通与表结构（只读）
    db_ok = False
    if env:
        try:
            import pymysql
            conn = pymysql.connect(host=env.get("DB_HOST", "127.0.0.1"), port=int(env.get("DB_PORT", "3306")),
                                   user=env.get("DB_USER", "root"), password=env.get("DB_PASSWORD", ""),
                                   database=env.get("DB_NAME", "family_assistant"), charset="utf8mb4",
                                   connect_timeout=5)
            try:
                cur = conn.cursor()
                cur.execute("SELECT VERSION()")
                ver = cur.fetchone()[0]
                cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema=%s", (env.get("DB_NAME", ""),))
                tables = {r[0] for r in cur.fetchall()}
                expected = {"sys_user", "family_space", "item_category", "item", "todo_category", "todo",
                            "reminder_config", "reminder", "history_record", "backup_record",
                            "ai_chat_session", "ai_chat_message", "ai_capture_draft", "announcement", "operation_log"}
                missing_tables = sorted(expected - tables)
                report("PASS", "MySQL 连接", f"版本 {ver}，库 {env.get('DB_NAME')} 共 {len(tables)} 张表")
                if missing_tables:
                    report("FAIL", "业务表完整性", "缺少表: " + ", ".join(missing_tables) + "（请执行 python seed.py 初始化）")
                else:
                    report("PASS", "业务表完整性", "15 张业务表齐全")
                counts = {}
                for t in ("sys_user", "item", "todo", "reminder", "history_record", "backup_record", "announcement"):
                    if t in tables:
                        cur.execute(f"SELECT COUNT(*) FROM `{t}`")
                        counts[t] = cur.fetchone()[0]
                report("INFO", "数据量摘要（只读）", json.dumps(counts, ensure_ascii=False))
                db_ok = True
            finally:
                conn.close()
        except Exception as exc:  # noqa: BLE001
            report("FAIL", "MySQL 连接", f"无法连接（检查 MySQL 服务是否启动、.env 数据库配置）: {exc}")
    if not env:
        report("FAIL", "MySQL 连接", "缺少 .env，跳过数据库检查")

    # 6. 微信小程序构建产物
    wx_app = MINIPROGRAM / "wechat" / "app.json"
    if wx_app.exists():
        try:
            pages = json.loads(wx_app.read_text(encoding="utf-8")).get("pages", [])
            report("PASS", "微信小程序构建产物", f"source/miniprogram-1/wechat（{len(pages)} 页）；重建命令：node source/miniprogram-1/build-wechat.cjs")
        except Exception as exc:  # noqa: BLE001
            report("WARN", "微信小程序构建产物", f"app.json 解析失败: {exc}")
    else:
        report("WARN", "微信小程序构建产物", "未找到 source/miniprogram-1/wechat/app.json；请运行 node source/miniprogram-1/build-wechat.cjs")

    # 7. 端口与服务（完整模式）
    if not PREFLIGHT:
        api_port_open = tcp_open("127.0.0.1", port)
        if api_port_open:
            status, body = http_get(f"http://127.0.0.1:{port}/api/v1/health")
            ok = False
            if status == 200 and isinstance(body, bytes):
                try:
                    ok = json.loads(body.decode("utf-8", "replace")).get("code") == 0
                except Exception:  # noqa: BLE001
                    ok = b'"code":0' in body.replace(b" ", b"")
            report("PASS" if ok else "FAIL", f"后端健康接口 :{port}",
                   f"HTTP {status} {body.decode('utf-8', 'replace')[:120] if isinstance(body, bytes) else body}")
        else:
            report("FAIL", f"后端服务 :{port}", f"端口未监听；请运行 deploy\\start_all.bat 或 cd source/backend && venv\\Scripts\\python.exe run.py")
        h5_open = tcp_open("localhost", 5173) or tcp_open("::1", 5173) or tcp_open("127.0.0.1", 5173)
        if h5_open:
            status, _ = http_get("http://localhost:5173/")
            report("PASS" if status == 200 else "FAIL", "H5 开发服务 :5173", f"HTTP {status} http://localhost:5173/")
        else:
            report("FAIL", "H5 开发服务 :5173", "端口未监听；请运行 deploy\\start_all.bat 或 cd source/frontend/app && npm run dev:h5")
    else:
        report("INFO", "启动前预检", "跳过 5000/5173 在线检查（服务将由 start_all.bat 随后启动）")

    errors = [r for r in RESULTS if r[0] == "FAIL"]
    warns = [r for r in RESULTS if r[0] == "WARN"]
    print("-" * 70)
    print(f" 结果：PASS {sum(1 for r in RESULTS if r[0] == 'PASS')} 项，WARN {len(warns)} 项，FAIL {len(errors)} 项")
    if errors:
        print(" 自检未通过，请先解决以下问题：")
        for _, item, detail in errors:
            print(f"   - {item}: {detail}")
    print("=" * 70)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
