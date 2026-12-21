"""AI 模块【04分册2.9/2.10】：智能问答 + 两阶段辅助录入（P1-2 统一路径 /ai/entry/confirm）。

问答（F07）：POST /ai/chat、会话列表/消息/删除（Q12 按用户隔离）。
录入（F08）：POST /ai/parse（只产出草稿，不写业务表）→ POST /ai/entry/confirm（确认后入库）。

【交互裁决】前端页面流程为"解析 → 填入表单 → 用户逐项修改 → 统一保存"：
- 页面解析后仅把字段填入新增表单，由普通创建接口（/items、/todos）统一入库，
  并以 source=AI 标记来源；用户点击最终保存前不会创建任何业务数据。
- /ai/entry/confirm 保留为程序化两阶段入库路径（归属/TTL/必填二次校验）。

草稿（AiCaptureDraft）生命周期：
- parse 成功即落库，status=PENDING，expires_at=当前时间+30分钟；
- 每次 parse 惰性清理：将本人已过期的 PENDING 草稿批量置为 EXPIRED；
- 状态机：PENDING →（confirm 成功）CONFIRMED /（超时）EXPIRED；记录留档不物理删除。
"""
import datetime
import json
import math
import uuid

from flask import Blueprint, current_app, g, request

from app.common.auth import user_required
from app.common.response import (BizError, json_object, ok, paginate_query,
                                 parse_boolean, parse_integer)
from app.extensions import db
from app.models import (AiCaptureDraft, AiChatMessage, AiChatSession, Item, ItemCategory,
                        Todo, TodoCategory)
from app.services.ai_service import (CHAT_SYSTEM_PROMPT, PARSE_SYSTEM_PROMPT,
                                     PROMPT_VERSION, build_chat_context, chat_fallback_answer,
                                     client, item_form_schema, safe_parse_json,
                                     todo_form_schema)
from app.services.reminder_service import generate_item_reminders, generate_todo_reminder

bp = Blueprint("ai", __name__)

# 进程内限流：每用户每分钟 10 次 AI 请求【04分册3.3，P2-5 不用 Redis】
_user_rate = {}


def _rate_limit(user_id, limit=10):
    now = datetime.datetime.now().timestamp()
    window = _user_rate.setdefault(user_id, [])
    _user_rate[user_id] = [t for t in window if now - t < 60]
    if len(_user_rate[user_id]) >= limit:
        raise BizError("AI_RATE_LIMITED")
    _user_rate[user_id].append(now)


def _get_or_create_session(session_id=None, title=None):
    """读取/创建会话，强制 user_id 归属校验（Q12）"""
    if session_id:
        session = db.session.get(AiChatSession, parse_integer(session_id, "conversation_id", 1))
        if (session is None or session.user_id != g.current_user.id
                or session.family_id != g.family_id or session.deleted_at is not None
                or session.status != "ACTIVE"):
            raise BizError("NOT_FOUND", "会话不存在")
        return session
    session = AiChatSession(family_id=g.family_id, user_id=g.current_user.id,
                            title=(title or "新会话")[:200],
                            model=current_app.config["DEEPSEEK_MODEL"])
    db.session.add(session)
    db.session.flush()
    return session


def _recent_messages(session, limit=6):
    """最近 4~6 轮对话作为上下文摘要【04分册3.1.1-②】"""
    rows = (AiChatMessage.query.filter_by(session_id=session.id, deleted_at=None)
            .order_by(AiChatMessage.created_at.desc()).limit(limit).all())
    return [{"role": m.role if m.role != "SYSTEM" else "assistant", "content": m.content}
            for m in reversed(rows)]


# ==================== F07 AI 智能问答 ====================

@bp.post("/chat")
@user_required
def chat():
    _rate_limit(g.current_user.id)
    data = json_object()
    question = data.get("question") or ""
    if not isinstance(question, str):
        raise BizError("VALIDATION_FAILED", "问题必须为文本")
    question = question.strip()
    if not question or len(question) > 500:
        raise BizError("VALIDATION_FAILED", "问题长度需为 1-500 字符")
    session_id = data.get("conversation_id")

    session = _get_or_create_session(session_id, title=question[:50])
    trace_id = uuid.uuid4().hex[:32]

    # 用户消息入库
    user_msg = AiChatMessage(session_id=session.id, role="USER", content=question,
                             trace_id=trace_id, prompt_version=PROMPT_VERSION)
    db.session.add(user_msg)
    db.session.flush()

    fallback = False
    answer = None
    sources = []
    latency_ms = None

    def _finish(session, answer, sources, fallback, latency_ms):
        """兜底/成功路径统一持久化助手消息（用户消息已在上方入库）"""
        assistant_msg = AiChatMessage(session_id=session.id, role="ASSISTANT",
                                      content=answer, latency_ms=latency_ms,
                                      reference_json={"sources": sources},
                                      trace_id=trace_id, prompt_version=PROMPT_VERSION)
        db.session.add(assistant_msg)
        session.last_message_at = datetime.datetime.now()
        if not session.title or session.title == "新会话":
            session.title = question[:50]
        db.session.commit()
        return assistant_msg

    if not client.configured:
        # 无 Key 优雅降级：不调模型，返回兜底文案【04分册3.1.5-1】
        answer, _ = chat_fallback_answer(question)
        assistant_msg = _finish(session, answer, [], True, 0)
        return ok({"answer": answer, "sources": [], "fallback": True,
                   "conversation_id": session.id, "message_id": assistant_msg.id,
                   "trace_id": trace_id})

    try:
        started = datetime.datetime.now()
        context = build_chat_context(g.family_id, question)
        history_msgs = _recent_messages(session)
        context_json = json.dumps(context, ensure_ascii=False)
        summary = "\n".join(f"{m['role']}: {m['content'][:100]}" for m in history_msgs[-6:])
        user_prompt = (f"当前时间：{datetime.datetime.now().isoformat()}\n"
                       f"<上下文>\n{context_json}\n</上下文>\n"
                       f"<历史对话摘要>\n{summary}\n</历史对话摘要>\n"
                       f"<问题>\n{question}\n</问题>")
        result = client.chat(
            [{"role": "system", "content": CHAT_SYSTEM_PROMPT},
             {"role": "user", "content": user_prompt}],
            temperature=0.2, max_tokens=800)
        latency_ms = int((datetime.datetime.now() - started).total_seconds() * 1000)
        answer = result["content"]

        # 解析来源标注 [来源: 物品#12, 待办#7]
        sources = _extract_sources(answer)
        # 来源 ID 必须存在于上下文，否则剔除并触发兜底【04分册3.1.5】
        answer, sources, fallback = _validate_sources(answer, sources, context)

        assistant_msg = AiChatMessage(
            session_id=session.id, role="ASSISTANT", content=answer,
            token_count=(result.get("input_tokens") or 0) + (result.get("output_tokens") or 0),
            latency_ms=latency_ms, reference_json={"sources": sources},
            trace_id=trace_id, prompt_version=PROMPT_VERSION)
        db.session.add(assistant_msg)
        session.model = current_app.config["DEEPSEEK_MODEL"]
        session.last_message_at = datetime.datetime.now()
        if not session.title or session.title == "新会话":
            session.title = question[:50]
        db.session.commit()
        return ok({
            "answer": answer,
            "sources": sources,
            "fallback": fallback,
            "conversation_id": session.id,
            "message_id": assistant_msg.id,
            "trace_id": trace_id,
        })
    except Exception:
        current_app.logger.exception("AI chat 调用失败，进入兜底流程")
        db.session.rollback()
        # 调用失败：重新加载会话，持久化兜底回复
        answer, _ = chat_fallback_answer(question)
        session = _get_or_create_session(session_id, title=question[:50])
        db.session.add(AiChatMessage(session_id=session.id, role="USER", content=question,
                                     trace_id=trace_id, prompt_version=PROMPT_VERSION))
        assistant_msg = _finish(session, answer, [], True, None)
        return ok({"answer": answer, "sources": [], "fallback": True,
                   "conversation_id": session.id, "message_id": assistant_msg.id,
                   "trace_id": trace_id})


def _extract_sources(answer):
    import re
    sources = []
    match = re.search(r"\[来源[:：]\s*(.+?)\]", answer or "")
    if match:
        for token in match.group(1).replace("，", ",").split(","):
            token = token.strip()
            m = re.match(r"(物品|待办|历史|提醒)#(\d+)", token)
            if m:
                type_map = {"物品": "item", "待办": "todo", "历史": "history", "提醒": "reminder"}
                sources.append({"type": type_map[m.group(1)], "id": int(m.group(2)),
                                "snippet": token})
    return sources


def _validate_sources(answer, sources, context):
    """来源 ID 必须存在于注入上下文【04分册3.1.3-输出约束】"""
    context_ids = {
        "item": {i["id"] for i in context.get("物品", [])},
        "todo": {t["id"] for t in context.get("待办", [])},
        "history": {h["id"] for h in context.get("历史", [])},
        "reminder": {r["id"] for r in context.get("提醒", [])},
    }
    valid = []
    for s in sources:
        if s["id"] in context_ids.get(s["type"], set()):
            valid.append(s)
    if sources and len(valid) < len(sources):
        # 存在编造来源：触发兜底
        answer = "抱歉，本次回答的依据存在异常，已终止返回。请重新提问或使用列表检索功能。"
        valid = []
        return answer, valid, True
    return answer, valid, False


@bp.get("/conversations")
@user_required
def list_conversations():
    args = request.args
    query = (AiChatSession.query
             .filter(AiChatSession.user_id == g.current_user.id,
                     AiChatSession.status == "ACTIVE", AiChatSession.deleted_at.is_(None))
             .order_by(AiChatSession.last_message_at.is_(None),
                      AiChatSession.last_message_at.desc()))
    return ok(paginate_query(query, args, lambda s: s.to_dict()))


@bp.get("/conversations/<int:session_id>/messages")
@user_required
def list_messages(session_id):
    session = db.session.get(AiChatSession, session_id)
    if (session is None or session.user_id != g.current_user.id
            or session.family_id != g.family_id or session.deleted_at is not None
            or session.status != "ACTIVE"):
        raise BizError("NOT_FOUND", "会话不存在")  # Q12 权限隔离
    query = (AiChatMessage.query.filter_by(session_id=session_id, deleted_at=None)
             .order_by(AiChatMessage.created_at.asc()))
    return ok(paginate_query(query, request.args, lambda m: m.to_dict()))


@bp.delete("/conversations/<int:session_id>")
@user_required
def delete_conversation(session_id):
    """删除本人会话及消息【Q12】"""
    session = db.session.get(AiChatSession, session_id)
    if (session is None or session.user_id != g.current_user.id
            or session.family_id != g.family_id or session.deleted_at is not None
            or session.status != "ACTIVE"):
        raise BizError("NOT_FOUND", "会话不存在")
    session.deleted_at = datetime.datetime.now()
    session.status = "DELETED"
    AiChatMessage.query.filter_by(session_id=session.id, deleted_at=None).update(
        {"deleted_at": session.deleted_at}, synchronize_session=False)
    db.session.commit()
    return ok(message="会话已删除")


# ==================== F08 AI 辅助录入（两阶段 Q2） ====================

@bp.post("/parse")
@user_required
def parse():
    """阶段一：自然语言 → 待确认表单草稿（绝不写业务表）"""
    _rate_limit(g.current_user.id)
    data = json_object()
    text = data.get("text") or ""
    if not isinstance(text, str):
        raise BizError("VALIDATION_FAILED", "输入必须为文本")
    text = text.strip()
    if not text or len(text) > 300:
        raise BizError("VALIDATION_FAILED", "输入长度需为 1-300 字符")
    expected = data.get("expected_type")  # item|todo|auto

    if not client.configured:
        raise BizError("AI_UNAVAILABLE", "AI 服务未配置（缺少 API Key），请手动录入")

    item_cats = [c.name for c in ItemCategory.query.filter(
        ItemCategory.status == "ACTIVE", ItemCategory.deleted_at.is_(None),
        db.or_(ItemCategory.family_id.is_(None), ItemCategory.family_id == g.family_id))
        .order_by(ItemCategory.sort_order).all()]
    todo_cats = [c.name for c in TodoCategory.query.filter_by(
        family_id=g.family_id, status="ACTIVE", deleted_at=None)
        .order_by(TodoCategory.sort_order).all()]

    user_prompt = (f"当前时间：{datetime.datetime.now().isoformat()}\n"
                   f"可选物品分类：{', '.join(item_cats) or '无'}\n"
                   f"可选待办分类：{', '.join(todo_cats) or '无'}\n"
                   f"可选优先级：LOW, MEDIUM, HIGH, URGENT\n"
                   f"用户输入：{text}")

    try:
        result = client.chat([{"role": "system", "content": PARSE_SYSTEM_PROMPT},
                              {"role": "user", "content": user_prompt}],
                             temperature=0.1, max_tokens=600)
        parsed = safe_parse_json(result["content"])
    except (RuntimeError, Exception):
        raise BizError("AI_UNAVAILABLE", "AI 服务调用失败，请稍后重试或手动录入")

    if not parsed or not isinstance(parsed, dict):
        # 温度 0 二次调用一次【04分册3.2.5-2】
        try:
            result = client.chat([{"role": "system", "content": PARSE_SYSTEM_PROMPT},
                                  {"role": "user", "content": user_prompt}],
                                 temperature=0, max_tokens=600)
            parsed = safe_parse_json(result["content"])
        except (RuntimeError, Exception):
            parsed = None
        if not isinstance(parsed, dict) or not parsed:
            raise BizError("AI_PARSE_FAILED", "未能识别内容，请手动录入")

    intent = parsed.get("intent")
    fields = parsed.get("fields") or {}
    # 兼容层：部分模型会输出 {"item": {...}, "todo": {...}} 顶层结构，而非标准 intent/fields
    if not fields and (parsed.get("item") or parsed.get("todo")):
        if expected in ("item", "todo"):
            intent = expected
        elif parsed.get("item"):
            intent = "item"
        elif parsed.get("todo"):
            intent = "todo"
        else:
            intent = "item"
        fields = parsed.get(intent) or {}
        # 将另一意图的建议并入 notes（如"买了X，记得补货"同时抽出物品与待办）
        other = "todo" if intent == "item" else "item"
        if parsed.get(other):
            extra_notes = parsed.get("notes") or ""
            other_fields = parsed.get(other)
            suggestion = (other_fields.get("content") or other_fields.get("title") or other_fields
                          if isinstance(other_fields, dict) else str(other_fields))
            parsed["notes"] = f"{extra_notes}（另识别到{other}建议：{suggestion}）".strip()
    if expected in ("item", "todo"):
        intent = expected
    if intent not in ("item", "todo"):
        intent = "item" if any(k in text for k in ("买", "放", "保质期", "保修", "瓶", "箱")) else "todo"

    # 归一化：分类名映射、日期解析、金额数值化
    fields = _normalize_fields(intent, fields, item_cats, todo_cats)
    confidence = _clamp_confidence(parsed.get("confidence"))
    missing = _missing_fields(intent, fields)

    schema = item_form_schema() if intent == "item" else todo_form_schema()
    target_type = "ITEM" if intent == "item" else "TODO"

    # 惰性过期清理：本人超时未确认的 PENDING 草稿批量置为 EXPIRED
    (AiCaptureDraft.query.filter_by(user_id=g.current_user.id, status="PENDING")
     .filter(AiCaptureDraft.expires_at.isnot(None),
             AiCaptureDraft.expires_at < datetime.datetime.now())
     .update({"status": "EXPIRED"}, synchronize_session=False))

    draft = AiCaptureDraft(
        family_id=g.family_id, user_id=g.current_user.id, target_type=target_type,
        form_type=intent, raw_text=text, suggested_json=fields,
        confidence=confidence, status="PENDING",
        expires_at=datetime.datetime.now() + datetime.timedelta(minutes=30))
    db.session.add(draft)
    db.session.commit()

    return ok({
        "draft_id": draft.id,
        "target_type": draft.target_type,
        "form_type": intent,
        "fields": fields,
        "field_meta": schema,
        "confidence": float(confidence) if confidence is not None else None,
        "missing_fields": missing,
        "notes": parsed.get("notes"),
        "expires_at": draft.expires_at.isoformat(),
    })


def _clamp_confidence(value):
    try:
        c = float(value)
        return round(max(0.0, min(1.0, c)), 2) if math.isfinite(c) else None
    except (TypeError, ValueError):
        return None


def _normalize_fields(intent, fields, item_cats, todo_cats):
    if not isinstance(fields, dict):
        raise BizError("AI_PARSE_FAILED", "AI 字段结构不正确，请重试或手动录入")
    fields = dict(fields)
    now = datetime.datetime.now()

    def parse_date(value):
        if not value:
            return None
        try:
            if isinstance(value, (int, float)):
                return None
            s = str(value).replace("/", "-")
            d = datetime.datetime.fromisoformat(s)
            if d.tzinfo:
                d = d.replace(tzinfo=None)
            return d.isoformat()
        except ValueError:
            return None

    if intent == "item":
        cat = fields.get("category")
        if cat and cat not in item_cats:
            # 模糊匹配
            matched = next((c for c in item_cats if str(cat) in c or c in str(cat)), None)
            fields["category"] = matched
        for key in ("purchase_date", "expiry_date", "warranty_end_date"):
            fields[key] = parse_date(fields.get(key))
        from app.api.items import _parse_amount
        try:
            amount = _parse_amount(fields.get("purchase_amount"), "purchase_amount")
            fields["purchase_amount"] = float(amount) if amount is not None else None
        except BizError:
            fields["purchase_amount"] = None
        try:
            fields["quantity"] = (parse_integer(fields["quantity"], "数量")
                                  if fields.get("quantity") is not None else None)
        except BizError:
            fields["quantity"] = None
        try:
            fields["is_consumable"] = (parse_boolean(fields["is_consumable"], "is_consumable")
                                       if fields.get("is_consumable") is not None else None)
        except BizError:
            fields["is_consumable"] = None
    else:
        cat = fields.get("category")
        if cat and cat not in todo_cats:
            matched = next((c for c in todo_cats if str(cat) in c or c in str(cat)), None)
            fields["category"] = matched
        fields["due_at"] = parse_date(fields.get("due_at"))
        if fields.get("priority") not in ("LOW", "MEDIUM", "HIGH", "URGENT"):
            fields["priority"] = None
    return fields


def _missing_fields(intent, fields):
    required = ["name"] if intent == "item" else ["title"]
    return [k for k in required if not fields.get(k)]


@bp.post("/entry/confirm")
@user_required
def confirm_entry():
    """阶段二：用户确认/编辑后入库（P1-2 统一路径）。二次校验归属/TTL/必填项。"""
    data = json_object()
    draft_id = data.get("draft_id")
    payload = data.get("payload")
    if not isinstance(payload, dict):
        raise BizError("VALIDATION_FAILED", "payload 必须为对象")
    if not draft_id:
        raise BizError("VALIDATION_FAILED", "缺少 draft_id")

    draft = db.session.get(AiCaptureDraft, parse_integer(draft_id, "draft_id", 1))
    # 归属校验（Q2/3.2.1）：draft 必须属于当前用户与当前空间
    if draft is None or draft.user_id != g.current_user.id or draft.family_id != g.family_id:
        raise BizError("NOT_FOUND", "草稿不存在")
    if draft.status != "PENDING":
        raise BizError("VALIDATION_FAILED", f"草稿状态为 {draft.status}，不能确认")
    if draft.expires_at and draft.expires_at < datetime.datetime.now():
        draft.status = "EXPIRED"
        db.session.commit()
        raise BizError("VALIDATION_FAILED", "草稿已过期，请重新解析")

    target = data.get("target") or draft.target_type.lower()
    if target != draft.target_type.lower():
        raise BizError("VALIDATION_FAILED", "target 必须与草稿类型一致")
    if target == "item":
        if not payload.get("name"):
            raise BizError("VALIDATION_FAILED", "物品名称不能为空", data={"missing_fields": ["name"]})
        cat_id = _map_item_category(payload.get("category"))
        from app.api.items import _apply_fields, validate_category, _sync_replace_schedule
        if "category_id" in payload:
            cat_id = validate_category(payload["category_id"])
        item = Item(family_id=g.family_id, category_id=cat_id, source="AI",
                    created_by=g.current_user.id, updated_by=g.current_user.id)
        # AI 草稿 fields 中未识别字段为 null：null 视为“未识别/不设置”，避免直接回传草稿导致类型校验 422。
        fields = {k: v for k, v in payload.items() if v is not None}
        # 草稿日期为 ISO datetime，物品表单/普通创建接口使用 YYYY-MM-DD。
        for key in ("purchase_date", "expiry_date", "warranty_start_date", "warranty_end_date",
                    "last_replaced_date", "next_replace_date"):
            value = fields.get(key)
            if isinstance(value, str) and "T" in value:
                try:
                    fields[key] = datetime.datetime.fromisoformat(value).date().isoformat()
                except ValueError:
                    raise BizError("VALIDATION_FAILED", f"{key} 日期格式不正确")
        _apply_fields(item, fields)
        _sync_replace_schedule(item, explicit_next=bool(fields.get("next_replace_date")))
        if item.barcode and Item.query.filter_by(family_id=g.family_id, barcode=item.barcode,
                                                 deleted_at=None).first():
            raise BizError("DUPLICATE", "同条码物品已存在")

        db.session.add(item)
        db.session.flush()
        from app.services.reminder_service import write_history
        if item.purchase_date or item.purchase_amount:
            write_history(g.family_id, "PURCHASE", f"购入物品「{item.name}」",
                          target_type="ITEM", target_id=item.id, item_id=item.id,
                          category_name=_item_cat_name_by_id(cat_id),
                          amount=item.purchase_amount, operator_id=g.current_user.id,
                          occurred_at=(datetime.datetime.combine(item.purchase_date, datetime.time.min)
                                       if item.purchase_date else None),
                          source="AI")
        generate_item_reminders(item, source="AI", created_by=g.current_user.id)
        draft.status = "CONFIRMED"
        draft.confirmed_payload_json = payload
        draft.related_item_id = item.id
        draft.confirmed_by = g.current_user.id
        draft.confirmed_at = datetime.datetime.now()
        db.session.commit()
        return ok({"target_type": "ITEM", "item_id": item.id,
                   "item": item.to_dict()}, message="物品已保存", http_status=201)

    elif target == "todo":
        if not payload.get("title"):
            raise BizError("VALIDATION_FAILED", "待办标题不能为空", data={"missing_fields": ["title"]})
        cat_id = _map_todo_category(payload.get("category"))
        from app.api.todos import _apply_fields, validate_category
        if "category_id" in payload:
            cat_id = validate_category(payload["category_id"])
        todo = Todo(family_id=g.family_id, category_id=cat_id, source="AI",
                    created_by=g.current_user.id, updated_by=g.current_user.id)
        # 同物品分支：过滤 AI 草稿中未识别的 null 字段（如 priority=null）。
        fields = {k: v for k, v in payload.items() if v is not None}
        _apply_fields(todo, fields)
        db.session.add(todo)
        db.session.flush()
        generate_todo_reminder(todo, source="AI", created_by=g.current_user.id)
        draft.status = "CONFIRMED"
        draft.confirmed_payload_json = payload
        draft.related_todo_id = todo.id
        draft.confirmed_by = g.current_user.id
        draft.confirmed_at = datetime.datetime.now()
        db.session.commit()
        return ok({"target_type": "TODO", "todo_id": todo.id,
                   "todo": todo.to_dict()}, message="待办已保存", http_status=201)

    raise BizError("VALIDATION_FAILED", "target 仅支持 item|todo")


def _map_item_category(name):
    if not name:
        return None
    cat = ItemCategory.query.filter(ItemCategory.name == str(name),
                                    ItemCategory.status == "ACTIVE",
                                    ItemCategory.deleted_at.is_(None),
                                    db.or_(ItemCategory.family_id.is_(None),
                                           ItemCategory.family_id == g.family_id)).first()
    return cat.id if cat else None


def _map_todo_category(name):
    if not name:
        return None
    cat = TodoCategory.query.filter_by(name=str(name), family_id=g.family_id,
                                       status="ACTIVE", deleted_at=None).first()
    return cat.id if cat else None


def _item_cat_name_by_id(cid):
    if not cid:
        return None
    c = db.session.get(ItemCategory, cid)
    return c.name if c else None
