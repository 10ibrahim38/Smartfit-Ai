"""Per-store CORS for /v1/widget/*: only allow-listed origins get Access-Control-Allow-Origin."""
from sqlmodel import Session
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from .db import engine
from .routers.widget import request_origin, resolve_store


class WidgetCORSMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if not request.url.path.startswith("/v1/widget/"):
            return await call_next(request)
        origin = request.headers.get("origin")
        key = request.query_params.get("key")
        allowed = False
        if origin and key:
            with Session(engine) as db:
                try:
                    resolve_store(db, key, request_origin(origin, None))
                    allowed = True
                except Exception:
                    allowed = False
        if request.method == "OPTIONS":
            if not allowed:
                return Response(status_code=403)
            return Response(status_code=204, headers={
                "Access-Control-Allow-Origin": origin,
                "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type",
                "Access-Control-Max-Age": "600",
                "Vary": "Origin",
            })
        response = await call_next(request)
        if allowed:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Expose-Headers"] = "Retry-After"  # NFR-05: the widget reads it on 429
            response.headers["Vary"] = "Origin"
        return response
