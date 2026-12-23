import json

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError

# Imported for its startup check: the app must not run without valid settings.
from app.config import settings  # noqa: F401
from app.routers import auth, expenses

# The largest valid expense is far smaller than this.
MAX_BODY_BYTES = 64 * 1024

app = FastAPI(title="Expense Tracker API", max_body_size=MAX_BODY_BYTES)
app.include_router(auth.router, prefix="/api")
app.include_router(expenses.router, prefix="/api")


@app.exception_handler(RequestValidationError)
def invalid_request(_request: Request, error: RequestValidationError) -> Response:
    """Say what is wrong without repeating the submitted values.

    FastAPI's own reply includes them, and they may be passwords.
    """
    problems = [
        {"type": e["type"], "loc": e["loc"], "msg": e["msg"]} for e in error.errors()
    ]
    # json.dumps escapes broken characters, which would crash a JSONResponse.
    return Response(
        json.dumps({"detail": problems}),
        status_code=422,
        media_type="application/json",
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
