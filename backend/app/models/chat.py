from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum
import uuid

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

class WSMessageType(str, Enum):
    USER_MESSAGE = "user_message"
    ASSISTANT_MESSAGE_START = "assistant_message_start"
    ASSISTANT_MESSAGE_CHUNK = "assistant_message_chunk"
    ASSISTANT_MESSAGE_END = "assistant_message_end"
    ERROR = "error"
    CONNECTION_ACK = "connection_ack"
    PING = "ping"
    PONG = "pong"

# Chat Models
class ChatMessage(BaseModel):
    message_id: str = Field(..., description="메시지 고유 식별자")
    session_id: str = Field(..., description="채팅 세션 ID")
    role: MessageRole
    content: str = Field(..., min_length=1, description="메시지 내용")
    timestamp: datetime = Field(default_factory=datetime.now)

class SourceChunk(BaseModel):
    chunk_id: str = Field(..., description="청크 고유 식별자")
    content: str = Field(..., description="관련 텍스트 조각")
    score: float = Field(..., ge=0, le=1, description="유사도 점수")
    page_number: Optional[int] = None

class AssistantMessage(ChatMessage):
    sources: List[SourceChunk] = Field(default_factory=list)
    processing_time: Optional[float] = Field(None, description="응답 생성 시간 (초)")

class ChatSettings(BaseModel):
    temperature: float = Field(default=0.7, ge=0, le=1)
    max_tokens: int = Field(default=1000, ge=1, le=4000)
    top_p: float = Field(default=0.9, ge=0, le=1)

# Request Models
class CreateSessionRequest(BaseModel):
    file_id: str = Field(..., description="대화할 파일 ID")
    model_name: str = Field(default="qwen3:8b")
    settings: Optional[ChatSettings] = Field(default_factory=ChatSettings)

# Response Models
class ChatSessionInfo(BaseModel):
    session_id: str
    file_id: str
    filename: str
    model_name: str
    created_at: datetime
    last_message_at: Optional[datetime] = None
    message_count: int = 0
    status: str = Field(default="active")

class ChatHistory(BaseModel):
    session_id: str
    messages: List[ChatMessage]
    total_count: int
    has_more: bool = False

class ChatMessageResponse(BaseModel):
    response: str = Field(..., description="AI 응답 메시지")
    session_id: str = Field(..., description="채팅 세션 ID")
    message_id: str = Field(..., description="메시지 고유 식별자")
    sources: Optional[List[Dict]] = Field(default=None, description="참조된 문서 소스")

# WebSocket Message Models
class WSBaseMessage(BaseModel):
    type: WSMessageType
    timestamp: datetime = Field(default_factory=datetime.now)

class WSUserMessage(WSBaseMessage):
    type: WSMessageType = WSMessageType.USER_MESSAGE
    content: str = Field(..., min_length=1)
    message_id: str = Field(..., description="클라이언트 생성 메시지 ID")

class WSAssistantMessageStart(WSBaseMessage):
    type: WSMessageType = WSMessageType.ASSISTANT_MESSAGE_START
    message_id: str = Field(..., description="서버 생성 메시지 ID")

class WSAssistantMessageChunk(WSBaseMessage):
    type: WSMessageType = WSMessageType.ASSISTANT_MESSAGE_CHUNK
    message_id: str
    content: str
    chunk_index: int = Field(..., ge=0)

class WSAssistantMessageEnd(WSBaseMessage):
    type: WSMessageType = WSMessageType.ASSISTANT_MESSAGE_END
    message_id: str
    final_content: str
    sources: List[SourceChunk] = Field(default_factory=list)

class WSError(WSBaseMessage):
    type: WSMessageType = WSMessageType.ERROR
    error_code: str
    message: str
    details: Optional[Dict[str, Any]] = None

class WSConnectionAck(WSBaseMessage):
    type: WSMessageType = WSMessageType.CONNECTION_ACK
    session_id: str
    connection_id: str

# Internal Models
class ChatSession(BaseModel):
    """Internal chat session record"""
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    file_id: str
    model_name: str
    settings: ChatSettings = Field(default_factory=ChatSettings)
    created_at: datetime = Field(default_factory=datetime.now)
    last_message_at: Optional[datetime] = None
    message_count: int = 0
    status: str = "active"