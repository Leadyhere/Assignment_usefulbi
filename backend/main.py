"""PolicyGuard API entry point; AI-assisted code for student review."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import logging
import json
import os
from pathlib import Path
import time
from uuid import uuid4
from starlette.exceptions import HTTPException as StarletteHTTPException
import psycopg

from backend.database import check_database
from backend.auth import router as auth_router
from backend.api import compliance, workflow
from backend.security import SecurityMiddleware, SECURITY_HEADERS

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

app = FastAPI(title="PolicyGuard API", version="1.0.0")
app.add_middleware(SecurityMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "FRONTEND_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173"
    ).split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth_router)
app.include_router(compliance)
app.include_router(workflow)
logger = logging.getLogger("policyguard")
logger.setLevel(logging.INFO)
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
logger.propagate = False


@app.middleware("http")
async def request_log(request: Request, call_next):
    request.state.request_id = str(uuid4())
    start = time.monotonic()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    logger.info(
        json.dumps(
            {
                "request_id": request.state.request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "ms": round((time.monotonic() - start) * 1000),
            }
        )
    )
    return response


def error_response(request, status, message, headers=None):
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "message": message,
                "request_id": getattr(request.state, "request_id", None),
            }
        },
        headers={**SECURITY_HEADERS, **(headers or {})},
    )


@app.exception_handler(StarletteHTTPException)
async def http_error(request, exc):
    return error_response(request, exc.status_code, str(exc.detail), exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Avoid reflecting raw input values, including credentials.
    fields = ", ".join(".".join(str(p) for p in e["loc"]) for e in exc.errors())
    return error_response(request, 422, "Invalid request fields: " + fields)


@app.exception_handler(psycopg.Error)
async def database_error(request, exc):
    return error_response(request, 503, "Database temporarily unavailable")


@app.exception_handler(Exception)
async def unexpected_error(request, exc):
    # Record only the class, never raw exception text/credentials.
    logger.error(
        json.dumps(
            {
                "request_id": getattr(request.state, "request_id", None),
                "error_type": type(exc).__name__,
            }
        )
    )
    return error_response(request, 500, "Unexpected server error")


@app.get("/health")
def health() -> dict[str, str]:
    """Report readiness only when the database and vector extension respond."""
    try:
        check_database()
    except (psycopg.Error, ValueError):
        raise HTTPException(
            status_code=503, detail="Database or vector extension unavailable"
        ) from None
    return {"status": "ok", "database": "connected", "pgvector": "enabled"}
