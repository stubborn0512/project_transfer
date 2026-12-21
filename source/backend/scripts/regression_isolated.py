"""独立 SQLite 回归：不加载真实数据库配置，不联网调用 AI，不启动调度器。
运行：项目 venv 的 python scripts/regression_isolated.py
"""
import datetime as dt
import io
import json
import os
import tempfile
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ["DISABLE_SCHEDULER"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import Integer, event
from app import create_app
from app.common.auth import _revoked_jtis, issue_tokens
from app.extensions import db
from app.models import (AiCaptureDraft, AiChatMessage, AiChatSession, Announcement,
                        FamilySpace, BackupRecord, HistoryRecord, Item, ItemCategory,
                        OperationLog, Reminder, ReminderConfig, Todo, TodoCategory, User)
from app.api.ai import _normalize_fields, _user_rate


class IsolatedConfig:
    TESTING = True
    SECRET_KEY = "isolated-test-only-secret-key-not-for-deployment"
    JWT_SECRET_KEY = "isolated-test-only-jwt-key-not-for-deployment"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {}
    JWT_ACCESS_TOKEN_EXPIRES = dt.timedelta(hours=2)
    JWT_REFRESH_TOKEN_EXPIRES = dt.timedelta(days=7)
    APP_NAME = "isolated-regression"
    DEEPSEEK_API_KEY = ""
    DEEPSEEK_MODEL = "test-model"
    AI_MAX_CONTEXT_ITEMS = 50
    AI_MAX_CONTEXT_TODOS = 30
    AI_MAX_CONTEXT_HISTORY = 20
    AI_MAX_CONTEXT_REMINDERS = 20


class Regression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 仅本测试进程的 SQLite 方言使用 INTEGER 自增，不改模型文件/MySQL 类型。
        for table in db.metadata.tables.values():
            for column in table.primary_key.columns:
                column.type = column.type.with_variant(Integer(), "sqlite")
        cls.app = create_app(IsolatedConfig)
        cls.app.logger.disabled = True
        with cls.app.app_context():
            assert db.engine.url.get_backend_name() == "sqlite"
            @event.listens_for(db.engine, "connect")
            def enable_foreign_keys(connection, _):
                connection.execute("PRAGMA foreign_keys=ON")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="family-backup-regression-")
        self.app.config["BACKUP_DIR"] = self.temp.name
        from app.api.backup import _import_tokens, _download_tokens
        _import_tokens.clear()
        _download_tokens.clear()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        _revoked_jtis.clear()
        _user_rate.clear()
        self.app.config["DEEPSEEK_API_KEY"] = ""
        self.user = User(username="tester", password_hash="unused", role="USER")
        self.other = User(username="other", password_hash="unused", role="USER")
        self.admin = User(username="admin", password_hash="unused", role="ADMIN")
        db.session.add_all([self.user, self.other, self.admin])
        db.session.flush()
        self.space = FamilySpace(name="test", owner_user_id=self.user.id)
        self.other_space = FamilySpace(name="other", owner_user_id=self.other.id)
        db.session.add_all([self.space, self.other_space])
        db.session.commit()
        self.headers = {"Authorization": "Bearer " + issue_tokens(self.user)["access_token"]}
        self.http = self.app.test_client()

    def tearDown(self):
        db.session.rollback()
        db.session.remove()
        db.drop_all()  # 仅删除当前测试进程内存库。
        self.ctx.pop()
        self.temp.cleanup()

    def call(self, method, path, expected=200, payload=None, headers=None):
        response = self.http.open("/api/v1" + path, method=method,
                                  json=payload, headers=headers or self.headers)
        self.assertEqual(response.status_code, expected, response.get_json())
        return response.get_json().get("data")

    def draft(self, target="ITEM"):
        draft = AiCaptureDraft(family_id=self.space.id, user_id=self.user.id,
                               target_type=target, form_type=target.lower(),
                               suggested_json={}, expires_at=dt.datetime.now() + dt.timedelta(minutes=30))
        db.session.add(draft)
        db.session.commit()
        return draft.id

    def test_refresh_version_and_single_use(self):
        tokens = issue_tokens(self.user)
        headers = {"Authorization": "Bearer " + tokens["access_token"]}
        self.call("POST", "/auth/refresh", payload={"refresh_token": tokens["refresh_token"]})
        # 刷新只撤销旧 refresh，不应连带撤销当前 access_token
        self.call("GET", "/items", headers=headers)
        self.call("POST", "/auth/refresh", 401, {"refresh_token": tokens["refresh_token"]})
        old = issue_tokens(self.user)["refresh_token"]
        self.user.token_version += 1
        db.session.commit()
        self.call("POST", "/auth/refresh", 401, {"refresh_token": old})

    def test_item_expiry_overview_counts_and_isolation(self):
        today = dt.date.today()
        cases = [
            ("expired", today - dt.timedelta(days=1), self.space.id, None),
            ("today", today, self.space.id, None),
            ("seventh-day", today + dt.timedelta(days=7), self.space.id, None),
            ("eighth-day", today + dt.timedelta(days=8), self.space.id, None),
            ("undated", None, self.space.id, None),
            ("deleted", today - dt.timedelta(days=2), self.space.id, dt.datetime.now()),
            ("other-family", today - dt.timedelta(days=3), self.other_space.id, None),
        ]
        for name, expiry_date, family_id, deleted_at in cases:
            db.session.add(Item(name=name, family_id=family_id,
                                expiry_date=expiry_date, deleted_at=deleted_at))
        db.session.commit()
        data = self.call("GET", "/stats/overview")
        self.assertEqual(data["item_total"], 5)
        self.assertEqual(data["expired_total"], 1)
        self.assertEqual(data["expiring_next_7_days"], 2)
        self.assertEqual(data["expiring_soon"], 3)  # 旧字段保留包含过期的口径。
        self.assertEqual(data["expired_total"] + data["expiring_next_7_days"],
                         data["expiring_soon"])

    def test_invalid_query_parameters(self):
        for path in ("/items?category_id=abc", "/todos?category_id=abc",
                     "/stats/purchase-expense?months=abc", "/stats/todo-completion?days=abc",
                     "/items?expiry_soon_days=-1", "/items?status=BAD", "/todos?status=BAD",
                     "/history?target_id=abc", "/history?item_id=0", "/history?date_from=bad",
                     "/history?date_from=2026-02-30", "/reminders?level=BAD",
                     "/reminders?status=BAD"):
            with self.subTest(path=path):
                self.call("GET", path, 422)

    def test_item_category_permissions_on_create_and_update(self):
        valid = ItemCategory(name="global", family_id=None)
        own = ItemCategory(name="own", family_id=self.space.id)
        foreign = ItemCategory(name="foreign", family_id=self.other_space.id)
        disabled = ItemCategory(name="disabled", status="DISABLED")
        deleted = ItemCategory(name="deleted", deleted_at=dt.datetime.now())
        db.session.add_all([valid, own, foreign, disabled, deleted])
        db.session.commit()
        item = self.call("POST", "/items", 201, {"name": "valid", "category_id": valid.id})
        self.call("PATCH", f"/items/{item['id']}", payload={"category_id": own.id})
        for cat in (foreign, disabled, deleted):
            with self.subTest(category=cat.name):
                self.call("POST", "/items", 422, {"name": "bad", "category_id": cat.id})
                self.call("PATCH", f"/items/{item['id']}", 422, {"category_id": cat.id})
        self.call("POST", "/items", 422, {"name": "bad", "category_id": "abc"})
        self.assertEqual(Item.query.count(), 1)

    def test_todo_category_permissions(self):
        categories = [TodoCategory(name="foreign", family_id=self.other_space.id),
                      TodoCategory(name="disabled", family_id=self.space.id, status="DISABLED"),
                      TodoCategory(name="deleted", family_id=self.space.id, deleted_at=dt.datetime.now())]
        db.session.add_all(categories)
        db.session.commit()
        todo = self.call("POST", "/todos", 201, {"title": "valid"})
        for cat in categories:
            self.call("POST", "/todos", 422, {"title": "bad", "category_id": cat.id})
            self.call("PATCH", f"/todos/{todo['id']}", 422, {"category_id": cat.id})

    def test_numeric_boolean_and_date_boundaries(self):
        for quantity in (-1, 1.5, True, "NaN", "Infinity", 2147483648):
            self.call("POST", "/items", 422, {"name": "bad", "quantity": quantity})
        for amount in ("NaN", "Infinity", -1, True, "10000000000"):
            self.call("POST", "/items", 422, {"name": "bad", "purchase_amount": amount})
        for field, value in (("purchase_date", []), ("is_consumable", "not-bool"),
                             ("replacement_cycle_days", 0), ("unit", {})):
            self.call("POST", "/items", 422, {"name": "bad", field: value})
        item = self.call("POST", "/items", 201,
                         {"name": "zero", "quantity": 0, "is_consumable": "false", "purchase_amount": "0"})
        self.assertEqual(item["quantity"], 0)
        self.assertFalse(item["is_consumable"])
        self.call("POST", "/todos", 422, {"title": "bad", "due_at": []})
        self.call("POST", "/todos", 422, {"title": "bad", "is_all_day": "bad"})

    def test_non_object_bodies(self):
        for path in ("/items", "/todos", "/ai/chat", "/auth/refresh"):
            self.call("POST", path, 400, [1])
        self.call("POST", "/ai/chat", 422, {"question": {"bad": 1}})
        self.call("POST", "/auth/login", 422, {"username": 42})

    def test_ai_confirm_defaults_and_zero(self):
        first = self.call("POST", "/ai/entry/confirm", 201,
                          {"draft_id": self.draft(), "payload": {"name": "default"}})
        self.assertEqual(first["item"]["quantity"], 1)
        second = self.call("POST", "/ai/entry/confirm", 201,
                           {"draft_id": self.draft(), "payload": {"name": "zero", "quantity": 0,
                            "is_consumable": "false", "purchase_date": "2026-01-02T00:00:00"}})
        self.assertEqual(second["item"]["quantity"], 0)
        self.assertFalse(second["item"]["is_consumable"])
        self.assertEqual(second["item"]["purchase_date"], "2026-01-02")

    def test_ai_confirm_rejects_invalid_fields(self):
        for fields in ({"quantity": -1}, {"quantity": 1.5}, {"purchase_amount": "NaN"},
                       {"purchase_date": "bad"}, {"name": "  "}):
            self.call("POST", "/ai/entry/confirm", 422,
                      {"draft_id": self.draft(), "payload": {"name": "bad", **fields}})
        self.call("POST", "/ai/entry/confirm", 422, {"draft_id": "abc", "payload": {}})
        self.call("POST", "/ai/entry/confirm", 422, {"draft_id": self.draft(), "payload": [1]})
        self.assertEqual(Item.query.count(), 0)

    def test_ai_normalization(self):
        for value in ("false", "0", False):
            normalized = _normalize_fields("item", {"quantity": 0, "is_consumable": value}, [], [])
            self.assertFalse(normalized["is_consumable"])
            self.assertEqual(normalized["quantity"], 0)

    def test_ai_failure_keeps_question_and_session(self):
        self.app.config["DEEPSEEK_API_KEY"] = "mock-only-never-sent"
        with patch("app.api.ai.client.chat", side_effect=RuntimeError("simulated failure")):
            result = self.call("POST", "/ai/chat", payload={"question": "test question"})
            self.assertTrue(result["fallback"])
            session_id = result["conversation_id"]
            result = self.call("POST", "/ai/chat", payload={"question": "second question",
                                                                "conversation_id": session_id})
            self.assertEqual(result["conversation_id"], session_id)
        messages = AiChatMessage.query.order_by(AiChatMessage.id).all()
        self.assertEqual([m.role for m in messages], ["USER", "ASSISTANT", "USER", "ASSISTANT"])
        self.assertEqual(messages[0].content, "test question")
        self.assertEqual(AiChatSession.query.count(), 1)

    def test_deleted_chat_unavailable(self):
        result = self.call("POST", "/ai/chat", payload={"question": "question"})
        sid = result["conversation_id"]
        self.call("DELETE", f"/ai/conversations/{sid}")
        self.call("GET", f"/ai/conversations/{sid}/messages", 404)
        self.call("POST", "/ai/chat", 404, {"question": "again", "conversation_id": sid})
        self.assertEqual(AiChatMessage.query.filter_by(deleted_at=None).count(), 0)

    def test_ai_parse_category_isolation_and_bad_structure(self):
        db.session.add_all([ItemCategory(name="global"),
                            ItemCategory(name="own", family_id=self.space.id),
                            ItemCategory(name="foreign-secret", family_id=self.other_space.id)])
        db.session.commit()
        self.app.config["DEEPSEEK_API_KEY"] = "mock-only-never-sent"
        with patch("app.api.ai.client.chat", return_value={"content": '{"intent":"item","fields":{"name":"test"}}'}) as mocked:
            self.call("POST", "/ai/parse", payload={"text": "test item", "expected_type": "item"})
            prompt = mocked.call_args.args[0][1]["content"]
            self.assertIn("global", prompt)
            self.assertIn("own", prompt)
            self.assertNotIn("foreign-secret", prompt)
        for content in ('[1]', '{"intent":"item","fields":[1]}'):
            with patch("app.api.ai.client.chat", return_value={"content": content}):
                self.call("POST", "/ai/parse", 422, {"text": "test item"})

    def test_purchase_history_uses_purchase_date(self):
        item = self.call("POST", "/items", 201,
                         {"name": "dated", "purchase_date": "2026-01-02", "purchase_amount": "12.30"})
        history = HistoryRecord.query.filter_by(item_id=item["id"], record_type="PURCHASE").one()
        self.assertEqual(history.occurred_at.date(), dt.date(2026, 1, 2))
        self.assertEqual(float(history.amount), 12.3)
        result = self.call("POST", "/ai/entry/confirm", 201,
                           {"draft_id": self.draft(), "payload": {"name": "ai-dated",
                            "purchase_date": "2026-02-03", "purchase_amount": "10"}})
        history = HistoryRecord.query.filter_by(item_id=result["item_id"], record_type="PURCHASE").one()
        self.assertEqual(history.occurred_at.date(), dt.date(2026, 2, 3))

    def preview_backup(self, data, expected=200):
        response = self.http.post("/api/v1/backup/import/preview", headers=self.headers,
                                  data={"file": (io.BytesIO(json.dumps(data).encode()), "backup.json")})
        self.assertEqual(response.status_code, expected, response.get_json())
        return response.get_json().get("data")

    def test_backup_rejects_invalid_rows_before_writes(self):
        for data in ({"items": [3]}, {"items": "bad"},
                     {"items": [{"id": 1, "name": "bad", "quantity": 1.5}]},
                     {"items": [{"id": 1, "name": "bad", "purchase_amount": "NaN"}]},
                     {"items": [{"id": 1, "name": "bad", "category_id": 999}]},
                     {"history": [{"id": 1, "title": "bad", "record_type": "PURCHASE",
                                   "occurred_at": "2026-01-02", "item_id": 999}]}):
            self.preview_backup({"version": "v1", **data}, 400)
        self.assertEqual(Item.query.count(), 0)
        self.assertEqual(BackupRecord.query.count(), 0)

    def test_backup_zero_skip_overwrite_and_confirm(self):
        own = self.call("POST", "/items", 201, {"name": "original", "quantity": 4})
        backup = {"version": "v1", "family_id": self.space.id, "items": [
            {"id": own["id"], "name": "changed", "quantity": 0,
             "purchase_date": "2026-01-02", "is_consumable": False}]}
        preview = self.preview_backup(backup)
        self.assertEqual(preview["conflicts"]["items"], [own["id"]])
        token = preview["upload_token"]
        self.call("POST", "/backup/import/apply", 409, {"upload_token": token})
        self.call("POST", "/backup/import/apply", 409,
                  {"upload_token": token, "confirm": True, "conflict_strategy": "overwrite"})
        result = self.call("POST", "/backup/import/apply", payload={"upload_token": token, "confirm": True})
        self.assertEqual(result["skipped"]["items"], 1)
        self.assertEqual(db.session.get(Item, own["id"]).name, "original")
        token = self.preview_backup(backup)["upload_token"]
        self.call("POST", "/backup/import/apply", payload={"upload_token": token, "confirm": True,
                  "conflict_strategy": "overwrite", "overwrite_confirmed": True})
        updated = db.session.get(Item, own["id"])
        self.assertEqual(updated.quantity, 0)
        self.assertEqual(updated.purchase_date, dt.date(2026, 1, 2))

    def test_backup_atomic_audit_failure_and_cleanup_failure(self):
        preview = self.preview_backup({"version": "v1", "items": [{"id": 50, "name": "atomic"}]})
        token = preview["upload_token"]
        with patch("app.api.backup.OperationLog", side_effect=RuntimeError("simulated audit failure")):
            self.call("POST", "/backup/import/apply", 500, {"upload_token": token, "confirm": True})
        self.assertEqual(Item.query.count(), 0)
        self.assertEqual(BackupRecord.query.count(), 0)
        from app.api.backup import _import_tokens
        self.assertIn(token, _import_tokens)
        with patch("app.api.backup.os.remove", side_effect=OSError("simulated cleanup failure")):
            self.call("POST", "/backup/import/apply", payload={"upload_token": token, "confirm": True})
        self.assertEqual(Item.query.count(), 1)
        self.assertEqual(BackupRecord.query.count(), 1)
        self.assertEqual(OperationLog.query.filter_by(action="IMPORT").count(), 1)
        self.assertNotIn(token, _import_tokens)

    def test_backup_export_download_and_scopes(self):
        self.call("POST", "/items", 201, {"name": "exported"})
        for scope in ("all", "items", "todos", "history"):
            result = self.call("POST", "/backup/export", 201, {"scope": scope})
            token = result["download_token"]
            response = self.http.get(f"/api/v1/backup/download/{token}")
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.data)
            self.preview_backup(data)
            self.http.get(f"/api/v1/backup/download/{token}").close()
            self.assertEqual(self.http.get(f"/api/v1/backup/download/{token}").status_code, 404)
            response.close()

    def test_backup_category_parent_mapping(self):
        backup = {"version": "v1", "item_categories": [
            {"id": 90, "name": "parent", "family_id": 999},
            {"id": 91, "name": "child", "family_id": 999, "parent_id": 90}],
            "items": [{"id": 98, "name": "categorized", "category_id": 91, "quantity": 0}]}
        preview = self.preview_backup(backup)
        result = self.call("POST", "/backup/import/apply",
                           payload={"upload_token": preview["upload_token"], "confirm": True})
        child = ItemCategory.query.filter_by(family_id=self.space.id, name="child").one()
        parent = ItemCategory.query.filter_by(family_id=self.space.id, name="parent").one()
        self.assertEqual(child.parent_id, parent.id)
        item = Item.query.filter_by(family_id=self.space.id, name="categorized").one()
        self.assertEqual(item.category_id, child.id)
        self.assertEqual(item.quantity, 0)
        self.assertEqual(result["id_map"]["items"]["98"], item.id)

    def test_backup_roundtrip(self):
        from app.api.backup import _export_space_data
        space = self.other_space
        # 业务数据
        item = Item(family_id=space.id, name="test item", quantity=3, is_consumable=False)
        todo = Todo(family_id=space.id, title="test todo", due_at=dt.datetime.now() + dt.timedelta(days=1))
        db.session.add_all([item, todo])
        db.session.flush()
        history = HistoryRecord(family_id=space.id, record_type="PURCHASE", title="buy", amount=99.9,
                                occurred_at=dt.datetime.now(), item_id=item.id, todo_id=todo.id)
        reminder = Reminder(family_id=space.id, business_type="ITEM", business_id=item.id,
                            reminder_type="ITEM_EXPIRY", title="expiry", remind_at=dt.datetime.now() + dt.timedelta(days=7))
        config = ReminderConfig(family_id=space.id, reminder_type="ITEM_EXPIRY", lead_days=3)
        db.session.add_all([item, todo, history, reminder, config])
        db.session.commit()
        backup = _export_space_data(space.id)
        response = self.http.post("/api/v1/backup/import/preview", headers=self.headers,
                                  data={"file": (io.BytesIO(json.dumps(backup).encode()), "backup.json")})
        self.assertEqual(response.status_code, 200, response.get_json())
        preview = response.get_json()["data"]
        apply = self.call("POST", "/backup/import/apply", payload={"upload_token": preview["upload_token"], "confirm": True})
        self.assertEqual(apply["imported"]["items"], 1)
        self.assertEqual(apply["imported"]["todos"], 1)
        self.assertEqual(apply["imported"]["history"], 1)
        self.assertEqual(apply["imported"]["reminders"], 1)
        self.assertEqual(apply["imported"]["reminder_configs"], 1)
        # 导入后确认数据
        item2 = Item.query.filter_by(family_id=self.space.id, name="test item").one()
        self.assertIsNotNone(item2)
        self.assertEqual(item2.quantity, 3)
        todo2 = Todo.query.filter_by(family_id=self.space.id, title="test todo").one()
        self.assertIsNotNone(todo2)
        reminder2 = Reminder.query.filter_by(family_id=self.space.id, business_type="ITEM", business_id=item2.id).one()
        self.assertIsNotNone(reminder2)
        config2 = ReminderConfig.query.filter_by(family_id=self.space.id, reminder_type="ITEM_EXPIRY").one()
        self.assertIsNotNone(config2)
        # 重新导出对比
        reexport_data = _export_space_data(self.space.id)
        self.assertEqual(len(reexport_data["items"]), 1)
        self.assertEqual(reexport_data["items"][0]["quantity"], 3)
        self.assertEqual(len(reexport_data["reminders"]), 1)
        self.assertEqual(reexport_data["reminders"][0]["title"], "expiry")
        self.assertEqual(len(reexport_data["reminder_configs"]), 1)
        restored_history = HistoryRecord.query.filter_by(family_id=self.space.id).one()
        self.assertEqual(restored_history.item_id, item2.id)
        self.assertEqual(restored_history.todo_id, todo2.id)
        self.assertNotEqual(item2.id, item.id)
        self.assertEqual(Item.query.filter_by(family_id=self.other_space.id).count(), 1)

    def test_item_update_syncs_purchase_history_and_barcode(self):
        item = self.call("POST", "/items", 201, {
            "name": "milk", "purchase_date": "2026-01-02", "purchase_amount": "12.50",
            "barcode": "S6-B1"})
        other = self.call("POST", "/items", 201, {"name": "other", "barcode": "S6-B2"})
        self.call("PATCH", f"/items/{item['id']}", 409, {"barcode": "S6-B2"})
        self.call("PATCH", f"/items/{item['id']}",
                  payload={"purchase_amount": "99.90", "purchase_date": "2026-02-03"})
        history = HistoryRecord.query.filter_by(item_id=item["id"], record_type="PURCHASE").one()
        self.assertEqual(float(history.amount), 99.9)
        self.assertEqual(history.occurred_at.date(), dt.date(2026, 2, 3))
        self.assertEqual(history.title, "购入物品「milk」")
        self.call("PATCH", f"/items/{item['id']}", payload={"name": "new milk"})
        self.assertEqual(history.title, "购入物品「new milk」")
        self.call("PATCH", f"/items/{other['id']}",
                  payload={"purchase_date": "2026-03-04", "purchase_amount": "5"})
        created = HistoryRecord.query.filter_by(item_id=other["id"], record_type="PURCHASE").one()
        self.assertEqual(float(created.amount), 5.0)
        self.call("PATCH", f"/items/{item['id']}",
                  payload={"purchase_amount": None, "purchase_date": None})
        self.assertEqual(HistoryRecord.query.filter_by(
            item_id=item["id"], record_type="PURCHASE", deleted_at=None).count(), 0)

    def test_consumable_cycle_autocomputes_next_replace_and_reminder(self):
        item = self.call("POST", "/items", 201, {
            "name": "consumable", "is_consumable": True, "replacement_cycle_days": 7,
            "purchase_date": (dt.date.today() - dt.timedelta(days=1)).isoformat()})
        row = db.session.get(Item, item["id"])
        self.assertEqual(row.next_replace_date, dt.date.today() + dt.timedelta(days=6))
        self.assertEqual(Reminder.query.filter_by(business_type="ITEM", business_id=item["id"],
                                                  reminder_type="CONSUMABLE_REPLACE").count(), 1)
        self.call("PATCH", f"/items/{item['id']}", payload={"replacement_cycle_days": 10})
        db.session.refresh(row)
        self.assertEqual(row.next_replace_date, dt.date.today() + dt.timedelta(days=9))
        self.call("PATCH", f"/items/{item['id']}", payload={"is_consumable": False})
        db.session.refresh(row)
        self.assertIsNone(row.next_replace_date)
        self.assertEqual(Reminder.query.filter_by(business_type="ITEM", business_id=item["id"],
                                                  reminder_type="CONSUMABLE_REPLACE",
                                                  status="PENDING").count(), 0)

    def test_todo_patch_status_transition_and_reminder_config(self):
        due = dt.datetime.now() + dt.timedelta(hours=5)
        todo = self.call("POST", "/todos", 201, {"title": "t1", "due_at": due.isoformat()})
        tid = todo["id"]
        self.assertEqual(Reminder.query.filter_by(business_type="TODO", business_id=tid,
                                                  status="PENDING").count(), 1)
        self.call("PATCH", f"/todos/{tid}", payload={"status": "COMPLETED"})
        row = db.session.get(Todo, tid)
        self.assertEqual(row.status, "COMPLETED")
        self.assertIsNotNone(row.completed_at)
        self.assertEqual(HistoryRecord.query.filter_by(todo_id=tid, record_type="TODO_COMPLETE").count(), 1)
        self.assertEqual(Reminder.query.filter_by(business_id=tid, status="PENDING").count(), 0)
        self.call("PATCH", f"/todos/{tid}/complete", payload={"status": "COMPLETED"})
        self.assertEqual(HistoryRecord.query.filter_by(todo_id=tid, record_type="TODO_COMPLETE").count(), 1)
        self.call("PATCH", f"/todos/{tid}/complete", payload={"status": "CANCELLED"})
        self.assertEqual(Reminder.query.filter_by(business_id=tid, status="PENDING").count(), 0)
        self.call("PATCH", f"/todos/{tid}", payload={"status": "PENDING"})
        self.assertEqual(Reminder.query.filter_by(business_id=tid, status="PENDING").count(), 1)
        self.call("PATCH", "/reminders/config", payload={"items": [
            {"reminder_type": "TODO_DUE", "lead_days": 1, "enabled": False}]})
        todo2 = self.call("POST", "/todos", 201, {"title": "t2", "due_at": due.isoformat()})
        self.assertEqual(Reminder.query.filter_by(business_id=todo2["id"]).count(), 0)

    def test_admin_input_validation_and_role_protection(self):
        headers = {"Authorization": "Bearer " + issue_tokens(self.admin)["access_token"]}
        self.call("POST", "/admin/backup/cleanup", 422,
                  {"target": "bogus", "days": "x", "confirm": True}, headers=headers)
        self.call("POST", "/admin/backup/cleanup", 422,
                  {"target": "log", "days": "x", "confirm": True}, headers=headers)
        self.call("POST", "/admin/backup/cleanup", 422,
                  {"target": "log", "days": 1, "confirm": False}, headers=headers)
        self.call("POST", "/admin/categories", 422,
                  {"name": "bad-sort", "sort_order": "x"}, headers=headers)
        self.call("POST", "/admin/notices", 422,
                  {"title": {"bad": 1}, "content": "c"}, headers=headers)
        self.call("PATCH", f"/admin/users/{self.admin.id}/status", 422,
                  {"status": "DISABLED"}, headers=headers)
        self.call("POST", f"/admin/users/{self.admin.id}/reset-password", 422, {}, headers=headers)
        self.call("PATCH", "/users/me", 422, {"nickname": {"bad": 1}})

    def test_expired_notice_detail_not_found(self):
        ann = Announcement(title="expired", content="x", status="PUBLISHED",
                           published_at=dt.datetime.now() - dt.timedelta(days=2),
                           expires_at=dt.datetime.now() - dt.timedelta(days=1))
        db.session.add(ann)
        db.session.commit()
        self.call("GET", f"/notices/{ann.id}", 404)

    def test_reminder_level_filter_matches_derived_level(self):
        now = dt.datetime.now()
        overdue = Reminder(family_id=self.space.id, business_type="TODO", business_id=1,
                           reminder_type="TODO_DUE", title="overdue", remind_at=now,
                           next_remind_at=now - dt.timedelta(hours=1), status="SENT")
        upcoming = Reminder(family_id=self.space.id, business_type="TODO", business_id=2,
                            reminder_type="TODO_DUE", title="upcoming", remind_at=now,
                            next_remind_at=now + dt.timedelta(days=1), status="SENT")
        db.session.add_all([overdue, upcoming])
        db.session.commit()
        over = self.call("GET", "/reminders?level=OVERDUE")
        up = self.call("GET", "/reminders?level=UPCOMING")
        self.assertEqual([r["id"] for r in over["list"]], [overdue.id])
        self.assertEqual([r["id"] for r in up["list"]], [upcoming.id])
        self.assertEqual(over["list"][0]["level"], "OVERDUE")
        self.assertEqual(up["list"][0]["level"], "UPCOMING")

    def test_overview_expense_excludes_next_month(self):
        today = dt.date.today()
        current = dt.datetime.combine(today.replace(day=1), dt.time(12, 0))
        next_month = (today.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        nxt = dt.datetime.combine(next_month, dt.time(12, 0))
        db.session.add_all([
            HistoryRecord(family_id=self.space.id, record_type="PURCHASE", title="cur",
                          amount=10, occurred_at=current),
            HistoryRecord(family_id=self.space.id, record_type="PURCHASE", title="next",
                          amount=100, occurred_at=nxt),
        ])
        db.session.commit()
        data = self.call("GET", "/stats/overview")
        self.assertEqual(data["month_expense"], 10.0)

    def test_role_and_space_isolation(self):
        headers = {"Authorization": "Bearer " + issue_tokens(self.admin)["access_token"]}
        self.call("GET", "/items", 403, headers=headers)
        other_item = Item(family_id=self.other_space.id, name="private")
        db.session.add(other_item)
        db.session.commit()
        self.call("GET", f"/items/{other_item.id}", 404)
        self.call("GET", "/admin/overview", 403)


if __name__ == "__main__":
    unittest.main(verbosity=2)
