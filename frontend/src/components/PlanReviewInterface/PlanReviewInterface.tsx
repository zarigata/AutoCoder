/**
 * Plan Review Interface - Tree view with task details
 * Allows users to review and approve/reject generated plans
 * Implements the specification from core.md
 */

import React, { useState } from 'react';
import './PlanReviewInterface.css';

interface Phase {
  id: string;
  name: string;
  description: string;
  tasks: Task[];
}

interface Task {
  id: string;
  name: string;
  description: string;
  agents: string[];
  dependencies: string[];
  estimatedTime?: string;
}

interface PlanReviewInterfaceProps {
  projectName: string;
  plan: {
    phases: Phase[];
    totalTasks: number;
    estimatedTime: string;
  };
  onApprove: () => void;
  onReject: () => void;
  onAddFeedback: (phaseId: string, taskId: string, feedback: string) => void;
}

export const PlanReviewInterface: React.FC<PlanReviewInterfaceProps> = ({
  projectName,
  plan,
  onApprove,
  onReject,
  onAddFeedback,
}) => {
  const [expandedPhases, setExpandedPhases] = useState<Set<string>>(new Set([plan.phases[0]?.id]));
  const [selectedTask, setSelectedTask] = useState<{ phaseId: string; task: Task } | null>(null);
  const [feedback, setFeedback] = useState('');

  const togglePhase = (phaseId: string) => {
    setExpandedPhases((prev) => {
      const next = new Set(prev);
      if (next.has(phaseId)) {
        next.delete(phaseId);
      } else {
        next.add(phaseId);
      }
      return next;
    });
  };

  const selectTask = (phaseId: string, task: Task) => {
    setSelectedTask({ phaseId, task });
    setFeedback('');
  };

  const handleSubmitFeedback = () => {
    if (selectedTask && feedback.trim()) {
      onAddFeedback(selectedTask.phaseId, selectedTask.task.id, feedback);
      setFeedback('');
    }
  };

  const getAgentIcon = (agent: string): string => {
    const icons: Record<string, string> = {
      'Architecture': '🏗️',
      'Coder': '💻',
      'Tester': '🧪',
      'Database': '💾',
      'Security': '🔒',
      'DevOps': '⚙️',
      'Documentation': '📚',
      'Performance': '⚡',
      'UI/UX': '🎨',
    };
    return icons[agent] || '🤖';
  };

  return (
    <div className="plan-review-interface">
      <div className="plan-review-header">
        <div>
          <h2>Review Plan: {projectName}</h2>
          <div className="plan-stats">
            <span>{plan.phases.length} phases</span>
            <span className="separator">•</span>
            <span>{plan.totalTasks} tasks</span>
            <span className="separator">•</span>
            <span>~{plan.estimatedTime}</span>
          </div>
        </div>
        <div className="header-actions">
          <button className="button button-reject" onClick={onReject}>
            Regenerate Plan
          </button>
          <button className="button button-approve" onClick={onApprove}>
            Approve Plan
          </button>
        </div>
      </div>

      <div className="plan-review-content">
        <div className="tree-panel">
          <div className="tree-container">
            {plan.phases.map((phase, phaseIndex) => (
              <div key={phase.id} className="phase-item">
                <div
                  className="phase-header"
                  onClick={() => togglePhase(phase.id)}
                  role="button"
                  tabIndex={0}
                >
                  <span className="phase-toggle">
                    {expandedPhases.has(phase.id) ? '▼' : '▶'}
                  </span>
                  <span className="phase-title">
                    Phase {phaseIndex + 1}: {phase.name}
                  </span>
                  <span className="phase-count">{phase.tasks.length} tasks</span>
                </div>

                {expandedPhases.has(phase.id) && (
                  <div className="task-list">
                    {phase.tasks.map((task, taskIndex) => (
                      <div
                        key={task.id}
                        className={`task-item ${
                          selectedTask?.task.id === task.id ? 'selected' : ''
                        }`}
                        onClick={() => selectTask(phase.id, task)}
                        role="button"
                        tabIndex={0}
                      >
                        <span className="task-name">
                          {taskIndex + 1}. {task.name}
                        </span>
                        <button
                          className="comment-button"
                          onClick={(e) => {
                            e.stopPropagation();
                            selectTask(phase.id, task);
                          }}
                        >
                          💬
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="details-panel">
          {selectedTask ? (
            <>
              <div className="detail-header">
                <h3>{selectedTask.task.name}</h3>
                <p className="detail-subtitle">
                  {plan.phases.find((p) => p.id === selectedTask.phaseId)?.name} • Task{' '}
                  {plan.phases
                    .find((p) => p.id === selectedTask.phaseId)
                    ?.tasks.findIndex((t) => t.id === selectedTask.task.id)! + 1}{' '}
                  of{' '}
                  {plan.phases.find((p) => p.id === selectedTask.phaseId)?.tasks.length}
                </p>
              </div>

              <div className="detail-section">
                <h4>Description</h4>
                <p>{selectedTask.task.description}</p>
              </div>

              <div className="detail-section">
                <h4>Agents Involved</h4>
                <div className="agents-list">
                  {selectedTask.task.agents.map((agent) => (
                    <span key={agent} className="agent-badge">
                      {getAgentIcon(agent)} {agent}
                    </span>
                  ))}
                </div>
              </div>

              {selectedTask.task.dependencies.length > 0 && (
                <div className="detail-section">
                  <h4>Dependencies</h4>
                  <ul className="dependencies-list">
                    {selectedTask.task.dependencies.map((dep) => (
                      <li key={dep}>{dep}</li>
                    ))}
                  </ul>
                </div>
              )}

              {selectedTask.task.estimatedTime && (
                <div className="detail-section">
                  <h4>Estimated Time</h4>
                  <p>{selectedTask.task.estimatedTime}</p>
                </div>
              )}

              <div className="detail-section">
                <h4>Add Feedback</h4>
                <textarea
                  className="feedback-textarea"
                  value={feedback}
                  onChange={(e) => setFeedback(e.target.value)}
                  placeholder="Add your comments or suggestions for this task..."
                  rows={4}
                />
                <button
                  className="button button-primary"
                  onClick={handleSubmitFeedback}
                  disabled={!feedback.trim()}
                >
                  Add Feedback
                </button>
              </div>
            </>
          ) : (
            <div className="empty-details">
              <div className="empty-icon">👈</div>
              <p>Select a task to view details</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
