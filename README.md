<div align="center">

<br/>

<img src="https://img.shields.io/badge/🏠-Airbnb%20Smart%20Pricing%20AI-E8705A?style=for-the-badge&labelColor=2D3748&color=E8705A" height="40"/>

<br/><br/>

<p>
  <strong>AI-powered Airbnb price prediction platform</strong><br/>
  10 global cities · 13 Tunisian cities · RAG chatbot · JWT auth · Admin panel
</p>

<br/>

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black)](https://react.dev)
[![XGBoost](https://img.shields.io/badge/XGBoost-2.0-FF6600?style=flat-square&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PC9zdmc+)](https://xgboost.ai)
[![TailwindCSS](https://img.shields.io/badge/Tailwind-CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://sqlalchemy.org)
[![Tests](https://img.shields.io/badge/Tests-95%20passing-22C55E?style=flat-square&logo=pytest&logoColor=white)](./backend/tests)
[![License](https://img.shields.io/badge/License-MIT-8B5CF6?style=flat-square)](LICENSE)

<br/>

[**🚀 Quick Start**](#-quick-start) &nbsp;·&nbsp; [**📡 API Docs**](http://localhost:8000/docs) &nbsp;·&nbsp; [**📓 Notebooks**](./notebooks) &nbsp;·&nbsp; [**🧪 Tests**](#-tests)

<br/>

</div>

---

## 📌 Overview

**Airbnb Smart Pricing AI** is a full-stack data science platform that helps Airbnb hosts set optimal nightly prices using machine learning. It combines a FastAPI backend, a React BI dashboard, XGBoost price models, and a RAG chatbot — all in one ready-to-run project.

```
🌍 Global predictor    — XGBoost for 10 cities (New York, London, Paris…)
🇹🇳 Tunisia analytics  — 10,000 real listings · 13 cities · 3 seasons
🤖 RAG chatbot         — grounded retrieval + free local Ollama LLM
🔐 Auth system         — Register · Login · Logout · Admin roles
📊 BI dashboard        — 12 pages of charts, maps, and revenue tools
🛡️  Admin panel         — User management · Stats · Prediction logs
```

---

## ✨ Features

<table>
<tr>
<td width="50%">

### 🌍 Global Price Predictor
XGBoost model predicts nightly price (USD) based on city, room type, bedrooms, rating, and availability. Includes confidence interval and market position.

### 🇹🇳 Tunisia Market Intelligence
Full analytics page for 13 Tunisian cities from 10,000 real listings — city stats, seasonal pricing (High / Medium / Low), amenity impact (Pool +12%, Sea View +10%), and a Tunisia-specific predictor in TND.

### 🤖 RAG Chatbot Assistant
Grounded assistant over project pricing context and workspace data. Uses a free local Ollama text model (`llama3:latest` by default) with deterministic rule fallback when Ollama is not running.

</td>
<td width="50%">

### 🔐 Simple Auth System
Register as a regular user or admin (using code `ADMIN2024`). Login returns a JWT token valid for 24 hours. No external dependencies — uses Python stdlib `hashlib.sha256`.

### 📊 BI Dashboard (7 pages)
Price trends, price gap analysis (actual vs AI), revenue projections, geographic neighbourhood heatmap, listings CRUD, and global market overview.

### 🛡️ Admin Panel
View all registered users, promote/disable accounts, inspect every prediction request, and see platform-wide KPIs.

</td>
</tr>
</table>

---

## 🖥️ Dashboard Pages

| Page | Route | Description |
|------|-------|-------------|
| 🏠 Overview | `/` | Global KPIs, city bar chart, stats table |
| 💡 Price Predictor | `/predict` | Enter listing details → get AI price |
| 📈 Trends | `/trends` | 12-month multi-city line chart |
| 🎯 Price Gap | `/price-gap` | Actual vs AI-predicted per city |
| 💰 Revenue | `/revenue` | Occupancy slider → projected revenue |
| 🗺️ Geographic | `/geographic` | Neighbourhood heatmap + radar |
| 🏡 Listings | `/listings` | Full CRUD with AI price column |
| 🇹🇳 Tunisia | `/tunisia` | 4-tab: overview · predictor · seasons · amenities |
| 🤖 AI Assistant | `/chat` | RAG chatbot with suggestions |
| 🛡️ Admin | `/admin` | Users · stats · prediction logs |
| 👤 Profile | `/profile` | Account info + security |

---

## 🚀 Quick Start

### Prerequisites

| Tool | Version | Download |
|------|---------|----------|
| Python | 3.9+ | [python.org](https://python.org/downloads) ⚠️ *Check "Add to PATH"* |
| Node.js | 18+ | [nodejs.org](https://nodejs.org) |
| Git | any | [git-scm.com](https://git-scm.com) |

---

### 1 — Clone the repo

```bash
git clone https://github.com/selimbenfraj/AirBnB-Pricing.git
cd AirBnB-Pricing/airbnb-final
```

---

### 2 — Backend

```powershell
cd backend

# Create virtual environment
python -m venv .venv

# Activate — Windows PowerShell
.venv\Scripts\Activate.ps1

# Activate — Windows CMD
.venv\Scripts\activate.bat

# Activate — macOS / Linux
source .venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Setup environment
copy .env.example .env      # Windows
cp .env.example .env        # macOS/Linux

# Optional free LLM chatbot
ollama list
# Set OLLAMA_TEXT_MODEL in backend/.env to an installed model, e.g. llama3:latest

# Start the API
python -m uvicorn app.main:app --reload --port 8000
```

> ✅ API running at **http://localhost:8000**  
> ✅ Interactive docs at **http://localhost:8000/docs**

---

### 3 — Frontend *(new terminal)*

```bash
cd frontend
npm install
npm run dev
```

> ✅ Dashboard at **http://localhost:5173**

---

### 4 — Seed the database *(new terminal, run once)*

```bash
cd airbnb-final               # project root
python seed_db.py
```

Expected output:
```
👤 Admin user:
   ✅ Admin created: admin@airbnb-pricing.com  (password: Admin123!)
📋 Seeding 500 listings…
✅ Done!  Listings in DB: 500  Users in DB: 1
```

---

### 5 — Login

Open **http://localhost:5173** and sign in:

```
Email:    admin@airbnb-pricing.com
Password: Admin123!
```

To **register as admin** from the app, use the Sign Up form with admin code: `ADMIN2024`

---

## 🐳 Docker (one command)

```bash
docker-compose up --build
```

| Service | URL |
|---------|-----|
| Dashboard | http://localhost |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

---

## 📡 API Reference

| Method | Endpoint | Auth | Description |
|--------|----------|:----:|-------------|
| `POST` | `/api/v1/auth/register` | — | Register (add `admin_code` for admin role) |
| `POST` | `/api/v1/auth/login` | — | Login → JWT token |
| `GET` | `/api/v1/auth/me` | ✓ | Current user profile |
| `POST` | `/api/v1/auth/logout` | — | Logout |
| `POST` | `/api/v1/predict/` | ✓ | Global price prediction (USD) |
| `GET` | `/api/v1/analytics/overview` | ✓ | Market KPIs |
| `GET` | `/api/v1/analytics/price-trends` | ✓ | 12-month trends |
| `GET` | `/api/v1/analytics/price-gap` | ✓ | Actual vs AI gap |
| `GET` | `/api/v1/analytics/revenue-projections` | ✓ | Revenue forecast |
| `POST` | `/api/v1/tunisia/predict` | ✓ | Tunisia price (TND) |
| `GET` | `/api/v1/tunisia/market-overview` | ✓ | Tunisia KPIs |
| `GET` | `/api/v1/tunisia/season-analysis` | ✓ | High/Medium/Low seasons |
| `GET` | `/api/v1/tunisia/amenity-impact` | ✓ | Amenity price premiums |
| `POST` | `/api/v1/chat/message` | — | RAG chatbot |
| `GET` | `/api/v1/admin/stats` | 🛡️ Admin | Platform statistics |
| `GET` | `/api/v1/admin/users` | 🛡️ Admin | All users |
| `PATCH` | `/api/v1/admin/users/{id}` | 🛡️ Admin | Update role / status |
| `DELETE` | `/api/v1/admin/users/{id}` | 🛡️ Admin | Delete user |

---

## 🧪 Tests

```bash
cd backend

pytest tests/ -v                          # all 95 tests
pytest tests/test_auth.py -v              # 18  auth tests
pytest tests/test_admin.py -v             # 15  admin tests
pytest tests/test_tunisia_chat.py -v      # 26  Tunisia + chatbot
pytest tests/test_prediction.py -v        # 13  prediction
pytest tests/test_analytics.py -v         # 20  BI analytics
pytest tests/test_integration.py -v       # 20  end-to-end
pytest tests/ --cov=app --cov-report=term-missing   # with coverage
```

---

## 🤖 Train ML Models

```bash
# Tunisia model — uses bundled 10k dataset (~30 seconds)
python train_tunisia_model.py

# Global model — synthetic 30k rows (~2 minutes)
python train_model.py --demo
```

After training, `.joblib` artifacts are saved automatically. Restart the backend to load them. Without training, the API uses a built-in rule-based predictor that works immediately.

---

## 🇹🇳 Tunisia Dataset

| Property | Value |
|----------|-------|
| **Rows** | 10,000 listings |
| **Cities** | 13 — Tunis, Djerba, Sousse, Hammamet, La Marsa… |
| **Property types** | Studio · Apartment · Loft · Penthouse · Villa |
| **Seasons** | High (summer) · Medium (spring/autumn) · Low (winter) |
| **Price range** | 51 – 604 TND/night · avg 213 TND ≈ $69 USD |
| **Features** | Price · Occupancy · Monthly revenue · Rating · Reviews · Amenities |

**Key insights:**

| Factor | Impact |
|--------|--------|
| 🏊 Pool | **+12%** price premium |
| 🌊 Sea View | **+10%** price premium |
| ☀️ High vs Low season | **+55%** higher in summer |
| 🏡 Villa vs Apartment | **+45%** more expensive |
| ⭐ Rating 4.5+ | **+10–15%** price premium |

---

## 📓 Notebooks

| # | Notebook | Output |
|---|----------|--------|
| 01 | `01_EDA.ipynb` — Price distributions, city comparisons, geo scatter | `clean_listings.parquet` |
| 02 | `02_Feature_Engineering.ipynb` — Log-price, target encoding, StandardScaler | `features.parquet` + encoders |
| 03 | `03_Model_Training.ipynb` — XGBoost with 12 quality tests | `xgb_model.joblib` |
| 04 | `04_Tunisia_Model.ipynb` — Tunisia XGBoost with amenity analysis | `tunisia_xgb_model.joblib` |

---

## 🗂️ Project Structure

```
airbnb-final/
│
├── 📓 notebooks/              Kaggle ML notebooks (EDA → Training)
│
├── ⚙️  backend/
│   ├── app/
│   │   ├── main.py            FastAPI entry point
│   │   ├── core/              Config + SQLAlchemy ORM
│   │   ├── auth/              Register · Login · JWT · SHA-256 hashing
│   │   ├── api/routes/        prediction · analytics · listings · tunisia · chat · admin
│   │   ├── ml/
│   │   │   ├── predictor.py   Global XGBoost → rule-based fallback
│   │   │   └── tunisia/       Tunisia model + 10k dataset (bundled)
│   │   ├── chatbot/engine.py  Grounded RAG + Ollama LLM
│   │   └── services/          BI data engine
│   └── tests/                 95 tests across 8 files
│
├── 🎨 frontend/src/
│   ├── context/AuthContext    JWT state + axios interceptor
│   ├── components/            Sidebar + shared UI
│   └── pages/                 12 pages
│
├── 🐳 docker-compose.yml
├── 🌱 seed_db.py              Creates DB + default admin user
├── 🤖 train_model.py          Global model training
└── 🇹🇳 train_tunisia_model.py  Tunisia model training
```

---

## 🛠️ Tech Stack

**Backend** — FastAPI · SQLAlchemy · XGBoost · python-jose · SQLite  
**Frontend** — React 18 · Vite · TailwindCSS · Recharts · Axios  
**ML** — XGBoost · scikit-learn · pandas · numpy  
**Auth** — JWT (python-jose) · SHA-256 password hashing (stdlib only)  
**DevOps** — Docker Compose · Nginx · Pytest

---

## 🔧 Troubleshooting

| Error | Fix |
|-------|-----|
| `uvicorn not recognized` | Use `python -m uvicorn app.main:app --reload --port 8000` |
| `Activate.ps1 cannot be loaded` | Run `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser` |
| `greenlet build failed` | `pip install greenlet==3.0.3` then retry |
| Ollama chatbot falls back to rules | Start Ollama on `http://localhost:11434` and set `OLLAMA_TEXT_MODEL` to an installed model such as `llama3:latest` |
| Login button spins forever | Run `python seed_db.py` — database is empty |
| White screen / React error | Press F12 → Console → share the red error message |
| Port already in use | Use `--port 8001` and update `vite.config.js` proxy |

---

## 👥 Authors

**Gafsi Mohamed Aziz** &nbsp;·&nbsp; **Selim Ben Fraj** — [@selimbenfraj](https://github.com/selimbenfraj)

---

## 📄 Data Sources

- **Global cities** — [Inside Airbnb](http://insideairbnb.com/get-the-data/) (New York · London · Paris · Amsterdam · Barcelona · Berlin · Tokyo · Sydney · Toronto · Los Angeles)
- **Tunisia** — Tunisia Apartments Dataset (10,000 listings · 13 cities)

---

<div align="center">

<br/>

⭐ **Star this repo if it helped you!**

<br/>

*Made with ❤️ in Tunisia*

</div>
