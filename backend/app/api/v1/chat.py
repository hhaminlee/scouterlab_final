from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from typing import Optional
import json
import asyncio

from app.models.chat import (
    CreateSessionRequest, ChatSessionInfo, ChatHistory,
    WSUserMessage, WSBaseMessage
)
from pydantic import BaseModel
from app.services.chat_service import ChatService
from app.core.exceptions import (
    SessionNotFoundError, FileNotFoundError, ModelUnavailableError, 
    FileProcessingError
)

router = APIRouter()

# API 요청/응답 데이터 형식 정의
class ChatMessageRequest(BaseModel):
    message: str
    file_id: str
    session_id: Optional[str] = None

class MultiFileChatRequest(BaseModel):
    message: str
    file_ids: list[str]
    session_id: Optional[str] = None

class ChatMessageResponse(BaseModel):
    response: str
    session_id: str
    message_id: str
    sources: Optional[list] = None

# 채팅 서비스를 관리하는 변수 (싱글톤)
_chat_service_instance = None

# 채팅 서비스 가져오기 (없으면 새로 생성)
def get_chat_service() -> ChatService:
    global _chat_service_instance
    if _chat_service_instance is None:
        _chat_service_instance = ChatService()
    return _chat_service_instance

@router.post("/sessions", response_model=ChatSessionInfo)
async def create_chat_session(
    request: CreateSessionRequest,
    chat_service: ChatService = Depends(get_chat_service)
):
    """새 채팅 시작하기"""
    try:
        return await chat_service.create_session(request)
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
    except ModelUnavailableError as e:
        raise HTTPException(
            status_code=503,
            detail={
                "error": {
                    "code": e.error_code,
                    "message": e.message
                }
            }
        )
    except FileProcessingError as e:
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

@router.post("/message", response_model=ChatMessageResponse)
async def send_chat_message(
    request: ChatMessageRequest,
    chat_service: ChatService = Depends(get_chat_service)
):
    """채팅 메시지 보내고 답변 받기"""
    try:
        # AI에게 질문하고 답변 받기
        response = await chat_service.send_message(
            file_id=request.file_id,
            message=request.message,
            session_id=request.session_id
        )
        
        return ChatMessageResponse(
            response=response.response,
            session_id=response.session_id,
            message_id=response.message_id,
            sources=response.sources or []
        )
        
    except Exception as e:
        # AI가 응답하지 못할 경우 에러 메시지 반환
        import uuid
        
        session_id = request.session_id or str(uuid.uuid4())
        message_id = str(uuid.uuid4())
        
        error_response = f"죄송합니다. AI 응답 생성 중 오류가 발생했습니다: {str(e)}"
        
        return ChatMessageResponse(
            response=error_response,
            session_id=session_id,
            message_id=message_id,
            sources=[]
        )

@router.post("/message/multi-file", response_model=ChatMessageResponse)
async def send_multi_file_chat_message(
    request: MultiFileChatRequest,
    chat_service: ChatService = Depends(get_chat_service)
):
    """여러 파일에 대해 동시에 질문하기"""
    try:
        response = await chat_service.send_multi_file_message(
            file_ids=request.file_ids,
            message=request.message,
            session_id=request.session_id
        )
        
        return ChatMessageResponse(
            response=response.response,
            session_id=response.session_id,
            message_id=response.message_id,
            sources=response.sources or []
        )
        
    except Exception as e:
        # Fallback response if AI service fails
        import uuid
        
        session_id = request.session_id or str(uuid.uuid4())
        message_id = str(uuid.uuid4())
        
        error_response = f"죄송합니다. 멀티 파일 AI 응답 생성 중 오류가 발생했습니다: {str(e)}"
        
        return ChatMessageResponse(
            response=error_response,
            session_id=session_id,
            message_id=message_id,
            sources=[]
        )

@router.get("/sessions/{session_id}", response_model=ChatSessionInfo)
async def get_chat_session(
    session_id: str,
    chat_service: ChatService = Depends(get_chat_service)
):
    """채팅방 정보 가져오기"""
    try:
        return await chat_service.get_session(session_id)
    except SessionNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": e.error_code,
                    "message": e.message
                }
            }
        )

@router.get("/sessions/{session_id}/messages", response_model=ChatHistory)
async def get_chat_messages(
    session_id: str,
    limit: int = 50,
    offset: int = 0,
    chat_service: ChatService = Depends(get_chat_service)
):
    """이전 대화 기록 가져오기"""
    try:
        return await chat_service.get_messages(session_id, limit, offset)
    except SessionNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": e.error_code,
                    "message": e.message
                }
            }
        )

@router.get("/sessions")
async def get_file_sessions(
    file_id: Optional[str] = None,
    chat_service: ChatService = Depends(get_chat_service)
):
    """특정 파일의 채팅 목록 가져오기"""
    try:
        if file_id:
            sessions = await chat_service.get_file_sessions(file_id)
            return {"sessions": sessions}
        else:
            # 파일 ID가 없으면 모든 채팅 목록 반환
            sessions = await chat_service.get_all_sessions()
            return {"sessions": sessions}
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

@router.delete("/sessions/{session_id}")
async def delete_chat_session(
    session_id: str,
    chat_service: ChatService = Depends(get_chat_service)
):
    """채팅방 삭제하기"""
    try:
        success = await chat_service.delete_session(session_id)
        return {
            "message": "Chat session deleted successfully",
            "session_id": session_id,
            "success": success
        }
    except SessionNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": e.error_code,
                    "message": e.message
                }
            }
        )

# 실시간 채팅 연결 관리자
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        self.active_connections[session_id] = websocket
        
        # 연결 성공 메시지 보내기
        await self.send_message(session_id, {
            "type": "connection_ack",
            "session_id": session_id,
            "connection_id": f"conn_{session_id}",
            "timestamp": "2024-01-01T00:00:00Z"
        })
    
    def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]
    
    async def send_message(self, session_id: str, message: dict):
        websocket = self.active_connections.get(session_id)
        if websocket:
            await websocket.send_text(json.dumps(message))

manager = ConnectionManager()

@router.websocket("/ws/{session_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    session_id: str
):
    """실시간 채팅 연결 (웹소켓)"""
    chat_service = ChatService()
    
    await manager.connect(websocket, session_id)
    
    try:
        # 채팅방이 존재하는지 확인
        try:
            await chat_service.get_session(session_id)
        except SessionNotFoundError:
            await manager.send_message(session_id, {
                "type": "error",
                "error_code": "SESSION_NOT_FOUND",
                "message": f"Session {session_id} not found",
                "timestamp": "2024-01-01T00:00:00Z"
            })
            return
        
        while True:
            # 사용자 메시지 받기
            try:
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                # 메시지 형식이 올바른지 확인
                if message_data.get("type") == "user_message":
                    content = message_data.get("content", "").strip()
                    if not content:
                        await manager.send_message(session_id, {
                            "type": "error",
                            "error_code": "INVALID_MESSAGE",
                            "message": "Message content cannot be empty",
                            "timestamp": "2024-01-01T00:00:00Z"
                        })
                        continue
                    
                    # 답변 생성 및 실시간 전송
                    try:
                        async for response_chunk in chat_service.send_message_stream(session_id, content):
                            await manager.send_message(session_id, response_chunk)
                    except Exception as e:
                        await manager.send_message(session_id, {
                            "type": "error",
                            "error_code": "PROCESSING_ERROR",
                            "message": f"Failed to process message: {str(e)}",
                            "timestamp": "2024-01-01T00:00:00Z"
                        })
                
                elif message_data.get("type") == "ping":
                    # 연결 확인(ping)에 응답(pong)
                    await manager.send_message(session_id, {
                        "type": "pong",
                        "timestamp": "2024-01-01T00:00:00Z"
                    })
                
                else:
                    await manager.send_message(session_id, {
                        "type": "error",
                        "error_code": "UNKNOWN_MESSAGE_TYPE",
                        "message": f"Unknown message type: {message_data.get('type')}",
                        "timestamp": "2024-01-01T00:00:00Z"
                    })
                    
            except json.JSONDecodeError:
                await manager.send_message(session_id, {
                    "type": "error",
                    "error_code": "INVALID_JSON",
                    "message": "Invalid JSON format",
                    "timestamp": "2024-01-01T00:00:00Z"
                })
            except Exception as e:
                await manager.send_message(session_id, {
                    "type": "error",
                    "error_code": "INTERNAL_ERROR",
                    "message": f"Internal error: {str(e)}",
                    "timestamp": "2024-01-01T00:00:00Z"
                })
                
    except WebSocketDisconnect:
        manager.disconnect(session_id)
    except Exception as e:
        print(f"WebSocket error for session {session_id}: {e}")
        manager.disconnect(session_id)