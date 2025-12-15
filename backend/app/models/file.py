from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from enum import Enum
import uuid

class FileStatus(str, Enum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"

class AnalysisMode(str, Enum):
    FAST = "fast"
    PRECISE = "precise"
    BALANCED = "balanced"

# Request Models
class FileUploadRequest(BaseModel):
    analysis_mode: Optional[AnalysisMode] = AnalysisMode.FAST

# Response Models
class FileUploadResponse(BaseModel):
    file_id: str = Field(..., description="고유 파일 식별자")
    filename: str = Field(..., description="원본 파일명")
    size: int = Field(..., description="파일 크기 (bytes)")
    status: FileStatus = Field(default=FileStatus.UPLOADING)
    uploaded_at: datetime = Field(default_factory=datetime.now)
    analysis_mode: AnalysisMode = Field(default=AnalysisMode.FAST)
    estimated_processing_time: int = Field(..., description="예상 처리 시간 (초)")

class FileProcessingStatus(BaseModel):
    file_id: str
    filename: str
    status: FileStatus
    progress: int = Field(..., ge=0, le=100, description="처리 진행률 (%)")
    text_length: Optional[int] = None
    chunk_count: Optional[int] = None
    error_message: Optional[str] = None
    processed_at: Optional[datetime] = None

class ProcessedFileMetadata(BaseModel):
    pages: int
    text_length: int
    chunk_count: int
    language: Optional[str] = None

class FileInfo(BaseModel):
    file_id: str
    filename: str
    size: int
    status: FileStatus
    uploaded_at: datetime
    analysis_mode: AnalysisMode
    metadata: Optional[ProcessedFileMetadata] = None

# Internal Models
class FileRecord(BaseModel):
    """Internal file record for storage"""
    file_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    original_filename: str
    file_path: str
    size: int
    content_type: str = "application/pdf"
    status: FileStatus = FileStatus.UPLOADING
    analysis_mode: AnalysisMode = AnalysisMode.FAST
    uploaded_at: datetime = Field(default_factory=datetime.now)
    processed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    progress: int = 0  # 0-100 진행률
    
    # Processing results
    text_content: Optional[str] = None
    text_length: Optional[int] = None
    chunk_count: Optional[int] = None
    pages: Optional[int] = None
    
    # Vector store path
    vector_store_path: Optional[str] = None