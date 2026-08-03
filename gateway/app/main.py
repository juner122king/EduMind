from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import catalog, chat, health, subjects, topics

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description=(
        "EduMind unified BFF for multi-client access. "
        "Routes subject-aware chat to Dify Service API; serves knowledge catalog for mobile."
    ),
    version="0.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=settings.cors_origin_list != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Public health under both root and versioned prefix (nginx may strip or keep /api)
app.include_router(health.router)
app.include_router(health.router, prefix="/api/v1")
app.include_router(subjects.router, prefix="/api/v1")
app.include_router(catalog.router, prefix="/api/v1")
app.include_router(topics.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "docs": "/docs",
        "health": "/api/v1/health",
        "api_base": "/api/v1",
        "catalog": "/api/v1/catalog",
        "topics": "/api/v1/topics",
    }
