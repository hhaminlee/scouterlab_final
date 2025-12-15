import axios from 'axios';

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

import { AnalysisMode } from '@/types/file';

// API 클라이언트 설정
export const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  timeout: 120000, // AI 응답 대기 시간 2분
  headers: {
    'Content-Type': 'application/json',
  },
});

// 에러 발생 시 처리
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    return Promise.reject(error);
  }
);

// API 호출 함수들
export const healthApi = {
  check: () => apiClient.get('/health/'),
  detailed: () => apiClient.get('/health/detailed'),
};

export const modelsApi = {
  list: () => apiClient.get('/models/'),
  getStatus: (modelName: string) => apiClient.get(`/models/${modelName}/status`),
};

export const filesApi = {
  upload: (file: File, analysisMode: AnalysisMode = 'fast') => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('analysis_mode', analysisMode);

    return apiClient.post('/files/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      timeout: 120000, // 파일 업로드 대기 시간 2분
    });
  },
  getStatus: (fileId: string) => apiClient.get(`/files/${fileId}/status`),
  getInfo: (fileId: string) => apiClient.get(`/files/${fileId}`),
  delete: (fileId: string) => apiClient.delete(`/files/${fileId}`),
};

export const chatApi = {
  sendMessage: (data: {
    message: string;
    file_id: string;
    session_id?: string;
  }) => apiClient.post('/chat/message', data),

  sendMultiFileMessage: (data: {
    message: string;
    file_ids: string[];
    session_id?: string;
  }) => apiClient.post('/chat/message/multi-file', data),

  getSession: (sessionId: string) => apiClient.get(`/chat/sessions/${sessionId}`),

  getSessions: (fileId?: string) => apiClient.get('/chat/sessions', {
    params: fileId ? { file_id: fileId } : {},
  }),

  deleteSession: (sessionId: string) => apiClient.delete(`/chat/sessions/${sessionId}`),

  getSessionMessages: (sessionId: string, limit?: number, offset?: number) => 
    apiClient.get(`/chat/sessions/${sessionId}/messages`, {
      params: { limit, offset }
    }),
};