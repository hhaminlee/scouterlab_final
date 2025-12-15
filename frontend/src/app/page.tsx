'use client';

import { useState, useCallback, useEffect } from 'react';
import { filesApi } from '@/lib/api';
import ChatInterface from '@/components/ChatInterface';
import Sidebar from '@/components/Sidebar';
import { FileUploadResponse, FileProcessingStatus, AnalysisMode } from '@/types/file';
import { ChatSession } from '@/types/chat';
import { useSessionStore } from '@/lib/sessionStore';

export default function Home() {
  // 파일 업로드 관련 상태 (여러 개 가능)
  const [uploadedFiles, setUploadedFiles] = useState<FileUploadResponse[]>([]);
  const [fileStatuses, setFileStatuses] = useState<{ [fileId: string]: FileProcessingStatus }>({});
  const [currentFileId, setCurrentFileId] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [selectedAnalysisMode, setSelectedAnalysisMode] = useState<AnalysisMode>('fast');

  // 대화 관련 상태
  const [currentSession, setCurrentSession] = useState<ChatSession | null>(null);
  
  // UI 상태
  const [showCompletedFilesList, setShowCompletedFilesList] = useState(false);
  const [showSidebar, setShowSidebar] = useState(true);

  // 선택된 파일 정보
  const currentFile = uploadedFiles.find(f => f.file_id === currentFileId) || null;
  const currentFileStatus = currentFileId ? fileStatuses[currentFileId] : null;

  const handleFileUpload = async (file: File, analysisMode: AnalysisMode) => {
    try {
      setUploadError(null);

      const response = await filesApi.upload(file, analysisMode);
      const uploadResponse: FileUploadResponse = response.data;

      // 목록에 파일 추가
      setUploadedFiles(prev => [...prev, uploadResponse]);

      // 첫 파일이면 바로 선택
      if (!currentFileId) {
        setCurrentFileId(uploadResponse.file_id);
      }

      startPollingStatus(uploadResponse.file_id);
    } catch (err) {
      console.error('File upload failed:', err);
      setUploadError('파일 업로드에 실패했습니다. 다시 시도해주세요.');
    }
  };

  const startPollingStatus = useCallback((fileId: string) => {
    const pollStatus = async () => {
      try {
        const response = await filesApi.getStatus(fileId);
        const status: FileProcessingStatus = response.data;

        // 해당 파일 상태 갱신
        setFileStatuses(prev => ({
          ...prev,
          [fileId]: status
        }));

        if (status.status === 'completed' || status.status === 'error') {
          return;
        }

        setTimeout(pollStatus, 2000);
      } catch (err) {
        console.error('Status polling failed:', err);
      }
    };

    pollStatus();
  }, []);

  const handleRemoveFile = (fileId: string) => {
    // 파일 삭제
    setUploadedFiles(prev => prev.filter(f => f.file_id !== fileId));

    // 상태 정보 삭제
    setFileStatuses(prev => {
      const newStatuses = { ...prev };
      delete newStatuses[fileId];
      return newStatuses;
    });

    // 보고 있던 파일 삭제 시 처리
    if (fileId === currentFileId) {
      const remainingFiles = uploadedFiles.filter(f => f.file_id !== fileId);
      setCurrentFileId(remainingFiles.length > 0 ? remainingFiles[0].file_id : null);
    }

    setUploadError(null);
  };

  const handleHideStatusBar = (fileId: string) => {
    // 상태바만 숨기기 (파일은 유지)
    setFileStatuses(prev => {
      const newStatuses = { ...prev };
      delete newStatuses[fileId];
      return newStatuses;
    });
  };

  const handleSelectFile = (fileId: string) => {
    setCurrentFileId(fileId);
    // 파일을 바꾸면 해당 파일의 가장 최근 세션으로 전환하거나 null로 초기화
    const { sessions } = useSessionStore.getState();
    const fileSessions = sessions[fileId] || [];
    if (fileSessions.length > 0) {
      // 가장 최근 세션 선택
      const latestSession = fileSessions.sort((a, b) => 
        new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()
      )[0];
      setCurrentSession(latestSession);
    } else {
      setCurrentSession(null); // 해당 파일에 세션이 없으면 초기화
    }
  };

  const handleSessionSelect = (session: ChatSession) => {
    setCurrentSession(session);
    // 다른 파일의 대화면 그 파일로 이동
    if (session.file_id !== currentFileId) {
      setCurrentFileId(session.file_id);
    }
  };

  const handleNewChat = () => {
    setCurrentSession(null);
    // 파일은 그대로 두고 새 대화 시작
  };

  return (
    <div className="h-screen bg-gray-50 flex">
      {/* 사이드바 */}
      {uploadedFiles.length > 0 && showSidebar && (
        <Sidebar
          uploadedFiles={uploadedFiles}
          currentFileId={currentFileId}
          currentSessionId={currentSession?.session_id}
          onFileSelect={handleSelectFile}
          onSessionSelect={handleSessionSelect}
          onNewChat={handleNewChat}
          onRemoveFile={handleRemoveFile}
        />
      )}

      {/* 메인 콘텐츠 */}
      <div className="flex-1 flex flex-col">
        {/* 헤더 */}
        <header className="bg-white shadow-sm border-b">
          <div className="max-w-4xl mx-auto py-4 px-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center space-x-3">
                  {uploadedFiles.length > 0 && (
                    <button
                      onClick={() => setShowSidebar(!showSidebar)}
                      className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
                      title={showSidebar ? "사이드바 숨기기" : "사이드바 보이기"}
                    >
                      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                      </svg>
                    </button>
                  )}
                  <div>
                    <h1 className="text-2xl font-bold text-gray-900">
                      📚 PDF AI 챗봇
                    </h1>
                    <p className="mt-1 text-sm text-gray-600">
                      PDF를 업로드하고 AI와 대화해보세요
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </header>

        {/* 메인 콘텐츠 */}
        <main className="flex-1 max-w-4xl mx-auto w-full px-4 py-6 flex flex-col">
          {/* 파일 상태 표시줄 */}
          {uploadedFiles.length > 0 && (() => {
            const completedFiles = uploadedFiles.filter(file => 
              fileStatuses[file.file_id]?.status === 'completed'
            );
            const processingFiles = uploadedFiles.filter(file => 
              fileStatuses[file.file_id]?.status === 'processing'
            );
            const totalCompleted = completedFiles.length;
            const totalProcessing = processingFiles.length;
            const allCompleted = totalCompleted === uploadedFiles.length;
            
            return (
              <div className="mb-4">
                <div className={`p-3 rounded-lg border ${
                  allCompleted ? 'bg-green-50 border-green-200' : 
                  totalProcessing > 0 ? 'bg-yellow-50 border-yellow-200' : 
                  'bg-gray-50 border-gray-200'
                }`}>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <span className="text-lg">
                        {allCompleted ? '✅' : totalProcessing > 0 ? '⚙️' : '📄'}
                      </span>
                      <div>
                        <div className="flex items-center space-x-2">
                          <p className="font-medium text-sm text-gray-900">
                            {allCompleted ? `총 ${uploadedFiles.length}개 문서 처리 완료` :
                             totalProcessing > 0 ? `${totalProcessing}개 문서 처리 중... (${totalCompleted}/${uploadedFiles.length} 완료)` :
                             `총 ${uploadedFiles.length}개 문서 대기 중`}
                          </p>
                          {uploadedFiles.length > 1 && (
                            <button
                              onClick={() => setShowCompletedFilesList(!showCompletedFilesList)}
                              className="text-xs text-blue-600 hover:text-blue-800 flex items-center space-x-1"
                            >
                              <span>{showCompletedFilesList ? '접기' : '펼치기'}</span>
                              <svg 
                                className={`w-3 h-3 transform transition-transform ${showCompletedFilesList ? 'rotate-180' : ''}`}
                                fill="none" 
                                stroke="currentColor" 
                                viewBox="0 0 24 24"
                              >
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                              </svg>
                            </button>
                          )}
                        </div>
                        <p className="text-xs text-gray-600">
                          {allCompleted ? 'AI와 채팅을 시작할 수 있습니다' :
                           totalProcessing > 0 ? '처리가 완료되면 채팅을 시작할 수 있습니다' :
                           '파일 처리를 시작하세요'}
                        </p>
                      </div>
                    </div>
                  </div>
                  
                  {/* 파일 목록 (토글) */}
                  {showCompletedFilesList && uploadedFiles.length > 1 && (
                    <div className="mt-3 p-3 bg-white rounded-lg border border-gray-200">
                      <h4 className="text-xs font-medium text-gray-700 mb-2">문서 상태:</h4>
                      <div className="space-y-1">
                        {uploadedFiles.map((file) => {
                          const status = fileStatuses[file.file_id]?.status || 'pending';
                          return (
                            <div key={file.file_id} className="flex items-center space-x-2 text-xs">
                              <div className={`w-1.5 h-1.5 rounded-full ${
                                status === 'completed' ? 'bg-green-500' :
                                status === 'processing' ? 'bg-yellow-500' :
                                status === 'error' ? 'bg-red-500' :
                                'bg-gray-400'
                              }`}></div>
                              <span className="text-gray-600 truncate">{file.filename}</span>
                              <span className="text-gray-400">
                                ({status === 'completed' ? '완료' :
                                  status === 'processing' ? '처리중' :
                                  status === 'error' ? '오류' : '대기'})
                              </span>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })()}

          {/* 오류 표시 */}
          {uploadError && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-800 text-sm">{uploadError}</p>
            </div>
          )}

          {/* 채팅 인터페이스 */}
          <div className="flex-1 flex flex-col">
            {currentFile && uploadedFiles.every(file => fileStatuses[file.file_id]?.status === 'completed') ? (
              <ChatInterface
                fileId={currentFile.file_id}
                filename={currentFile.filename}
                sessionId={currentSession?.session_id}
                uploadedFiles={uploadedFiles}
                onError={(error) => setUploadError(error)}
                onFileUpload={handleFileUpload}
                onSessionCreated={(sessionId) => {
                  // 새 대화 시작 시 상태 업데이트
                  if (!currentSession) {
                    setCurrentSession({
                      session_id: sessionId,
                      file_id: currentFile.file_id,
                      created_at: new Date().toISOString(),
                      updated_at: new Date().toISOString()
                    });
                  }
                }}
              />
            ) : uploadedFiles.length > 0 ? (
              <div className="flex-1 flex items-center justify-center">
                <div className="text-center">
                  <div className="text-6xl mb-4">⏳</div>
                  <h2 className="text-xl font-medium text-gray-900 mb-2">
                    파일 처리 중...
                  </h2>
                  <p className="text-gray-600 mb-6">
                    파일이 처리되면 채팅을 시작할 수 있습니다
                  </p>
                </div>
              </div>
            ) : (
              <div className="flex-1 flex items-center justify-center">
                <div className="text-center">
                  <div className="text-6xl mb-4">📄</div>
                  <h2 className="text-xl font-medium text-gray-900 mb-2">
                    PDF 파일을 업로드해주세요
                  </h2>
                  <p className="text-gray-600 mb-6">
                    문서를 분석하고 AI와 대화할 수 있습니다
                  </p>

                  {/* 분석 모드 선택 */}
                  <div className="mb-6">
                    <label className="block text-sm font-medium text-gray-700 mb-3">
                      분석 모드 선택
                    </label>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      {[
                        { value: 'fast', label: '빠른 분석', desc: '빠른 처리, 기본 품질' },
                        { value: 'balanced', label: '균형 분석', desc: '속도와 품질 균형' },
                        { value: 'precise', label: '정밀 분석', desc: '높은 품질, 느린 처리' }
                      ].map((mode) => (
                        <button
                          key={mode.value}
                          onClick={() => setSelectedAnalysisMode(mode.value as AnalysisMode)}
                          className={`p-3 border rounded-lg text-left transition-colors ${selectedAnalysisMode === mode.value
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

                  <label className="cursor-pointer inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
                    <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                    </svg>
                    파일 업로드
                    <input
                      type="file"
                      className="hidden"
                      accept=".pdf"
                      multiple
                      onChange={(e) => {
                        const files = e.target.files;
                        if (files) {
                          // 각 파일 업로드
                          Array.from(files).forEach(file => {
                            handleFileUpload(file, selectedAnalysisMode);
                          });
                        }
                        // 같은 파일 다시 올릴 수 있게 초기화
                        e.target.value = '';
                      }}
                    />
                  </label>
                </div>
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
