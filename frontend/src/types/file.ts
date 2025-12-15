export type FileStatus = 'uploading' | 'processing' | 'completed' | 'error';
export type AnalysisMode = 'fast' | 'precise' | 'balanced';

export interface FileUploadResponse {
  file_id: string;
  filename: string;
  size: number;
  status: FileStatus;
  uploaded_at: string;
  analysis_mode: AnalysisMode;
  estimated_processing_time: number;
}

export interface FileProcessingStatus {
  file_id: string;
  filename: string;
  status: FileStatus;
  progress: number;
  text_length?: number;
  chunk_count?: number;
  error_message?: string;
  processed_at?: string;
}

export interface ProcessedFileMetadata {
  pages: number;
  text_length: number;
  chunk_count: number;
  language?: string;
}

export interface FileInfo {
  file_id: string;
  filename: string;
  size: number;
  status: FileStatus;
  uploaded_at: string;
  analysis_mode: AnalysisMode;
  metadata?: ProcessedFileMetadata;
}