"""Role-specific professional starter prompts (FR/EN) — user may ask anything; these are optional shortcuts."""

from __future__ import annotations

SUGGESTIONS_BY_ROLE: dict[str, list[dict[str, str]]] = {
    "guest": [
        {"category": "Discovery", "question": "What does StaySense do for a host before I create an account?"},
        {"category": "Demo", "question": "Walk me through how a nightly price and confidence band are produced in this engine."},
        {"category": "Markets", "question": "Which cities are modelled out of the box and how should I read the zone list for Tunis?"},
        {"category": "Trust", "question": "How is explainability surfaced so I am not staring at a black-box number?"},
        {"category": "Product", "question": "What pages exist in the workspace and what is each one optimised for?"},
        {"category": "Upgrade", "question": "What do I unlock in this chat once I am signed in with a real listing?"},
        {"category": "Compare", "question": "How is this different from tracking comps manually in a spreadsheet?"},
        {"category": "Next step", "question": "If I only had ten minutes to evaluate the product, what flow would you recommend?"},
        {"category": "Tunisian Arabic", "question": "شنوة تنجم تعمل StaySense لمضيف في تونس قبل ما يعمل حساب؟"},
    ],
    "host": [
        {"category": "ADR vs occupancy", "question": "For my current snapshot, where would you push ADR first without crushing occupancy — and why?"},
        {"category": "Weekend / weekday", "question": "How should I interpret the weekend vs weekday price spread in my dynamic band, concretely?"},
        {"category": "Drivers", "question": "Which positive and negative drivers in the explainability block matter most for my city right now?"},
        {"category": "Experiment", "question": "Propose a disciplined 14-day pricing experiment I can run and how I would read success vs noise."},
        {"category": "Tunis", "question": "I am positioning a listing in Tunis for high season — what trade-offs does the engine highlight for that market?"},
        {"category": "Amenities", "question": "Given my attributes, which amenity or trust lever would you prioritise next for incremental ADR?"},
        {"category": "Reviews", "question": "How does review score and volume interact with the implied rate in this model?"},
        {"category": "Ops", "question": "What is the fastest way in Host studio to refresh the numbers this assistant is using?"},
        {"category": "Tunisian Arabic", "question": "عندي دار كراء في تونس، شنوما اهم حاجات نبدلهم باش نحسن السعر والتعمير؟"},
    ],
    "investor": [
        {"category": "Thesis", "question": "In one sentence, give an investment thesis for this snapshot and a confidence label (low/medium/high)."},
        {"category": "Top risks", "question": "List the top 5 investment risks visible in this snapshot, ranked by severity."},
        {"category": "Return drivers", "question": "Which 3 levers (ADR, occupancy, fees, renovation) will most quickly change projected returns? Quantify direction."},
        {"category": "Sensitivity", "question": "Estimate impact: -10% ADR, +10% occupancy — percent change in annual revenue."},
        {"category": "Due diligence", "question": "What 5 data checks or documents should I request from a seller to validate these signals?"},
        {"category": "Financing", "question": "Which financing assumptions (LTV, rate, vacancy buffer) most affect viability — give simple thresholds."},
        {"category": "Portfolio", "question": "If buying two listings with these snapshots, suggest a 3-point diversification rule and rationale."},
        {"category": "Exit", "question": "What market signs here indicate good resale/liquidity over 12–24 months?"},
        {"category": "Quick red flags", "question": "Give 3 concise red flags that would make you pause on this deal."},
        {"category": "Next steps", "question": "Recommend one immediate next action for an investor (e.g., run Predict, request comps, site visit checklist)."},
        {"category": "Tunisian Arabic", "question": "شنوة الاحياء في تونس اللي نستحق نقارنهم في Investor lab، وباش نحكم عليهم؟"},
    ],
    "admin": [
        {"category": "Health", "question": "What platform-wide signals should I watch weekly to catch drift or adoption issues early?"},
        {"category": "Users", "question": "How should I think about host vs investor mix when reviewing accounts in Admin?"},
        {"category": "Security", "question": "What are the non-negotiables for JWT sessions and privileged routes in this codebase’s design?"},
        {"category": "Capacity", "question": "Which metrics endpoint or log would you inspect first if latency on pricing calls increased?"},
        {"category": "Quality", "question": "How do I validate that explainability outputs remain aligned after a model artifact swap?"},
        {"category": "Governance", "question": "What is a sensible policy for who receives admin role in a production tenant?"},
        {"category": "Adoption", "question": "Which user actions correlate with sticky usage in this product and how would you measure them?"},
        {"category": "Escalation", "question": "When an operator sees inconsistent prices across UI and API, what structured checklist would you run?"},
        {"category": "Tunisian Arabic", "question": "كمدير، شنوما المؤشرات اللي نراقبهم باش نعرف المنصة تخدم مليح؟"},
    ],
}
