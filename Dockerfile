# SmartFit AI — one Cloud Run service: FastAPI API + merchant dashboard (static) + widget.js + demo store.

# 1) Storefront widget (Preact) -> apps/api/static/widget.js, widget-camera.js and vendor/mediapipe (WG-04)
FROM node:22-slim AS widget
WORKDIR /src/apps/widget
COPY apps/widget/package.json apps/widget/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/widget/ ./
RUN npm test && npm run build && npm run size

# 2) Merchant dashboard (Next.js static export) -> apps/dashboard/out
FROM node:22-slim AS dashboard
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /src/apps/dashboard
COPY apps/dashboard/package.json apps/dashboard/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/dashboard/ ./
RUN npm run build

# 3) FastAPI runtime
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
WORKDIR /app
COPY apps/api/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY apps/api/ ./
COPY --from=widget /src/apps/api/static/widget.js ./static/widget.js
COPY --from=widget /src/apps/api/static/widget-camera.js ./static/widget-camera.js
COPY --from=widget /src/apps/api/static/vendor ./static/vendor
COPY --from=dashboard /src/apps/dashboard/out ./static/dashboard
RUN chmod +x start.sh && useradd --create-home app && chown -R app /app
USER app
EXPOSE 8080
CMD ["./start.sh"]
