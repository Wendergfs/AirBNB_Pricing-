"""
Airbnb Smart Pricing API — main FastAPI application.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import init_db
from app.api.routes import prediction, analytics, listings, tunisia, chat, admin
from app.auth.routes import router as auth_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## 🏠 Global Airbnb Smart Pricing AI

Multi-city price prediction & market intelligence platform.

### Features
- **Auth** — Simple register/login/logout with admin roles
- **Price Prediction** — XGBoost model (10 global cities + 13 Tunisian cities)
- **Tunisia Analytics** — Season, property type, amenity impact from 10k real listings
- **RAG Chatbot** — TF-IDF retrieval over dataset knowledge base
- **BI Dashboard** — City stats, trends, price gap, revenue projections
- **Admin Panel** — User management, prediction logs, platform stats
    """,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PREFIX = "/api/v1"
app.include_router(auth_router,       prefix=PREFIX)
app.include_router(prediction.router, prefix=PREFIX)
app.include_router(analytics.router,  prefix=PREFIX)
app.include_router(listings.router,   prefix=PREFIX)
app.include_router(tunisia.router,    prefix=PREFIX)
app.include_router(chat.router,       prefix=PREFIX)
app.include_router(admin.router,      prefix=PREFIX)


@app.get("/", tags=["Health"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
