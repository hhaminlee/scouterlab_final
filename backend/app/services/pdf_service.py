import asyncio
from typing import Tuple
from pathlib import Path

from pypdf import PdfReader

from app.core.exceptions import FileProcessingError

class PDFService:
    def __init__(self):
        pass
    
    async def extract_text(self, file_path: str) -> Tuple[str, int]:
        """
        Extract text from PDF file
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Tuple of (extracted_text, page_count)
        """
        if not Path(file_path).exists():
            raise FileProcessingError(f"File not found: {file_path}")
        
        try:
            # Run PDF processing in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            text_content, page_count = await loop.run_in_executor(
                None, self._extract_text_sync, file_path
            )
            
            if not text_content.strip():
                raise FileProcessingError(
                    "No text could be extracted from the PDF file",
                    details={"file_path": file_path}
                )
            
            return text_content, page_count
            
        except Exception as e:
            if isinstance(e, FileProcessingError):
                raise e
            raise FileProcessingError(
                f"Failed to extract text from PDF: {str(e)}",
                details={"file_path": file_path, "error_type": type(e).__name__}
            )
    
    def _extract_text_sync(self, file_path: str) -> Tuple[str, int]:
        """Synchronous PDF text extraction"""
        try:
            reader = PdfReader(file_path)
            text_content = ""
            page_count = len(reader.pages)
            
            print(f"Processing PDF with {page_count} pages: {file_path}")
            
            for page_num, page in enumerate(reader.pages):
                try:
                    # Try multiple extraction methods
                    page_text = page.extract_text()
                    
                    # If basic extraction fails, try with different strategies
                    if not page_text or len(page_text.strip()) < 10:
                        try:
                            # Alternative extraction method
                            page_text = page.extract_text(extraction_mode="layout")
                        except:
                            # Fallback to basic extraction
                            page_text = page.extract_text()
                    
                    if page_text and page_text.strip():
                        # Add page separator for better text chunking
                        text_content += f"\n\n--- Page {page_num + 1} ---\n\n"
                        text_content += page_text.strip()
                        print(f"Successfully extracted {len(page_text)} characters from page {page_num + 1}")
                    else:
                        print(f"Warning: No text found on page {page_num + 1}")
                        
                except Exception as e:
                    # Log page extraction error but continue
                    print(f"Warning: Failed to extract text from page {page_num + 1}: {e}")
                    continue
            
            if not text_content.strip():
                print(f"No text could be extracted from any page of the PDF: {file_path}")
                # Try to provide more info about the PDF
                try:
                    info = self._get_pdf_info_sync(file_path)
                    print(f"PDF info: {info}")
                except:
                    pass
                    
            print(f"Total extracted text length: {len(text_content)} characters")
            return text_content.strip(), page_count
            
        except Exception as e:
            print(f"PDF parsing error: {str(e)}")
            raise FileProcessingError(f"PDF parsing error: {str(e)}")
    
    async def get_pdf_info(self, file_path: str) -> dict:
        """
        Get PDF metadata information
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Dictionary with PDF metadata
        """
        if not Path(file_path).exists():
            raise FileProcessingError(f"File not found: {file_path}")
        
        try:
            loop = asyncio.get_event_loop()
            info = await loop.run_in_executor(
                None, self._get_pdf_info_sync, file_path
            )
            return info
            
        except Exception as e:
            raise FileProcessingError(
                f"Failed to get PDF info: {str(e)}",
                details={"file_path": file_path}
            )
    
    def _get_pdf_info_sync(self, file_path: str) -> dict:
        """Synchronous PDF info extraction"""
        try:
            reader = PdfReader(file_path)
            
            info = {
                "page_count": len(reader.pages),
                "title": None,
                "author": None,
                "subject": None,
                "creator": None,
                "producer": None,
                "creation_date": None,
                "modification_date": None
            }
            
            # Extract metadata if available
            if reader.metadata:
                metadata = reader.metadata
                info.update({
                    "title": metadata.get("/Title"),
                    "author": metadata.get("/Author"), 
                    "subject": metadata.get("/Subject"),
                    "creator": metadata.get("/Creator"),
                    "producer": metadata.get("/Producer"),
                    "creation_date": metadata.get("/CreationDate"),
                    "modification_date": metadata.get("/ModDate")
                })
            
            return info
            
        except Exception as e:
            raise FileProcessingError(f"PDF info extraction error: {str(e)}")
    
    def validate_pdf(self, file_path: str) -> bool:
        """
        Validate if file is a proper PDF
        
        Args:
            file_path: Path to file
            
        Returns:
            True if valid PDF, False otherwise
        """
        try:
            reader = PdfReader(file_path)
            # Try to access pages to ensure it's a valid PDF
            page_count = len(reader.pages)
            return page_count > 0
        except Exception:
            return False