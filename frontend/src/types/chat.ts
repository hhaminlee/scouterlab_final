export type MessageRole = 'user' | 'assistant' | 'system';

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  timestamp: Date;
  file_id?: string;
}

export interface ChatSession {
  session_id: string;
  file_id: string;
  created_at: string;
  updated_at: string;
  title?: string;
}

export interface ChatRequest {
  message: string;
  file_id: string;
  session_id?: string;
}

export interface ChatResponse {
  response: string;
  session_id: string;
  message_id: string;
  sources?: DocumentSource[];
}

export interface DocumentSource {
  page: number;
  content: string;
  score: number;
}

export interface ChatState {
  messages: ChatMessage[];
  isLoading: boolean;
  error: string | null;
  currentSession: ChatSession | null;
}