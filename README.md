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
| WG-01 Widget loader | `widget.js` (Preact, closed Shadow DOM, ~25 KB gzipped); hidden for unknown keys or non-allowed origins | `apps/widget`, `apps/api/app/cors.py` |
| WG-02 18+ gate and consent | Under-18 exit sends nothing; Continue disabled until consent is ticked; consent record stored | `apps/widget/src/Widget.tsx`, `apps/api/app/routers/widget.py` |
| WG-03 Fit profile | cm/kg and ft-in/lb, ranges 120–220 cm and 35–200 kg checked in the browser and the API | `apps/widget/src/units.ts`, `apps/api/app/schemas.py` |

## What is in Sprint 2

| Story | What works |
|---|---|
| PC-03 Size charts | Merchants enter adult or kids' charts in cm or inches; gaps and overlaps are refused |
| BM-07 Estimate without a photo | Chest, waist, hip and shoulder from height, weight, age range and gender |
| BM-02 Size recommendation | Size, confidence score and reason, matched to the brand's own chart |
| AM-05 Password reset | Secure email link from Firebase |
| AM-07 Rotate or revoke a key | A rotated key keeps working for 24 hours; a revoked key stops at once |
| WG-04 Camera or photo upload | Distance, framing and light checked on the shopper's device |
| BM-01 Measure from a photo | Photo measured in memory and never stored; falls back to BM-07 |
| NFR-05 Rate limiting | Per key and per IP address on the widget endpoints |
| AM-06 Staff invites | One-time link, valid for 7 days; merchandisers edit size charts only |
| WG-05 No photo and Urdu | Full widget in English or Urdu (right to left) |
| WG-06 Keep measurements | Remembered across products in one visit |
| WG-07 Kids' sizing | Parent enters age and height; no photo, and the child's details are not stored |

Model accuracy and its limits: [services/measurement/ACCURACY.md](services/measurement/ACCURACY.md).

## Architecture

Two Google Cloud Run services: a public one for the app and a private one for measurements.

```
Browser ──► Cloud Run: FastAPI (apps/api)
              ├─ /v1/...            REST API (merchant + widget)
              ├─ /                  merchant dashboard (Next.js static export)
              ├─ /widget.js         storefront widget (Preact)
              ├─ /demo/?key=...     demo product page that embeds the widget
              └─ /docs              OpenAPI docs
            Cloud SQL (PostgreSQL) ◄─ SQLModel + Alembic migrations
            Firebase Authentication ◄─ merchant sign-in
            Cloud Run (private): services/measurement ◄─ MediaPipe + LightGBM
```

## Run it locally

**With Docker (PostgreSQL included):** `docker compose up --build`, then open http://localhost:8080.

**Without Docker:**


Requirements: Python 3.12 and Node.js 22.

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

# 4. Measurement service, in a second terminal (sizing needs it)
cd services/measurement
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --port 8001

# 5. Start the app, in the first terminal
cd ../api && uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000, create an account, connect a store, generate a **Test** key, add `http://127.0.0.1:8000`
to the allowed domains, then click **Open the demo store with this key**.

## Tests

```bash
cd apps/api && ruff check . && mypy app --ignore-missing-imports   # lint + type check
cd apps/api && pytest -q          # 83 API tests
cd services/measurement && pytest -q   # 8 measurement tests
cd apps/widget && npm test        # unit conversion and boundary values (TID16, TID17)
cd apps/widget && npm run size    # fails if widget.js is over 50 KB gzipped
```

GitHub Actions (`.github/workflows/ci.yml`) runs all of these on every push, plus the dashboard build, the migrations on PostgreSQL 16, and a Docker build with a smoke test of the running container.

## Deploy

One command, `deploy.ps1`, deploys everything. See [DEPLOY.md](DEPLOY.md) for what you need first.
