from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import chat, health, subjects

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description=(
        "EduMind unified BFF for multi-client access. "
        "Routes subject-aware chat to Dify Service API."
    ),
    version="0.1.0",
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
app.include_router(chat.router, prefix="/api/v1")


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "docs": "/docs",
        "health": "/api/v1/health",
        "api_base": "/api/v1",
    }
