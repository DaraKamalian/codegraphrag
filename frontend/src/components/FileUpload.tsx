import React, { useState, useRef } from 'react';
import './FileUpload.css';

interface FileUploadProps {
  onUploadSuccess: (projectName: string, result: any) => void;
  onUploadError: (error: string) => void;
}

interface UploadStatus {
  isUploading: boolean;
  progress: number;
  status: 'idle' | 'uploading' | 'processing' | 'success' | 'error';
  message: string;
  result?: any;
}

const FileUpload: React.FC<FileUploadProps> = ({ onUploadSuccess, onUploadError }) => {
  const [uploadStatus, setUploadStatus] = useState<UploadStatus>({
    isUploading: false,
    progress: 0,
    status: 'idle',
    message: '',
  });
  const [dragActive, setDragActive] = useState(false);
  const [clearDatabase, setClearDatabase] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      handleFile(e.target.files[0]);
    }
  };

  const handleFile = async (file: File) => {
    // Validate file type
    if (!file.name.toLowerCase().endsWith('.zip')) {
      setUploadStatus({
        isUploading: false,
        progress: 0,
        status: 'error',
        message: 'Please upload a ZIP file containing your code.',
      });
      return;
    }

    // Validate file size (max 50MB)
    if (file.size > 50 * 1024 * 1024) {
      setUploadStatus({
        isUploading: false,
        progress: 0,
        status: 'error',
        message: 'File size must be less than 50MB.',
      });
      return;
    }

    setUploadStatus({
      isUploading: true,
      progress: 0,
      status: 'uploading',
      message: 'Uploading file...',
    });

    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('clear_db', clearDatabase.toString());

      // Simulate progress
      const progressInterval = setInterval(() => {
        setUploadStatus(prev => {
          if (prev.progress < 90) {
            return { ...prev, progress: prev.progress + 10 };
          }
          return prev;
        });
      }, 200);

      const response = await fetch('http://localhost:5001/api/upload', {
        method: 'POST',
        body: formData,
      });

      clearInterval(progressInterval);

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Upload failed');
      }

      const result = await response.json();

      setUploadStatus({
        isUploading: false,
        progress: 100,
        status: 'success',
        message: `Successfully processed ${result.files_processed} files with ${result.total_chunks} code chunks.`,
        result,
      });

      onUploadSuccess(result.project_name, result);

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Upload failed';
      setUploadStatus({
        isUploading: false,
        progress: 0,
        status: 'error',
        message: errorMessage,
      });
      onUploadError(errorMessage);
    }
  };

  const openFileDialog = () => {
    fileInputRef.current?.click();
  };

  const resetUpload = () => {
    setUploadStatus({
      isUploading: false,
      progress: 0,
      status: 'idle',
      message: '',
    });
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const getStatusIcon = () => {
    switch (uploadStatus.status) {
      case 'uploading':
        return '⏳';
      case 'processing':
        return '⚙️';
      case 'success':
        return '✅';
      case 'error':
        return '❌';
      default:
        return '📁';
    }
  };

  const getStatusColor = () => {
    switch (uploadStatus.status) {
      case 'uploading':
        return '#1976d2';
      case 'processing':
        return '#ff9800';
      case 'success':
        return '#4caf50';
      case 'error':
        return '#f44336';
      default:
        return '#666';
    }
  };

  return (
    <div className="file-upload-container">
      <div
        className={`file-upload-area ${dragActive ? 'drag-active' : ''} ${uploadStatus.isUploading ? 'uploading' : ''}`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={openFileDialog}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".zip"
          onChange={handleFileInput}
          className="file-input"
          disabled={uploadStatus.isUploading}
        />

        <div className="upload-content">
          <div className="upload-icon" style={{ color: getStatusColor() }}>
            {getStatusIcon()}
          </div>

          {uploadStatus.status === 'idle' && (
            <div className="upload-prompt">
              <h3>Upload Your Codebase</h3>
              <p>Drag and drop a ZIP file here, or click to browse</p>
              <p className="upload-hint">
                Supports PHP, JavaScript, and TypeScript files
              </p>
              <p className="upload-limit">Maximum file size: 50MB</p>
              
              <div className="upload-options">
                <label className="checkbox-option">
                  <input
                    type="checkbox"
                    checked={clearDatabase}
                    onChange={(e) => setClearDatabase(e.target.checked)}
                    disabled={uploadStatus.isUploading}
                  />
                  <span className="checkmark"></span>
                  <span className="checkbox-text">
                    Clear database before uploading (recommended for new projects)
                  </span>
                </label>
              </div>
            </div>
          )}

          {uploadStatus.status === 'uploading' && (
            <div className="upload-progress">
              <h3>Uploading File...</h3>
              <div className="progress-bar">
                <div
                  className="progress-fill"
                  style={{ width: `${uploadStatus.progress}%` }}
                ></div>
              </div>
              <p className="progress-text">{uploadStatus.progress}%</p>
            </div>
          )}

          {uploadStatus.status === 'processing' && (
            <div className="upload-progress">
              <h3>Processing Codebase...</h3>
              <p>{uploadStatus.message}</p>
              <div className="processing-steps">
                <div className="step">📦 Extracting files</div>
                <div className="step">🔍 Parsing code</div>
                <div className="step">🧠 Generating embeddings</div>
                <div className="step">🕸️ Building knowledge graph</div>
              </div>
            </div>
          )}

          {uploadStatus.status === 'success' && (
            <div className="upload-success">
              <h3>Upload Successful!</h3>
              <p>{uploadStatus.message}</p>
              {uploadStatus.result && (
                <div className="upload-stats">
                  <div className="stat">
                    <span className="stat-label">Files Processed:</span>
                    <span className="stat-value">{uploadStatus.result.files_processed}</span>
                  </div>
                  <div className="stat">
                    <span className="stat-label">Code Chunks:</span>
                    <span className="stat-value">{uploadStatus.result.total_chunks}</span>
                  </div>
                  <div className="stat">
                    <span className="stat-label">Embeddings:</span>
                    <span className="stat-value">{uploadStatus.result.total_embeddings}</span>
                  </div>
                </div>
              )}
              <button onClick={resetUpload} className="reset-button">
                Upload Another Project
              </button>
            </div>
          )}

          {uploadStatus.status === 'error' && (
            <div className="upload-error">
              <h3>Upload Failed</h3>
              <p>{uploadStatus.message}</p>
              <button onClick={resetUpload} className="reset-button">
                Try Again
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="supported-formats">
        <h4>Supported File Formats</h4>
        <div className="format-grid">
          <div className="format-item">
            <span className="format-icon">🐘</span>
            <div>
              <div className="format-name">PHP</div>
              <div className="format-ext">.php, .php4, .php5, .phtml</div>
            </div>
          </div>
          <div className="format-item">
            <span className="format-icon">🟨</span>
            <div>
              <div className="format-name">JavaScript</div>
              <div className="format-ext">.js, .jsx</div>
            </div>
          </div>
          <div className="format-item">
            <span className="format-icon">🔷</span>
            <div>
              <div className="format-name">TypeScript</div>
              <div className="format-ext">.ts, .tsx</div>
            </div>
          </div>
        </div>
      </div>

      <div className="upload-tips">
        <h4>Tips for Best Results</h4>
        <ul>
          <li>Include all relevant source files in your ZIP archive</li>
          <li>Organize your code in a logical directory structure</li>
          <li>Include configuration files if they're relevant to your questions</li>
          <li>Archive only the source code, not dependencies or build artifacts</li>
          <li>The system works best with well-structured, commented code</li>
        </ul>
      </div>
    </div>
  );
};

export default FileUpload;