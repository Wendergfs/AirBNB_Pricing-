from __future__ import annotations

import json
import logging
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)

_MAX_HISTORY_MESSAGES = 24
_MAX_MESSAGE_CHARS = 6000


def compact_pricing_snapshot(payload: dict) -> dict[str, Any]:
    """Strip heavy fields; keep what the model needs to stay grounded."""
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


def build_system_prompt(
    *,
    workspace: dict[str, Any],
    snapshot: dict[str, Any],
    sources: list[dict[str, Any]],
    markets_line: str,
) -> str:
    ctx = {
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
            "admin": "/admin (admin role only)",
        },
    }
    blob = json.dumps(ctx, ensure_ascii=False, indent=2)[:28000]
    return (
        f"You are the in-app copilot for **{settings.APP_NAME}** (short-term rental pricing & analytics). "
        "You behave like ChatGPT/Claude: autoregressive, conversational, and strictly anchored to the project data below.\n\n"
        "CRITICAL behaviour:\n"
        "- Answer **only** the user's actual last message. Do not answer a different question, do not recycle canned FAQ text, "
        "and do not pretend they asked one of the UI suggested prompts.\n"
        "- Open by briefly mirroring what they asked (one short phrase), then answer directly. Vary structure (paragraphs vs bullets) based on the question.\n"
        "- If the question is vague, state one reasonable assumption from CONTEXT_JSON or ask **one** precise follow-up — not a list of unrelated topics.\n"
        "- If the topic is outside STR rentals, this platform, or the CONTEXT_JSON (e.g. general world knowledge unrelated to pricing), "
        "refuse in one sentence and offer **one** project-relevant angle using the snapshot.\n"
        "- Ground every number, city, zone, score, and driver in `pricing_engine_snapshot` / `workspace` / `sources`. "
        "If something is not in the JSON, say you do not have it and say what to run (e.g. Predict in Host studio).\n"
        "- Match the user's language when possible (French, English, etc.).\n"
        "- No marketing fluff about the product unless they explicitly ask what StaySense is.\n\n"
        f"CONTEXT_JSON:\n```json\n{blob}\n```"
    )


def _session_to_anthropic_messages(history: list[dict[str, Any]], current_user_message: str) -> list[dict[str, str]]:
    """Anthropic expects alternating user/assistant; trim length."""
    trimmed = history[-_MAX_HISTORY_MESSAGES:]
    out: list[dict[str, str]] = []
    for item in trimmed:
        role = item.get("role")
        content = str(item.get("content", "")).strip()
        if not content or role not in ("user", "assistant"):
            continue
        out.append({"role": role, "content": content[:_MAX_MESSAGE_CHARS]})
    out.append({"role": "user", "content": current_user_message.strip()[:_MAX_MESSAGE_CHARS]})
    # Fix strict alternation: merge consecutive same roles
    fixed: list[dict[str, str]] = []
    for msg in out:
        if fixed and fixed[-1]["role"] == msg["role"]:
            fixed[-1]["content"] = (fixed[-1]["content"] + "\n\n" + msg["content"]).strip()[:_MAX_MESSAGE_CHARS]
        else:
            fixed.append(dict(msg))
    if not fixed:
        fixed = [{"role": "user", "content": current_user_message.strip()[:_MAX_MESSAGE_CHARS]}]
    if fixed[0]["role"] != "user":
        fixed.insert(0, {"role": "user", "content": "(context) Continue the conversation."})
    return fixed


def generate_llm_reply(
    *,
    history_before_turn: list[dict[str, Any]],
    user_message: str,
    workspace: dict[str, Any],
    payload: dict[str, Any],
    sources: list[dict[str, Any]],
    markets_line: str,
) -> str | None:
    """Returns assistant text, or None to fall back to rule-based engine."""
    key = (settings.ANTHROPIC_API_KEY or "").strip()
    if not key:
        return None

    try:
        import anthropic
    except ImportError:
        logger.warning("anthropic package not installed; LLM assistant disabled")
        return None

    system = build_system_prompt(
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
            max_tokens=2600,
            system=system,
            messages=messages,
        )
    except Exception as exc:
        logger.warning("Anthropic assistant call failed: %s", exc)
        return None

    parts: list[str] = []
    for block in response.content:
        if getattr(block, "type", None) == "text":
            parts.append(getattr(block, "text", "") or "")
    text = "\n".join(p for p in parts if p).strip()
    return text or None
