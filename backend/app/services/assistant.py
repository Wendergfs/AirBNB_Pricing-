from __future__ import annotations

import re
import uuid
from collections import defaultdict

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.models import UserDB
from app.core.config import settings
from app.ml.predictor import AMENITY_WEIGHTS, predictor
from app.models.domain import PredictionLog, PropertyDB
from app.services.assistant_llm import generate_llm_reply

_sessions: dict[str, list[dict]] = defaultdict(list)


def _latest_prediction_for_user(db: Session, user: UserDB | None, prediction_id: int | None) -> PredictionLog | None:
    query = db.query(PredictionLog)
    if prediction_id:
        return query.filter(PredictionLog.id == prediction_id).first()
    if user is None:
        return query.order_by(PredictionLog.created_at.desc()).first()
    return query.filter(PredictionLog.user_id == user.id).order_by(PredictionLog.created_at.desc()).first()


def _property_context(db: Session, user: UserDB | None, property_id: int | None) -> PropertyDB | None:
    if property_id is None:
        if user is None:
            return None
        return db.query(PropertyDB).filter(PropertyDB.owner_id == user.id).order_by(PropertyDB.created_at.desc()).first()
    return db.query(PropertyDB).filter(PropertyDB.id == property_id).first()


def _workspace_snapshot(db: Session, user: UserDB | None) -> dict:
    if user is None:
        return {
            "signed_in": False,
            "role": None,
            "property_count": 0,
            "cities": [],
            "predictions_count": 0,
            "last_city": None,
        }
    prop_count = db.query(func.count(PropertyDB.id)).filter(PropertyDB.owner_id == user.id).scalar() or 0
    cities_rows = (
        db.query(PropertyDB.city).filter(PropertyDB.owner_id == user.id).distinct().order_by(PropertyDB.city.asc()).limit(8).all()
    )
    cities = [row[0] for row in cities_rows if row[0]]
    pred_count = db.query(func.count(PredictionLog.id)).filter(PredictionLog.user_id == user.id).scalar() or 0
    last_pred = (
        db.query(PredictionLog.city).filter(PredictionLog.user_id == user.id).order_by(PredictionLog.created_at.desc()).first()
    )
    return {
        "signed_in": True,
        "role": user.role.value if hasattr(user.role, "value") else str(user.role),
        "property_count": int(prop_count),
        "cities": cities,
        "predictions_count": int(pred_count),
        "last_city": last_pred[0] if last_pred else None,
    }


def _markets_summary() -> str:
    ref = predictor.reference_data()
    markets = ref.get("markets", [])
    parts = [f"{m['city']} ({m['country']}, {m['currency']})" for m in markets[:12]]
    return ", ".join(parts)


def _tunisia_blurb() -> str:
    m = predictor.get_market("Tunis")
    zones = ", ".join(z.name for z in m.zones)
    return (
        f"Tunisia is covered via the **{m.city}** market profile in {settings.APP_NAME}: "
        f"pricing in **{m.currency}**, typical occupancy around **{round(m.default_occupancy_rate * 100)}%**, "
        f"with reference zones: {zones}. Use **Host studio** to model a listing or **Pricing** flows with city Tunis."
    )


_STOPWORDS = frozenset(
    """
    the a an is are was were be been being to of and or for in on at by from with without as if than then so
    you your our their they we it its this that these those what which who how when where why not no yes do does did
    je tu il elle nous vous ils les un une des du de la le et ou en sur pour par dans comme ne pas plus moins très
    peut aussi alors même déjà bien peu quoi qui aux des ces ses son sa mes tes ses leur leurs est sont était été
    """.split()
)


def _normalize_message(message: str) -> str:
    return re.sub(r"\s+", " ", message.strip().lower())


def _last_assistant_text(session_id: str) -> str:
    msgs = _sessions.get(session_id, [])
    for item in reversed(msgs):
        if item.get("role") == "assistant":
            return str(item.get("content", ""))
    return ""


def _classify_intent(message: str, session_id: str) -> str:
    t = _normalize_message(message)
    prior = _last_assistant_text(session_id).lower()

    if any(
        w in t
        for w in (
            "bonjour",
            "salut",
            "coucou",
            "hello",
            "hi ",
            "hi!",
            "hey",
            "good morning",
            "good evening",
            "buongiorno",
        )
    ):
        return "greeting"
    if any(w in t for w in ("thank", "thanks", "merci", "gracias", "thx")):
        return "thanks"
    if any(
        w in t
        for w in (
            "what is staysense",
            "what is this app",
            "about the platform",
            "about staysense",
            "qu'est-ce",
            "quest ce",
            "c'est quoi",
            "about the project",
            "describe the product",
            "fonctionne le site",
        )
    ) or ("staysense" in t and "?" in message):
        return "platform"
    if any(
        w in t
        for w in (
            "where do i",
            "where is",
            "where can",
            "where to find",
            "how do i open",
            "how to access",
            "which page",
            "navigation",
            "comment aller",
            "où trouver",
            "ou trouver",
        )
    ) or ("where" in t and any(p in t for p in ("host", "investor", "dashboard", "profile", "admin", "/host", "/investor"))):
        return "navigation"
    if any(
        w in t
        for w in (
            "how does the model",
            "machine learning",
            "algorithm",
            "xgboost",
            "shap",
            "explainability method",
        )
    ):
        return "methodology"
    if any(
        w in t
        for w in (
            "which cities",
            "supported cities",
            "supported markets",
            "list of markets",
            "villes disponibles",
            "marchés disponibles",
            "quels pays",
        )
    ):
        return "markets"
    if any(w in t for w in ("tunisia", "tunisie", " tunis", "tnd", "la marsa", "carthage", "sousse")):
        return "tunisia"
    if any(w in t for w in ("amenity", "amenities", "équipement", "wifi", "pool", "parking", "adr impact")):
        return "amenities"
    if "why" in t and "low" in t:
        return "why_low"
    if any(w in t for w in ("too high", "above market", "trop cher", "price high")):
        return "why_high"
    if "competitiveness" in t or "competitive score" in t or "score de comp" in t:
        return "competitiveness"
    if any(w in t for w in ("confidence", "interval", "incertitude", "fourchette")):
        return "confidence"
    if any(w in t for w in ("weekend", "peak season", "dynamic pricing", "bande", "saison")):
        return "dynamic_pricing"
    if any(w in t for w in ("occupancy", "occupation", "remplissage", "taux d'occup")):
        return "occupancy"
    if any(
        w in t
        for w in (
            "increase revenue",
            "more revenue",
            "boost revenue",
            "augmenter les revenus",
            "plus de revenus",
            "maximize revenue",
        )
    ):
        return "revenue"
    if any(
        w in t
        for w in (
            "best zone",
            "which zone",
            "zone roi",
            "compare zones",
            "investor",
            "investissement",
            "meilleur quartier",
        )
    ):
        return "zones_roi"
    if any(w in t for w in ("more detail", "explain more", "go deeper", "elaborate", "pourquoi en détail")):
        if prior:
            return "follow_up"
    return "default"


def _resolve_payload(
    db: Session,
    user: UserDB | None,
    prediction_id: int | None,
    property_id: int | None,
) -> tuple[dict, list[dict], str]:
    """Returns (predict payload dict, sources list, context_label)."""
    latest_prediction = _latest_prediction_for_user(db, user, prediction_id)
    property_record = _property_context(db, user, property_id)
    sources: list[dict] = []

    if latest_prediction:
        payload = latest_prediction.response_payload
        sources.append({"type": "prediction", "id": latest_prediction.id, "city": latest_prediction.city})
        return payload, sources, "latest_prediction"

    if property_record:
        payload = predictor.predict(
            {
                "city": property_record.city,
                "country": property_record.country,
                "zone": property_record.zone,
                "property_type": property_record.property_type,
                "room_type": property_record.room_type,
                "bedrooms": property_record.bedrooms,
                "bathrooms": property_record.bathrooms,
                "beds": property_record.beds,
                "guests": property_record.guests,
                "minimum_nights": property_record.minimum_nights,
                "review_score": property_record.review_score,
                "review_count": property_record.review_count,
                "availability_365": property_record.availability_365,
                "base_occupancy_rate": property_record.base_occupancy_rate,
                "amenities": property_record.amenities,
                "latitude": property_record.latitude,
                "longitude": property_record.longitude,
                "superhost": property_record.is_superhost,
                "instant_book": property_record.instant_book,
                "season": "shoulder",
            }
        )
        sources.append({"type": "property", "id": property_record.id, "city": property_record.city})
        return payload, sources, "primary_property"

    payload = predictor.predict(
        {
            "city": "New York",
            "country": "United States",
            "zone": "Manhattan",
            "property_type": "Apartment",
            "room_type": "Entire home/apt",
            "bedrooms": 1,
            "bathrooms": 1,
            "beds": 1,
            "guests": 2,
            "minimum_nights": 2,
            "review_score": 4.7,
            "review_count": 50,
            "availability_365": 200,
            "base_occupancy_rate": 0.73,
            "amenities": ["Wifi", "Dedicated workspace"],
            "season": "shoulder",
            "superhost": True,
            "instant_book": True,
        }
    )
    sources.append({"type": "market", "city": "New York", "note": "demo_baseline"})
    return payload, sources, "demo_market"


def _workspace_sentence(ws: dict) -> str:
    if not ws["signed_in"]:
        return "You are browsing as a guest; sign in to anchor answers on **your** listings and prediction history."
    pc = ws["property_count"]
    prop_line = f"**{pc}** saved propert{'ies' if pc != 1 else 'y'}" if pc else "no saved properties yet"
    bits = [
        f"signed in as **{ws['role']}**",
        prop_line,
        f"**{ws['predictions_count']}** prediction(s) logged",
    ]
    if ws["cities"]:
        bits.append(f"cities on file: {', '.join(ws['cities'])}")
    if ws["last_city"]:
        bits.append(f"last prediction city: **{ws['last_city']}**")
    return "You are " + ", ".join(bits) + "."


def _words_in(text: str) -> set[str]:
    t = text.lower()
    return {w for w in re.findall(r"[a-zA-Zàâäéèêëïîôùûüçœæ]+", t) if len(w) > 2 and w not in _STOPWORDS}


def _token_set(message: str) -> set[str]:
    return _words_in(_normalize_message(message))


def _intent_line_boost(intent: str, line_low: str) -> float:
    b = 0.0
    if intent == "why_low" and any(w in line_low for w in ("negative", "down", "below", "pull", "drag", "missing")):
        b += 5
    if intent == "why_high" and any(w in line_low for w in ("above", "min", "reduce", "high", "expensive")):
        b += 5
    if intent == "tunisia" and any(w in line_low for w in ("tunis", "tunisia", "tnd", "marsa", "carthage")):
        b += 5
    if intent == "amenities" and "amenit" in line_low:
        b += 4
    if intent == "occupancy" and "occup" in line_low:
        b += 4
    if intent == "revenue" and any(w in line_low for w in ("revenue", "monthly", "annual", "revpar")):
        b += 4
    if intent == "dynamic_pricing" and any(w in line_low for w in ("weekend", "peak", "min", "max", "dynamic", "band")):
        b += 4
    if intent == "confidence" and any(w in line_low for w in ("confidence", "interval", "band")):
        b += 4
    if intent == "competitiveness" and "competit" in line_low:
        b += 4
    if intent == "zones_roi" and any(w in line_low for w in ("zone", "market", "city", "invest")):
        b += 3
    if intent == "markets" and any(w in line_low for w in ("market", "city", "supported", "zone")):
        b += 3
    if intent == "methodology" and any(w in line_low for w in ("model", "explain", "method", "algorithm", "shap")):
        b += 3
    if intent == "platform" and any(w in line_low for w in ("host", "investor", "dashboard", "staysense", "studio", "lab")):
        b += 3
    if intent == "follow_up":
        b += 1.5
    return b


def _score_fact_line(line: str, tokens: set[str], intent: str) -> float:
    lw = _words_in(line)
    overlap = len(tokens & lw)
    return overlap * 2.4 + _intent_line_boost(intent, line.lower()) + min(len(lw), 24) * 0.02


def _all_fact_lines(payload: dict, ws: dict) -> list[str]:
    """Atomic facts the adaptive engine can rank against the user's wording."""
    lines: list[str] = []
    expl = payload.get("explanation") or {}
    pos = expl.get("top_positive") or []
    neg = expl.get("top_negative") or []
    recs = payload.get("recommendations") or []
    dyn = payload.get("dynamic_pricing") or {}
    rev = payload.get("revenue_estimate") or {}
    ci = payload.get("confidence_interval") or {}
    city = payload.get("city")
    cur = payload.get("currency")
    price = payload.get("predicted_price_local")
    market_pos = str(payload.get("market_position", "at_market")).replace("_", " ")
    score = payload.get("competitiveness_score")

    if city and price is not None and cur:
        lines.append(f"Engine baseline for **{city}**: recommended **{price} {cur}**, market position **{market_pos}**.")
    if score is not None:
        lines.append(f"Competitiveness score on this snapshot: **{score}** (higher usually means better alignment vs comparable inventory).")
    if ci.get("low") is not None and ci.get("high") is not None and price is not None:
        lines.append(f"Model-style confidence band around the recommendation: **{ci.get('low')} – {ci.get('high')}** (same unit context as the engine output).")
    occ = rev.get("occupancy_rate")
    if occ is not None:
        lines.append(f"Implied occupancy after price pressure in this run: **{round(float(occ) * 100, 1)}%**.")
    pmr = rev.get("projected_monthly_revenue")
    if pmr is not None:
        lines.append(f"Projected monthly revenue (engine estimate): **{pmr}**.")
    if dyn:
        lines.append(
            f"Dynamic bands: min **{dyn.get('min_price')}**, max **{dyn.get('max_price')}**, weekend **{dyn.get('weekend_price')}**, "
            f"peak **{dyn.get('peak_season_price')}**, low season **{dyn.get('off_season_price')}**."
        )
        if dyn.get("strategy_note"):
            lines.append(f"Strategy note from engine: {dyn.get('strategy_note')}")
    for item in pos[:4]:
        feat = item.get("feature")
        nar = item.get("narrative", "")
        if feat:
            lines.append(f"Positive driver **{feat}**: {nar}".strip())
    for item in neg[:4]:
        feat = item.get("feature")
        nar = item.get("narrative", "")
        if feat:
            lines.append(f"Negative / drag factor **{feat}**: {nar}".strip())
    for r in recs[:5]:
        title = r.get("title")
        act = r.get("action", "")
        if title:
            lines.append(f"Recommendation **{title}**: {act}".strip())
    if expl.get("summary"):
        lines.append(f"Explainability summary: {expl.get('summary')}")
    if expl.get("method"):
        lines.append(f"Explainability method tag: **{expl.get('method')}** (heuristic proxy and/or tree model blend).")
    lines.append(f"Reference markets baked into this build include: {_markets_summary()}.")
    lines.append(_tunisia_blurb().replace("**", ""))
    top_am = sorted(AMENITY_WEIGHTS.items(), key=lambda kv: kv[1], reverse=True)[:6]
    lines.append(
        "High-impact amenities in the heuristic table include: "
        + ", ".join(f"{n} (weight {round(w * 100)}%)" for n, w in top_am)
        + "."
    )
    if ws.get("signed_in"):
        cities = ", ".join(ws.get("cities") or [])
        cities_part = f", cities on file: {cities}" if cities else ""
        lines.append(
            f"Your workspace: role **{ws.get('role')}**, **{ws.get('property_count', 0)}** properties{cities_part}, "
            f"**{ws.get('predictions_count', 0)}** predictions stored."
        )
    else:
        lines.append("Workspace: guest session — sign in so answers latch onto **your** predictions and listings.")
    return [ln for ln in lines if ln]


def _adaptive_rules_reply(message: str, payload: dict, ws: dict, intent: str) -> str:
    """Question-specific reply without canned FAQ templates: rank project facts by overlap with the user text."""
    tokens = _token_set(message)
    facts = _all_fact_lines(payload, ws)
    scored = sorted(((_score_fact_line(f, tokens, intent), f) for f in facts), key=lambda x: x[0], reverse=True)
    preview = message.strip().replace("\n", " ")
    if len(preview) > 300:
        preview = preview[:297] + "…"

    parts: list[str] = [
        f"Re: « {preview} »",
        "",
        "Here is what the **current pricing snapshot** supports (ordered by relevance to your wording):",
        "",
    ]
    seen: set[str] = set()
    bullet_count = 0
    for _, line in scored:
        if line in seen:
            continue
        seen.add(line)
        parts.append(f"- {line}")
        bullet_count += 1
        if bullet_count >= 7:
            break
    if bullet_count == 0:
        parts.append("- I do not have extra structured fields beyond the baseline; run **Predict** in Host studio on your listing to tighten this.")
    parts.extend(
        [
            "",
            "If you need a different angle, ask a narrower follow-up — each reply is rebuilt from your question plus live engine data, not from a fixed prompt list.",
            "",
            _workspace_sentence(ws),
        ]
    )
    return "\n".join(parts).strip()


def _contextual_insights(message: str, payload: dict, ws: dict, limit: int) -> list[str]:
    tokens = _token_set(message)
    facts = _all_fact_lines(payload, ws)
    scored = sorted(((_score_fact_line(f, tokens, "default"), f) for f in facts), key=lambda x: x[0], reverse=True)
    out: list[str] = []
    seen: set[str] = set()
    for _, line in scored:
        if line in seen:
            continue
        seen.add(line)
        short = line if len(line) <= 180 else line[:177] + "…"
        out.append(short.replace("**", ""))
        if len(out) >= limit:
            break
    if not out:
        return ["Add a prediction from Host studio to unlock richer, question-specific insight chips."]
    return out


def _compose_answer(intent: str, payload: dict, ws: dict, message: str, session_id: str) -> str:
    city = payload.get("city")
    price = payload.get("predicted_price_local")
    cur = payload.get("currency")
    score = payload.get("competitiveness_score")
    ws_line = _workspace_sentence(ws)

    if intent == "greeting":
        city_l = city or "the active market"
        price_l = price if price is not None else "—"
        cur_l = cur or ""
        score_l = score if score is not None else "—"
        return (
            f"Hi — **{settings.APP_NAME}** copilot here, hooked to your latest engine row for **{city_l}** "
            f"(about **{price_l} {cur_l}**, competitiveness **{score_l}**). Ask me anything pricing-related in your own words. {ws_line}"
        )

    if intent == "thanks":
        return f"You're welcome. {ws_line}"

    if intent == "navigation":
        role = ws.get("role") or "guest"
        lines = [
            "- **Dashboard** (`/dashboard`) — KPIs, trends, market map.",
            "- **Host studio** (`/host`) — listings & pricing (roles: host, admin).",
            "- **Investor lab** (`/investor`) — zone comparison & ROI-style views (investor, admin).",
            "- **AI assistant** (`/assistant`) — this chat, grounded on your prediction/property data.",
            "- **Profile** (`/profile`) — account details.",
        ]
        if role == "admin":
            lines.append("- **Admin** (`/admin`) — users & system health.")
        return "Here is how to move around the app:\n\n" + "\n".join(lines) + f"\n\n{ws_line}"

    return _adaptive_rules_reply(message, payload, ws, intent)


def reply(
    db: Session,
    *,
    message: str,
    user: UserDB | None,
    session_id: str | None = None,
    property_id: int | None = None,
    prediction_id: int | None = None,
) -> dict:
    active_session = session_id or f"session_{uuid.uuid4().hex[:10]}"
    ws = _workspace_snapshot(db, user)
    payload, sources, ctx_label = _resolve_payload(db, user, prediction_id, property_id)
    if sources:
        sources[0]["context"] = ctx_label

    history_before = list(_sessions.get(active_session, []))
    markets_line = _markets_summary()

    llm_text = generate_llm_reply(
        history_before_turn=history_before,
        user_message=message,
        workspace=ws,
        payload=payload,
        sources=sources,
        markets_line=markets_line,
    )
    if llm_text:
        answer = llm_text
        intent = "llm"
        generator = "llm"
    else:
        intent = _classify_intent(message, active_session)
        answer = _compose_answer(intent, payload, ws, message, active_session)
        generator = "rules"

    insight_limit = 2 if generator == "llm" else 4
    insights = _contextual_insights(message, payload, ws, limit=insight_limit)

    _sessions[active_session].append({"role": "user", "content": message})
    _sessions[active_session].append({"role": "assistant", "content": answer})

    # keep sessions bounded
    if len(_sessions[active_session]) > 40:
        _sessions[active_session] = _sessions[active_session][-40:]

    return {
        "session_id": active_session,
        "answer": answer,
        "insights": insights[:4],
        "sources": sources,
        "intent": intent,
        "generator": generator,
        "turn": len([item for item in _sessions[active_session] if item["role"] == "user"]),
    }


def suggestions() -> list[dict]:
    """Open-ended starters suited for LLM-style dialogue (still grounded on engine data)."""
    return [
        {
            "question": "I'm launching a listing in Tunis for high season — what trade-offs should I expect between ADR and occupancy?",
            "category": "Strategy",
        },
        {
            "question": "Given my workspace and the latest engine snapshot, what are the top 3 moves you'd try this week?",
            "category": "Action plan",
        },
        {
            "question": "Explain the story behind my recommendation in plain language: price, confidence band, and drivers.",
            "category": "Explainability",
        },
        {
            "question": "How should I read the gap between weekend and weekday prices — when is it safe to stretch the band?",
            "category": "Dynamic pricing",
        },
        {
            "question": "What could make my listing look expensive to the model even if reviews are strong?",
            "category": "Diagnostics",
        },
        {
            "question": "Design a simple 14-day pricing experiment I can run without confusing guests.",
            "category": "Experiment",
        },
        {
            "question": "If you could only diligence two zones for ROI next, which would you pick and why?",
            "category": "Investor",
        },
        {
            "question": "Compare how premium amenities vs instant book typically move the needle in this engine.",
            "category": "Levers",
        },
        {
            "question": "In under a minute: what makes this product different from tracking prices in a spreadsheet?",
            "category": "Product",
        },
        {
            "question": "Quels réglages ou pages du workspace tu regarderais en premier pour un hôte francophone ?",
            "category": "Parcours",
        },
    ]
