'use client';

import { useState, useEffect } from 'react';
import { ChatSession } from '@/types/chat';
import { FileUploadResponse } from '@/types/file';
import { chatApi } from '@/lib/api';
import { useSessionStore } from '@/lib/sessionStore';

interface SidebarProps {
  uploadedFiles: FileUploadResponse[];
  currentFileId?: string | null;
  currentSessionId?: string;
  onFileSelect: (fileId: string) => void;
  onSessionSelect: (session: ChatSession) => void;
  onNewChat: () => void;
  onRemoveFile: (fileId: string) => void;
  onSessionCreated?: () => void; // 새 세션 생성 시 호출
}

export default function Sidebar({
  uploadedFiles,
  currentFileId,
  currentSessionId,
  onFileSelect,
  onSessionSelect,
  onNewChat,
  onRemoveFile,
  onSessionCreated
}: SidebarProps) {
  const [isLoading, setIsLoading] = useState(false);
  
  // Zustand 전역 상태 사용
  const { sessions, setSessions, removeSession: removeFromStore } = useSessionStore();
  const fileSessions = currentFileId ? (sessions[currentFileId] || []) : [];

  useEffect(() => {
    if (currentFileId) {
      loadSessions();
    }
  }, [currentFileId]);

  // currentSessionId가 변경되면 세션 목록 새로고침
  useEffect(() => {
    if (currentSessionId && currentFileId) {
      loadSessions();
    }
  }, [currentSessionId]);

  const loadSessions = async () => {
    if (!currentFileId) return;
    
    try {
      setIsLoading(true);
      const response = await chatApi.getSessions(currentFileId);
      setSessions(currentFileId, response.data.sessions || []);
    } catch (error) {
      console.error('Failed to load sessions:', error);
      setSessions(currentFileId, []);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteSession = async (sessionId: string, event: React.MouseEvent) => {
    event.stopPropagation();
    if (!confirm('이 세션을 삭제하시겠습니까?')) return;

    try {
      await chatApi.deleteSession(sessionId);
      if (currentFileId) {
        removeFromStore(currentFileId, sessionId);
      }

      // 보고 있던 대화 삭제하면 새 대화 시작
      if (sessionId === currentSessionId) {
        onNewChat();
      }
    } catch (error) {
      console.error('Failed to delete session:', error);
    }
  };

  const [sessionTitles, setSessionTitles] = useState<{[sessionId: string]: string}>({});

  const getSessionDisplayTitle = (session: ChatSession): string => {
    // 세션에 title이 있으면 사용
    if (session.title) {
      return session.title;
    }
    
    // 캐시된 title이 있으면 사용
    if (sessionTitles[session.session_id]) {
      return sessionTitles[session.session_id];
    }
    
    // title이 없으면 세션의 첫 번째 사용자 메시지에서 생성
    generateSessionTitle(session);
    return '새 대화'; // 로딩 중에는 기본값 표시
  };

  const generateSessionTitle = async (session: ChatSession) => {
    try {
      const response = await chatApi.getSessionMessages(session.session_id, 10); // 처음 10개 메시지만
      const messageHistory = response.data;
      
      if (messageHistory.messages && messageHistory.messages.length > 0) {
        // 첫 번째 사용자 메시지 찾기
        const firstUserMessage = messageHistory.messages.find((msg: any) => msg.role === 'user');
        if (firstUserMessage && firstUserMessage.content) {
          const title = firstUserMessage.content.length > 30 
            ? firstUserMessage.content.slice(0, 30) + '...'
            : firstUserMessage.content;
          
          // 캐시에 저장
          setSessionTitles(prev => ({
            ...prev,
            [session.session_id]: title
          }));
          
          // 전역 스토어에도 업데이트
          const { updateSession } = useSessionStore.getState();
          updateSession(session.file_id, session.session_id, { title });
        }
      }
    } catch (error) {
      console.error('Failed to generate session title:', error);
    }
  };

  const getSessionTitle = (session: ChatSession) => {
    const date = new Date(session.created_at);
    
    // 날짜가 유효하지 않은 경우 기본값 반환
    if (isNaN(date.getTime())) {
      return '새 대화';
    }
    
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(today.getDate() - 1);

    if (date.toDateString() === today.toDateString()) {
      return `오늘 ${date.toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' })}`;
    } else if (date.toDateString() === yesterday.toDateString()) {
      return `어제 ${date.toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' })}`;
    } else {
      return date.toLocaleDateString('ko-KR');
    }
  };

  return (
    <div className="w-80 bg-gray-50 border-r border-gray-200 flex flex-col h-full">
      {/* 헤더 */}
      <div className="p-4 border-b border-gray-200">
        <div className="text-center mb-4">
          <div className="text-sm font-semibold text-gray-700">📚 PDF AI 챗봇</div>
        </div>
        <button
          onClick={onNewChat}
          className="w-full flex items-center justify-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          <span className="text-sm font-medium">새 채팅</span>
        </button>
      </div>

      <div className="flex-1 overflow-y-auto">
        {/* 파일 섹션 */}
        <div className="p-3">
          <div className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-2">
            업로드된 파일 ({uploadedFiles.length})
          </div>
          <div className="space-y-1">
            {uploadedFiles.map((file) => (
              <div
                key={file.file_id}
                onClick={() => onFileSelect(file.file_id)}
                className={`group relative p-2 rounded-lg cursor-pointer transition-colors ${file.file_id === currentFileId
                  ? 'bg-blue-100 border border-blue-200'
                  : 'hover:bg-gray-100'
                  }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2 flex-1 min-w-0">
                    <span className="text-sm">📄</span>
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-medium text-gray-900 truncate">
                        {file.filename}
                      </p>
                      <p className="text-xs text-gray-500">
                        {(file.size / 1024 / 1024).toFixed(1)}MB
                      </p>
                    </div>
                  </div>

                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onRemoveFile(file.file_id);
                    }}
                    className="opacity-0 group-hover:opacity-100 p-1 text-gray-400 hover:text-red-600 transition-all"
                    title="파일 삭제"
                  >
                    <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 세션 섹션 */}
        {currentFileId && (
          <div className="border-t border-gray-200 p-3">
            <div className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-2">
              채팅 세션
            </div>
            {isLoading ? (
              <div className="p-2 text-center text-gray-500 text-xs">
                세션 로딩중...
              </div>
            ) : fileSessions.length === 0 ? (
              <div className="p-2 text-center text-gray-500 text-xs">
                아직 세션이 없습니다.
              </div>
            ) : (
              <div className="space-y-1">
                {fileSessions.map((session) => (
                  <div
                    key={session.session_id}
                    onClick={() => onSessionSelect(session)}
                    className={`group relative p-2 rounded-lg cursor-pointer transition-colors ${session.session_id === currentSessionId
                      ? 'bg-green-100 border border-green-200'
                      : 'hover:bg-gray-100'
                      }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex-1 min-w-0">
                        <p className="text-xs font-medium text-gray-900 truncate">
                          {getSessionDisplayTitle(session)}
                        </p>
                        <p className="text-xs text-gray-500 mt-1">
                          {getSessionTitle(session)}
                        </p>
                      </div>

                      <button
                        onClick={(e) => handleDeleteSession(session.session_id, e)}
                        className="opacity-0 group-hover:opacity-100 p-1 text-gray-400 hover:text-red-600 transition-all"
                        title="세션 삭제"
                      >
                        <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                        </svg>
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

    </div>
  );
}