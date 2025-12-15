'use client';

import { useState, useEffect, useRef } from 'react';
import { ChatMessage, ChatResponse, DocumentSource } from '@/types/chat';
import { AnalysisMode } from '@/types/file';
import { chatApi } from '@/lib/api';
import ReactMarkdown from 'react-markdown';
import { useSessionStore } from '@/lib/sessionStore';

interface ChatInterfaceProps {
  fileId: string;
  filename: string;
  sessionId?: string;
  uploadedFiles?: Array<{ file_id: string; filename: string }>;
  onError?: (error: string) => void;
  onFileUpload?: (file: File, analysisMode: AnalysisMode) => void;
  onSessionCreated?: (sessionId: string) => void;
}

export default function ChatInterface({ fileId, filename, sessionId, uploadedFiles, onError, onFileUpload, onSessionCreated }: ChatInterfaceProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [loadingSessionId, setLoadingSessionId] = useState<string | null>(null);
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(sessionId || null);
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [selectedAnalysisMode, setSelectedAnalysisMode] = useState<AnalysisMode>('fast');
  const [showModelDropdown, setShowModelDropdown] = useState(false);
  const [isMultiFileMode, setIsMultiFileMode] = useState(false);
  const [showFileList, setShowFileList] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  
  // 전역 세션 스토어 사용
  const { addSession } = useSessionStore();

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    if (fileId) {
      initializeChat();
    }
  }, [fileId]);

  useEffect(() => {
    setCurrentSessionId(sessionId || null);
    
    // 세션이 변경되면 로딩 상태 초기화
    setIsLoading(false);
    setLoadingSessionId(null);
    
    // 세션이 변경되면 해당 세션의 메시지 히스토리 로드
    if (sessionId) {
      loadSessionMessages(sessionId);
    } else {
      // 새 세션이면 welcome 메시지만 표시
      initializeChat();
    }
  }, [sessionId]);

  // 바깥 클릭하면 메뉴 닫기
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (showModelDropdown) {
        setShowModelDropdown(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [showModelDropdown]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const initializeChat = () => {
    const totalFiles = uploadedFiles ? uploadedFiles.length : 1;
    let welcomeContent = '';
    
    if (totalFiles === 1) {
      welcomeContent = `안녕하세요! "${filename}" 문서에 대해 질문해보세요. 문서 내용을 바탕으로 답변드리겠습니다.`;
    } else {
      welcomeContent = `안녕하세요! 총 ${totalFiles}개의 문서가 업로드되었습니다. 문서들의 내용을 바탕으로 답변드리겠습니다.`;
    }
    
    const welcomeMessage: ChatMessage = {
      id: 'welcome',
      role: 'assistant',
      content: welcomeContent,
      timestamp: new Date(),
      file_id: fileId,
    };
    setMessages([welcomeMessage]);
  };

  const loadSessionMessages = async (sessionId: string) => {
    try {
      const response = await chatApi.getSessionMessages(sessionId);
      const messageHistory = response.data;
      
      if (messageHistory.messages && messageHistory.messages.length > 0) {
        // 백엔드에서 받은 메시지를 ChatMessage 형태로 변환
        const convertedMessages: ChatMessage[] = messageHistory.messages.map((msg: any) => ({
          id: msg.id || `msg-${Date.now()}-${Math.random()}`,
          role: msg.role,
          content: msg.content,
          timestamp: new Date(msg.timestamp),
          file_id: fileId,
        }));
        
        setMessages(convertedMessages);
      } else {
        // 메시지가 없으면 welcome 메시지 표시
        initializeChat();
      }
    } catch (error) {
      console.error('Failed to load session messages:', error);
      // 에러 발생시 welcome 메시지 표시
      initializeChat();
    }
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: inputMessage,
      timestamp: new Date(),
      file_id: fileId,
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);
    setLoadingSessionId(currentSessionId);

    try {
      const response = await chatApi.sendMessage({
        message: inputMessage,
        file_id: fileId,
        session_id: currentSessionId || undefined,
      });

      const chatResponse: ChatResponse = response.data;

      if (!currentSessionId) {
        setCurrentSessionId(chatResponse.session_id);
        
        // 첫 번째 질문을 요약해서 세션 타이틀로 사용
        const questionSummary = inputMessage.length > 30 
          ? inputMessage.slice(0, 30) + '...' 
          : inputMessage;
        
        // 전역 스토어에 새 세션 추가
        const newSession = {
          session_id: chatResponse.session_id,
          file_id: fileId,
          title: questionSummary,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        };
        addSession(fileId, newSession);
        
        // 새 대화 시작 알림
        if (onSessionCreated) {
          onSessionCreated(chatResponse.session_id);
        }
      }

      const assistantMessage: ChatMessage = {
        id: chatResponse.message_id,
        role: 'assistant',
        content: chatResponse.response,
        timestamp: new Date(),
        file_id: fileId,
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Chat error:', error);

      const errorMessage: ChatMessage = {
        id: `error-${Date.now()}`,
        role: 'assistant',
        content: '죄송합니다. 현재 채팅 서비스에 연결할 수 없습니다. 잠시 후 다시 시도해주세요.',
        timestamp: new Date(),
        file_id: fileId,
      };

      setMessages(prev => [...prev, errorMessage]);

      if (onError) {
        onError('메시지 전송에 실패했습니다.');
      }
    } finally {
      setIsLoading(false);
      setLoadingSessionId(null);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const formatTimestamp = (timestamp: Date) => {
    return timestamp.toLocaleTimeString('ko-KR', {
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const getAnalysisModeLabel = (mode: AnalysisMode) => {
    switch (mode) {
      case 'fast': return '빠른 분석';
      case 'balanced': return '균형 분석';
      case 'precise': return '정밀 분석';
      default: return '빠른 분석';
    }
  };

  const analysisOptions = [
    { value: 'fast', label: '빠른 분석', desc: '빠른 처리, 기본 품질' },
    { value: 'balanced', label: '균형 분석', desc: '속도와 품질 균형' },
    { value: 'precise', label: '정밀 분석', desc: '높은 품질, 느린 처리' }
  ];

  return (
    <div className="flex flex-col flex-1 max-h-[calc(100vh-200px)] bg-white rounded-lg shadow border">
      {/* 채팅 헤더 */}
      <div className="p-4 border-b bg-gray-50 rounded-t-lg">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-3 h-3 bg-green-500 rounded-full"></div>
            <div>
              <h3 className="font-medium text-gray-900">AI 채팅</h3>
              <div className="flex items-center space-x-2">
                <p className="text-sm text-gray-500">
                  {uploadedFiles && uploadedFiles.length > 1 
                    ? `${uploadedFiles.length}개 문서` 
                    : '1개 문서'}
                </p>
                {uploadedFiles && uploadedFiles.length > 1 && (
                  <button
                    onClick={() => setShowFileList(!showFileList)}
                    className="text-xs text-blue-600 hover:text-blue-800 flex items-center space-x-1"
                  >
                    <span>{showFileList ? '접기' : '펼치기'}</span>
                    <svg 
                      className={`w-3 h-3 transform transition-transform ${showFileList ? 'rotate-180' : ''}`}
                      fill="none" 
                      stroke="currentColor" 
                      viewBox="0 0 24 24"
                    >
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                    </svg>
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
        
        {/* 파일 목록 (토글) */}
        {showFileList && uploadedFiles && uploadedFiles.length > 1 && (
          <div className="mt-3 p-3 bg-white rounded-lg border border-gray-200">
            <h4 className="text-xs font-medium text-gray-700 mb-2">업로드된 문서:</h4>
            <div className="space-y-1">
              {uploadedFiles.map((file, index) => (
                <div key={file.file_id} className="flex items-center space-x-2 text-xs">
                  <div className="w-1.5 h-1.5 bg-blue-500 rounded-full"></div>
                  <span className="text-gray-600 truncate">{file.filename}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* 메시지 컨테이너 */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4" style={{ scrollbarWidth: 'thin' }}>
        {messages.map((message) => (
          <div
            key={message.id}
            className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${message.role === 'user'
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-900'
                }`}
            >
              <div className="text-sm">
                {message.role === 'user' ? (
                  <p className="whitespace-pre-wrap">{message.content}</p>
                ) : (
                  <ReactMarkdown
                    components={{
                      p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,
                      ul: ({ children }) => <ul className="mb-2 ml-4 list-disc space-y-1">{children}</ul>,
                      ol: ({ children }) => <ol className="mb-2 ml-4 list-decimal space-y-1">{children}</ol>,
                      li: ({ children }) => <li>{children}</li>,
                      strong: ({ children }) => <strong className="font-bold text-gray-900">{children}</strong>,
                      em: ({ children }) => <em className="italic">{children}</em>,
                      h1: ({ children }) => <h1 className="text-lg font-bold mb-2">{children}</h1>,
                      h2: ({ children }) => <h2 className="text-base font-bold mb-2">{children}</h2>,
                      h3: ({ children }) => <h3 className="font-bold mb-1">{children}</h3>,
                      blockquote: ({ children }) => <blockquote className="border-l-2 border-gray-300 pl-2 italic">{children}</blockquote>,
                      code: ({ children }) => <code className="bg-gray-200 px-1 rounded text-xs">{children}</code>,
                    }}
                  >
                    {message.content}
                  </ReactMarkdown>
                )}
              </div>
              <p
                className={`text-xs mt-1 ${message.role === 'user' ? 'text-blue-100' : 'text-gray-500'
                  }`}
              >
                {formatTimestamp(message.timestamp)}
              </p>
            </div>
          </div>
        ))}

        {isLoading && loadingSessionId === currentSessionId && (
          <div className="flex justify-start">
            <div className="bg-gray-100 text-gray-900 px-4 py-2 rounded-lg max-w-sm">
              <div className="flex items-center space-x-2">
                <div className="flex space-x-1">
                  <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse"></div>
                  <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse delay-75"></div>
                  <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse delay-150"></div>
                </div>
                <span className="text-sm text-gray-600">AI가 문서를 분석하고 있습니다...</span>
              </div>
              <div className="text-xs text-gray-400 mt-1">
                모델이 무거우면 최대 2분까지 소요될 수 있습니다
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* 업로드 모달 */}
      {showUploadModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
            <h3 className="text-lg font-medium text-gray-900 mb-4">새 PDF 업로드</h3>

            {/* 분석 모드 선택 */}
            <div className="mb-6">
              <label className="block text-sm font-medium text-gray-700 mb-3">
                분석 모드 선택
              </label>
              <div className="space-y-2">
                {[
                  { value: 'fast', label: '빠른 분석', desc: '빠른 처리, 기본 품질' },
                  { value: 'balanced', label: '균형 분석', desc: '속도와 품질 균형' },
                  { value: 'precise', label: '정밀 분석', desc: '높은 품질, 느린 처리' }
                ].map((mode) => (
                  <button
                    key={mode.value}
                    onClick={() => setSelectedAnalysisMode(mode.value as AnalysisMode)}
                    className={`w-full p-3 border rounded-lg text-left transition-colors ${selectedAnalysisMode === mode.value
                      ? 'border-blue-500 bg-blue-50 text-blue-900'
                      : 'border-gray-300 bg-white text-gray-700 hover:border-gray-400'
                      }`}
                  >
                    <div className="font-medium text-sm">{mode.label}</div>
                    <div className="text-xs text-gray-500 mt-1">{mode.desc}</div>
                  </button>
                ))}
              </div>
            </div>

            <div className="flex space-x-3">
              <button
                onClick={() => setShowUploadModal(false)}
                className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors"
              >
                취소
              </button>
              <label className="flex-1 cursor-pointer px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-center">
                업로드
                <input
                  type="file"
                  className="hidden"
                  accept=".pdf"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file && onFileUpload) {
                      onFileUpload(file, selectedAnalysisMode);
                      setShowUploadModal(false);
                    }
                    // 같은 파일 다시 올릴 수 있게 초기화
                    e.target.value = '';
                  }}
                />
              </label>
            </div>
          </div>
        </div>
      )}

      {/* 입력 영역 */}
      <div className="p-4 border-t space-y-3">
        {/* 상단 행 - 텍스트 입력 (전체 너비) */}
        <div className="w-full">
          <textarea
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="문서에 대해 질문해보세요..."
            rows={3}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:border-gray-500 resize-none text-gray-900"
            disabled={isLoading}
          />
        </div>

        {/* 하단 행 - 컨트롤 */}
        <div className="flex justify-between items-center">
          {/* 왼쪽 - 파일 업로드 + 모델 선택 */}
          <div className="flex items-center space-x-2">
            {onFileUpload && (
              <button
                onClick={() => setShowUploadModal(true)}
                className="flex items-center justify-center w-9 h-9 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
              >
                <svg className="w-4 h-4 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                </svg>
              </button>
            )}

            {/* 모델 선택 드롭다운 */}
            <div className="relative">
              <button
                onClick={() => setShowModelDropdown(!showModelDropdown)}
                className="flex items-center space-x-2 px-3 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors min-w-[120px]"
              >
                <span className="text-sm text-gray-700">{getAnalysisModeLabel(selectedAnalysisMode)}</span>
                <svg className="w-3 h-3 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {showModelDropdown && (
                <div className="absolute bottom-full mb-2 left-0 bg-white rounded-lg shadow-lg border min-w-[200px] z-50">
                  <div className="p-2">
                    <div className="text-xs text-gray-500 px-2 py-1 border-b">분석 모드</div>
                    {analysisOptions.map((option) => (
                      <button
                        key={option.value}
                        onClick={() => {
                          setSelectedAnalysisMode(option.value as AnalysisMode);
                          setShowModelDropdown(false);
                        }}
                        className={`w-full text-left px-2 py-2 hover:bg-gray-100 rounded ${selectedAnalysisMode === option.value ? 'bg-blue-50 text-blue-900' : 'text-gray-900'
                          }`}
                      >
                        <div className="font-medium text-sm">{option.label}</div>
                        <div className="text-xs text-gray-500">{option.desc}</div>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* 오른쪽 - 전송 버튼 */}
          <button
            onClick={sendMessage}
            disabled={!inputMessage.trim() || isLoading}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
              />
            </svg>
          </button>
        </div>
      </div>
    </div>
  );
}