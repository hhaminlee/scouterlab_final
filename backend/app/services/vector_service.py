import asyncio
import pickle
import os
from pathlib import Path
from typing import Tuple, List
import tempfile

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores.faiss import FAISS
from langchain_core.documents import Document

from app.core.config import settings
from app.core.exceptions import FileProcessingError, OllamaConnectionError
from app.models.file import AnalysisMode

class VectorService:
    def __init__(self):
        self.embeddings = None
    
    async def _get_embeddings(self):
        """Get or create embeddings instance"""
        if self.embeddings is None:
            try:
                self.embeddings = OllamaEmbeddings(
                    model=settings.EMBEDDING_MODEL,
                    base_url=settings.OLLAMA_BASE_URL
                )
                # Test connection
                await self._test_embeddings_connection()
            except Exception as e:
                raise OllamaConnectionError(settings.OLLAMA_BASE_URL)
        return self.embeddings
    
    async def _test_embeddings_connection(self):
        """Test if embeddings service is available"""
        try:
            # Test with a small text
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self.embeddings.embed_query("test")
            )
        except Exception as e:
            raise OllamaConnectionError(settings.OLLAMA_BASE_URL)
    
    async def create_vector_store(
        self, 
        text_content: str, 
        file_id: str,
        analysis_mode: AnalysisMode = AnalysisMode.FAST
    ) -> Tuple[int, str]:
        """
        Create FAISS vector store from text content
        
        Args:
            text_content: Extracted text from PDF
            file_id: Unique file identifier
            analysis_mode: Processing mode that affects chunking
            
        Returns:
            Tuple of (chunk_count, vector_store_path)
        """
        try:
            # Get analysis mode settings
            mode_config = settings.ANALYSIS_MODES[analysis_mode.value]
            chunk_size = mode_config["chunk_size"]
            chunk_overlap = mode_config["chunk_overlap"]
            
            # Split text into chunks
            chunks = await self._split_text(
                text_content, chunk_size, chunk_overlap
            )
            
            if not chunks:
                raise FileProcessingError("No text chunks were created")
            
            # Create embeddings
            embeddings = await self._get_embeddings()
            
            # Create vector store
            loop = asyncio.get_event_loop()
            vector_store = await loop.run_in_executor(
                None,
                lambda: FAISS.from_documents(chunks, embeddings)
            )
            
            # Save vector store
            vector_store_path = await self._save_vector_store(vector_store, file_id)
            
            return len(chunks), vector_store_path
            
        except Exception as e:
            if isinstance(e, (FileProcessingError, OllamaConnectionError)):
                raise e
            raise FileProcessingError(
                f"Failed to create vector store: {str(e)}",
                details={"file_id": file_id, "analysis_mode": analysis_mode.value}
            )
    
    async def _split_text(
        self, 
        text_content: str, 
        chunk_size: int, 
        chunk_overlap: int
    ) -> List[Document]:
        """Split text into chunks using LangChain text splitter"""
        try:
            # Create text splitter
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                length_function=len,
                separators=["\n\n", "\n", " ", ""]
            )
            
            # Create document
            document = Document(
                page_content=text_content,
                metadata={"source": "uploaded_pdf"}
            )
            
            # Split document
            loop = asyncio.get_event_loop()
            chunks = await loop.run_in_executor(
                None,
                text_splitter.split_documents,
                [document]
            )
            
            # Add chunk IDs to metadata
            for i, chunk in enumerate(chunks):
                chunk.metadata.update({
                    "chunk_id": f"chunk_{i}",
                    "chunk_index": i
                })
            
            return chunks
            
        except Exception as e:
            raise FileProcessingError(f"Text splitting failed: {str(e)}")
    
    async def _save_vector_store(self, vector_store: FAISS, file_id: str) -> str:
        """Save FAISS vector store to disk"""
        try:
            # Create vectors directory
            vectors_dir = Path(settings.UPLOAD_DIR) / "vectors"
            vectors_dir.mkdir(exist_ok=True)
            
            # Vector store path
            vector_store_path = vectors_dir / f"{file_id}.faiss"
            
            # Save vector store
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                vector_store.save_local,
                str(vector_store_path)
            )
            
            return str(vector_store_path)
            
        except Exception as e:
            raise FileProcessingError(f"Failed to save vector store: {str(e)}")
    
    async def load_vector_store(self, vector_store_path: str) -> FAISS:
        """Load FAISS vector store from disk"""
        try:
            if not os.path.exists(vector_store_path):
                raise FileProcessingError(f"Vector store not found: {vector_store_path}")
            
            # Get embeddings
            embeddings = await self._get_embeddings()
            
            # Load vector store with allow_dangerous_deserialization
            loop = asyncio.get_event_loop()
            vector_store = await loop.run_in_executor(
                None,
                lambda: FAISS.load_local(vector_store_path, embeddings, allow_dangerous_deserialization=True)
            )
            
            return vector_store
            
        except Exception as e:
            if isinstance(e, FileProcessingError):
                raise e
            raise FileProcessingError(f"Failed to load vector store: {str(e)}")
    
    async def similarity_search(
        self, 
        vector_store_path: str, 
        query: str, 
        k: int = 4
    ) -> List[Document]:
        """
        Perform similarity search on vector store
        
        Args:
            vector_store_path: Path to saved vector store
            query: Search query
            k: Number of similar documents to return
            
        Returns:
            List of similar documents with scores
        """
        try:
            vector_store = await self.load_vector_store(vector_store_path)
            
            # Perform similarity search
            loop = asyncio.get_event_loop()
            similar_docs = await loop.run_in_executor(
                None,
                vector_store.similarity_search,
                query,
                k
            )
            
            return similar_docs
            
        except Exception as e:
            if isinstance(e, FileProcessingError):
                raise e
            raise FileProcessingError(f"Similarity search failed: {str(e)}")
    
    async def similarity_search_with_score(
        self, 
        vector_store_path: str, 
        query: str, 
        k: int = 4
    ) -> List[Tuple[Document, float]]:
        """
        Perform similarity search with scores
        
        Args:
            vector_store_path: Path to saved vector store
            query: Search query
            k: Number of similar documents to return
            
        Returns:
            List of (document, score) tuples
        """
        try:
            vector_store = await self.load_vector_store(vector_store_path)
            
            # Perform similarity search with scores
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None,
                vector_store.similarity_search_with_score,
                query,
                k
            )
            
            return results
            
        except Exception as e:
            if isinstance(e, FileProcessingError):
                raise e
            raise FileProcessingError(f"Similarity search with score failed: {str(e)}")
    
    def delete_vector_store(self, vector_store_path: str) -> bool:
        """Delete vector store files"""
        try:
            if os.path.exists(vector_store_path):
                # FAISS creates multiple files
                base_path = Path(vector_store_path)
                
                # Remove .faiss and .pkl files
                for suffix in [".faiss", ".pkl"]:
                    file_path = base_path.with_suffix(suffix)
                    if file_path.exists():
                        file_path.unlink()
                
                # Remove directory if empty
                try:
                    base_path.rmdir()
                except OSError:
                    pass  # Directory not empty
                
                return True
            return False
        except Exception:
            return False