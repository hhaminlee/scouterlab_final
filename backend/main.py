from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from pathlib import Path

from app.core.config import settings
from app.api.v1.api import api_router

# 업로드 폴더 만들기 (없으면 생성)
uploads_dir = Path("uploads")
uploads_dir.mkdir(exist_ok=True)

app = FastAPI(
    title="Scouterlab PDF AI Chatbot API",
    description="API for PDF document analysis and AI chat",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS(보안 정책) 설정 - 다른 주소에서의 접근 허용
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 업로드된 파일을 웹에서 접근할 수 있도록 설정
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# API 주소 연결 (/api/v1 로 시작)
app.include_router(api_router, prefix="/api/v1")

@app.get("/")
async def root():
    return {
        "message": "Scouterlab PDF AI Chatbot API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "environment": settings.ENVIRONMENT
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True if settings.ENVIRONMENT == "development" else False
    )