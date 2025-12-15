from fastapi import APIRouter, UploadFile, File, BackgroundTasks, Depends, HTTPException, Form
from typing import Optional

from app.models.file import (
    FileUploadResponse, FileProcessingStatus, FileInfo, AnalysisMode
)
from app.services.file_service import FileService
from app.core.exceptions import FileValidationError, FileNotFoundError, FileProcessingError

router = APIRouter()

# 파일 처리 서비스 변수 (싱글톤)
_file_service_instance = None

# 파일 서비스 가져오기 (없으면 새로 생성)
def get_file_service() -> FileService:
    global _file_service_instance
    if _file_service_instance is None:
        _file_service_instance = FileService()
    return _file_service_instance

@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="PDF file to upload"),
    analysis_mode: Optional[AnalysisMode] = Form(AnalysisMode.FAST),
    file_service: FileService = Depends(get_file_service)
):
    """
    PDF 파일 업로드하기
    
    - **file**: 업로드할 PDF 파일 (최대 50MB)
    - **analysis_mode**: 분석 방식 (fast: 빠름, balanced: 균형, precise: 정밀)
    """
    try:
        return await file_service.upload_file(
            upload_file=file,
            analysis_mode=analysis_mode,
            background_tasks=background_tasks
        )
    except FileValidationError as e:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "code": e.error_code,
                    "message": e.message,
                    "details": e.details
                }
            }
        )
    except FileProcessingError as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": e.error_code,
                    "message": e.message,
                    "details": e.details
                }
            }
        )

@router.get("/{file_id}/status", response_model=FileProcessingStatus)
async def get_file_status(
    file_id: str,
    file_service: FileService = Depends(get_file_service)
):
    """파일 처리 상태 확인"""
    try:
        return await file_service.get_file_status(file_id)
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": e.error_code,
                    "message": e.message
                }
            }
        )

@router.get("/{file_id}", response_model=FileInfo)
async def get_file_info(
    file_id: str,
    file_service: FileService = Depends(get_file_service)
):
    """파일 상세 정보 확인"""
    try:
        return await file_service.get_file_info(file_id)
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": e.error_code,
                    "message": e.message
                }
            }
        )

@router.delete("/{file_id}")
async def delete_file(
    file_id: str,
    file_service: FileService = Depends(get_file_service)
):
    """파일 삭제하기"""
    try:
        success = await file_service.delete_file(file_id)
        return {
            "message": "File deleted successfully",
            "file_id": file_id,
            "success": success
        }
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": e.error_code,
                    "message": e.message
                }
            }
        )
    except FileProcessingError as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": e.error_code,
                    "message": e.message,
                    "details": e.details
                }
            }
        )