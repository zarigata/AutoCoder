/**
 * Task Editor Component
 *
 * Allows editing tasks during mid-execution.
 * Users can modify task descriptions, add subtasks, or change priorities.
 */

import { useState, useEffect } from 'react';
import './TaskEditor.css';

interface Task {
  id: string;
  title: string;
  description: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed' | 'blocked';
  priority: 'low' | 'medium' | 'high' | 'critical';
  taskType: string;
  dependencies: string[];
  subtasks?: Task[];
}

interface TaskEditorProps {
  task: Task;
  onSave: (updatedTask: Task) => void;
  onCancel: () => void;
  onAddSubtask: (parentId: string, subtask: Partial<Task>) => void;
  allTasks: Task[];
}

export function TaskEditor({
  task,
  onSave,
  onCancel,
  onAddSubtask,
  allTasks,
}: TaskEditorProps) {
  const [editedTask, setEditedTask] = useState<Task>(task);
  const [isAddingSubtask, setIsAddingSubtask] = useState(false);
  const [newSubtask, setNewSubtask] = useState({
    title: '',
    description: '',
    priority: 'medium' as const,
  });

  useEffect(() => {
    setEditedTask(task);
  }, [task]);

  const handleSave = () => {
    // Validate
    if (!editedTask.title.trim()) {
      alert('Task title is required');
      return;
    }

    onSave(editedTask);
  };

  const handleAddSubtask = () => {
    if (!newSubtask.title.trim()) {
      alert('Subtask title is required');
      return;
    }

    onAddSubtask(task.id, newSubtask);

    // Reset form
    setNewSubtask({
      title: '',
      description: '',
      priority: 'medium',
    });
    setIsAddingSubtask(false);
  };

  const statusColors = {
    pending: '#999',
    in_progress: '#0066cc',
    completed: '#34c759',
    failed: '#ff3b30',
    blocked: '#ff9500',
  };

  const priorityColors = {
    low: '#34c759',
    medium: '#ff9500',
    high: '#ff3b30',
    critical: '#8b0000',
  };

  return (
    <div className="task-editor-overlay">
      <div className="task-editor-dialog">
        <div className="editor-header">
          <h2>✏️ Edit Task</h2>
          <button className="close-button" onClick={onCancel}>×</button>
        </div>

        <div className="editor-content">
          {/* Task Title */}
          <div className="editor-field">
            <label>Task Title *</label>
            <input
              type="text"
              value={editedTask.title}
              onChange={(e) => setEditedTask({ ...editedTask, title: e.target.value })}
              placeholder="Enter task title..."
              autoFocus
            />
          </div>

          {/* Task Description */}
          <div className="editor-field">
            <label>Description</label>
            <textarea
              value={editedTask.description}
              onChange={(e) => setEditedTask({ ...editedTask, description: e.target.value })}
              placeholder="Describe what this task should accomplish..."
              rows={5}
            />
          </div>

          {/* Status & Priority Row */}
          <div className="editor-row">
            <div className="editor-field">
              <label>Status</label>
              <select
                value={editedTask.status}
                onChange={(e) => setEditedTask({ ...editedTask, status: e.target.value as any })}
                style={{ borderLeftColor: statusColors[editedTask.status] }}
              >
                <option value="pending">Pending</option>
                <option value="in_progress">In Progress</option>
                <option value="completed">Completed</option>
                <option value="failed">Failed</option>
                <option value="blocked">Blocked</option>
              </select>
            </div>

            <div className="editor-field">
              <label>Priority</label>
              <select
                value={editedTask.priority}
                onChange={(e) => setEditedTask({ ...editedTask, priority: e.target.value as any })}
                style={{ borderLeftColor: priorityColors[editedTask.priority] }}
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </div>
          </div>

          {/* Task Type */}
          <div className="editor-field">
            <label>Task Type</label>
            <select
              value={editedTask.taskType}
              onChange={(e) => setEditedTask({ ...editedTask, taskType: e.target.value })}
            >
              <option value="coding">Coding</option>
              <option value="testing">Testing</option>
              <option value="debugging">Debugging</option>
              <option value="research">Research</option>
              <option value="git_config">Git Configuration</option>
              <option value="request_secrets">Request Secrets</option>
              <option value="manual_intervention">Manual Intervention</option>
            </select>
          </div>

          {/* Dependencies */}
          <div className="editor-field">
            <label>Dependencies</label>
            <div className="dependencies-list">
              {editedTask.dependencies.length === 0 && (
                <p className="empty-message">No dependencies</p>
              )}
              {editedTask.dependencies.map((depId) => {
                const depTask = allTasks.find((t) => t.id === depId);
                return (
                  <div key={depId} className="dependency-item">
                    <span>{depTask?.title || depId}</span>
                    <button
                      className="remove-button"
                      onClick={() => setEditedTask({
                        ...editedTask,
                        dependencies: editedTask.dependencies.filter((id) => id !== depId),
                      })}
                    >
                      ×
                    </button>
                  </div>
                );
              })}
            </div>
            <select
              onChange={(e) => {
                if (e.target.value && !editedTask.dependencies.includes(e.target.value)) {
                  setEditedTask({
                    ...editedTask,
                    dependencies: [...editedTask.dependencies, e.target.value],
                  });
                  e.target.value = '';
                }
              }}
              defaultValue=""
            >
              <option value="">Add dependency...</option>
              {allTasks
                .filter((t) => t.id !== task.id && !editedTask.dependencies.includes(t.id))
                .map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title}
                  </option>
                ))}
            </select>
          </div>

          {/* Subtasks */}
          <div className="editor-field">
            <div className="subtasks-header">
              <label>Subtasks ({editedTask.subtasks?.length || 0})</label>
              <button
                className="add-subtask-button"
                onClick={() => setIsAddingSubtask(!isAddingSubtask)}
              >
                {isAddingSubtask ? '✖ Cancel' : '➕ Add Subtask'}
              </button>
            </div>

            {isAddingSubtask && (
              <div className="subtask-form">
                <input
                  type="text"
                  placeholder="Subtask title..."
                  value={newSubtask.title}
                  onChange={(e) => setNewSubtask({ ...newSubtask, title: e.target.value })}
                />
                <textarea
                  placeholder="Subtask description..."
                  value={newSubtask.description}
                  onChange={(e) => setNewSubtask({ ...newSubtask, description: e.target.value })}
                  rows={3}
                />
                <select
                  value={newSubtask.priority}
                  onChange={(e) => setNewSubtask({ ...newSubtask, priority: e.target.value as any })}
                >
                  <option value="low">Low Priority</option>
                  <option value="medium">Medium Priority</option>
                  <option value="high">High Priority</option>
                  <option value="critical">Critical Priority</option>
                </select>
                <button className="button-primary" onClick={handleAddSubtask}>
                  ✅ Add Subtask
                </button>
              </div>
            )}

            {editedTask.subtasks && editedTask.subtasks.length > 0 && (
              <div className="subtasks-list">
                {editedTask.subtasks.map((subtask) => (
                  <div key={subtask.id} className="subtask-item">
                    <span className="subtask-status" style={{ background: statusColors[subtask.status] }} />
                    <span className="subtask-title">{subtask.title}</span>
                    <span className="subtask-priority" style={{ color: priorityColors[subtask.priority] }}>
                      {subtask.priority}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="editor-footer">
          <div className="footer-warning">
            ⚠️ Changes will affect the current execution
          </div>
          <div className="footer-buttons">
            <button className="button-secondary" onClick={onCancel}>
              Cancel
            </button>
            <button className="button-primary" onClick={handleSave}>
              💾 Save Changes
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
