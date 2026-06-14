from fastapi import FastAPI

from app.api.routes.search import router as search_router
from app.core.config import settings


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Hybrid search and RAG API for textual and visual video JSON indexes.",
)


@app.get("/health", tags=["health"])
def health_check() -> dict:
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "env": settings.APP_ENV,
    }


app.include_router(search_router)