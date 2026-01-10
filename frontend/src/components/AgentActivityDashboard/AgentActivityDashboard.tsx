/**
 * Agent Activity Dashboard - Real-time agent monitoring during execution
 * Shows grid of agent cards with current activity and progress
 * Implements the execution monitoring from core.md specification
 */

import React, { useState, useEffect } from 'react';
import './AgentActivityDashboard.css';

interface Agent {
  id: string;
  name: string;
  icon: string;
  status: 'working' | 'idle' | 'reviewing';
  currentTask?: string;
  progress: number;
  color: string;
}

interface Task {
  id: string;
  name: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed';
}

interface AgentActivityDashboardProps {
  projectId: string;
  agents: Agent[];
  tasks: Task[];
  onPause: () => void;
  onStop: () => void;
}

export const AgentActivityDashboard: React.FC<AgentActivityDashboardProps> = ({
  projectId: _projectId,
  agents,
  tasks,
  onPause,
  onStop,
}) => {
  const [elapsedTime, setElapsedTime] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setElapsedTime((prev) => prev + 1);
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  const formatTime = (seconds: number): string => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;

    if (hours > 0) {
      return `${hours}h ${minutes}m`;
    } else if (minutes > 0) {
      return `${minutes}m ${secs}s`;
    } else {
      return `${secs}s`;
    }
  };

  const getStatusColor = (status: Agent['status']): string => {
    switch (status) {
      case 'working':
        return '#27ae60';
      case 'reviewing':
        return '#3498db';
      case 'idle':
        return '#95a5a6';
      default:
        return '#95a5a6';
    }
  };

  const getStatusText = (status: Agent['status']): string => {
    switch (status) {
      case 'working':
        return '● Working';
      case 'reviewing':
        return '● Reviewing';
      case 'idle':
        return '○ Idle';
      default:
        return 'Unknown';
    }
  };

  const tasksCompleted = tasks.filter((t) => t.status === 'completed').length;
  const tasksInProgress = tasks.filter((t) => t.status === 'in_progress').length;
  const tasksFailed = tasks.filter((t) => t.status === 'failed').length;
  const activeAgents = agents.filter((a) => a.status === 'working' || a.status === 'reviewing').length;

  return (
    <div className="agent-activity-dashboard">
      <div className="dashboard-header">
        <div className="header-info">
          <h3>Agent Activity</h3>
          <div className="stats-summary">
            <span className="stat-item">
              <span className="stat-label">Active:</span>
              <span className="stat-value">{activeAgents}/{agents.length}</span>
            </span>
            <span className="stat-item">
              <span className="stat-label">Tasks:</span>
              <span className="stat-value">
                {tasksCompleted}/{tasks.length}
              </span>
            </span>
            <span className="stat-item">
              <span className="stat-label">Time:</span>
              <span className="stat-value">{formatTime(elapsedTime)}</span>
            </span>
          </div>
        </div>
        <div className="header-controls">
          <button className="control-button pause-button" onClick={onPause}>
            ⏸️ Pause
          </button>
          <button className="control-button stop-button" onClick={onStop}>
            ⏹️ Stop
          </button>
        </div>
      </div>

      <div className="agents-grid">
        {agents.map((agent) => (
          <div
            key={agent.id}
            className={`agent-card ${agent.status}`}
            style={{ borderLeftColor: agent.color }}
          >
            <div className="agent-card-header">
              <div className="agent-icon">{agent.icon}</div>
              <div className="agent-info">
                <h4 className="agent-name">{agent.name}</h4>
                <div
                  className="agent-status"
                  style={{ color: getStatusColor(agent.status) }}
                >
                  {getStatusText(agent.status)}
                </div>
              </div>
            </div>

            <div className="agent-card-body">
              {agent.currentTask ? (
                <>
                  <p className="agent-task">{agent.currentTask}</p>
                  <div className="agent-progress-bar">
                    <div
                      className="agent-progress-fill"
                      style={{
                        width: `${agent.progress}%`,
                        background: agent.color,
                      }}
                    />
                  </div>
                  <div className="agent-progress-text">{agent.progress}%</div>
                </>
              ) : (
                <p className="agent-task idle-text">Waiting for tasks...</p>
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="tasks-section">
        <h4>Task Progress</h4>
        <div className="tasks-list">
          {tasks.slice(0, 10).map((task) => (
            <div key={task.id} className={`task-row ${task.status}`}>
              <span className="task-status-icon">
                {task.status === 'completed' && '✓'}
                {task.status === 'in_progress' && '⚙️'}
                {task.status === 'failed' && '✗'}
                {task.status === 'pending' && '○'}
              </span>
              <span className="task-name">{task.name}</span>
              <span className={`task-status-badge ${task.status}`}>
                {task.status.replace('_', ' ')}
              </span>
            </div>
          ))}
          {tasks.length > 10 && (
            <div className="tasks-more">
              +{tasks.length - 10} more tasks
            </div>
          )}
        </div>
      </div>

      <div className="stats-panel">
        <div className="stat-card">
          <div className="stat-icon">✅</div>
          <div className="stat-content">
            <div className="stat-number">{tasksCompleted}</div>
            <div className="stat-label">Completed</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">⚙️</div>
          <div className="stat-content">
            <div className="stat-number">{tasksInProgress}</div>
            <div className="stat-label">In Progress</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">❌</div>
          <div className="stat-content">
            <div className="stat-number">{tasksFailed}</div>
            <div className="stat-label">Failed</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">⏱️</div>
          <div className="stat-content">
            <div className="stat-number">{formatTime(elapsedTime)}</div>
            <div className="stat-label">Elapsed</div>
          </div>
        </div>
      </div>
    </div>
  );
};
