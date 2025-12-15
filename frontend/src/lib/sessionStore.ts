import { create } from 'zustand';
import { ChatSession } from '@/types/chat';

interface SessionState {
  sessions: Record<string, ChatSession[]>; // fileId -> sessions[]
  currentSession: ChatSession | null;
  
  // Actions
  setSessions: (fileId: string, sessions: ChatSession[]) => void;
  addSession: (fileId: string, session: ChatSession) => void;
  updateSession: (fileId: string, sessionId: string, updates: Partial<ChatSession>) => void;
  removeSession: (fileId: string, sessionId: string) => void;
  setCurrentSession: (session: ChatSession | null) => void;
  clearSessions: (fileId?: string) => void;
}

export const useSessionStore = create<SessionState>((set, get) => ({
  sessions: {},
  currentSession: null,
  
  setSessions: (fileId: string, sessions: ChatSession[]) =>
    set(state => ({
      sessions: { ...state.sessions, [fileId]: sessions }
    })),
  
  addSession: (fileId: string, session: ChatSession) =>
    set(state => ({
      sessions: {
        ...state.sessions,
        [fileId]: [...(state.sessions[fileId] || []), session]
      }
    })),

  updateSession: (fileId: string, sessionId: string, updates: Partial<ChatSession>) =>
    set(state => ({
      sessions: {
        ...state.sessions,
        [fileId]: (state.sessions[fileId] || []).map(session =>
          session.session_id === sessionId
            ? { ...session, ...updates }
            : session
        )
      }
    })),
  
  removeSession: (fileId: string, sessionId: string) =>
    set(state => ({
      sessions: {
        ...state.sessions,
        [fileId]: (state.sessions[fileId] || []).filter(s => s.session_id !== sessionId)
      }
    })),
  
  setCurrentSession: (session: ChatSession | null) =>
    set({ currentSession: session }),
  
  clearSessions: (fileId?: string) =>
    set(state => {
      if (fileId) {
        const { [fileId]: _, ...rest } = state.sessions;
        return { sessions: rest };
      }
      return { sessions: {} };
    })
}));