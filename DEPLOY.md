# Deploying SmartFit AI to Google Cloud (Windows)

Result: one public HTTPS URL such as `https://smartfit-ai-xxxxxxxx-el.a.run.app` that serves the merchant dashboard,
the API (`/docs`), `widget.js` and the demo store (`/demo/?key=...`).

All commands are for **Windows PowerShell**, run from the `SmartFit-AI` folder.
You sign in yourself; never paste passwords into chat tools.

## 0. One-time setup

1. **Google Cloud project with billing.** Create a project at https://console.cloud.google.com and link a billing
   account (the free trial credit covers this project). Note the **Project ID**.
2. **Firebase on the same project.** At https://console.firebase.google.com choose *Add project* → pick the same
   Google Cloud project. Then *Build → Authentication → Get started → Sign-in method → Email/Password → Enable*.
3. **Firebase web app.** *Project settings → General → Your apps → Web (`</>`)* → register "SmartFit Dashboard".
   Copy `apiKey`, `authDomain` and `appId` from the config it shows (these are public values, not secrets).
4. **Google Cloud CLI.** Install from https://cloud.google.com/sdk/docs/install#windows, open a new PowerShell, then:

```powershell
gcloud auth login
$PROJECT = "your-project-id"        # <- your Project ID
$REGION  = "asia-south1"            # Mumbai, closest Cloud Run region to Lahore
gcloud config set project $PROJECT
gcloud services enable run.googleapis.com sqladmin.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
```

## 1. Cloud SQL (PostgreSQL)

```powershell
gcloud sql instances create smartfit-db --database-version=POSTGRES_16 --edition=ENTERPRISE `
  --tier=db-f1-micro --region=$REGION --storage-size=10 --storage-auto-increase
gcloud sql databases create smartfit --instance=smartfit-db
gcloud sql users create smartfit --instance=smartfit-db --prompt-for-password
```

The last command asks you to type a database password. Choose letters and digits only (no `@ : / ? # %`)
so it can sit inside the connection URL below.

## 2. Deploy to Cloud Run

Fill in the three Firebase values from step 0.3 and your database password:

```powershell
$DB_PASS  = Read-Host "Database password"
$FB_KEY   = "AIza..."                          # apiKey
$FB_DOMAIN = "$PROJECT.firebaseapp.com"        # authDomain
$FB_APPID = "1:1234567890:web:abc123"          # appId
$CONN     = "${PROJECT}:${REGION}:smartfit-db"

gcloud run deploy smartfit-ai --source . --region $REGION --allow-unauthenticated `
  --add-cloudsql-instances $CONN `
  --set-env-vars "DATABASE_URL=postgresql+psycopg2://smartfit:${DB_PASS}@/smartfit?host=/cloudsql/${CONN},FIREBASE_PROJECT_ID=${PROJECT},FIREBASE_API_KEY=${FB_KEY},FIREBASE_AUTH_DOMAIN=${FB_DOMAIN},FIREBASE_APP_ID=${FB_APPID}"
```

- First run asks to create an Artifact Registry repository: answer **Y**.
- Cloud Build builds the Dockerfile (widget tests + 50 KB size check, dashboard build, Python image).
  The container runs `alembic upgrade head` on start, so the tables are created automatically.
- At the end it prints the **Service URL**.

### Rate limits (NFR-05, optional settings)

Widget endpoints are limited per IP address and per publishable key, per minute. Defaults (per IP / per key):
config 60/1200, consent and sessions 20/600, recommendation 20/600, photo recommendation 10/120; 30 failed key
attempts per IP. Change them without a code change, e.g. add to `--set-env-vars`:
`RATE_LIMITS=photo=10/120,config=60/1200` (only the groups you list change). `RATE_LIMIT_ENABLED=0` turns limiting
off. `TRUSTED_PROXY_HOPS` (default 1) is how many proxies add to `X-Forwarded-For`; 1 is right for Cloud Run.

### Visit length (WG-06, optional setting)

A shopper sized on one product page is sized straight away on other product pages for `VISIT_HOURS` (default 2)
after giving consent, as long as the browser tab stays open. After that they start again from the 18+ check.

## 3. Allow the URL in Firebase

Firebase console → *Authentication → Settings → Authorized domains → Add domain* → paste the Service URL host
(for example `smartfit-ai-xxxxxxxx-el.a.run.app`, without `https://`).

## 4. Demo script (for the Sprint 1 presentation)

1. Open the Service URL → **Create account** (business name, email, password ≥ 6 characters).
2. **Connect store** (e.g. Noor & Thread, Shopify) → the Overview shows the embed snippet and checklist.
3. **API & domains** → **Generate key** (Test) → copy the key (it is shown once).
4. Add the Service URL (e.g. `https://smartfit-ai-xxxxxxxx-el.a.run.app`) under **Allowed domains**.
5. Click **Open the demo store with this key** → **Try It On** → 18+ gate → consent → fit profile → saved.
6. Back on **Overview**, "Shopper sessions this month" shows 1. `/docs` shows the API.

Negative checks worth showing: wrong password (error message), `noorthread.example` without `https://` (rejected),
"I'm under 18" (widget closes, nothing sent), 119 cm or 77 lb (inline error, no request).

## Redeploy after code changes

```powershell
gcloud run deploy smartfit-ai --source . --region $REGION
```

Environment variables and the Cloud SQL connection are kept between deploys.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Build fails with a permission error on the Compute Engine default service account | `gcloud projects add-iam-policy-binding $PROJECT --member="serviceAccount:$(gcloud projects describe $PROJECT --format='value(projectNumber)')-compute@developer.gserviceaccount.com" --role="roles/run.builder"` then deploy again |
| Container fails to start, logs mention Cloud SQL | Check `--add-cloudsql-instances` matches `PROJECT:REGION:smartfit-db` and the password in `DATABASE_URL` |
| Sign-in shows `auth/unauthorized-domain` | Do step 3 |
| Sign-in always says invalid sign-in after login | `FIREBASE_PROJECT_ID` must equal the Firebase project ID |
| Demo store shows no Try It On button | The Service URL is not in Allowed domains, or the key in `?key=` is wrong |
| Shoppers see "Too many tries in a short time" | A rate limit was reached. Check the logs for many requests from one IP; raise `RATE_LIMITS` if real traffic needs it |

Logs: `gcloud run services logs read smartfit-ai --region $REGION --limit 50`

## Cost note

Cloud Run scales to zero (free tier covers a demo). Cloud SQL `db-f1-micro` is roughly USD 9–10 per month while it
exists; stop it between demos with `gcloud sql instances patch smartfit-db --activation-policy=NEVER`
(start again with `--activation-policy=ALWAYS`).
