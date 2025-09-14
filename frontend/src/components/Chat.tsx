import React, { useState, useRef, useEffect } from 'react';
import './Chat.css';

interface Message {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  sources?: Array<{
    file_path?: string;
    chunk_name?: string;
    similarity?: number;
    type: string;
    query?: string;
    description?: string;
  }>;
  query_strategy?: string;
  confidence?: number;
}

interface ChatProps {
  projectName?: string;
}

const Chat: React.FC<ChatProps> = ({ projectName }) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [queryStrategy, setQueryStrategy] = useState<'auto' | 'rag' | 'cypher' | 'hybrid'>('auto');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: inputValue,
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);

    try {
      const response = await fetch('http://localhost:5000/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          question: inputValue,
          project_name: projectName,
          query_strategy: queryStrategy,
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to get response');
      }

      const data = await response.json();

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: data.response,
        timestamp: new Date(),
        sources: data.sources || [],
        query_strategy: data.query_strategy,
        confidence: data.confidence,
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: 'I apologize, but I encountered an error while processing your question. Please try again.',
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const formatTimestamp = (timestamp: Date) => {
    return timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const formatConfidence = (confidence?: number) => {
    if (!confidence) return null;
    const percentage = Math.round(confidence * 100);
    return (
      <span className={`confidence-badge ${percentage >= 70 ? 'high' : percentage >= 40 ? 'medium' : 'low'}`}>
        {percentage}% confidence
      </span>
    );
  };

  const renderSources = (sources: Message['sources']) => {
    if (!sources || sources.length === 0) return null;

    return (
      <div className="sources">
        <div className="sources-header">Sources:</div>
        <div className="sources-list">
          {sources.map((source, index) => (
            <div key={index} className="source-item">
              {source.type === 'code_chunk' && (
                <>
                  <div className="source-type">Code Chunk</div>
                  <div className="source-details">
                    {source.file_path && <div className="source-file">{source.file_path}</div>}
                    {source.chunk_name && <div className="source-name">{source.chunk_name}</div>}
                    {source.similarity && (
                      <div className="source-similarity">
                        Similarity: {(source.similarity * 100).toFixed(1)}%
                      </div>
                    )}
                  </div>
                </>
              )}
              {source.type === 'graph_query' && (
                <>
                  <div className="source-type">Graph Query</div>
                  <div className="source-details">
                    {source.description && <div className="source-description">{source.description}</div>}
                    {source.query && (
                      <details className="source-query">
                        <summary>View Query</summary>
                        <pre>{source.query}</pre>
                      </details>
                    )}
                  </div>
                </>
              )}
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <div className="chat-title">
          <h2>CodeGraphRAG Chat</h2>
          {projectName && (
            <div className="project-info">
              <span className="project-name">Project: {projectName}</span>
            </div>
          )}
        </div>
        <div className="chat-controls">
          <select
            value={queryStrategy}
            onChange={(e) => setQueryStrategy(e.target.value as any)}
            className="query-strategy-select"
            disabled={isLoading}
          >
            <option value="auto">Auto Strategy</option>
            <option value="rag">Semantic Search (RAG)</option>
            <option value="cypher">Graph Query (Cypher)</option>
            <option value="hybrid">Hybrid Approach</option>
          </select>
          </div>
      </div>

      <div className="messages-container">
        {messages.length === 0 && (
          <div className="welcome-message">
            <h3>Welcome to CodeGraphRAG!</h3>
            <p>I can help you analyze your codebase using semantic search and graph queries.</p>
            <div className="example-queries">
              <h4>Example questions you can ask:</h4>
              <ul>
                <li>"Find functions that validate user input"</li>
                <li>"Show me the call graph for UserController"</li>
                <li>"What classes inherit from BaseController?"</li>
                <li>"Explain how the database connection works"</li>
                <li>"Where is the $db variable used?"</li>
              </ul>
            </div>
            {!projectName && (
              <div className="upload-prompt">
                <p>Start by uploading a ZIP file containing your codebase.</p>
              </div>
            )}
          </div>
        )}

        {messages.map((message) => (
          <div key={message.id} className={`message ${message.type}`}>
            <div className="message-header">
              <span className="message-author">
                {message.type === 'user' ? 'You' : 'CodeGraphRAG'}
              </span>
              <span className="message-time">
                {formatTimestamp(message.timestamp)}
              </span>
              {message.query_strategy && (
                <span className="strategy-badge">
                  {message.query_strategy.toUpperCase()}
                </span>
              )}
              {formatConfidence(message.confidence)}
            </div>
            <div className="message-content">
              {message.content.split('\n').map((line, index) => (
                <p key={index}>{line}</p>
              ))}
            </div>
            {renderSources(message.sources)}
          </div>
        ))}

        {isLoading && (
          <div className="message assistant loading">
            <div className="typing-indicator">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={handleSubmit} className="input-form">
        <div className="input-container">
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder={
              projectName
                ? "Ask about your code..."
                : "Upload code first to start asking questions..."
            }
            disabled={isLoading || !projectName}
            className="chat-input"
          />
          <button
            type="submit"
            disabled={isLoading || !inputValue.trim() || !projectName}
            className="send-button"
          >
            {isLoading ? 'Sending...' : 'Send'}
          </button>
        </div>
      </form>
    </div>
  );
};

export default Chat;