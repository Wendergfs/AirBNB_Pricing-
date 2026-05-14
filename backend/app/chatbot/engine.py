"""
RAG Chatbot — Retrieval-Augmented Generation for Airbnb pricing Q&A.

Architecture:
  1. Knowledge base — built from Tunisia dataset (10k rows) + static docs
  2. TF-IDF retriever — lightweight, no external vector DB needed
  3. Generator - free local Ollama text model (graceful fallback to template answers)

Topics covered:
  - Tunisia pricing by city, season, property type, amenity
  - Global city comparisons (10 cities, USD)
  - Seasonality effects, revenue optimisation, platform usage
"""
import re
import math
import logging
from typing import List
from pathlib import Path
from datetime import datetime

import pandas as pd
import numpy as np
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

TUNISIA_DATA = Path(__file__).parent.parent / "ml" / "tunisia" / "tunisia_listings.csv"

# ── Static knowledge documents ────────────────────────────────────────────────
STATIC_DOCS = [
    {
        "id": "platform_overview",
        "title": "Platform Overview",
        "content": (
            "The Global Airbnb Smart Pricing AI helps hosts set optimal nightly prices. "
            "It covers 10 global cities and 13 Tunisian cities using XGBoost ML models. "
            "Features include price predictor, BI dashboard, Tunisia market analytics, "
            "revenue projections, geographic heat maps, and a RAG chatbot assistant."
        ),
        "tags": ["platform", "overview", "features", "tool"],
    },
    {
        "id": "prediction_howto",
        "title": "How to Use the Price Predictor",
        "content": (
            "Global predictor: select city, room type, bedrooms, bathrooms, accommodates, "
            "review score, availability. Click Predict Price for a USD price with confidence interval. "
            "Tunisia predictor: select city, property type, season (High/Medium/Low), rooms, "
            "rating, occupancy rate, check amenities. Gets price in TND and USD. "
            "Market position: below_market means you can raise price, at_market is optimal, "
            "above_market means risk of lower occupancy."
        ),
        "tags": ["predictor", "how to", "tutorial", "guide", "use"],
    },
    {
        "id": "global_cities",
        "title": "Global Cities and Prices",
        "content": (
            "10 supported global cities with average nightly prices in USD: "
            "New York $185, Los Angeles $170, London £125 GBP, Sydney $145 AUD, "
            "Paris €130 EUR, Amsterdam €120 EUR, Toronto $120 CAD, Tokyo ¥16000 JPY, "
            "Barcelona €98 EUR, Berlin €88 EUR. "
            "New York is most expensive. Berlin is most affordable. "
            "London has the most listings. Currency conversion is automatic."
        ),
        "tags": ["cities", "global", "new york", "london", "paris", "berlin", "prices"],
    },
    {
        "id": "tunisia_overview",
        "title": "Tunisia Market Overview",
        "content": (
            "Tunisia has 13 supported cities: Tunis, Ariana, La Marsa, Sousse, Monastir, "
            "Nabeul, Hammamet, Djerba, Mahdia, Sfax, Bizerte, Kelibia, Gabes. "
            "Average nightly price is approximately 213 TND (about $69 USD). "
            "Djerba commands the highest average price at 223 TND. "
            "Tunis is the most affordable at 204 TND average. "
            "Property types: Studio, Apartment, Loft, Penthouse, Villa. "
            "Villas are 45% more expensive than apartments. Prices are in Tunisian Dinar (TND)."
        ),
        "tags": ["tunisia", "cities", "tnd", "dinar", "djerba", "tunis", "sousse", "hammamet"],
    },
    {
        "id": "tunisia_seasons",
        "title": "Seasonal Pricing in Tunisia",
        "content": (
            "Tunisia has three pricing seasons. High season (June–August): prices are 25% above "
            "average, occupancy peaks at 65–74%. Average price 267 TND. "
            "Medium season (spring/autumn March–May, September–November): prices at baseline, "
            "occupancy 50–60%. Average price 213 TND. "
            "Low season (December–February): prices 22% below average, occupancy 35–45%. "
            "Average price 172 TND. Coastal cities Djerba, Hammamet, Sousse, Kelibia see "
            "the biggest seasonal swings due to beach tourism."
        ),
        "tags": ["season", "seasonality", "high", "low", "summer", "winter", "june", "august"],
    },
    {
        "id": "amenity_impact",
        "title": "Amenity Price Impact in Tunisia",
        "content": (
            "Amenity price premiums in Tunisia from highest to lowest: "
            "Pool (+12% price premium), Sea View (+10%), Balcony (+6%), "
            "Air Conditioning (+5%), Parking (+4%), Wifi (+3%), "
            "Security (+3%), Kitchen (+3%), Washer (+2%), Heating (+2%). "
            "A villa with Pool and Sea View in Djerba in High season can exceed 580 TND/night. "
            "Wifi is expected by guests and barely affects the price anymore."
        ),
        "tags": ["amenities", "pool", "sea view", "air conditioning", "wifi", "revenue", "premium"],
    },
    {
        "id": "property_types",
        "title": "Property Type Pricing",
        "content": (
            "Tunisia property type price multipliers vs base: "
            "Villa 1.45x (most expensive), Penthouse 1.30x, Loft 1.10x, "
            "Apartment 1.00x (baseline), Studio 0.72x (most affordable). "
            "Global room types: Entire home 1.00x, Hotel room 0.70x, "
            "Private room 0.45x, Shared room 0.25x. "
            "Entire homes earn more than 2x private rooms on average."
        ),
        "tags": ["villa", "apartment", "studio", "penthouse", "loft", "room type", "entire home"],
    },
    {
        "id": "revenue_tips",
        "title": "Revenue Optimisation Tips",
        "content": (
            "Top strategies to maximise Airbnb revenue: "
            "1. Raise prices 25% in High season — biggest revenue lever in Tunisia. "
            "2. Add a pool — increases price 12% and booking desirability significantly. "
            "3. Maintain rating above 4.5 — unlocks 10–15% price premium. "
            "4. List 200+ days per year to maximise annual revenue. "
            "5. Compare to neighbourhood average on the Geographic page. "
            "6. Sea View commands 10% premium in coastal cities — worth investing in view-facing rooms. "
            "7. Use the Revenue Projections page to test different occupancy scenarios."
        ),
        "tags": ["revenue", "tips", "optimize", "strategy", "pricing", "rating", "occupancy"],
    },
    {
        "id": "price_gap",
        "title": "Price Gap Analysis",
        "content": (
            "The Price Gap Analysis page compares actual host prices to AI-predicted optimal prices. "
            "Positive gap means the listing is under-priced (AI suggests higher). "
            "Negative gap means the listing is over-priced (risk of lower occupancy). "
            "Overpriced listings typically see occupancy drop 15–20%. "
            "The platform shows overpriced and underpriced listings per city."
        ),
        "tags": ["price gap", "overpriced", "underpriced", "analysis", "actual", "predicted"],
    },
    {
        "id": "admin_features",
        "title": "Admin Panel Features",
        "content": (
            "The Admin Panel is accessible only to admin-role users. Features: "
            "User management — view all users, promote to admin, disable/enable accounts, delete. "
            "Platform statistics — total users, active users, recent signups, prediction counts. "
            "Prediction logs — see every price prediction made, filter by city. "
            "Default admin: admin@airbnb-pricing.com / Admin123! (after running seed_db.py)."
        ),
        "tags": ["admin", "panel", "users", "management", "statistics", "logs"],
    },
    {
        "id": "auth_features",
        "title": "Authentication",
        "content": (
            "The platform uses JWT authentication. Register at /auth with email, username, password. "
            "Login returns a Bearer token valid for 24 hours. All dashboard pages require login. "
            "Admin pages additionally require the admin role. "
            "Passwords are hashed with bcrypt. Tokens are signed with HMAC-SHA256."
        ),
        "tags": ["auth", "login", "register", "jwt", "token", "security", "password"],
    },
]


# ── TF-IDF Retriever ──────────────────────────────────────────────────────────
class TFIDFRetriever:
    """Lightweight TF-IDF retriever — no external vector DB dependencies."""

    def __init__(self):
        self.docs  = []
        self.matrix = None
        self.vocab  = {}

    def _tokenize(self, text: str) -> List[str]:
        text = re.sub(r"[^a-z0-9\s]", " ", text.lower())
        return [t for t in text.split() if len(t) > 2]

    def _build(self):
        all_tokens, doc_tokens = [], []
        for doc in self.docs:
            combined = f"{doc['title']} {doc['content']} {' '.join(doc.get('tags', []))}"
            tokens = self._tokenize(combined)
            doc_tokens.append(tokens)
            all_tokens.extend(tokens)

        vocab = sorted(set(all_tokens))
        self.vocab = {w: i for i, w in enumerate(vocab)}
        V, N = len(vocab), len(self.docs)

        tf = np.zeros((N, V))
        for i, tokens in enumerate(doc_tokens):
            for t in tokens:
                if t in self.vocab:
                    tf[i, self.vocab[t]] += 1
            if tf[i].sum() > 0:
                tf[i] /= tf[i].sum()

        df  = (tf > 0).sum(axis=0)
        idf = np.log((N + 1) / (df + 1)) + 1
        self.matrix = tf * idf

    def add_docs(self, docs: List[dict]):
        self.docs.extend(docs)
        self._build()

    def retrieve(self, query: str, top_k: int = 3) -> List[dict]:
        if self.matrix is None or not self.docs:
            return self.docs[:top_k]

        q_tokens = self._tokenize(query)
        q_vec    = np.zeros(len(self.vocab))
        for t in q_tokens:
            if t in self.vocab:
                q_vec[self.vocab[t]] += 1
        if q_vec.sum() > 0:
            q_vec /= q_vec.sum()

        scores     = self.matrix @ q_vec
        top_idx    = scores.argsort()[::-1][:top_k]
        return [self.docs[i] for i in top_idx if scores[i] > 0]


# ── Chat Session ──────────────────────────────────────────────────────────────
class ChatSession:
    def __init__(self, session_id: str):
        self.session_id  = session_id
        self.history: List[dict] = []
        self.created_at  = datetime.utcnow()

    def add(self, role: str, content: str):
        self.history.append({
            "role": role, "content": content,
            "ts": datetime.utcnow().isoformat(),
        })

    def get_context(self, last_n: int = 6) -> str:
        recent = self.history[-last_n:]
        return "\n".join(f"{m['role'].upper()}: {m['content']}" for m in recent)


# ── RAG Engine ────────────────────────────────────────────────────────────────
class RAGChatbot:

    def __init__(self):
        self.retriever = TFIDFRetriever()
        self.sessions: dict = {}
        self._build_knowledge_base()

    def _build_knowledge_base(self):
        docs = list(STATIC_DOCS)

        if TUNISIA_DATA.exists():
            try:
                df = pd.read_csv(TUNISIA_DATA)
                for city in df["city"].unique():
                    sub = df[df["city"] == city]
                    avg_p   = sub["price"].mean()
                    avg_rev = sub["monthly_revenue"].mean()
                    avg_occ = sub["occupancy_rate"].mean()
                    top_p   = sub.groupby("property_type")["price"].mean().idxmax()
                    high_p  = sub[sub["season"] == "High"]["price"].mean()
                    low_p   = sub[sub["season"] == "Low"]["price"].mean()
                    docs.append({
                        "id":    f"city_{city.lower().replace(' ', '_')}",
                        "title": f"Tunisia — {city}",
                        "content": (
                            f"{city} is a Tunisian Airbnb market with {len(sub):,} listings. "
                            f"Average nightly price: {avg_p:.0f} TND. "
                            f"High season average: {high_p:.0f} TND. "
                            f"Low season average: {low_p:.0f} TND. "
                            f"Average monthly revenue: {avg_rev:.0f} TND. "
                            f"Average occupancy: {avg_occ*100:.0f}%. "
                            f"Most profitable property type in {city}: {top_p}."
                        ),
                        "tags": ["tunisia", city.lower(), "price", "revenue", "occupancy"],
                    })
                logger.info("Knowledge base: %d docs (%d from dataset)", len(docs), len(df["city"].unique()))
            except Exception as e:
                logger.error("Dataset doc build failed: %s", e)
        else:
            logger.warning("Tunisia dataset not found — using static docs only")

        self.retriever.add_docs(docs)

    def _build_prompt(self, query: str, retrieved: List[dict], history: str) -> str:
        context = "\n\n".join(
            f"[{d['title']}]\n{d['content']}" for d in retrieved
        )
        return (
            "You are an expert Airbnb pricing assistant for the Global Airbnb Smart Pricing AI. "
            "Help hosts maximise revenue with data-driven pricing advice. "
            "Be concise, specific, and always cite numbers when available. "
            "Tunisia prices are in TND (Tunisian Dinar). Global prices in USD unless stated. "
            "\n\nKNOWLEDGE:\n" + context +
            ("\n\nCONVERSATION HISTORY:\n" + history if history.strip() else "") +
            f"\n\nUSER: {query}\nASSISTANT:"
        )

    def _template_answer(self, query: str, retrieved: List[dict]) -> str:
        if not retrieved:
            return (
                "I can help with Airbnb pricing! Ask me about Tunisia cities, "
                "seasonal pricing, amenity impact, or how to use the platform."
            )
        best = retrieved[0]
        content  = best["content"]
        q_words  = set(query.lower().split())
        sentences = content.split(". ")
        scored = sorted(
            [(len(q_words & set(s.lower().split())), s) for s in sentences],
            reverse=True
        )
        answer = ". ".join(s for _, s in scored[:3] if s.strip())
        if not answer:
            answer = sentences[0]
        return answer.strip() + ("." if not answer.endswith(".") else "")

    def chat(self, session_id: str, message: str) -> dict:
        if session_id not in self.sessions:
            self.sessions[session_id] = ChatSession(session_id)
        session   = self.sessions[session_id]
        retrieved = self.retriever.retrieve(message, top_k=3)
        history   = session.get_context(last_n=6)

        # Try free local Ollama text model
        answer = None
        model = (settings.OLLAMA_TEXT_MODEL or "").strip()
        if model:
            try:
                prompt = self._build_prompt(message, retrieved, history)
                response = httpx.post(
                    f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat",
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "stream": False,
                        "options": {"temperature": 0.25, "top_p": 0.9, "num_predict": 700},
                    },
                    timeout=settings.OLLAMA_TEXT_TIMEOUT_SECONDS,
                )
                response.raise_for_status()
                data = response.json()
                answer = ((data.get("message") or {}).get("content") or "").strip()
            except Exception as e:
                logger.warning("Ollama text call failed (%s) - using template", e)

        if not answer:
            answer = self._template_answer(message, retrieved)

        session.add("user",      message)
        session.add("assistant", answer)

        return {
            "session_id": session_id,
            "answer":     answer,
            "sources":    [{"title": d["title"], "id": d["id"]} for d in retrieved],
            "turn":       sum(1 for m in session.history if m["role"] == "user"),
        }

    def get_history(self, session_id: str) -> List[dict]:
        return self.sessions.get(session_id, ChatSession(session_id)).history

    def clear_session(self, session_id: str):
        self.sessions.pop(session_id, None)


# Singleton
chatbot = RAGChatbot()
