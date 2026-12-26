from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from app.database import BASE, ROOT, initialize
from routers import api


def error(status, message):
    return JSONResponse(
        {"error": {"code": status, "message": message}}, status_code=status
    )


def create_app(url=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.engine = initialize(url)
        api.setup(app)
        try:
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(
        title="KeyExchange",
        version="1.0",
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
        description="Offline classroom simulation. Use synthetic input only. No external participants.",
    )

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        e = exc.errors()[0]
        field = ".".join(map(str, e["loc"][:2]))
        if "extra_forbidden" in e["type"]:
            field = "request"
        return error(
            422, "Invalid " + field + ". Check field type, format and length in /docs."
        )

    @app.exception_handler(HTTPException)
    async def http(request, exc):
        return error(exc.status_code, str(exc.detail))

    @app.exception_handler(SQLAlchemyError)
    async def storage(request, exc):
        return error(503, "History storage unavailable. Check the database.")

    @app.middleware("http")
    async def protect(request, call_next):
        if request.url.hostname not in ("localhost", "127.0.0.1", "::1", "testserver"):
            return error(403, "Only local requests are accepted.")
        if request.method == "POST":
            if request.headers.get("sec-fetch-site") in ("cross-site", "same-site"):
                return error(403, "Use the same origin.")
            if (
                request.headers.get("content-type", "").split(";")[0].strip()
                != "application/json"
            ):
                return error(415, "Use application/json.")
            length = request.headers.get("content-length", "")
            if not length.isdecimal() or len(length) > 6 or int(length) > 16384:
                return error(
                    413, "A bounded JSON request of at most 16 KiB is required."
                )
        try:
            response = await call_next(request)
        except Exception:
            response = error(500, "Simulation failed. No session was released.")
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "X-Frame-Options": "DENY",
            }
        )
        return response

    @app.get("/docs", include_in_schema=False)
    def docs():
        return get_swagger_ui_html(
            openapi_url="/openapi.json",
            title="KeyExchange API",
            swagger_js_url="/swagger/swagger-ui-bundle.js",
            swagger_css_url="/swagger/swagger-ui.css",
            swagger_favicon_url="/mark.svg",
            swagger_ui_parameters={"validatorUrl": None},
        )

    app.include_router(api.router)
    app.mount("/swagger", StaticFiles(directory=BASE / "static"))
    dist = ROOT / "frontend" / "dist"
    if (dist / "index.html").exists():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app


app = create_app()
