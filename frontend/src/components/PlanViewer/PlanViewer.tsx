import React, { useState } from 'react';
import './PlanViewer.css';

interface Phase {
  phase_number: number;
  phase_name: string;
  tasks: Task[];
}

interface Task {
  task_id: string;
  title: string;
  description: string;
  task_type: string;
  complexity: string;
  acceptance_criteria: string[];
  dependencies: string[];
  files_to_create?: string[];
  files_to_modify?: string[];
  subtasks?: Subtask[];
}

interface Subtask {
  subtask_id: string;
  title: string;
  description: string;
}

interface PlanData {
  project_name: string;
  description: string;
  phases: Phase[];
  success_criteria: string[];
}

interface PlanViewerProps {
  planJson: PlanData;
  planMarkdown: string;
  projectId: string;
  taskCount: number;
  approved: boolean;
  onApprove?: () => void;
  onReject?: () => void;
  onEdit?: () => void;
}

export const PlanViewer: React.FC<PlanViewerProps> = ({
  planJson,
  planMarkdown,
  projectId,
  taskCount,
  approved,
  onApprove,
  onReject,
  onEdit,
}) => {
  const [activeTab, setActiveTab] = useState<'markdown' | 'json' | 'tasks'>('markdown');

  const renderMarkdown = () => (
    <div className="markdown-content">
      <pre>{planMarkdown}</pre>
    </div>
  );

  const renderJson = () => (
    <div className="json-content">
      <pre>{JSON.stringify(planJson, null, 2)}</pre>
    </div>
  );

  const renderTasks = () => (
    <div className="tasks-view">
      <div className="plan-header">
        <h2>{planJson.project_name}</h2>
        <p>{planJson.description}</p>
        <div className="task-count">Total Tasks: {taskCount}</div>
      </div>

      {planJson.phases.map((phase) => (
        <div key={phase.phase_number} className="phase-section">
          <h3>
            Phase {phase.phase_number}: {phase.phase_name}
          </h3>
          <div className="phase-tasks">
            {phase.tasks.map((task) => (
              <div key={task.task_id} className="task-card">
                <div className="task-header">
                  <h4>{task.title}</h4>
                  <span className={`task-type ${task.task_type}`}>
                    {task.task_type}
                  </span>
                  <span className={`task-complexity ${task.complexity}`}>
                    {task.complexity}
                  </span>
                </div>

                <p className="task-description">{task.description}</p>

                {task.acceptance_criteria && task.acceptance_criteria.length > 0 && (
                  <div className="task-section">
                    <strong>Acceptance Criteria:</strong>
                    <ul>
                      {task.acceptance_criteria.map((criteria, idx) => (
                        <li key={idx}>{criteria}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {task.files_to_create && task.files_to_create.length > 0 && (
                  <div className="task-section">
                    <strong>Files to Create:</strong>
                    <ul className="file-list">
                      {task.files_to_create.map((file, idx) => (
                        <li key={idx}>
                          <code>{file}</code>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {task.files_to_modify && task.files_to_modify.length > 0 && (
                  <div className="task-section">
                    <strong>Files to Modify:</strong>
                    <ul className="file-list">
                      {task.files_to_modify.map((file, idx) => (
                        <li key={idx}>
                          <code>{file}</code>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {task.dependencies && task.dependencies.length > 0 && (
                  <div className="task-section">
                    <strong>Dependencies:</strong>
                    <span className="dependencies-count">
                      {task.dependencies.length} task(s)
                    </span>
                  </div>
                )}

                {task.subtasks && task.subtasks.length > 0 && (
                  <div className="task-section">
                    <strong>Subtasks:</strong>
                    <ul className="subtasks-list">
                      {task.subtasks.map((subtask) => (
                        <li key={subtask.subtask_id}>
                          <strong>{subtask.title}</strong>: {subtask.description}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      ))}

      {planJson.success_criteria && planJson.success_criteria.length > 0 && (
        <div className="success-criteria">
          <h3>Success Criteria</h3>
          <ul>
            {planJson.success_criteria.map((criteria, idx) => (
              <li key={idx}>{criteria}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );

  return (
    <div className="plan-viewer">
      <div className="plan-viewer-header">
        <h1>Project Plan</h1>
        {approved && <span className="approved-badge">✓ Approved</span>}
        {!approved && (
          <div className="plan-actions">
            {onEdit && (
              <button className="btn btn-secondary" onClick={onEdit}>
                Edit Plan
              </button>
            )}
            {onReject && (
              <button className="btn btn-danger" onClick={onReject}>
                Reject
              </button>
            )}
            {onApprove && (
              <button className="btn btn-primary" onClick={onApprove}>
                Approve Plan
              </button>
            )}
          </div>
        )}
      </div>

      <div className="plan-tabs">
        <button
          className={`tab ${activeTab === 'tasks' ? 'active' : ''}`}
          onClick={() => setActiveTab('tasks')}
        >
          Task View
        </button>
        <button
          className={`tab ${activeTab === 'markdown' ? 'active' : ''}`}
          onClick={() => setActiveTab('markdown')}
        >
          Markdown
        </button>
        <button
          className={`tab ${activeTab === 'json' ? 'active' : ''}`}
          onClick={() => setActiveTab('json')}
        >
          JSON
        </button>
      </div>

      <div className="plan-content">
        {activeTab === 'markdown' && renderMarkdown()}
        {activeTab === 'json' && renderJson()}
        {activeTab === 'tasks' && renderTasks()}
      </div>
    </div>
  );
};

export default PlanViewer;
