import os
import uuid
import aiofiles
from pathlib import Path
from typing import Tuple
from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import FileValidationError

def generate_file_id() -> str:
    """Generate a unique file ID"""
    return str(uuid.uuid4())

def get_file_extension(filename: str) -> str:
    """Get file extension from filename"""
    return Path(filename).suffix.lower()

def validate_file_type(filename: str) -> bool:
    """Validate if file type is allowed"""
    extension = get_file_extension(filename)
    return extension in settings.ALLOWED_FILE_TYPES

def validate_file_size(file_size: int) -> bool:
    """Validate if file size is within limits"""
    return file_size <= settings.max_file_size_bytes

def get_safe_filename(original_filename: str) -> str:
    """Generate a safe filename for storage"""
    # Remove any path components and sanitize
    safe_name = os.path.basename(original_filename)
    
    # Replace any potentially dangerous characters
    safe_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_"
    safe_name = "".join(c if c in safe_chars else "_" for c in safe_name)
    
    # Ensure it's not empty and has reasonable length
    if not safe_name or len(safe_name) > 255:
        safe_name = "document.pdf"
    
    return safe_name

def get_file_path(file_id: str, original_filename: str) -> str:
    """Generate file storage path"""
    safe_filename = get_safe_filename(original_filename)
    extension = get_file_extension(safe_filename)
    
    # Create filename with file_id to ensure uniqueness
    stored_filename = f"{file_id}{extension}"
    
    # Ensure upload directory exists
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(exist_ok=True)
    
    return str(upload_dir / stored_filename)

async def save_upload_file(
    upload_file: UploadFile, 
    file_path: str
) -> Tuple[int, str]:
    """
    Save uploaded file to disk
    Returns: (file_size, content_type)
    """
    file_size = 0
    
    try:
        async with aiofiles.open(file_path, 'wb') as f:
            while chunk := await upload_file.read(8192):  # 8KB chunks
                file_size += len(chunk)
                
                # Check file size during upload
                if file_size > settings.max_file_size_bytes:
                    # Clean up partial file
                    await f.close()
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    raise FileValidationError(
                        f"File size exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB"
                    )
                
                await f.write(chunk)
    
    except Exception as e:
        # Clean up on any error
        if os.path.exists(file_path):
            os.remove(file_path)
        raise e
    
    return file_size, upload_file.content_type or "application/pdf"

def delete_file(file_path: str) -> bool:
    """Delete file from storage"""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False
    except Exception:
        return False

def get_file_info(file_path: str) -> dict:
    """Get basic file information"""
    if not os.path.exists(file_path):
        return {}
    
    stat = os.stat(file_path)
    return {
        "size": stat.st_size,
        "created": stat.st_ctime,
        "modified": stat.st_mtime
    }

def estimate_processing_time(file_size: int, analysis_mode: str = "fast") -> int:
    """
    Estimate processing time based on file size and analysis mode
    Returns time in seconds
    """
    # Base processing time (per MB)
    base_time_per_mb = {
        "fast": 2,      # 2 seconds per MB
        "balanced": 3,   # 3 seconds per MB  
        "precise": 5     # 5 seconds per MB
    }
    
    file_size_mb = file_size / (1024 * 1024)
    base_time = base_time_per_mb.get(analysis_mode, 3)
    
    # Minimum 10 seconds, maximum 300 seconds (5 minutes)
    estimated_time = max(10, min(300, int(file_size_mb * base_time)))
    
    return estimated_time