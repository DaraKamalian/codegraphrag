import React, { useState } from 'react';
import Chat from './components/Chat';
import FileUpload from './components/FileUpload';
import DatabaseManager from './components/DatabaseManager';
import './App.css';

interface ProjectInfo {
  name: string;
  filesProcessed: number;
  totalChunks: number;
  totalEmbeddings: number;
  uploadTime: Date;
}

function App() {
  const [currentProject, setCurrentProject] = useState<ProjectInfo | null>(null);
  const [showUpload, setShowUpload] = useState(true);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const handleUploadSuccess = (projectName: string, result: any) => {
    const projectInfo: ProjectInfo = {
      name: projectName,
      filesProcessed: result.files_processed,
      totalChunks: result.total_chunks,
      totalEmbeddings: result.total_embeddings,
      uploadTime: new Date(),
    };
    setCurrentProject(projectInfo);
    setShowUpload(false);
    setUploadError(null);
  };

  const handleUploadError = (error: string) => {
    setUploadError(error);
  };

  const handleNewUpload = () => {
    setShowUpload(true);
    setCurrentProject(null);
    setUploadError(null);
  };

  return (
    <div className="App">
      <header className="app-header">
        <div className="header-content">
          <div className="logo-section">
            <h1>CodeGraphRAG</h1>
            <p className="tagline">AI-Powered Code Analysis with Knowledge Graphs</p>
          </div>
          {currentProject && (
            <div className="project-info">
              <div className="project-details">
                <span className="project-name">{currentProject.name}</span>
                <span className="project-stats">
                  {currentProject.filesProcessed} files • {currentProject.totalChunks} chunks
                </span>
              </div>
              <button onClick={handleNewUpload} className="new-project-btn">
                New Project
              </button>
            </div>
          )}
        </div>
      </header>

      <main className="main-content">
        {showUpload ? (
          <div className="upload-section">
            <div className="upload-container">
              <FileUpload
                onUploadSuccess={handleUploadSuccess}
                onUploadError={handleUploadError}
              />
              {uploadError && (
                <div className="error-notification">
                  <strong>Upload Error:</strong> {uploadError}
                </div>
              )}
            </div>
            <DatabaseManager onDatabaseCleared={handleNewUpload} />
          </div>
        ) : (
          <div className="chat-section">
            <Chat
              projectName={currentProject?.name}
            />
          </div>
        )}
      </main>

      <footer className="app-footer">
        <div className="footer-content">
          <p>CodeGraphRAG - Built with React, TypeScript, Flask, and Neo4j</p>
          <div className="footer-links">
            <a href="https://github.com" target="_blank" rel="noopener noreferrer">
              GitHub
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;
