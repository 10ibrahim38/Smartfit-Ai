"""SmartFit AI — FastAPI application (Sprint 1)."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .cors import WidgetCORSMiddleware
from .routers import merchant, recommendation, size_charts, widget
from .schemas import PublicConfig

app = FastAPI(title="SmartFit AI API", version="0.2.0")
app.add_middleware(WidgetCORSMiddleware)
app.include_router(merchant.router)
app.include_router(size_charts.router)
app.include_router(widget.router)
app.include_router(recommendation.router)

STATIC = Path(__file__).resolve().parent.parent / "static"


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}


@app.get("/v1/public-config", response_model=PublicConfig)
def public_config():
    return PublicConfig(firebase=config.FIREBASE_WEB_CONFIG, policy_version=config.POLICY_VERSION,
                        auth_mode=config.AUTH_MODE)


@app.get("/widget.js", include_in_schema=False)
def widget_js():
    path = STATIC / "widget.js"
    if not path.is_file():
        raise HTTPException(404, "widget.js has not been built yet (run `npm run build` in apps/widget).")
    return FileResponse(path, media_type="application/javascript",
                        headers={"Cache-Control": "public, max-age=300", "Access-Control-Allow-Origin": "*"})


if (STATIC / "demo").is_dir():
    app.mount("/demo", StaticFiles(directory=STATIC / "demo", html=True), name="demo")
if (STATIC / "dashboard").is_dir():
    app.mount("/", StaticFiles(directory=STATIC / "dashboard", html=True), name="dashboard")
else:
    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse("/docs")
