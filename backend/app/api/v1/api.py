from fastapi import APIRouter

from app.api.v1 import health, models, files, chat

api_router = APIRouter()

# 라우트 모듈 포함
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(files.router, prefix="/files", tags=["files"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(models.router, prefix="/models", tags=["models"])