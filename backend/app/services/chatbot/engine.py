from __future__ import annotations

import uuid
from collections import defaultdict

from sqlalchemy.orm import Session

from app.auth.models import UserDB
from app.services.chatbot import context as ctx
from app.services.chatbot.llm import generate_llm_reply
from app.services.chatbot.policy import normalize_language, refusal_message, scope_violation
from app.services.chatbot.prompts import SUGGESTIONS_BY_ROLE
from app.services.chatbot import rules

CHAT_SESSIONS: dict[str, list[dict]] = defaultdict(list)


def suggestions_response(user: UserDB | None) -> dict:
    role = ctx.effective_chat_role(user)
    return {
        "active_role": role,
        "by_role": {k: list(v) for k, v in SUGGESTIONS_BY_ROLE.items()},
        "prompts_for_you": SUGGESTIONS_BY_ROLE.get(role, SUGGESTIONS_BY_ROLE["guest"]),
    }


def reply(
    db: Session,
    *,
    message: str,
    user: UserDB | None,
    session_id: str | None = None,
    property_id: int | None = None,
    prediction_id: int | None = None,
    language: str | None = None,
    image_data: str | None = None,
    image_mime: str | None = None,
    image_name: str | None = None,
) -> dict:
    active_session = session_id or f"cb_{uuid.uuid4().hex[:12]}"
    chat_role = ctx.effective_chat_role(user)
    ws = ctx.workspace_snapshot(db, user)
    payload, sources, ctx_label = ctx.resolve_payload(db, user, prediction_id, property_id)
    if sources:
        sources[0]["context"] = ctx_label

    history_before = list(CHAT_SESSIONS.get(active_session, []))
    markets_line = ctx.markets_summary()
    language = normalize_language(language, message)
    violation = None if image_data else scope_violation(message, chat_role)

    # If policy detects a scope violation, still attempt an LLM reply first (prefer LLM).
    llm_text = None
    if violation:
        llm_text = generate_llm_reply(
            chat_role=chat_role,
            language=language,
            history_before_turn=history_before,
            user_message=message,
            workspace=ws,
            payload=payload,
            sources=sources,
            markets_line=markets_line,
            image_data=image_data,
            image_mime=image_mime,
            image_name=image_name,
        )
        if not llm_text:
            # LLM did not produce a reply; enforce policy refusal.
            answer = refusal_message(violation, chat_role, language)
            CHAT_SESSIONS[active_session].append({"role": "user", "content": message})
            CHAT_SESSIONS[active_session].append({"role": "assistant", "content": answer})
            if len(CHAT_SESSIONS[active_session]) > 40:
                CHAT_SESSIONS[active_session] = CHAT_SESSIONS[active_session][-40:]
            return {
                "session_id": active_session,
                "answer": answer,
                "insights": [
                    f"Active role: {chat_role}.",
                    "Assistant scope: StaySense project data, markets, listings, pricing, neighborhoods, and role workflows.",
                ],
                "sources": sources,
                "intent": violation,
                "generator": "policy",
                "role": chat_role,
                "turn": len([item for item in CHAT_SESSIONS[active_session] if item["role"] == "user"]),
            }
    else:
        # No violation; call LLM normally.
        llm_text = generate_llm_reply(
            chat_role=chat_role,
            language=language,
            history_before_turn=history_before,
            user_message=message,
            workspace=ws,
            payload=payload,
            sources=sources,
            markets_line=markets_line,
            image_data=image_data,
            image_mime=image_mime,
            image_name=image_name,
        )
    if llm_text:
        answer = llm_text
        intent = "llm"
        generator = "llm"
    else:
        intent = "image_analysis" if image_data else rules.classify_intent(message, history_before)
        answer = rules.compose_image_answer(message, payload, ws, image_name=image_name, language=language) if image_data else rules.compose_answer(intent, payload, ws, message, language=language)
        generator = "rules"

    insights = rules.contextual_insights(message, payload, ws, limit=2) if generator == "llm" else []

    CHAT_SESSIONS[active_session].append({"role": "user", "content": message})
    CHAT_SESSIONS[active_session].append({"role": "assistant", "content": answer})
    if len(CHAT_SESSIONS[active_session]) > 40:
        CHAT_SESSIONS[active_session] = CHAT_SESSIONS[active_session][-40:]

    return {
        "session_id": active_session,
        "answer": answer,
        "insights": insights[:4],
        "sources": sources,
        "intent": intent,
        "generator": generator,
        "role": chat_role,
        "turn": len([item for item in CHAT_SESSIONS[active_session] if item["role"] == "user"]),
    }
