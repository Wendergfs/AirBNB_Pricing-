.PHONY: help install dev test test-all test-auth test-admin test-tunisia \
        test-cov seed seed-clear train train-demo train-tunisia \
        frontend-install frontend-dev frontend-build \
        docker-up docker-down docker-logs clean

CYAN  := \033[36m
RESET := \033[0m
BOLD  := \033[1m

help: ## Show all available commands
	@echo "$(BOLD)Airbnb Smart Pricing AI$(RESET)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN{FS=":.*?## "}{printf "  $(CYAN)%-22s$(RESET) %s\n", $$1, $$2}'
	@echo ""

# ── Backend ───────────────────────────────────────────────────────────────────
install: ## Install Python dependencies
	cd backend && pip install -r requirements.txt

dev: ## Start FastAPI with hot reload on port 8000
	cd backend && uvicorn app.main:app --reload --port 8000

# ── Tests ─────────────────────────────────────────────────────────────────────
test: ## Run all 95 tests
	cd backend && pytest tests/ -v --tb=short

test-all: test ## Alias for test

test-auth: ## Auth tests only (18)
	cd backend && pytest tests/test_auth.py -v

test-admin: ## Admin panel tests (15)
	cd backend && pytest tests/test_admin.py -v

test-tunisia: ## Tunisia + chatbot tests (26)
	cd backend && pytest tests/test_tunisia_chat.py -v

test-prediction: ## Price prediction tests (13)
	cd backend && pytest tests/test_prediction.py -v

test-integration: ## End-to-end integration tests (20)
	cd backend && pytest tests/test_integration.py -v

test-cov: ## Tests with HTML coverage report
	cd backend && pytest tests/ --cov=app --cov-report=term-missing --cov-report=html

# ── Database ──────────────────────────────────────────────────────────────────
seed: ## Seed 500 listings + create default admin user
	python seed_db.py

seed-clear: ## Wipe DB and reseed
	python seed_db.py --count 500 --clear

# ── ML Training ───────────────────────────────────────────────────────────────
train-demo: ## Train global model with 30k synthetic rows (~2 min)
	python train_model.py --demo

train: ## Train global model with real data (set DATA=path/to/file.parquet)
	python train_model.py --data $(DATA)

train-tunisia: ## Train Tunisia model on bundled 10k dataset (~30s)
	python train_tunisia_model.py

# ── Frontend ──────────────────────────────────────────────────────────────────
frontend-install: ## Install Node.js dependencies
	cd frontend && npm install

frontend-dev: ## Start Vite dev server on port 5173
	cd frontend && npm run dev

frontend-build: ## Production build
	cd frontend && npm run build

# ── Docker ────────────────────────────────────────────────────────────────────
docker-up: ## Start full stack with Docker Compose
	docker-compose up --build -d

docker-down: ## Stop all Docker containers
	docker-compose down

docker-logs: ## Tail container logs
	docker-compose logs -f

# ── Utilities ─────────────────────────────────────────────────────────────────
clean: ## Remove __pycache__, *.db, dist, coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	find . -name "*.db"  -delete 2>/dev/null || true
	rm -rf backend/.pytest_cache backend/htmlcov
	rm -rf frontend/dist frontend/node_modules/.vite
	@echo "Clean done."
