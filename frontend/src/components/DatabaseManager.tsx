import React, { useState } from 'react';
import './DatabaseManager.css';

interface DatabaseManagerProps {
  onDatabaseCleared?: () => void;
}

const DatabaseManager: React.FC<DatabaseManagerProps> = ({ onDatabaseCleared }) => {
  const [isClearing, setIsClearing] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleClearDatabase = async () => {
    if (!showConfirm) {
      setShowConfirm(true);
      return;
    }

    setIsClearing(true);
    setError(null);
    setStatus(null);

    try {
      const response = await fetch('http://localhost:5001/api/clear-database', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          confirmation: 'CLEAR_DATABASE'
        }),
      });

      const result = await response.json();

      if (response.ok) {
        setStatus(result.message);
        setShowConfirm(false);
        if (onDatabaseCleared) {
          onDatabaseCleared();
        }
      } else {
        setError(result.error || 'Failed to clear database');
      }
    } catch (err) {
      setError('Network error: Unable to connect to backend');
    } finally {
      setIsClearing(false);
    }
  };

  const handleCancel = () => {
    setShowConfirm(false);
    setError(null);
  };

  return (
    <div className="database-manager">
      <div className="db-manager-header">
        <h3>Database Management</h3>
        <p className="db-manager-description">
          Clear all data from Neo4j and ChromaDB to start fresh with a new codebase
        </p>
      </div>

      <div className="db-manager-actions">
        <button
          onClick={handleClearDatabase}
          disabled={isClearing}
          className={`clear-db-btn ${showConfirm ? 'confirm-mode' : ''} ${isClearing ? 'loading' : ''}`}
        >
          {isClearing ? (
            <>
              <span className="spinner"></span>
              Clearing...
            </>
          ) : showConfirm ? (
            'Confirm Clear Database'
          ) : (
            'Clear Database'
          )}
        </button>

        {showConfirm && (
          <button
            onClick={handleCancel}
            disabled={isClearing}
            className="cancel-btn"
          >
            Cancel
          </button>
        )}
      </div>

      {showConfirm && (
        <div className="confirm-warning">
          <div className="warning-icon">⚠️</div>
          <div className="warning-content">
            <h4>Warning: This action cannot be undone!</h4>
            <p>This will permanently delete all nodes, relationships, and embeddings from both Neo4j and ChromaDB databases.</p>
            <p>Make sure you have backups if needed before proceeding.</p>
          </div>
        </div>
      )}

      {status && (
        <div className="status-message success">
          <div className="status-icon">✓</div>
          <div className="status-content">
            <strong>Success:</strong> {status}
          </div>
        </div>
      )}

      {error && (
        <div className="status-message error">
          <div className="status-icon">✗</div>
          <div className="status-content">
            <strong>Error:</strong> {error}
          </div>
        </div>
      )}

      <div className="db-info">
        <h4>What gets cleared:</h4>
        <ul>
          <li>📊 <strong>Neo4j:</strong> All nodes (Files, Functions, Classes, Variables, Imports) and relationships</li>
          <li>🔍 <strong>ChromaDB:</strong> All document embeddings and metadata</li>
          <li>🗂️ <strong>Projects:</strong> All project data and associations</li>
        </ul>
      </div>
    </div>
  );
};

export default DatabaseManager;