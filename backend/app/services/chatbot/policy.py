from __future__ import annotations

import re

PROJECT_TERMS = frozenset(
    """
    staysense airbnb short rental nightly price pricing adr occupancy revenue revpar forecast prediction model engine
    listing property properties house houses home apartment villa room rooms guest guests host investor admin dashboard
    market markets city cities country countries zone zones neighborhood neighbourhood quartier pays ville maison logement
    image photo picture analyse analyze investment invest roi
    hote investisseur administrateur prix revenu occupation saison equipement amenity amenities wifi pool parking review
    tunis tunisia tunisie tnd marsa carthage sousse hammamet lac menzah
    دار كراء سعر اسعار بيت شقة فيلا تونس حي احياء منطقة مناطق مدينة مدن بلاد مضيف مستثمر مدير
    دار كرا كراء سوم سومة حومة حوم فلوس مردود ستايسنس
    """.split()
)

CASUAL_TERMS = frozenset(
    """
    hi hello hey bonjour salut merci thanks thank صباح مساء ahla ahlan chnoua chnowa شنو شنوة سلام يعطيك
    """.split()
)

HOST_ONLY_TERMS = frozenset(
    """
    my listing my property host studio amenities reviews superhost instant book guest message calendar
    mon annonce ma propriete mes biens hote equipements avis voyageur
    اعلاني عقاري ضيوف تجهيزات تقييمات مضيف
    """.split()
)

INVESTOR_ONLY_TERMS = frozenset(
    """
    investor investment invest roi cap rate yield buy purchase acquisition portfolio diligence diversification
    investisseur investissement rendement acheter achat portefeuille opportunite
    مستثمر استثمار مردود شراء محفظة فرصة
    """.split()
)

ADMIN_ONLY_TERMS = frozenset(
    """
    admin administrator user users account accounts jwt route routes latency logs metrics health system platform-wide
    administrateur utilisateurs comptes securite metriques logs
    مدير مستخدمين حسابات صلاحيات سجلات نظام
    """.split()
)


def _norm(text: str) -> str:
    lowered = text.strip().lower()
    lowered = lowered.replace("é", "e").replace("è", "e").replace("ê", "e").replace("à", "a").replace("ç", "c")
    return re.sub(r"\s+", " ", lowered)


def _contains_any(text: str, terms: frozenset[str]) -> bool:
    padded = f" {text} "
    return any(term in padded for term in terms)


def detect_language(message: str) -> str:
    if re.search(r"[\u0600-\u06ff]", message):
        return "ar"
    t = _norm(message)
    if any(w in t for w in ("bonjour", "salut", "merci", "comment", "pourquoi", "prix", "hote", "investisseur", "quartier")):
        return "fr"
    return "en"


def normalize_language(value: str | None, message: str) -> str:
    if not value:
        return detect_language(message)
    v = value.strip().lower()
    if v.startswith("fr"):
        return "fr"
    if v.startswith("ar"):
        return "ar"
    if v.startswith("en"):
        return "en"
    return detect_language(message)


def scope_violation(message: str, chat_role: str) -> str | None:
    t = _norm(message)
    if not t:
        return None

    if not (_contains_any(t, PROJECT_TERMS) or _contains_any(t, CASUAL_TERMS)):
        return "off_topic"

    if chat_role == "admin":
        return None
    # Keep tested role boundaries: cross-role investor/host questions require the
    # matching workspace role, while image uploads can still be analyzed when the
    # route passes image_data and bypasses this policy check.
    if chat_role == "host" and _contains_any(t, INVESTOR_ONLY_TERMS):
        return "host_investor_boundary"
    if chat_role == "investor" and _contains_any(t, HOST_ONLY_TERMS):
        return "investor_host_boundary"
    if chat_role in {"host", "investor", "guest"} and _contains_any(t, ADMIN_ONLY_TERMS):
        return "admin_boundary"
    if chat_role == "guest" and (_contains_any(t, HOST_ONLY_TERMS) or _contains_any(t, INVESTOR_ONLY_TERMS)):
        return "guest_boundary"
    return None


def refusal_message(reason: str, chat_role: str, language: str) -> str:
    if language == "fr":
        base = {
            "off_topic": "Je peux aider seulement sur StaySense: logements, villes, quartiers, prix, revenus, occupation et workflows du projet.",
            "host_investor_boundary": "Vue hote: je ne peux pas traiter les questions d'investissement ou ROI.",
            "investor_host_boundary": "Vue investisseur: je ne peux pas traiter les donnees operationnelles privees d'un hote.",
            "admin_boundary": "Cette question est reservee a la vue admin.",
            "guest_boundary": "Connecte-toi avec un role hote ou investisseur pour ce niveau de detail.",
        }.get(reason, "Je dois rester dans le perimetre de StaySense.")
        return f"{base} Je peux reformuler vers un angle autorise pour le role **{chat_role}**."
    if language == "ar":
        base = {
            "off_topic": "نجم نعاونك كان في StaySense: ديار الكراء، المدن، الاحياء، الاسعار، المداخيل، ونسبة التعمير.",
            "host_investor_boundary": "في دور المضيف، ما نجمش نجاوب على اسئلة الاستثمار والـ ROI.",
            "investor_host_boundary": "في دور المستثمر، ما نجمش نستعمل معطيات تشغيلية خاصة بمضيف.",
            "admin_boundary": "السؤال هذا خاص بدور المدير.",
            "guest_boundary": "يلزمك تدخل بدور مضيف ولا مستثمر للتفاصيل هاذي.",
        }.get(reason, "لازم نبقى داخل نطاق StaySense.")
        return f"{base} اسألني على موضوع مناسب لدور **{chat_role}**."
    base = {
        "off_topic": "I can only help with StaySense: homes, cities, countries, neighborhoods, pricing, revenue, occupancy, and project workflows.",
        "host_investor_boundary": "Host view: I cannot answer investor, acquisition, or ROI questions.",
        "investor_host_boundary": "Investor view: I cannot answer private host operations or listing-management questions.",
        "admin_boundary": "That question is reserved for the admin view.",
        "guest_boundary": "Sign in as a host or investor for that level of detail.",
    }.get(reason, "I need to stay inside StaySense.")
    return f"{base} Ask an allowed question for the **{chat_role}** role and I will answer from the project data."
