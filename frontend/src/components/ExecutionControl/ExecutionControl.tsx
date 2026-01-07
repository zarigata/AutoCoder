/**
 * ExecutionControl Component - Control panel for execution
 * Start, pause, resume, stop execution with real-time status
 */

import React from 'react';
import { useProjectStore } from '../../store/projectStore';
import './ExecutionControl.css';

export const ExecutionControl: React.FC = () => {
  const { currentProject, execution, startExecution, pauseExecution, resumeExecution, stopExecution } = useProjectStore();

  if (!currentProject) {
    return (
      <div className="execution-control-empty">
        <p>No project selected</p>
      </div>
    );
  }

  const canStart = currentProject.status === 'plan_review' && !execution;
  const canPause = execution?.status === 'running';
  const canResume = execution?.status === 'paused';
  const canStop = execution && ['running', 'paused'].includes(execution.status);

  const handleStart = async () => {
    if (currentProject.id) {
      await startExecution(currentProject.id);
    }
  };

  const handlePause = async () => {
    if (execution?.id) {
      await pauseExecution(execution.id);
    }
  };

  const handleResume = async () => {
    if (execution?.id) {
      await resumeExecution(execution.id);
    }
  };

  const handleStop = async () => {
    if (execution?.id) {
      if (confirm('Are you sure you want to stop execution? This cannot be undone.')) {
        await stopExecution(execution.id);
      }
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'running': return '#4caf50';
      case 'paused': return '#ff9800';
      case 'stopped': return '#9e9e9e';
      case 'completed': return '#2196f3';
      case 'failed': return '#f44336';
      default: return '#9e9e9e';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'running': return '▶️';
      case 'paused': return '⏸️';
      case 'stopped': return '⏹️';
      case 'completed': return '✅';
      case 'failed': return '❌';
      default: return '⏸️';
    }
  };

  return (
    <div className="execution-control">
      <div className="execution-header">
        <h3>Execution Control</h3>
        {execution && (
          <div className="execution-status" style={{ color: getStatusColor(execution.status) }}>
            <span className="status-icon">{getStatusIcon(execution.status)}</span>
            <span className="status-text">{execution.status.toUpperCase()}</span>
          </div>
        )}
      </div>

      <div className="execution-info">
        <div className="info-row">
          <span className="info-label">Project:</span>
          <span className="info-value">{currentProject.name}</span>
        </div>
        <div className="info-row">
          <span className="info-label">Status:</span>
          <span className="info-value">{currentProject.status}</span>
        </div>
        {execution && (
          <>
            <div className="info-row">
              <span className="info-label">Progress:</span>
              <div className="progress-container">
                <div className="progress-bar">
                  <div 
                    className="progress-fill" 
                    style={{ width: `${execution.progress}%` }}
                  />
                </div>
                <span className="progress-text">{Math.round(execution.progress)}%</span>
              </div>
            </div>
            <div className="info-row">
              <span className="info-label">Started:</span>
              <span className="info-value">
                {new Date(execution.started_at).toLocaleString()}
              </span>
            </div>
            {execution.completed_at && (
              <div className="info-row">
                <span className="info-label">Completed:</span>
                <span className="info-value">
                  {new Date(execution.completed_at).toLocaleString()}
                </span>
              </div>
            )}
          </>
        )}
      </div>

      <div className="execution-controls">
        <button
          className="control-button start-button"
          onClick={handleStart}
          disabled={!canStart}
          title="Start execution"
        >
          <span className="button-icon">▶️</span>
          <span>Start</span>
        </button>

        <button
          className="control-button pause-button"
          onClick={handlePause}
          disabled={!canPause}
          title="Pause execution"
        >
          <span className="button-icon">⏸️</span>
          <span>Pause</span>
        </button>

        <button
          className="control-button resume-button"
          onClick={handleResume}
          disabled={!canResume}
          title="Resume execution"
        >
          <span className="button-icon">▶️</span>
          <span>Resume</span>
        </button>

        <button
          className="control-button stop-button"
          onClick={handleStop}
          disabled={!canStop}
          title="Stop execution"
        >
          <span className="button-icon">⏹️</span>
          <span>Stop</span>
        </button>
      </div>

      {execution?.error && (
        <div className="execution-error">
          <div className="error-header">⚠️ Error</div>
          <div className="error-message">{execution.error}</div>
        </div>
      )}
    </div>
  );
};
