import json
import logging
import sqlite3
from pathlib import Path
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from app.api.routes import router
from app.core.config import cfg
from app.core.common import Problem

app = FastAPI(title=cfg.app_name, version="0.2.0", docs_url=None, redoc_url=None)
app.add_middleware(CORSMiddleware, allow_origins=[cfg.web_origin], allow_credentials=True,
                   allow_methods=["GET", "POST", "PATCH", "DELETE"],
                   allow_headers=["Content-Type", "X-CSRF-Token", "X-Hotel-ID"])
app.include_router(router)


@app.get("/docs", include_in_schema=False)
def docs():
    page = get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Hospitality AI OS · API",
        swagger_js_url="/docs/swagger-ui-bundle.js",
        swagger_css_url="/docs/swagger-ui.css",
        swagger_favicon_url="data:,",
        swagger_ui_parameters={"validatorUrl": None, "queryConfigEnabled": False},
    )
    page.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'"
    )
    return page


@app.get("/docs/{asset}", include_in_schema=False)
def documentation_asset(asset: str):
    if asset not in {"swagger-ui-bundle.js", "swagger-ui.css"}:
        raise Problem("Risorsa non trovata", 404)
    from swagger_ui_bundle import swagger_ui_path
    return FileResponse(Path(swagger_ui_path) / asset)


@app.exception_handler(Problem)
async def business_error(request: Request, exc: Problem):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status)


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    fields = [str(error["loc"][-1]) for error in exc.errors() if error["loc"]]
    return JSONResponse({"detail": "Controlla i campi " + ", ".join(fields)}, status_code=422)


@app.exception_handler(Exception)
async def internal(request: Request, exc: Exception):
    logging.error(json.dumps({"event": "api.error", "type": type(exc).__name__}))
    if isinstance(exc, sqlite3.IntegrityError) or type(exc).__name__ == "IntegrityError":
        return JSONResponse({"detail": "Vincolo di integrità o conflitto"}, status_code=409)
    return JSONResponse({"detail": "Errore interno"}, status_code=500)
