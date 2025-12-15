from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
import httpx
import asyncio

from app.core.config import settings

router = APIRouter()

# Mock model data for development
MOCK_MODELS = [
    {
        "name": "qwen3:8b",
        "display_name": "Qwen3 8B",
        "description": "빠르고 정확한 한국어 모델",
        "status": "available",
        "size": "8B",
        "languages": ["ko", "en"]
    },
    {
        "name": "llama3.2",
        "display_name": "Llama 3.2",
        "description": "범용 다국어 모델",
        "status": "available", 
        "size": "7B",
        "languages": ["ko", "en", "zh"]
    },
    {
        "name": "mistral",
        "display_name": "Mistral",
        "description": "효율적인 추론 모델",
        "status": "available",
        "size": "7B", 
        "languages": ["en", "ko"]
    }
]

@router.get("/")
async def get_available_models():
    """Get list of available models"""
    try:
        # Try to get models from Ollama
        ollama_models = await get_ollama_models()
        
        if ollama_models:
            return {"models": ollama_models}
        else:
            # Fallback to mock data
            return {"models": MOCK_MODELS}
            
    except Exception as e:
        # Return mock data if Ollama is not available
        return {"models": MOCK_MODELS}

@router.get("/{model_name}/status")
async def get_model_status(model_name: str):
    """Get status of a specific model"""
    try:
        # Check if model exists in Ollama
        is_available = await check_ollama_model(model_name)
        
        return {
            "name": model_name,
            "status": "available" if is_available else "unavailable",
            "last_used": None,
            "response_time_avg": None
        }
    except Exception:
        # Check in mock data
        for model in MOCK_MODELS:
            if model["name"] == model_name:
                return {
                    "name": model_name,
                    "status": model["status"],
                    "last_used": None,
                    "response_time_avg": 2.5
                }
        
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "MODEL_NOT_FOUND",
                    "message": f"Model {model_name} not found"
                }
            }
        )

async def get_ollama_models() -> List[Dict[str, Any]]:
    """Fetch models from Ollama API"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            
            if response.status_code == 200:
                data = response.json()
                models = []
                
                for model_info in data.get("models", []):
                    model_name = model_info.get("name", "").replace(":latest", "")
                    
                    # Map Ollama model info to our format
                    models.append({
                        "name": model_name,
                        "display_name": model_name.title(),
                        "description": f"Ollama model {model_name}",
                        "status": "available",
                        "size": model_info.get("size", "Unknown"),
                        "languages": ["en", "ko"]  # Default languages
                    })
                
                return models
            
    except Exception as e:
        print(f"Failed to fetch Ollama models: {e}")
        return []

async def check_ollama_model(model_name: str) -> bool:
    """Check if a specific model is available in Ollama"""
    try:
        models = await get_ollama_models()
        return any(model["name"] == model_name for model in models)
    except Exception:
        return False

@router.post("/pull/{model_name}")
async def pull_model(model_name: str):
    """Pull/download a model from Ollama (development helper)"""
    try:
        async with httpx.AsyncClient(timeout=300.0) as client:  # 5 minute timeout
            response = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/pull",
                json={"name": model_name}
            )
            
            if response.status_code == 200:
                return {
                    "message": f"Successfully pulled model {model_name}",
                    "model_name": model_name
                }
            else:
                raise HTTPException(
                    status_code=500,
                    detail={
                        "error": {
                            "code": "MODEL_PULL_FAILED",
                            "message": f"Failed to pull model {model_name}"
                        }
                    }
                )
                
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=408,
            detail={
                "error": {
                    "code": "MODEL_PULL_TIMEOUT", 
                    "message": f"Timeout pulling model {model_name}"
                }
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "MODEL_PULL_ERROR",
                    "message": f"Error pulling model {model_name}: {str(e)}"
                }
            }
        )