from fastapi import HTTPException
from typing import Any, Dict, Optional

class ScouterlabException(Exception):
    """Base exception for Scouterlab application"""
    
    def __init__(
        self,
        message: str,
        error_code: str = "INTERNAL_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)

class FileNotFoundError(ScouterlabException):
    def __init__(self, file_id: str):
        super().__init__(
            message=f"File with ID {file_id} not found",
            error_code="FILE_NOT_FOUND"
        )

class FileProcessingError(ScouterlabException):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="PROCESSING_ERROR",
            details=details
        )

class FileValidationError(ScouterlabException):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR", 
            details=details
        )

class SessionNotFoundError(ScouterlabException):
    def __init__(self, session_id: str):
        super().__init__(
            message=f"Session with ID {session_id} not found",
            error_code="SESSION_NOT_FOUND"
        )

class ModelUnavailableError(ScouterlabException):
    def __init__(self, model_name: str):
        super().__init__(
            message=f"Model {model_name} is not available",
            error_code="MODEL_UNAVAILABLE"
        )

class OllamaConnectionError(ScouterlabException):
    def __init__(self, base_url: str):
        super().__init__(
            message=f"Cannot connect to Ollama server at {base_url}",
            error_code="OLLAMA_CONNECTION_ERROR"
        )

# HTTP Exception handlers
def create_http_exception(
    status_code: int,
    error_code: str,
    message: str,
    details: Optional[Dict[str, Any]] = None
) -> HTTPException:
    """Create a standardized HTTP exception"""
    return HTTPException(
        status_code=status_code,
        detail={
            "error": {
                "code": error_code,
                "message": message,
                "details": details or {}
            }
        }
    )

# Common HTTP exceptions
def validation_error(message: str, details: Optional[Dict[str, Any]] = None) -> HTTPException:
    return create_http_exception(400, "VALIDATION_ERROR", message, details)

def not_found_error(message: str) -> HTTPException:
    return create_http_exception(404, "NOT_FOUND", message)

def processing_error(message: str, details: Optional[Dict[str, Any]] = None) -> HTTPException:
    return create_http_exception(500, "PROCESSING_ERROR", message, details)

def service_unavailable_error(message: str) -> HTTPException:
    return create_http_exception(503, "SERVICE_UNAVAILABLE", message)