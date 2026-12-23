from fastapi import FastAPI

# Imported for its startup check: the app must not run without valid settings.
from app.config import settings  # noqa: F401
from app.routers import auth

app = FastAPI(title="Expense Tracker API")
app.include_router(auth.router, prefix="/api")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
