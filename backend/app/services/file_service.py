import asyncio
import json
from datetime import datetime
from typing import Dict, Optional
from pathlib import Path

from fastapi import UploadFile, BackgroundTasks

from app.models.file import (
    FileRecord, FileUploadResponse, FileProcessingStatus, 
    FileInfo, ProcessedFileMetadata, FileStatus, AnalysisMode
)
from app.core.config import settings
from app.core.exceptions import (
    FileValidationError, FileNotFoundError, FileProcessingError
)
from app.utils.file_utils import (
    generate_file_id, validate_file_type, validate_file_size,
    get_file_path, save_upload_file, delete_file, estimate_processing_time
)

class FileService:
    def __init__(self):
        self.file_storage: Dict[str, FileRecord] = {}
        self._ensure_upload_dir()
    
    def _ensure_upload_dir(self):
        """Ensure upload directory exists"""
        Path(settings.UPLOAD_DIR).mkdir(exist_ok=True)
    
    async def upload_file(
        self, 
        upload_file: UploadFile,
        analysis_mode: AnalysisMode = AnalysisMode.FAST,
        background_tasks: BackgroundTasks = None
    ) -> FileUploadResponse:
        """Upload and validate a PDF file"""
        
        # Validate file type
        if not validate_file_type(upload_file.filename):
            raise FileValidationError(
                "Only PDF files are allowed",
                details={"allowed_types": settings.ALLOWED_FILE_TYPES}
            )
        
        # Generate file ID and path
        file_id = generate_file_id()
        file_path = get_file_path(file_id, upload_file.filename)
        
        try:
            # Save file to disk
            file_size, content_type = await save_upload_file(upload_file, file_path)
            
            # Validate file size
            if not validate_file_size(file_size):
                delete_file(file_path)
                raise FileValidationError(
                    f"File size ({file_size} bytes) exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB",
                    details={"max_size_bytes": settings.max_file_size_bytes}
                )
            
            # Create file record
            file_record = FileRecord(
                file_id=file_id,
                filename=upload_file.filename,
                original_filename=upload_file.filename,
                file_path=file_path,
                size=file_size,
                content_type=content_type,
                analysis_mode=analysis_mode,
                status=FileStatus.PROCESSING,
                progress=5  # Upload completed
            )
            
            # Store in memory (in production, use database)
            self.file_storage[file_id] = file_record
            
            # Start background processing
            if background_tasks:
                background_tasks.add_task(self._process_file, file_id)
            else:
                # For testing, process immediately
                asyncio.create_task(self._process_file(file_id))
            
            # Return upload response
            return FileUploadResponse(
                file_id=file_id,
                filename=upload_file.filename,
                size=file_size,
                status=FileStatus.PROCESSING,
                uploaded_at=file_record.uploaded_at,
                analysis_mode=analysis_mode,
                estimated_processing_time=estimate_processing_time(file_size, analysis_mode.value)
            )
            
        except Exception as e:
            # Clean up file on error
            delete_file(file_path)
            if isinstance(e, FileValidationError):
                raise e
            raise FileProcessingError(f"Failed to upload file: {str(e)}")
    
    async def _process_file(self, file_id: str):
        """Background task to process uploaded file"""
        try:
            file_record = self.file_storage.get(file_id)
            if not file_record:
                return
            
            # Import here to avoid circular dependencies
            from app.services.pdf_service import PDFService
            from app.services.vector_service import VectorService
            
            # Update status to processing
            file_record.status = FileStatus.PROCESSING
            file_record.progress = 10
            print(f"Starting PDF processing: {file_id}")
            
            # Extract text from PDF
            pdf_service = PDFService()
            text_content, pages = await pdf_service.extract_text(file_record.file_path)
            file_record.progress = 40
            print(f"PDF text extraction completed: {len(text_content)} characters")
            
            # Create vector store (skip if Ollama not available)
            chunk_count = 0
            vector_store_path = None
            file_record.progress = 60
            print(f"Starting vector store creation: {file_id}")
            
            try:
                vector_service = VectorService()
                chunk_count, vector_store_path = await vector_service.create_vector_store(
                    text_content, 
                    file_id,
                    file_record.analysis_mode
                )
                file_record.progress = 90
                print(f"Vector store created successfully: {chunk_count} chunks")
            except Exception as vector_error:
                print(f"Vector store creation failed (Ollama not available): {vector_error}")
                # Calculate approximate chunk count for display
                mode_config = settings.ANALYSIS_MODES[file_record.analysis_mode.value]
                chunk_size = mode_config["chunk_size"]
                chunk_count = max(1, len(text_content) // chunk_size)
                file_record.progress = 85
            
            # Update file record
            file_record.text_content = text_content
            file_record.text_length = len(text_content)
            file_record.pages = pages
            file_record.chunk_count = chunk_count
            file_record.vector_store_path = vector_store_path
            file_record.status = FileStatus.COMPLETED
            file_record.progress = 100
            file_record.processed_at = datetime.now()
            
            print(f"File processing completed: {file_id}, text_length: {len(text_content)}, chunks: {chunk_count}")
            
        except Exception as e:
            # Update status to error
            file_record.status = FileStatus.ERROR
            file_record.error_message = str(e)
            print(f"Error processing file {file_id}: {e}")
    
    async def get_file_status(self, file_id: str) -> FileProcessingStatus:
        """Get file processing status"""
        file_record = self.file_storage.get(file_id)
        if not file_record:
            raise FileNotFoundError(file_id)
        
        return FileProcessingStatus(
            file_id=file_id,
            filename=file_record.filename,
            status=file_record.status,
            progress=file_record.progress,  # Use actual progress from record
            text_length=file_record.text_length,
            chunk_count=file_record.chunk_count,
            error_message=file_record.error_message,
            processed_at=file_record.processed_at
        )
    
    async def get_file_info(self, file_id: str) -> FileInfo:
        """Get detailed file information"""
        file_record = self.file_storage.get(file_id)
        if not file_record:
            raise FileNotFoundError(file_id)
        
        metadata = None
        if file_record.status == FileStatus.COMPLETED:
            metadata = ProcessedFileMetadata(
                pages=file_record.pages or 0,
                text_length=file_record.text_length or 0,
                chunk_count=file_record.chunk_count or 0
            )
        
        return FileInfo(
            file_id=file_id,
            filename=file_record.filename,
            size=file_record.size,
            status=file_record.status,
            uploaded_at=file_record.uploaded_at,
            analysis_mode=file_record.analysis_mode,
            metadata=metadata
        )
    
    async def delete_file(self, file_id: str) -> bool:
        """Delete file and all associated data"""
        file_record = self.file_storage.get(file_id)
        if not file_record:
            raise FileNotFoundError(file_id)
        
        try:
            # Delete physical file
            delete_file(file_record.file_path)
            
            # Delete vector store if exists
            if file_record.vector_store_path:
                delete_file(file_record.vector_store_path)
            
            # Remove from storage
            del self.file_storage[file_id]
            
            return True
        except Exception as e:
            raise FileProcessingError(f"Failed to delete file: {str(e)}")
    
    def get_file_record(self, file_id: str) -> Optional[FileRecord]:
        """Get internal file record (for other services)"""
        return self.file_storage.get(file_id)