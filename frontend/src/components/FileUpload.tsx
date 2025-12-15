'use client';

import { useState, useRef } from 'react';
import { AnalysisMode } from '@/types/file';

interface FileUploadProps {
  onFileSelect: (file: File) => void;
  onUpload: (file: File, analysisMode: AnalysisMode) => Promise<void>;
  isUploading: boolean;
  error?: string;
}

export default function FileUpload({ onFileSelect, onUpload, isUploading, error }: FileUploadProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [analysisMode, setAnalysisMode] = useState<AnalysisMode>('fast');
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (file: File | null) => {
    if (file) {
      // PDF 파일인지 확인
      if (file.type !== 'application/pdf') {
        alert('PDF 파일만 업로드 가능합니다.');
        return;
      }

      // 50MB 넘는지 확인
      const maxSize = 50 * 1024 * 1024;
      if (file.size > maxSize) {
        alert('파일 크기는 50MB 이하여야 합니다.');
        return;
      }

      setSelectedFile(file);
      onFileSelect(file);
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] || null;
    handleFileChange(file);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);

    const files = e.dataTransfer.files;
    if (files.length > 0) {
      handleFileChange(files[0]);
    }
  };

  const handleUpload = async () => {
    if (selectedFile) {
      await onUpload(selectedFile, analysisMode);
    }
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div className="bg-white p-6 rounded-lg shadow">
      <h3 className="text-lg font-medium text-gray-900 mb-4">PDF 파일 업로드</h3>

      {/* 파일 드롭 영역 */}
      <div
        className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${dragOver
          ? 'border-blue-400 bg-blue-50'
          : 'border-gray-300 hover:border-gray-400'
          }`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <div className="space-y-4">
          <div className="text-4xl">📄</div>
          <div>
            <p className="text-lg text-gray-600">
              PDF 파일을 드래그하거나 클릭해서 업로드하세요
            </p>
            <p className="text-sm text-gray-500 mt-2">
              최대 50MB, PDF 형식만 지원
            </p>
          </div>
          <button
            type="button"
            className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 disabled:opacity-50"
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading}
          >
            파일 선택
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf"
            onChange={handleInputChange}
            className="hidden"
          />
        </div>
      </div>

      {/* 선택된 파일 정보 */}
      {selectedFile && (
        <div className="mt-4 p-4 bg-gray-50 rounded border">
          <h4 className="font-medium text-gray-900 mb-2">선택된 파일</h4>
          <div className="space-y-2 text-sm text-gray-600">
            <p><strong>파일명:</strong> {selectedFile.name}</p>
            <p><strong>크기:</strong> {formatFileSize(selectedFile.size)}</p>
            <p><strong>형식:</strong> {selectedFile.type}</p>
          </div>
        </div>
      )}

      {/* 분석 모드 선택 */}
      <div className="mt-4">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          분석 모드
        </label>
        <div className="space-y-2">
          {[
            { value: 'fast' as AnalysisMode, label: '⚡ 빠른 분석', desc: '속도 우선, 일반적인 질문에 적합' },
            { value: 'balanced' as AnalysisMode, label: '🎯 균형잡힌 분석', desc: '속도와 정확도의 균형 (권장)' },
            { value: 'precise' as AnalysisMode, label: '🔍 정밀한 분석', desc: '정확도 우선, 세부적인 내용 분석 시 사용' }
          ].map((mode) => (
            <label key={mode.value} className="flex items-center space-x-3 cursor-pointer">
              <input
                type="radio"
                name="analysisMode"
                value={mode.value}
                checked={analysisMode === mode.value}
                onChange={(e) => setAnalysisMode(e.target.value as AnalysisMode)}
                className="text-blue-600 focus:ring-blue-500"
                disabled={isUploading}
              />
              <div>
                <div className="font-medium text-gray-900">{mode.label}</div>
                <div className="text-sm text-gray-500">{mode.desc}</div>
              </div>
            </label>
          ))}
        </div>
      </div>

      {/* 오류 메시지 */}
      {error && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded">
          <p className="text-red-800 text-sm">{error}</p>
        </div>
      )}

      {/* 업로드 버튼 */}
      <div className="mt-6">
        <button
          type="button"
          onClick={handleUpload}
          disabled={!selectedFile || isUploading}
          className="w-full bg-blue-600 text-white py-3 px-4 rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed font-medium"
        >
          {isUploading ? '업로드 중...' : '업로드 시작'}
        </button>
      </div>
    </div>
  );
}