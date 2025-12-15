import asyncio
import uuid
from datetime import datetime
from typing import Dict, List, Optional, AsyncGenerator

from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

from app.models.chat import (
    ChatSession, ChatMessage, ChatSettings, CreateSessionRequest,
    ChatSessionInfo, ChatHistory, SourceChunk, MessageRole
)
from app.core.config import settings
from app.core.exceptions import (
    SessionNotFoundError, FileNotFoundError, ModelUnavailableError, 
    OllamaConnectionError, FileProcessingError
)
from app.services.file_service import FileService
from app.services.vector_service import VectorService

class ChatService:
    def __init__(self):
        self.sessions: Dict[str, ChatSession] = {}
        self.messages: Dict[str, List[ChatMessage]] = {}
        self.vector_service = VectorService()
        self.file_service = None
    
    def _get_file_service(self):
        """Lazy initialization to avoid circular imports"""
        if self.file_service is None:
            from app.api.v1.files import get_file_service
            self.file_service = get_file_service()
        return self.file_service
    
    async def create_session(self, request: CreateSessionRequest) -> ChatSessionInfo:
        """Create a new chat session"""
        
        # Verify file exists and is processed
        file_record = self._get_file_service().get_file_record(request.file_id)
        if not file_record:
            raise FileNotFoundError(request.file_id)
        
        if file_record.status.value != "completed":
            raise FileProcessingError(
                "File is not ready for chat. Please wait for processing to complete."
            )
        
        # Test model availability
        await self._test_model_connection(request.model_name)
        
        # Create session
        session = ChatSession(
            file_id=request.file_id,
            model_name=request.model_name,
            settings=request.settings or ChatSettings()
        )
        
        # Store session
        self.sessions[session.session_id] = session
        self.messages[session.session_id] = []
        
        return ChatSessionInfo(
            session_id=session.session_id,
            file_id=session.file_id,
            filename=file_record.filename,
            model_name=session.model_name,
            created_at=session.created_at,
            last_message_at=session.last_message_at,
            message_count=session.message_count,
            status=session.status
        )
    
    async def _test_model_connection(self, model_name: str):
        """Test if the specified model is available"""
        try:
            llm = ChatOllama(
                model=model_name,
                base_url=settings.OLLAMA_BASE_URL,
                temperature=0.1
            )
            
            # Test with a simple query
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: llm.invoke("Hello")
            )
        except Exception as e:
            raise ModelUnavailableError(model_name)
    
    async def get_session(self, session_id: str) -> ChatSessionInfo:
        """Get session information"""
        session = self.sessions.get(session_id)
        if not session:
            raise SessionNotFoundError(session_id)
        
        file_record = self._get_file_service().get_file_record(session.file_id)
        filename = file_record.filename if file_record else "Unknown"
        
        return ChatSessionInfo(
            session_id=session.session_id,
            file_id=session.file_id,
            filename=filename,
            model_name=session.model_name,
            created_at=session.created_at,
            last_message_at=session.last_message_at,
            message_count=session.message_count,
            status=session.status
        )
    
    async def get_messages(
        self, 
        session_id: str, 
        limit: int = 50, 
        offset: int = 0
    ) -> ChatHistory:
        """Get chat history for a session"""
        if session_id not in self.sessions:
            raise SessionNotFoundError(session_id)
        
        session_messages = self.messages.get(session_id, [])
        
        # Apply pagination
        total_count = len(session_messages)
        start = offset
        end = offset + limit
        
        paginated_messages = session_messages[start:end]
        has_more = end < total_count
        
        return ChatHistory(
            session_id=session_id,
            messages=paginated_messages,
            total_count=total_count,
            has_more=has_more
        )
    
    async def send_message_stream(
        self, 
        session_id: str, 
        user_message: str
    ) -> AsyncGenerator[Dict, None]:
        """
        Send message and stream response
        
        Yields:
            Dictionary with message chunks and metadata
        """
        session = self.sessions.get(session_id)
        if not session:
            raise SessionNotFoundError(session_id)
        
        # Get file record
        file_record = self._get_file_service().get_file_record(session.file_id)
        if not file_record or not file_record.vector_store_path:
            raise FileProcessingError("Vector store not available for this file")
        
        # Save user message
        user_msg = ChatMessage(
            message_id=str(uuid.uuid4()),
            session_id=session_id,
            role=MessageRole.USER,
            content=user_message,
            timestamp=datetime.now()
        )
        
        self.messages[session_id].append(user_msg)
        
        # Update session
        session.last_message_at = datetime.now()
        session.message_count += 1
        
        try:
            # Generate response
            assistant_msg_id = str(uuid.uuid4())
            
            # Signal start of assistant message
            yield {
                "type": "assistant_message_start",
                "message_id": assistant_msg_id,
                "timestamp": datetime.now().isoformat()
            }
            
            # Get relevant context from vector store
            similar_docs = await self.vector_service.similarity_search_with_score(
                file_record.vector_store_path, 
                user_message, 
                k=4
            )
            
            # Format context
            context = self._format_context(similar_docs)
            sources = self._create_source_chunks(similar_docs)
            
            # Create LLM chain
            llm = ChatOllama(
                model=session.model_name,
                base_url=settings.OLLAMA_BASE_URL,
                temperature=session.settings.temperature
            )
            
            prompt = PromptTemplate(
                input_variables=["context", "question"],
                template="""다음 문서를 기반으로 질문에 답변해주세요:

문서:
{context}

질문: {question}

답변은 반드시 한국어로 해주시고, 문서에 있는 정보만을 사용해서 답변해주세요.
만약 문서에 관련 정보가 없다면 "제공된 문서에서 해당 정보를 찾을 수 없습니다"라고 답변해주세요.

답변:"""
            )
            
            # Stream response
            full_response = ""
            chunk_index = 0
            
            async for chunk in self._stream_llm_response(llm, prompt, context, user_message):
                full_response += chunk
                
                yield {
                    "type": "assistant_message_chunk",
                    "message_id": assistant_msg_id,
                    "content": chunk,
                    "chunk_index": chunk_index
                }
                chunk_index += 1
            
            # Save assistant message
            assistant_msg = ChatMessage(
                message_id=assistant_msg_id,
                session_id=session_id,
                role=MessageRole.ASSISTANT,
                content=full_response,
                timestamp=datetime.now()
            )
            
            self.messages[session_id].append(assistant_msg)
            
            # Update session
            session.message_count += 1
            
            # Signal end of message
            yield {
                "type": "assistant_message_end",
                "message_id": assistant_msg_id,
                "final_content": full_response,
                "sources": [source.dict() for source in sources],
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            yield {
                "type": "error",
                "error_code": "PROCESSING_ERROR",
                "message": f"답변 생성 중 오류가 발생했습니다: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
    
    async def _stream_llm_response(
        self, 
        llm: ChatOllama, 
        prompt: PromptTemplate, 
        context: str, 
        question: str
    ) -> AsyncGenerator[str, None]:
        """Stream response from LLM"""
        try:
            # Create chain
            chain = prompt | llm | StrOutputParser()
            
            # Stream response
            loop = asyncio.get_event_loop()
            
            # Note: This is a simplified streaming implementation
            # In practice, you might want to use actual streaming from Ollama
            response = await loop.run_in_executor(
                None,
                chain.invoke,
                {"context": context, "question": question}
            )
            
            # Simulate streaming by yielding chunks
            words = response.split()
            chunk_size = 3  # Words per chunk
            
            for i in range(0, len(words), chunk_size):
                chunk_words = words[i:i + chunk_size]
                chunk = " ".join(chunk_words)
                if i + chunk_size < len(words):
                    chunk += " "
                
                yield chunk
                await asyncio.sleep(0.05)  # Small delay to simulate streaming
            
        except Exception as e:
            raise FileProcessingError(f"LLM response generation failed: {str(e)}")
    
    def _format_context(self, similar_docs: List[tuple]) -> str:
        """Format retrieved documents as context"""
        context_parts = []
        
        for i, (doc, score) in enumerate(similar_docs):
            context_parts.append(f"[문서 {i+1}]\n{doc.page_content}\n")
        
        return "\n".join(context_parts)
    
    def _create_source_chunks(self, similar_docs: List[tuple]) -> List[SourceChunk]:
        """Create source chunks from similar documents"""
        sources = []
        
        for doc, score in similar_docs:
            chunk_id = doc.metadata.get("chunk_id", "unknown")
            page_number = doc.metadata.get("page_number")
            
            # FAISS returns distance scores, convert to similarity score (0-1)
            # Higher distance = lower similarity
            normalized_score = 1.0 / (1.0 + float(score))  # Normalize to 0-1 range
            normalized_score = min(1.0, max(0.0, normalized_score))  # Clamp to 0-1
            
            sources.append(SourceChunk(
                chunk_id=chunk_id,
                content=doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                score=normalized_score,
                page_number=page_number
            ))
        
        return sources
    
    async def send_message(
        self, 
        file_id: str, 
        message: str, 
        session_id: Optional[str] = None
    ):
        """Send a message and get response (non-streaming version)"""
        from app.models.chat import ChatMessageResponse
        
        # Create session if not provided
        if not session_id:
            # Create a simple session for this file
            session_id = str(uuid.uuid4())
            session = ChatSession(
                session_id=session_id,
                file_id=file_id,
                model_name=settings.DEFAULT_MODEL,
                settings=ChatSettings()
            )
            self.sessions[session_id] = session
            self.messages[session_id] = []
        
        # Get existing session
        session = self.sessions.get(session_id)
        if not session:
            raise SessionNotFoundError(session_id)
        
        # Get file record
        file_record = self._get_file_service().get_file_record(file_id)
        if not file_record:
            raise FileNotFoundError(file_id)
        
        if not file_record.vector_store_path:
            raise FileProcessingError("Vector store not available for this file")
        
        try:
            # Save user message
            user_msg_id = str(uuid.uuid4())
            user_msg = ChatMessage(
                message_id=user_msg_id,
                session_id=session_id,
                role=MessageRole.USER,
                content=message,
                timestamp=datetime.now()
            )
            
            # Add to session messages
            if session_id not in self.messages:
                self.messages[session_id] = []
            self.messages[session_id].append(user_msg)
            
            # Update session metadata
            session.last_message_at = datetime.now()
            session.message_count += 1
            
            # Get relevant context from vector store
            similar_docs = await self.vector_service.similarity_search_with_score(
                file_record.vector_store_path, 
                message, 
                k=4
            )
            
            # Format context
            context = self._format_context(similar_docs)
            sources = self._create_source_chunks(similar_docs)
            
            # Create LLM chain
            llm = ChatOllama(
                model=settings.DEFAULT_MODEL,
                base_url=settings.OLLAMA_BASE_URL,
                temperature=0.1
            )
            
            prompt = PromptTemplate(
                input_variables=["context", "question"],
                template="""다음 문서를 기반으로 질문에 답변해주세요:

문서:
{context}

질문: {question}

답변은 반드시 한국어로 해주시고, 문서에 있는 정보만을 사용해서 답변해주세요.
만약 문서에 관련 정보가 없다면 "제공된 문서에서 해당 정보를 찾을 수 없습니다"라고 답변해주세요.

답변:"""
            )
            
            # Create chain
            chain = prompt | llm | StrOutputParser()
            
            # Get response
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                chain.invoke,
                {"context": context, "question": message}
            )
            
            # Save assistant message
            assistant_msg_id = str(uuid.uuid4())
            assistant_msg = ChatMessage(
                message_id=assistant_msg_id,
                session_id=session_id,
                role=MessageRole.ASSISTANT,
                content=response,
                timestamp=datetime.now()
            )
            
            # Add to session messages
            self.messages[session_id].append(assistant_msg)
            
            # Update session metadata again
            session.message_count += 1
            session.last_message_at = datetime.now()
            
            return ChatMessageResponse(
                response=response,
                session_id=session_id,
                message_id=assistant_msg_id,
                sources=[source.dict() for source in sources]
            )
            
        except Exception as e:
            raise FileProcessingError(f"AI response generation failed: {str(e)}")
    
    async def send_multi_file_message(
        self, 
        file_ids: List[str], 
        message: str, 
        session_id: Optional[str] = None
    ):
        """Send a message across multiple files and get response"""
        from app.models.chat import ChatMessageResponse
        
        # Create session if not provided - use first file as primary
        if not session_id:
            session_id = str(uuid.uuid4())
            session = ChatSession(
                session_id=session_id,
                file_id=file_ids[0] if file_ids else "multi-file",
                model_name=settings.DEFAULT_MODEL,
                settings=ChatSettings()
            )
            self.sessions[session_id] = session
            self.messages[session_id] = []
        
        # Get existing session
        session = self.sessions.get(session_id)
        if not session:
            raise SessionNotFoundError(session_id)
        
        try:
            # Save user message
            user_msg_id = str(uuid.uuid4())
            user_msg = ChatMessage(
                message_id=user_msg_id,
                session_id=session_id,
                role=MessageRole.USER,
                content=message,
                timestamp=datetime.now()
            )
            
            # Add to session messages
            if session_id not in self.messages:
                self.messages[session_id] = []
            self.messages[session_id].append(user_msg)
            
            # Update session metadata
            session.last_message_at = datetime.now()
            session.message_count += 1
            
            # Collect context from all files
            all_similar_docs = []
            file_contexts = []
            
            for file_id in file_ids:
                file_record = self._get_file_service().get_file_record(file_id)
                if file_record and file_record.vector_store_path:
                    try:
                        similar_docs = await self.vector_service.similarity_search_with_score(
                            file_record.vector_store_path, 
                            message, 
                            k=3  # Fewer per file to keep total manageable
                        )
                        
                        # Add file context
                        file_context = f"\n=== {file_record.filename} ===\n"
                        file_context += self._format_context(similar_docs)
                        file_contexts.append(file_context)
                        all_similar_docs.extend(similar_docs)
                        
                    except Exception as e:
                        print(f"Error processing file {file_id}: {e}")
                        continue
            
            # Combine all contexts
            combined_context = "\n".join(file_contexts)
            sources = self._create_source_chunks(all_similar_docs)
            
            # Create LLM chain
            llm = ChatOllama(
                model=settings.DEFAULT_MODEL,
                base_url=settings.OLLAMA_BASE_URL,
                temperature=0.1
            )
            
            prompt = PromptTemplate(
                input_variables=["context", "question"],
                template="""다음 여러 문서들을 기반으로 질문에 답변해주세요:

문서들:
{context}

질문: {question}

답변은 반드시 한국어로 해주시고, 문서에 있는 정보만을 사용해서 답변해주세요.
여러 문서에서 관련 정보를 찾아 종합적으로 답변해주세요.
만약 문서들에 관련 정보가 없다면 "제공된 문서들에서 해당 정보를 찾을 수 없습니다"라고 답변해주세요.
답변할 때는 어느 문서에서 가져온 정보인지 언급해주세요.

답변:"""
            )
            
            # Create chain
            chain = prompt | llm | StrOutputParser()
            
            # Get response
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                chain.invoke,
                {"context": combined_context, "question": message}
            )
            
            # Save assistant message
            assistant_msg_id = str(uuid.uuid4())
            assistant_msg = ChatMessage(
                message_id=assistant_msg_id,
                session_id=session_id,
                role=MessageRole.ASSISTANT,
                content=response,
                timestamp=datetime.now()
            )
            
            # Add to session messages
            self.messages[session_id].append(assistant_msg)
            
            # Update session metadata again
            session.message_count += 1
            session.last_message_at = datetime.now()
            
            return ChatMessageResponse(
                response=response,
                session_id=session_id,
                message_id=assistant_msg_id,
                sources=[source.dict() for source in sources]
            )
            
        except Exception as e:
            raise FileProcessingError(f"Multi-file AI response generation failed: {str(e)}")
    
    async def get_file_sessions(self, file_id: str) -> List[ChatSessionInfo]:
        """Get all chat sessions for a specific file"""
        file_sessions = []
        
        for session in self.sessions.values():
            if session.file_id == file_id:
                file_record = self._get_file_service().get_file_record(session.file_id)
                filename = file_record.filename if file_record else "Unknown"
                
                session_info = ChatSessionInfo(
                    session_id=session.session_id,
                    file_id=session.file_id,
                    filename=filename,
                    model_name=session.model_name,
                    created_at=session.created_at,
                    last_message_at=session.last_message_at,
                    message_count=session.message_count,
                    status=session.status
                )
                file_sessions.append(session_info)
        
        # Sort by last_message_at (most recent first)
        file_sessions.sort(key=lambda x: x.last_message_at or x.created_at, reverse=True)
        return file_sessions
    
    async def get_all_sessions(self) -> List[ChatSessionInfo]:
        """Get all chat sessions"""
        all_sessions = []
        
        for session in self.sessions.values():
            file_record = self._get_file_service().get_file_record(session.file_id)
            filename = file_record.filename if file_record else "Unknown"
            
            session_info = ChatSessionInfo(
                session_id=session.session_id,
                file_id=session.file_id,
                filename=filename,
                model_name=session.model_name,
                created_at=session.created_at,
                last_message_at=session.last_message_at,
                message_count=session.message_count,
                status=session.status
            )
            all_sessions.append(session_info)
        
        # Sort by last_message_at (most recent first)
        all_sessions.sort(key=lambda x: x.last_message_at or x.created_at, reverse=True)
        return all_sessions

    async def delete_session(self, session_id: str) -> bool:
        """Delete a chat session"""
        if session_id not in self.sessions:
            raise SessionNotFoundError(session_id)
        
        # Remove session and messages
        del self.sessions[session_id]
        if session_id in self.messages:
            del self.messages[session_id]
        
        return True