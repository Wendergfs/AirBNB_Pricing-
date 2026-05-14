from __future__ import annotations

import json
import logging
from typing import Any

import httpx
import time

from app.core.config import settings

logger = logging.getLogger(__name__)

_MAX_HISTORY_MESSAGES = 24
_MAX_MESSAGE_CHARS = 3000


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
    blob = json.dumps(ctx, ensure_ascii=False, indent=2)[:8000]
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
        "- Investor responses: when chat_role is investor, always return a short structured reply: (A) one-line thesis with a simple confidence label (low/medium/high), (B) top 3 drivers affecting returns, (C) three immediate data checks or assumptions to validate, and (D) a single concrete next step (e.g., run Predict or request comps).\n\n"
        f"CONTEXT_JSON:\n```json\n{blob}\n```"
    )


def _normalize_image_data(image_data: str | None) -> str | None:
    if not image_data:
        return None
    value = image_data.strip()
    if "," in value and value.lower().startswith("data:"):
        return value.split(",", 1)[1].strip()
    return value


def _ollama_vision_reply(
    *,
    user_message: str,
    workspace: dict[str, Any],
    payload: dict[str, Any],
    image_data: str | None,
    image_name: str | None,
) -> str | None:
    model = (settings.OLLAMA_VISION_MODEL or "").strip()
    if not model:
        return None

    clean_image = _normalize_image_data(image_data)
    if not clean_image:
        return None

    snapshot = compact_pricing_snapshot(payload)
    prompt = (
        "You are analyzing a user-uploaded image for Staylytics AI, an Airbnb / short-term-rental market intelligence platform.\n"
        "Analyze only what is visually supported. Do not invent exact location, price, size, or hidden amenities.\n\n"
        f"Image file: {image_name or 'uploaded image'}\n"
        f"User question: {user_message}\n"
        f"Workspace context: {json.dumps(workspace, ensure_ascii=False)[:4000]}\n"
        f"Pricing context: {json.dumps(snapshot, ensure_ascii=False)[:4000]}\n\n"
        "Return a concise investment/listing analysis with:\n"
        "1. Visual quality and guest appeal\n"
        "2. Visible strengths\n"
        "3. Visible risks or missing proof\n"
        "4. Pricing / occupancy implications\n"
        "5. Concrete improvements before publishing the listing\n"
    )

    max_attempts = 3
    backoffs = [1, 2, 4]
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            response = httpx.post(
                f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat",
                json={
                    "model": model,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt,
                            "images": [clean_image],
                        }
                    ],
                    "stream": False,
                    "options": {"num_predict": 128},
                },
                timeout=settings.OLLAMA_TEXT_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            data = response.json()
            content = ((data.get("message") or {}).get("content") or "").strip()
            return content or None
        except Exception as exc:
            last_exc = exc
            logger.warning("Ollama vision attempt %d/%d failed: %s", attempt, max_attempts, exc)
            if attempt < max_attempts:
                time.sleep(backoffs[attempt - 1])
    logger.warning("Ollama vision call failed after %d attempts: %s", max_attempts, last_exc)
    return None


def _session_to_ollama_messages(
    history: list[dict[str, Any]],
    current_user_message: str,
) -> list[dict[str, Any]]:
    trimmed = history[-_MAX_HISTORY_MESSAGES:]
    out: list[dict[str, str]] = []
    for item in trimmed:
        role = item.get("role")
        content = str(item.get("content", "")).strip()
        if not content or role not in ("user", "assistant"):
            continue
        out.append({"role": role, "content": content[:_MAX_MESSAGE_CHARS]})
    out.append({"role": "user", "content": current_user_message.strip()[:_MAX_MESSAGE_CHARS]})
    fixed: list[dict[str, Any]] = []
    for msg in out:
        if fixed and fixed[-1]["role"] == msg["role"]:
            prev = fixed[-1]["content"]
            cur = msg["content"]
            fixed[-1]["content"] = (str(prev) + "\n\n" + str(cur)).strip()[:_MAX_MESSAGE_CHARS]
        else:
            fixed.append(dict(msg))
    if not fixed:
        fixed = [{"role": "user", "content": current_user_message.strip()[:_MAX_MESSAGE_CHARS]}]
    return fixed


def _ollama_text_reply(system: str, messages: list[dict[str, Any]]) -> str | None:
    model = (settings.OLLAMA_TEXT_MODEL or "").strip()
    if not model:
        return None

    max_attempts = 3
    backoffs = [1, 2, 4]
    last_exc = None
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system}, *messages],
        "stream": False,
        "options": {
            "temperature": 0.12,
            "top_p": 0.9,
            "num_predict": 256,
        },
    }
    logger.debug("Ollama payload size: %d bytes, messages=%d", len(json.dumps(payload, ensure_ascii=False)), len(payload["messages"]))

    for attempt in range(1, max_attempts + 1):
        try:
            response = httpx.post(
                f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat",
                json=payload,
                timeout=settings.OLLAMA_TEXT_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            data = response.json()
            content = ((data.get("message") or {}).get("content") or "").strip()
            return content or None
        except Exception as exc:
            last_exc = exc
            resp = getattr(exc, "response", None)
            if resp is not None:
                try:
                    body = resp.text
                except Exception:
                    body = "<unreadable response body>"
                logger.warning(
                    "Ollama text attempt %d/%d failed: %s (status=%s, body=%s)",
                    attempt,
                    max_attempts,
                    exc,
                    getattr(resp, "status_code", None),
                    body[:2000],
                )
            else:
                logger.warning("Ollama text attempt %d/%d failed: %s", attempt, max_attempts, exc)
            if attempt < max_attempts:
                time.sleep(backoffs[attempt - 1])
    logger.warning("Ollama text chatbot call failed after %d attempts: %s", max_attempts, last_exc)
    return None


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
    image_data: str | None = None,
    image_mime: str | None = None,
    image_name: str | None = None,
) -> str | None:
    if image_data:
        vision_text = _ollama_vision_reply(
            user_message=user_message,
            workspace=workspace,
            payload=payload,
            image_data=image_data,
            image_name=image_name,
        )
        if vision_text:
            return vision_text

    system = build_system_prompt(
        chat_role=chat_role,
        language=language,
        workspace=workspace,
        snapshot=compact_pricing_snapshot(payload),
        sources=sources,
        markets_line=markets_line,
    )
    messages = _session_to_ollama_messages(history_before_turn, user_message)
    return _ollama_text_reply(system, messages)
