'use client';

import { FileProcessingStatus } from '@/types/file';

interface FileStatusProps {
  fileStatus: FileProcessingStatus | null;
  onRemove: () => void;
  onRetry?: () => void;
}

export default function FileStatus({ fileStatus, onRemove, onRetry }: FileStatusProps) {
  if (!fileStatus) return null;

  const getStatusIcon = () => {
    switch (fileStatus.status) {
      case 'uploading':
        return '⏫';
      case 'processing':
        return '⚙️';
      case 'completed':
        return '✅';
      case 'error':
        return '❌';
      default:
        return '📄';
    }
  };

  const getStatusText = () => {
    switch (fileStatus.status) {
      case 'uploading':
        return '업로드 중...';
      case 'processing':
        if (fileStatus.progress <= 10) return '파일 분석 시작...';
        if (fileStatus.progress <= 40) return 'PDF 텍스트 추출 중...';
        if (fileStatus.progress <= 60) return '텍스트 처리 중...';
        if (fileStatus.progress <= 90) return 'AI 벡터 생성 중...';
        return '마무리 중...';
      case 'completed':
        return '처리 완료';
      case 'error':
        return '오류 발생';
      default:
        return '알 수 없음';
    }
  };

  const getStatusColor = () => {
    switch (fileStatus.status) {
      case 'uploading':
        return 'text-blue-600 bg-blue-50 border-blue-200';
      case 'processing':
        return 'text-yellow-600 bg-yellow-50 border-yellow-200';
      case 'completed':
        return 'text-green-600 bg-green-50 border-green-200';
      case 'error':
        return 'text-red-600 bg-red-50 border-red-200';
      default:
        return 'text-gray-600 bg-gray-50 border-gray-200';
    }
  };

  const formatDate = (dateString?: string) => {
    if (!dateString) return '';
    return new Date(dateString).toLocaleString();
  };

  return (
    <div className={`border rounded-lg p-4 ${getStatusColor()}`}>
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center space-x-3">
          <span className="text-2xl">{getStatusIcon()}</span>
          <div>
            <h3 className="font-medium">{fileStatus.filename}</h3>
            <p className="text-sm opacity-75">{getStatusText()}</p>
          </div>
        </div>
        <button
          onClick={onRemove}
          className="text-gray-400 hover:text-gray-600 transition-colors"
          title="파일 제거"
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      {/* Progress Bar */}
      {(fileStatus.status === 'uploading' || fileStatus.status === 'processing') && (
        <div className="mb-3">
          <div className="flex justify-between text-sm mb-1">
            <span>진행률</span>
            <span>{fileStatus.progress}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
            <div
              className="bg-current h-2 rounded-full transition-all duration-500 ease-out"
              style={{ width: `${fileStatus.progress}%` }}
            ></div>
          </div>
        </div>
      )}

      {/* Details */}
      <div className="space-y-2 text-sm">
        {fileStatus.text_length && (
          <div className="flex justify-between">
            <span>추출된 텍스트:</span>
            <span>{fileStatus.text_length.toLocaleString()} 문자</span>
          </div>
        )}
        
        {fileStatus.chunk_count && (
          <div className="flex justify-between">
            <span>텍스트 청크:</span>
            <span>{fileStatus.chunk_count.toLocaleString()} 개</span>
          </div>
        )}

        {fileStatus.processed_at && (
          <div className="flex justify-between">
            <span>처리 완료:</span>
            <span>{formatDate(fileStatus.processed_at)}</span>
          </div>
        )}

        {fileStatus.error_message && (
          <div className="mt-3 p-2 bg-red-100 border border-red-200 rounded">
            <p className="text-red-800 text-sm">{fileStatus.error_message}</p>
            {onRetry && (
              <button
                onClick={onRetry}
                className="mt-2 px-3 py-1 bg-red-600 text-white text-sm rounded hover:bg-red-700"
              >
                다시 시도
              </button>
            )}
          </div>
        )}
      </div>

      {/* Success Actions */}
      {fileStatus.status === 'completed' && (
        <div className="mt-4 p-3 bg-white bg-opacity-50 rounded border border-current border-opacity-20">
          <p className="text-sm font-medium mb-2">✨ 파일이 성공적으로 처리되었습니다!</p>
          <p className="text-sm opacity-75">이제 아래에서 AI와 대화할 수 있습니다.</p>
        </div>
      )}
    </div>
  );
}