# SmartFit AI

**Machine Learning-Based Body Measurement Estimation and Virtual Try-On for Fashion E-Commerce**
Final Year Project, University of Management and Technology (UMT), Section W2.

| Team | Supervisor | Co-Supervisor |
|---|---|---|
| M. Ahmer Jahangir (F2023065197), M. Abdullah Nasir (F2023065204), Mohammad Ibrahim (F2023065227) | Sundas Sagheer | Dr. Amber Sultan |

## What is in Sprint 1

| Story | What works | Where |
|---|---|---|
| AM-01 Merchant account | Create account / sign in with Firebase Authentication; FastAPI verifies the ID token on every call | `apps/dashboard/app/signin`, `apps/api/app/auth.py` |
| AM-02 Store, keys, domains | Connect a store, generate publishable keys (raw key shown once, SHA-256 hash stored), allow-list origins | `apps/dashboard/app/dashboard/keys`, `apps/api/app/routers/merchant.py` |
| AM-03 Overview | Embed snippet, sessions vs. monthly quota, setup checklist | `apps/dashboard/app/dashboard` |
| WG-01 Widget loader | `widget.js` (Preact, closed Shadow DOM, ~11 KB gzipped); hidden for unknown keys or non-allowed origins | `apps/widget`, `apps/api/app/cors.py` |
| WG-02 18+ gate and consent | Under-18 exit sends nothing; Continue disabled until consent is ticked; consent record stored | `apps/widget/src/Widget.tsx`, `apps/api/app/routers/widget.py` |
| WG-03 Fit profile | cm/kg and ft-in/lb, ranges 120–220 cm and 35–200 kg checked in the browser and the API | `apps/widget/src/units.ts`, `apps/api/app/schemas.py` |

## Architecture

One Google Cloud Run service runs everything:

```
Browser ──► Cloud Run: FastAPI (apps/api)
              ├─ /v1/...            REST API (merchant + widget)
              ├─ /                  merchant dashboard (Next.js static export)
              ├─ /widget.js         storefront widget (Preact)
              ├─ /demo/?key=...     demo product page that embeds the widget
              └─ /docs              OpenAPI docs
            Cloud SQL (PostgreSQL) ◄─ SQLModel + Alembic migrations
            Firebase Authentication ◄─ merchant sign-in
```

## Run it locally

**With Docker (PostgreSQL included):** `docker compose up --build`, then open http://localhost:8080.

**Without Docker:**


Requirements: Python 3.10+ and Node.js 22.

```bash
# 1. API (local test mode: SQLite + fake sign-in, no Firebase needed)
cd apps/api
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
export AUTH_MODE=dev DATABASE_URL=sqlite:///./smartfit.db   # Windows PowerShell: $env:AUTH_MODE="dev"
alembic upgrade head

# 2. Widget -> apps/api/static/widget.js
cd ../widget && npm install && npm run build

# 3. Dashboard -> apps/api/static/dashboard
cd ../dashboard && npm install && npm run build && npm run export:api

# 4. Start
cd ../api && uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000, create an account, connect a store, generate a **Test** key, add `http://127.0.0.1:8000`
to the allowed domains, then click **Open the demo store with this key**.

## Tests

```bash
cd apps/api && ruff check . && mypy app --ignore-missing-imports   # lint + type check
cd apps/api && pytest -q          # 33 API tests mapped to TID1–TID18
cd apps/widget && npm test        # unit conversion and boundary values (TID16, TID17)
cd apps/widget && npm run size    # fails if widget.js is over 50 KB gzipped
```

GitHub Actions (`.github/workflows/ci.yml`) runs all of these on every push, plus the dashboard build, the migrations on PostgreSQL 16, and a Docker build with a smoke test of the running container.

## Deploy

See [DEPLOY.md](DEPLOY.md) for the Google Cloud Run + Cloud SQL + Firebase steps.
