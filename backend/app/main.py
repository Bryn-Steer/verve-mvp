from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings

app = FastAPI(
    title="Verve API",
    description="AI-assisted post-lesson coaching for driving schools",
    version=settings.app_version,
    docs_url="/docs" if settings.debug else "/docs",
    redoc_url="/redoc" if settings.debug else "/redoc",
)

app.include_router(api_router, prefix="/v1")


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "version": settings.app_version}


@app.get("/v1/health", tags=["health"])
def health_v1() -> dict[str, str]:
    return {"status": "ok", "version": settings.app_version}
