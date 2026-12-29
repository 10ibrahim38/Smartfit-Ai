"""SmartFit AI — FastAPI application."""
import re
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import config, i18n, measurement_client
from .cors import WidgetCORSMiddleware
from .ratelimit import RateLimitMiddleware
from .routers import kids, merchant, recommendation, size_charts, team, widget
from .schemas import PublicConfig


@asynccontextmanager
async def lifespan(_: FastAPI):
    measurement_client.warm_up()  # so the first shopper doesn't wait while the HTTP client is set up
    yield


app = FastAPI(title="SmartFit AI API", version="0.2.0", lifespan=lifespan)
# Added first, so it runs inside the CORS middleware and 429 responses still carry CORS headers.
app.add_middleware(RateLimitMiddleware)
app.add_middleware(WidgetCORSMiddleware)


@app.exception_handler(StarletteHTTPException)
async def widget_errors_in_shopper_language(request: Request, exc: StarletteHTTPException):
    """WG-05: errors on /v1/widget/* come back in Urdu when the widget asks for it."""
    if (request.url.path.startswith("/v1/widget/") and isinstance(exc.detail, str)
            and i18n.lang_of(request.headers.get("accept-language")) == "ur"):
        exc = StarletteHTTPException(exc.status_code, i18n.error_ur(exc.detail), exc.headers)
    return await http_exception_handler(request, exc)


app.include_router(merchant.router)
app.include_router(size_charts.router)
app.include_router(team.router)
app.include_router(widget.router)
app.include_router(recommendation.router)
app.include_router(kids.router)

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


@app.get("/widget-camera.js", include_in_schema=False)
def widget_camera_js():
    """WG-04: pose engine, imported by widget.js only when a shopper chooses the camera or photo upload."""
    path = STATIC / "widget-camera.js"
    if not path.is_file():
        raise HTTPException(404, "widget-camera.js has not been built yet (run `npm run build` in apps/widget).")
    return FileResponse(path, media_type="application/javascript",
                        headers={"Cache-Control": "public, max-age=300", "Access-Control-Allow-Origin": "*"})


# WG-04: MediaPipe runtime and pose model, served by us (not a third-party CDN). The version is in the path,
# so browsers may cache them for a year. Only these three files can be fetched.
MEDIAPIPE_FILES = {
    "vision_wasm_internal.js": "application/javascript",
    "vision_wasm_internal.wasm": "application/wasm",
    "pose_landmarker_lite.task": "application/octet-stream",
}


@app.get("/vendor/mediapipe/{version}/{name}", include_in_schema=False)
def mediapipe_file(version: str, name: str):
    path = STATIC / "vendor" / "mediapipe" / version / name
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or name not in MEDIAPIPE_FILES or not path.is_file():
        raise HTTPException(404, "Not found.")
    return FileResponse(path, media_type=MEDIAPIPE_FILES[name], headers={
        "Cache-Control": "public, max-age=31536000, immutable", "Access-Control-Allow-Origin": "*",
        "Cross-Origin-Resource-Policy": "cross-origin"})


class Pages(StaticFiles):
    """Browsers check for a newer copy on every visit, so an update shows at once (unchanged files answer 304).
    Next.js puts a content hash in the file names under _next/static, so those can be kept for a year."""

    def file_response(self, full_path, *args, **kwargs):
        response = super().file_response(full_path, *args, **kwargs)
        hashed = "_next/static/" in Path(full_path).as_posix()
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if hashed else "no-cache"
        return response


if (STATIC / "demo").is_dir():
    app.mount("/demo", Pages(directory=STATIC / "demo", html=True), name="demo")
if (STATIC / "dashboard").is_dir():
    app.mount("/", Pages(directory=STATIC / "dashboard", html=True), name="dashboard")
else:
    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse("/docs")
