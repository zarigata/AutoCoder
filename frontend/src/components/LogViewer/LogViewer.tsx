/**
 * LogViewer Component - Real-time log streaming and filtering
 * Shows logs with filtering by level, source, and search
 */

import React, { useEffect, useRef } from 'react';
import { useLogStore, LogEntry } from '../../store/logStore';
import './LogViewer.css';

export const LogViewer: React.FC = () => {
  const { filter, autoScroll, setFilter, setAutoScroll, getFilteredLogs, clearLogs } = useLogStore();
  const logsEndRef = useRef<HTMLDivElement>(null);
  const logsContainerRef = useRef<HTMLDivElement>(null);

  const filteredLogs = getFilteredLogs();

  useEffect(() => {
    if (autoScroll && logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [filteredLogs, autoScroll]);

  const handleScroll = () => {
    if (!logsContainerRef.current) return;
    
    const { scrollTop, scrollHeight, clientHeight } = logsContainerRef.current;
    const isAtBottom = scrollHeight - scrollTop - clientHeight < 50;
    
    if (isAtBottom !== autoScroll) {
      setAutoScroll(isAtBottom);
    }
  };

  const getLevelColor = (level: LogEntry['level']) => {
    switch (level) {
      case 'debug': return '#9e9e9e';
      case 'info': return '#2196f3';
      case 'warning': return '#ff9800';
      case 'error': return '#f44336';
      default: return '#333';
    }
  };

  const getLevelIcon = (level: LogEntry['level']) => {
    switch (level) {
      case 'debug': return '🔍';
      case 'info': return 'ℹ️';
      case 'warning': return '⚠️';
      case 'error': return '❌';
      default: return '•';
    }
  };

  return (
    <div className="log-viewer">
      <div className="log-header">
        <h3>Logs</h3>
        <div className="log-controls">
          <select
            className="log-filter"
            value={filter.level}
            onChange={(e) => setFilter({ level: e.target.value as any })}
          >
            <option value="all">All Levels</option>
            <option value="debug">Debug</option>
            <option value="info">Info</option>
            <option value="warning">Warning</option>
            <option value="error">Error</option>
          </select>

          <input
            type="text"
            className="log-search"
            placeholder="Search logs..."
            value={filter.search}
            onChange={(e) => setFilter({ search: e.target.value })}
          />

          <button
            className={`auto-scroll-button ${autoScroll ? 'active' : ''}`}
            onClick={() => setAutoScroll(!autoScroll)}
            title={autoScroll ? 'Auto-scroll enabled' : 'Auto-scroll disabled'}
          >
            {autoScroll ? '📌' : '📍'}
          </button>

          <button
            className="clear-button"
            onClick={clearLogs}
            title="Clear logs"
          >
            🗑️
          </button>
        </div>
      </div>

      <div 
        className="log-content" 
        ref={logsContainerRef}
        onScroll={handleScroll}
      >
        {filteredLogs.length === 0 ? (
          <div className="log-empty">
            <p>No logs to display</p>
            <p className="log-empty-hint">
              Logs will appear here when execution starts
            </p>
          </div>
        ) : (
          <>
            {filteredLogs.map((log) => (
              <div 
                key={log.id} 
                className={`log-entry log-${log.level}`}
                style={{ borderLeftColor: getLevelColor(log.level) }}
              >
                <div className="log-entry-header">
                  <span className="log-icon">{getLevelIcon(log.level)}</span>
                  <span className="log-timestamp">
                    {new Date(log.timestamp).toLocaleTimeString()}
                  </span>
                  <span className="log-source">{log.source}</span>
                  <span 
                    className="log-level-badge"
                    style={{ background: getLevelColor(log.level) }}
                  >
                    {log.level}
                  </span>
                </div>
                <div className="log-message">{log.message}</div>
                {log.metadata && Object.keys(log.metadata).length > 0 && (
                  <details className="log-metadata">
                    <summary>Metadata</summary>
                    <pre>{JSON.stringify(log.metadata, null, 2)}</pre>
                  </details>
                )}
              </div>
            ))}
            <div ref={logsEndRef} />
          </>
        )}
      </div>

      <div className="log-footer">
        <span className="log-count">
          Showing {filteredLogs.length} logs
        </span>
      </div>
    </div>
  );
};
