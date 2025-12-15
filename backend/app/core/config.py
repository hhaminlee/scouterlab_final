from pydantic_settings import BaseSettings
from typing import List, ClassVar, Dict, Any
import os

class Settings(BaseSettings):
    # Basic
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "info"
    
    # API
    API_V1_STR: str = "/api/v1"
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ]
    
    # File Upload
    MAX_FILE_SIZE_MB: int = 50
    UPLOAD_DIR: str = "./uploads"
    ALLOWED_FILE_TYPES: List[str] = [".pdf"]
    
    # Ollama
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    DEFAULT_MODEL: str = "qwen3:8b"
    EMBEDDING_MODEL: str = "embeddinggemma"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Session
    SESSION_TTL_HOURS: int = 24
    
    # Analysis Modes
    ANALYSIS_MODES: ClassVar[Dict[str, Any]] = {
        "fast": {"chunk_size": 1500, "chunk_overlap": 75},
        "precise": {"chunk_size": 800, "chunk_overlap": 150},
        "balanced": {"chunk_size": 1000, "chunk_overlap": 100}
    }
    
    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()