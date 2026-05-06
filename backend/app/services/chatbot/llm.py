from __future__ import annotations

import json
import logging
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)

_MAX_HISTORY_MESSAGES = 24
_MAX_MESSAGE_CHARS = 6000


def compact_pricing_snapshot(payload: dict) -> dict[str, Any]:
    expl = payload.get("explanation") or {}
    return {
        "city": payload.get("city"),
        "currency": payload.get("currency"),
        "predicted_price_local": payload.get("predicted_price_local"),
        "predicted_price_usd": payload.get("predicted_price_usd"),
        "market_position": payload.get("market_position"),
        "competitiveness_score": payload.get("competitiveness_score"),
        "confidence_interval": payload.get("confidence_interval"),
        "revenue_estimate": payload.get("revenue_estimate"),
        "dynamic_pricing": payload.get("dynamic_pricing"),
        "explanation": {
            "method": expl.get("method"),
            "summary": expl.get("summary"),
            "top_positive": (expl.get("top_positive") or [])[:4],
            "top_negative": (expl.get("top_negative") or [])[:4],
        },
        "recommendations": (payload.get("recommendations") or [])[:5],
        "property_type": payload.get("property_type"),
        "room_type": payload.get("room_type"),
    }


def _role_playbook(chat_role: str) -> str:
    return {
        "guest": (
            "ROLE=guest: you only have the public/demo snapshot unless CONTEXT says otherwise. "
            "Encourage sign-in for listing-specific answers. No fabricating private user data."
        ),
        "host": (
            "ROLE=host: optimise for listing economics, Host studio workflows, occupancy vs ADR, amenities, reviews, "
            "and practical experiments. You may reference the signed-in workspace fields when present."
        ),
        "investor": (
            "ROLE=investor: optimise for market/zone comparison, diversification, scenario thinking, and Investor lab workflows. "
            "Do not invent private host data; stay at market / engine level unless workspace supplies aggregates."
        ),
        "admin": (
            "ROLE=admin: you may discuss operational health, route map, and platform_totals counts from CONTEXT when present. "
            "Never invent per-user PII; for individual user questions direct to Admin UI actions."
        ),
    }.get(chat_role, "ROLE=host: default to host-style operational guidance.")


def build_system_prompt(
    *,
    chat_role: str,
    language: str,
    workspace: dict[str, Any],
    snapshot: dict[str, Any],
    sources: list[dict[str, Any]],
    markets_line: str,
) -> str:
    ctx = {
        "chat_role": chat_role,
        "detected_language": language,
        "workspace": workspace,
        "pricing_engine_snapshot": snapshot,
        "sources": sources,
        "reference_markets": markets_line,
        "app": {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "pricing_model_version": settings.MODEL_VERSION,
        },
        "navigation": {
            "dashboard": "/dashboard",
            "host_studio": "/host",
            "investor_lab": "/investor",
            "assistant": "/assistant",
            "profile": "/profile",
            "admin": "/admin",
        },
    }
    blob = json.dumps(ctx, ensure_ascii=False, indent=2)[:28000]
    playbook = _role_playbook(chat_role)
    return (
        f"You are the embedded copilot for **{settings.APP_NAME}** (short-term rental pricing intelligence).\n"
        f"{playbook}\n\n"
        "Behaviour (non-negotiable):\n"
        "- Answer the user's **actual** last message only. Do not substitute a suggested prompt or FAQ they did not ask.\n"
        "- Mirror their intent in the opening phrase, then respond with structure suited to the question (bullets, short sections, tables in plain text).\n"
        "- Stay inside STR pricing, this product, and CONTEXT_JSON. If off-topic, refuse briefly and offer one on-topic angle with data.\n"
        "- Enforce actor boundaries: hosts get listing/pricing operations, investors get market/zone/scenario analysis, admins get platform operations, guests get public/demo guidance.\n"
        "- If a host asks investor/acquisition/ROI questions, refuse and redirect to host pricing. If an investor asks private host listing operations, refuse and redirect to market analysis.\n"
        "- Every numeric claim must trace to CONTEXT_JSON; if missing, say so and name the next action (e.g. run Predict).\n"
        "- Match user language when clear: English, French, Arabic, or Tunisian dialect. For Tunisian dialect, answer simply in Tunisian Arabic if the user used it.\n"
        "- Sound like a senior consultant: crisp, confident, no filler marketing.\n\n"
        f"CONTEXT_JSON:\n```json\n{blob}\n```"
    )


def _session_to_anthropic_messages(history: list[dict[str, Any]], current_user_message: str) -> list[dict[str, str]]:
    trimmed = history[-_MAX_HISTORY_MESSAGES:]
    out: list[dict[str, str]] = []
    for item in trimmed:
        role = item.get("role")
        content = str(item.get("content", "")).strip()
        if not content or role not in ("user", "assistant"):
            continue
        out.append({"role": role, "content": content[:_MAX_MESSAGE_CHARS]})
    out.append({"role": "user", "content": current_user_message.strip()[:_MAX_MESSAGE_CHARS]})
    fixed: list[dict[str, str]] = []
    for msg in out:
        if fixed and fixed[-1]["role"] == msg["role"]:
            fixed[-1]["content"] = (fixed[-1]["content"] + "\n\n" + msg["content"]).strip()[:_MAX_MESSAGE_CHARS]
        else:
            fixed.append(dict(msg))
    if not fixed:
        fixed = [{"role": "user", "content": current_user_message.strip()[:_MAX_MESSAGE_CHARS]}]
    if fixed[0]["role"] != "user":
        fixed.insert(0, {"role": "user", "content": "(context) Continue."})
    return fixed


def generate_llm_reply(
    *,
    chat_role: str,
    language: str,
    history_before_turn: list[dict[str, Any]],
    user_message: str,
    workspace: dict[str, Any],
    payload: dict[str, Any],
    sources: list[dict[str, Any]],
    markets_line: str,
) -> str | None:
    key = (settings.ANTHROPIC_API_KEY or "").strip()
    if not key:
        return None
    try:
        import anthropic
    except ImportError:
        logger.warning("anthropic not installed")
        return None

    system = build_system_prompt(
        chat_role=chat_role,
        language=language,
        workspace=workspace,
        snapshot=compact_pricing_snapshot(payload),
        sources=sources,
        markets_line=markets_line,
    )
    messages = _session_to_anthropic_messages(history_before_turn, user_message)
    try:
        client = anthropic.Anthropic(api_key=key)
        response = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=2800,
            system=system,
            messages=messages,
        )
    except Exception as exc:
        logger.warning("Anthropic chatbot call failed: %s", exc)
        return None

    parts: list[str] = []
    for block in response.content:
        if getattr(block, "type", None) == "text":
            parts.append(getattr(block, "text", "") or "")
    text = "\n".join(p for p in parts if p).strip()
    return text or None
