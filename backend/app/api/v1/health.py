from fastapi import APIRouter, HTTPException
from datetime import datetime
from typing import Dict, Any
import httpx

from app.core.config import settings

router = APIRouter()

@router.get("/")
async def health_check():
    """기본 헬스 체크"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT
    }

@router.get("/detailed")
async def detailed_health_check():
    """상세 헬스 체크 - 외부 서비스 연결 상태 포함"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT,
        "services": {}
    }
    
    # Ollama 서비스 체크
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.OLLAMA_BASE_URL}/api/version",
                timeout=5.0
            )
            if response.status_code == 200:
                health_status["services"]["ollama"] = "connected"
            else:
                health_status["services"]["ollama"] = "disconnected"
                health_status["status"] = "degraded"
    except Exception:
        health_status["services"]["ollama"] = "disconnected"
        health_status["status"] = "degraded"
    
    # Redis 체크 (향후 구현)
    health_status["services"]["redis"] = "not_configured"
    
    # Storage 체크
    try:
        import os
        upload_dir = settings.UPLOAD_DIR
        if os.path.exists(upload_dir) and os.access(upload_dir, os.W_OK):
            health_status["services"]["storage"] = "available"
        else:
            health_status["services"]["storage"] = "unavailable"
            health_status["status"] = "degraded"
    except Exception:
        health_status["services"]["storage"] = "unavailable" 
        health_status["status"] = "degraded"
    
    return health_status