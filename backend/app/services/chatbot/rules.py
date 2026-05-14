from __future__ import annotations

import re

from app.core.config import settings
from app.ml.predictor import AMENITY_WEIGHTS

from app.services.chatbot import context as ctx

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


def _last_assistant_text(history: list[dict]) -> str:
    for item in reversed(history):
        if item.get("role") == "assistant":
            return str(item.get("content", ""))
    return ""


def classify_intent(message: str, history_before: list[dict]) -> str:
    t = _normalize_message(message)
    prior = _last_assistant_text(history_before).lower()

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
            "سلام",
            "صباح",
            "مساء",
            "ahla",
            "ahlan",
        )
    ):
        return "greeting"
    if any(w in t for w in ("thank", "thanks", "merci", "gracias", "thx", "يعطيك", "شكرا", "baraka")):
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
            "chnowa staysense",
            "شنوة",
            "شنو",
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
            "win nal9a",
            "وين",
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
            "اي مدن",
            "اي بلاد",
        )
    ):
        return "markets"
    if any(w in t for w in ("tunisia", "tunisie", " tunis", "tnd", "la marsa", "carthage", "sousse", "تونس", "المرسى", "قرطاج")):
        return "tunisia"
    if any(w in t for w in ("equipement", "tajhizet", "tajhizat", "msab7", "piscine")):
        return "amenities"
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
    if any(w in t for w in ("ta3mir", "taux occupation", "occupancy rate")):
        return "occupancy"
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
            "madakhil",
            "d5oul",
            "flous",
        )
    ):
        return "revenue"
    if any(
        w in t
        for w in (
            "host vs investor",
            "host investor mix",
            "mix when reviewing accounts",
            "account mix",
            "user mix",
            "host/investor",
            "hote vs investisseur",
            "mix hote investisseur",
        )
    ):
        return "admin_user_mix"
    if any(
        w in t
        for w in (
            "best zone",
            "which zone",
            "zone roi",
            "compare zones",
            "investissement",
            "meilleur quartier",
            "ahsen houma",
            "ahsen 7ouma",
        )
    ):
        return "zones_roi"
    if any(w in t for w in ("more detail", "explain more", "go deeper", "elaborate", "pourquoi en détail")):
        if prior:
            return "follow_up"
    return "default"


def _words_in(text: str) -> set[str]:
    t = text.lower()
    return {w for w in re.findall(r"[a-zA-Zàâäéèêëïîôùûüçœæ]+", t) if len(w) > 2 and w not in _STOPWORDS}


def _words_in(text: str) -> set[str]:
    t = text.lower()
    pattern = r"[a-zA-ZÃ Ã¢Ã¤Ã©Ã¨ÃªÃ«Ã¯Ã®Ã´Ã¹Ã»Ã¼Ã§Å“Ã¦\u0600-\u06ff]+"
    return {w for w in re.findall(pattern, t) if len(w) > 2 and w not in _STOPWORDS}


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
        lines.append(f"Competitiveness score on this snapshot: **{score}**.")
    if ci.get("low") is not None and ci.get("high") is not None:
        lines.append(f"Confidence-style band: **{ci.get('low')} – {ci.get('high')}**.")
    occ = rev.get("occupancy_rate")
    if occ is not None:
        lines.append(f"Implied occupancy after price pressure: **{round(float(occ) * 100, 1)}%**.")
    pmr = rev.get("projected_monthly_revenue")
    if pmr is not None:
        lines.append(f"Projected monthly revenue (engine): **{pmr}**.")
    if dyn:
        lines.append(
            f"Dynamic bands: min **{dyn.get('min_price')}**, max **{dyn.get('max_price')}**, weekend **{dyn.get('weekend_price')}**, "
            f"peak **{dyn.get('peak_season_price')}**, low season **{dyn.get('off_season_price')}**."
        )
        if dyn.get("strategy_note"):
            lines.append(f"Strategy note: {dyn.get('strategy_note')}")
    for item in pos[:4]:
        feat = item.get("feature")
        nar = item.get("narrative", "")
        if feat:
            lines.append(f"Positive driver **{feat}**: {nar}".strip())
    for item in neg[:4]:
        feat = item.get("feature")
        nar = item.get("narrative", "")
        if feat:
            lines.append(f"Negative / drag **{feat}**: {nar}".strip())
    for r in recs[:5]:
        title = r.get("title")
        act = r.get("action", "")
        if title:
            lines.append(f"Recommendation **{title}**: {act}".strip())
    if expl.get("summary"):
        lines.append(f"Explainability summary: {expl.get('summary')}")
    if expl.get("method"):
        lines.append(f"Explainability method: **{expl.get('method')}**.")
    lines.append(f"Reference markets: {ctx.markets_summary()}.")
    lines.append(ctx.tunisia_blurb())
    top_am = sorted(AMENITY_WEIGHTS.items(), key=lambda kv: kv[1], reverse=True)[:6]
    lines.append(
        "Amenity heuristic weights (top): "
        + ", ".join(f"{n} ({round(w * 100)}%)" for n, w in top_am)
        + "."
    )
    if ws.get("signed_in"):
        cities = ", ".join(ws.get("cities") or [])
        cities_part = f", cities: {cities}" if cities else ""
        lines.append(
            f"Workspace (**{ws.get('chat_role', 'host')}**): **{ws.get('property_count', 0)}** properties{cities_part}, "
            f"**{ws.get('predictions_count', 0)}** predictions."
        )
    else:
        lines.append("Workspace: guest — sign in for listing-scoped numbers.")
    if ws.get("platform_totals"):
        t = ws["platform_totals"]
        lines.append(f"Admin platform totals: **{t.get('users')}** users, **{t.get('properties')}** properties, **{t.get('predictions')}** predictions.")
    return [ln for ln in lines if ln]


def adaptive_rules_reply(message: str, payload: dict, ws: dict, intent: str) -> str:
    tokens = _token_set(message)
    facts = _all_fact_lines(payload, ws)
    scored = sorted(((_score_fact_line(f, tokens, intent), f) for f in facts), key=lambda x: x[0], reverse=True)
    preview = message.strip().replace("\n", " ")
    if len(preview) > 320:
        preview = preview[:317] + "…"

    parts: list[str] = [
        f"**Your question** — « {preview} »",
        "",
        "Grounded lines from the **current engine snapshot** (ranked for relevance to your wording):",
        "",
    ]
    seen: set[str] = set()
    n = 0
    for _, line in scored:
        if line in seen:
            continue
        seen.add(line)
        parts.append(f"- {line}")
        n += 1
        if n >= 8:
            break
    if n == 0:
        parts.append("- Run **Predict** in Host studio to attach a fresh prediction log to this thread.")
    parts.extend(["", "Ask a follow-up in natural language — this path rebuilds from your text + live data (no fixed FAQ list).", "", ctx.workspace_sentence(ws)])
    return "\n".join(parts).strip()


def contextual_insights(message: str, payload: dict, ws: dict, limit: int) -> list[str]:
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
        return ["Run Predict from Host studio to unlock richer insight chips."]
    return out


def compose_image_answer(message: str, payload: dict, ws: dict, image_name: str | None = None, language: str = "en") -> str:
    city = payload.get("city") or "the active market"
    price = _money(payload)
    score = payload.get("competitiveness_score")
    score_part = f", competitiveness **{score}**" if score is not None else ""
    name = image_name or "your image"

    if language == "fr":
        return (
            f"J'ai bien recu **{name}**. Sans moteur vision configure cote serveur, je ne vais pas inventer ce que l'image contient. "
            "Je peux quand meme te donner une grille d'analyse investissement a appliquer a cette photo.\n\n"
            f"Contexte actif: **{city}**, prix moteur **{price}**{score_part}.\n\n"
            "- Qualite photo: verifie lumiere naturelle, cadrage large, propreté visuelle, absence de désordre et impression premium.\n"
            "- Potentiel investissement: une image qui montre espace, luminosite, cuisine/salle de bain et couchages augmente la conversion plus qu'une photo decorative.\n"
            "- Risques: pieces sombres, angles trop serres, mobilier fatigue, manque de fenetres visibles, ou absence d'equipements cles reduisent ADR et occupation.\n"
            "- Action: ajoute cette image au logement, puis compare le prix recommande avec/sans equipements dans Host Studio.\n\n"
            "Pour une vraie lecture visuelle automatique, lance Ollama et configure OLLAMA_VISION_MODEL; l'endpoint accepte deja l'image."
        )
    if language == "ar":
        return (
            f"Ø§Ø³ØªÙ„Ù…Øª **{name}**. Ø¨Ø¯ÙˆÙ† vision model Ù…ØªÙƒÙˆÙ†ÙÙŠØºÙŠ Ø¹Ù„Ù‰ Ø§Ù„Ø³ÙŠØ±ÙØ±ØŒ Ù…Ø§ Ù†Ø­Ø¨Ø´ Ù†Ø®ØªØ±Ø¹ Ø´Ù†ÙˆØ© ÙÙŠ Ø§Ù„ØªØµÙˆÙŠØ±Ø©.\n\n"
            f"Ø§Ù„ÙƒÙˆÙ†ØªÙƒØ³Øª Ø§Ù„Ø­Ø§Ù„ÙŠ: **{city}**ØŒ Ø§Ù„Ø³Ø¹Ø± Ø§Ù„Ù…Ù‚ØªØ±Ø­ **{price}**{score_part}.\n\n"
            "- Ø´ÙˆÙ Ø§Ù„Ø¶ÙˆØ¡ØŒ Ø§Ù„Ù†Ø¸Ø§ÙØ©ØŒ Ø§Ù„ÙˆØ³Ø¹ØŒ ÙˆÙ‡Ù„ Ø§Ù„Ù…ÙƒØ§Ù† ÙŠØ¨Ø§Ù† premium.\n"
            "- ØµÙˆØ± Ø§Ù„ÙƒÙˆØ¬ÙŠÙ†Ø©ØŒ Ø§Ù„Ø¯ÙˆØ´ØŒ Ø§Ù„Ø¶ÙˆØŒ ÙˆØ§Ù„Ø³Ø±ÙŠØ± ÙŠØ£Ø«Ø±ÙˆØ§ Ø¹Ù„Ù‰ conversion.\n"
            "- Ø§Ù„Ù…Ø®Ø§Ø·Ø±: Ø¸Ù„Ø§Ù…ØŒ Ø²Ø­Ù…Ø©ØŒ Ù…ÙˆØ¨ÙŠÙ„ÙŠØ§ Ù‚Ø¯ÙŠÙ…Ø©ØŒ ÙˆÙ„Ø§ ØªØ¬Ù‡ÙŠØ²Ø§Øª Ù…Ù‡Ù…Ø© Ù…ÙˆØ´ Ø¨Ø§ÙŠÙ†Ø©.\n\n"
            "For real visual analysis, run Ollama and configure OLLAMA_VISION_MODEL; the backend already accepts the image."
        )
    return (
        f"I received **{name}**. Because no server-side vision model is configured, I will not pretend I can see exact visual details. "
        "The image pipeline is ready, and with Ollama vision enabled this same upload can be analyzed visually.\n\n"
        f"Active context: **{city}**, engine price **{price}**{score_part}.\n\n"
        "- Photo quality: check natural light, wide framing, cleanliness, premium feel, and whether the room looks bookable at first glance.\n"
        "- Investment signal: images that clearly show space, sleeping capacity, kitchen/bathroom quality, view, workspace, and amenities usually help conversion.\n"
        "- Risk signals: dark rooms, tight angles, worn furniture, clutter, missing windows, or hidden bathrooms can reduce ADR and occupancy confidence.\n"
        "- Next action: attach the image to the listing, then run Host Studio scenarios for amenities and positioning.\n\n"
        "For real visual reading, run Ollama and configure OLLAMA_VISION_MODEL; the endpoint already accepts the uploaded image."
    )


def _money(payload: dict) -> str:
    price = payload.get("predicted_price_local")
    cur = payload.get("currency") or ""
    if price is None:
        return "no active price"
    return f"{price} {cur}".strip()


def _role_focus(ws: dict, language: str) -> str:
    role = ws.get("chat_role") or "guest"
    if language == "fr":
        return {
            "admin": "vue admin: adoption, qualite des donnees, roles, securite et sante plateforme",
            "host": "vue hote: prix, occupation, revenus, equipements et experience voyageur",
            "investor": "vue investisseur: marches, quartiers, rendement, risque et scenarios",
            "guest": "vue demo: fonctionnement public du produit",
        }.get(role, "vue projet")
    if language == "ar":
        return {
            "admin": "دور المدير: استعمال المنصة، جودة الداتا، الادوار، الامان وصحة النظام",
            "host": "دور المضيف: السعر، التعمير، المداخيل، التجهيزات وتجربة الضيف",
            "investor": "دور المستثمر: الاسواق، الاحياء، المردود، المخاطر والسيناريوات",
            "guest": "دور زائر: شرح عام للمنتج",
        }.get(role, "دور المشروع")
    return {
        "admin": "admin view: adoption, data quality, roles, security, and platform health",
        "host": "host view: price, occupancy, revenue, amenities, and guest conversion",
        "investor": "investor view: markets, zones, ROI-style signals, risk, and scenarios",
        "guest": "guest view: public product explanation",
    }.get(role, "project view")


def _admin_user_mix_answer(ws: dict, language: str) -> str:
    totals = ws.get("platform_totals") or {}
    users = totals.get("users", "unknown")
    props = totals.get("properties", "unknown")
    preds = totals.get("predictions", "unknown")
    if language == "fr":
        return (
            "Pour analyser le mix **hotes vs investisseurs** en Admin, je ne le lirais pas comme un simple compteur. "
            "Je le lirais comme un signal d'equilibre produit.\n\n"
            f"Aujourd'hui, le contexte Admin voit **{users} utilisateurs**, **{props} bien(s)** et **{preds} prediction(s)**. "
            "Donc la question principale est: est-ce que les roles creent vraiment de la donne utile ?\n\n"
            "- Si les **hotes** dominent mais creent peu de biens ou de predictions, le probleme est probablement l'activation: onboarding, creation de logement, ou comprehension du prix recommande.\n"
            "- Si les **investisseurs** dominent, regarde s'ils utilisent surtout les comparaisons de zones et les scenarios. Sinon, Investor lab risque d'etre percu comme une vitrine sans decision concrete.\n"
            "- Si le mix est equilibre, compare la profondeur: predictions par hote, zones consultees par investisseur, retours vers Dashboard, et frequence de retour.\n\n"
            "Mon KPI prioritaire: **actions utiles par role**, pas seulement nombre de comptes. Pour un admin, un hote actif doit produire des listings/predictions; un investisseur actif doit comparer des marches/zones."
        )
    if language == "ar":
        return (
            "باش تقيم mix بين **المضيفين والمستثمرين** في Admin، ما تشوفوش كان كعدد حسابات. شوفو كتوازن في استعمال المنتج.\n\n"
            f"حسب الكونتكست الحالي: **{users} مستخدمين**، **{props} عقار**، و **{preds} توقعات سعر**. "
            "السؤال المهم: كل دور قاعد ينتج داتا وقرارات والا لا؟\n\n"
            "- كان المضيفين برشة اما العقارات والتوقعات قليلين، المشكل غالبا في onboarding ولا في فهم Host studio.\n"
            "- كان المستثمرين برشة، راقب هل يستعملو مقارنة الاحياء والسيناريوات والا يدخلوا ويخرجوا بلا قرار.\n"
            "- كان العدد متوازن، قارن العمق: توقعات لكل مضيف، احياء مقارنة لكل مستثمر، والرجوع للـ Dashboard.\n\n"
            "اهم KPI: **افعال مفيدة لكل دور**، موش عدد الحسابات وحدو."
        )
    return (
        "I would treat **host vs investor mix** as a product-balance signal, not just a user-count metric.\n\n"
        f"Current admin context: **{users} users**, **{props} property/properties**, and **{preds} predictions**. "
        "So the key question is whether each role is producing useful project activity.\n\n"
        "- If **hosts** dominate but properties or predictions are low, the issue is likely activation: onboarding, listing creation, or trust in the recommended price.\n"
        "- If **investors** dominate, check whether they actually compare zones and scenarios. If not, Investor lab may be interesting but not decision-driving.\n"
        "- If the mix is balanced, compare depth: predictions per host, zones compared per investor, dashboard returns, and repeat sessions.\n\n"
        "The KPI I would prioritize is **useful actions by role**, not raw accounts. A healthy host creates listings/predictions; a healthy investor compares markets/zones and comes back to refine a thesis."
    )


def _conversational_answer(intent: str, payload: dict, ws: dict, message: str, language: str) -> str:
    role = ws.get("chat_role") or "guest"
    city = payload.get("city") or "the active market"
    price = _money(payload)
    score = payload.get("competitiveness_score")
    dyn = payload.get("dynamic_pricing") or {}
    rev = payload.get("revenue_estimate") or {}
    score_part = f", competitiveness **{score}**" if score is not None else ""

    if intent == "admin_user_mix":
        return _admin_user_mix_answer(ws, language)

    if language == "fr":
        if intent in {"revenue", "occupancy", "dynamic_pricing", "confidence", "competitiveness", "why_low", "why_high"}:
            return (
                f"Pour cette question, je partirais de la ligne active **{city}**: prix recommande **{price}**{score_part}.\n\n"
                f"- Cote revenu, le moteur estime une occupation autour de **{round(float(rev.get('occupancy_rate', 0)) * 100, 1)}%** si cette donnee est disponible.\n"
                f"- Cote pricing, utilise une fourchette plutot qu'un prix fixe: min **{dyn.get('min_price', 'n/a')}**, weekend **{dyn.get('weekend_price', 'n/a')}**, pic saison **{dyn.get('peak_season_price', 'n/a')}**.\n"
                "- Ma recommandation: teste un changement a la fois pendant 10-14 jours, puis compare occupation, revenu mensuel projete et score de competitivite.\n\n"
                f"Je reponds ici dans le cadre **{_role_focus(ws, language)}**."
            )
        if intent == "markets":
            return f"Les marches de reference disponibles sont: {ctx.markets_summary()}. Pour la Tunisie, le profil principal est **Tunis** avec les zones Lac 2, Carthage, Centre Ville et La Marsa."
        if intent == "tunisia":
            return f"Pour Tunis, je regarderais d'abord le quartier, la saison, la capacite et les equipements. {ctx.tunisia_blurb()} Ensuite lance une prediction Host studio pour remplacer le demo New York par ton vrai logement."
        if intent == "amenities":
            top_am = sorted(AMENITY_WEIGHTS.items(), key=lambda kv: kv[1], reverse=True)[:5]
            return "Les equipements qui bougent le plus le prix dans l'heuristique sont: " + ", ".join(f"**{n}**" for n, _ in top_am) + ". Choisis ceux qui changent vraiment la conversion, pas juste ceux qui ajoutent du cout."
        if intent == "platform":
            return "StaySense est un workspace de pricing pour location courte duree: Host studio pour modeliser un logement, Investor lab pour comparer marches/quartiers, Dashboard pour suivre les signaux, Admin pour piloter les utilisateurs et la sante plateforme."
        return (
            f"Je peux repondre a ca dans le contexte **{_role_focus(ws, language)}**.\n\n"
            f"Pour l'instant, le snapshot actif est **{city}** avec un prix recommande **{price}**{score_part}. "
            "Si tu veux une reponse plus precise, lance une prediction sur le logement ou le marche exact, puis repose la question."
        )

    if language == "ar":
        if intent in {"revenue", "occupancy", "dynamic_pricing", "confidence", "competitiveness", "why_low", "why_high"}:
            return (
                f"نبدأ من السوق النشط **{city}**: السعر المقترح **{price}**{score_part}.\n\n"
                f"- التعمير المتوقع: **{round(float(rev.get('occupancy_rate', 0)) * 100, 1)}%** اذا الداتا موجودة.\n"
                f"- استعمل range موش سعر واحد: min **{dyn.get('min_price', 'n/a')}**، weekend **{dyn.get('weekend_price', 'n/a')}**، peak **{dyn.get('peak_season_price', 'n/a')}**.\n"
                "- جرب تغيير واحد مدة 10-14 يوم، وبعد قارن التعمير، المدخول، و competitiveness score.\n\n"
                f"الجواب هذا داخل **{_role_focus(ws, language)}**."
            )
        if intent == "tunisia":
            return f"بالنسبة لتونس، ركز على الحومة، الموسم، عدد الضيوف، والتجهيزات. {ctx.tunisia_blurb()} باش تكون الاجابة ادق، اعمل prediction في Host studio لدارك الحقيقية."
        if intent == "markets":
            return f"المدن الموجودة في النموذج: {ctx.markets_summary()}. في تونس، السوق الرئيسي هو Tunis ومعاه Lac 2, Carthage, Centre Ville, La Marsa."
        return (
            f"نجم نجاوبك حسب **{_role_focus(ws, language)}**.\n\n"
            f"الـ snapshot الحالي هو **{city}** بسعر مقترح **{price}**{score_part}. "
            "كان تحب جواب ادق، اعمل prediction للسوق ولا الدار المقصودة وبعد اسألني."
        )

    if intent in {"revenue", "occupancy", "dynamic_pricing", "confidence", "competitiveness", "why_low", "why_high"}:
        return (
            f"I would start from the active **{city}** snapshot: recommended price **{price}**{score_part}.\n\n"
            f"- Revenue depends on the occupancy response; the current engine estimate is **{round(float(rev.get('occupancy_rate', 0)) * 100, 1)}%** when available.\n"
            f"- Do not use one flat price. Use the band: min **{dyn.get('min_price', 'n/a')}**, weekend **{dyn.get('weekend_price', 'n/a')}**, peak **{dyn.get('peak_season_price', 'n/a')}**.\n"
            "- Change one lever at a time for 10-14 days, then compare occupancy, projected revenue, and competitiveness score.\n\n"
            f"This answer is scoped to the **{_role_focus(ws, language)}**."
        )
    if intent == "markets":
        return f"Supported reference markets are: {ctx.markets_summary()}. Tunisia is represented by **Tunis**, with Lac 2, Carthage, Centre Ville, and La Marsa as reference zones."
    if intent == "tunisia":
        return f"For Tunis, I would start with zone, season, capacity, and amenities. {ctx.tunisia_blurb()} Run a Host studio prediction for the exact listing to replace the demo snapshot."
    if intent == "amenities":
        top_am = sorted(AMENITY_WEIGHTS.items(), key=lambda kv: kv[1], reverse=True)[:5]
        return "The highest-impact amenities in the heuristic layer are: " + ", ".join(f"**{n}**" for n, _ in top_am) + ". Prioritize the ones that improve conversion, not just the ones that add cost."
    if intent == "platform":
        return "StaySense is a short-term-rental pricing workspace: Host studio models listings, Investor lab compares markets/zones, Dashboard tracks signals, and Admin manages users and platform health."
    return (
        f"I can answer this inside the **{_role_focus(ws, language)}**.\n\n"
        f"The active snapshot is **{city}** with recommended price **{price}**{score_part}. "
        "For a sharper answer, run a prediction for the exact listing or market, then ask the same question again."
    )


def compose_answer(intent: str, payload: dict, ws: dict, message: str, language: str = "en") -> str:
    city = payload.get("city")
    price = payload.get("predicted_price_local")
    cur = payload.get("currency")
    score = payload.get("competitiveness_score")
    ws_line = ctx.workspace_sentence(ws)

    if intent == "greeting":
        city_l = city or "the active market"
        price_l = price if price is not None else "—"
        cur_l = cur or ""
        score_l = score if score is not None else "—"
        return (
            f"Hi — **{settings.APP_NAME}** copilot (**{ws.get('chat_role', 'guest')}** view). Latest row **{city_l}**: "
            f"**{price_l} {cur_l}**, competitiveness **{score_l}**. Ask anything in your own words. {ws_line}"
        )

    if intent == "thanks":
        return f"You're welcome. {ws_line}"

    if intent == "navigation":
        role = ws.get("chat_role") or "guest"
        lines = [
            "- **Dashboard** `/dashboard` — KPIs, trends, market map.",
            "- **Host studio** `/host` — listings & pricing (host, admin, legacy user tier).",
            "- **Investor lab** `/investor` — zone comparison (investor, admin).",
            "- **Assistant** `/assistant` — this chat.",
            "- **Profile** `/profile` — account.",
        ]
        if role == "admin":
            lines.append("- **Admin** `/admin` — users & system.")
        return "Navigation:\n\n" + "\n".join(lines) + f"\n\n{ws_line}"

    return _conversational_answer(intent, payload, ws, message, language)


def compose_answer(intent: str, payload: dict, ws: dict, message: str, language: str = "en") -> str:
    """Final rules fallback: answer conversationally instead of exposing ranked fact lines."""
    city = payload.get("city")
    price = payload.get("predicted_price_local")
    cur = payload.get("currency")
    score = payload.get("competitiveness_score")
    ws_line = ctx.workspace_sentence(ws)

    if intent == "greeting":
        city_l = city or "the active market"
        price_l = price if price is not None else "n/a"
        cur_l = cur or ""
        score_l = score if score is not None else "n/a"
        if language == "fr":
            return (
                f"Bonjour, je suis le copilote **{settings.APP_NAME}** en vue **{ws.get('chat_role', 'guest')}**. "
                f"Snapshot actif **{city_l}**: **{price_l} {cur_l}**, competitivite **{score_l}**. {ws_line}"
            )
        if language == "ar":
            return (
                f"اهلا، انا مساعد **{settings.APP_NAME}** لدور **{ws.get('chat_role', 'guest')}**. "
                f"السوق النشط **{city_l}**: **{price_l} {cur_l}**، score **{score_l}**. {ws_line}"
            )
        return (
            f"Hi, I am the **{settings.APP_NAME}** copilot in **{ws.get('chat_role', 'guest')}** view. "
            f"Active snapshot **{city_l}**: **{price_l} {cur_l}**, competitiveness **{score_l}**. {ws_line}"
        )

    if intent == "thanks":
        if language == "fr":
            return f"Avec plaisir. {ws_line}"
        if language == "ar":
            return f"بالشفاء. {ws_line}"
        return f"You're welcome. {ws_line}"

    if intent == "navigation":
        role = ws.get("chat_role") or "guest"
        if language == "fr":
            lines = [
                "- **Dashboard** `/dashboard` : KPIs, tendances, carte marche.",
                "- **Host studio** `/host` : logements et pricing.",
                "- **Investor lab** `/investor` : comparaison marches/quartiers.",
                "- **Assistant** `/assistant` : ce chat.",
                "- **Profile** `/profile` : compte.",
            ]
            if role == "admin":
                lines.append("- **Admin** `/admin` : utilisateurs et systeme.")
            return "Navigation:\n\n" + "\n".join(lines) + f"\n\n{ws_line}"
        if language == "ar":
            lines = [
                "- **Dashboard** `/dashboard`: KPIs، trends، وخريطة السوق.",
                "- **Host studio** `/host`: ديار الكراء والاسعار.",
                "- **Investor lab** `/investor`: مقارنة الاسواق والاحياء.",
                "- **Assistant** `/assistant`: الشات هذا.",
                "- **Profile** `/profile`: الحساب.",
            ]
            if role == "admin":
                lines.append("- **Admin** `/admin`: المستخدمين والنظام.")
            return "Navigation:\n\n" + "\n".join(lines) + f"\n\n{ws_line}"
        lines = [
            "- **Dashboard** `/dashboard`: KPIs, trends, market map.",
            "- **Host studio** `/host`: listings and pricing.",
            "- **Investor lab** `/investor`: market and zone comparison.",
            "- **Assistant** `/assistant`: this chat.",
            "- **Profile** `/profile`: account.",
        ]
        if role == "admin":
            lines.append("- **Admin** `/admin`: users and system health.")
        return "Navigation:\n\n" + "\n".join(lines) + f"\n\n{ws_line}"

    return _conversational_answer(intent, payload, ws, message, language)
