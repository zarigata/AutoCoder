/**
 * TaskTree Component - Interactive task hierarchy visualization
 * Shows tasks in tree structure with real-time status updates
 */

import React, { useMemo } from 'react';
import { useProjectStore, Task } from '../../store/projectStore';
import './TaskTree.css';

interface TaskNodeProps {
  task: Task;
  level: number;
  onTaskClick?: (task: Task) => void;
}

const TaskNode: React.FC<TaskNodeProps> = ({ task, level, onTaskClick }) => {
  const [expanded, setExpanded] = React.useState(true);

  const statusIcon = {
    pending: '⏸️',
    in_progress: '▶️',
    completed: '✅',
    failed: '❌',
    blocked: '🚫',
  }[task.status];

  const statusColor = {
    pending: 'status-pending',
    in_progress: 'status-in-progress',
    completed: 'status-completed',
    failed: 'status-failed',
    blocked: 'status-blocked',
  }[task.status];

  const hasChildren = task.children && task.children.length > 0;

  return (
    <div className="task-node" style={{ marginLeft: `${level * 20}px` }}>
      <div
        className={`task-item ${statusColor}`}
        onClick={() => onTaskClick?.(task)}
      >
        {hasChildren && (
          <button
            className="expand-button"
            onClick={(e) => {
              e.stopPropagation();
              setExpanded(!expanded);
            }}
          >
            {expanded ? '▼' : '▶'}
          </button>
        )}
        
        <span className="task-icon">{statusIcon}</span>
        
        <div className="task-info">
          <div className="task-name">{task.name}</div>
          <div className="task-meta">
            <span className="task-type">{task.task_type}</span>
            {task.progress !== undefined && (
              <span className="task-progress">{Math.round(task.progress)}%</span>
            )}
            {task.dependencies.length > 0 && (
              <span className="task-deps">
                {task.dependencies.length} dependencies
              </span>
            )}
          </div>
        </div>

        {task.status === 'in_progress' && (
          <div className="task-spinner">
            <div className="spinner"></div>
          </div>
        )}
      </div>

      {expanded && hasChildren && (
        <div className="task-children">
          {task.children!.map((child) => (
            <TaskNode
              key={child.id}
              task={child}
              level={level + 1}
              onTaskClick={onTaskClick}
            />
          ))}
        </div>
      )}
    </div>
  );
};

interface TaskTreeProps {
  onTaskClick?: (task: Task) => void;
}

export const TaskTree: React.FC<TaskTreeProps> = ({ onTaskClick }) => {
  const { tasks } = useProjectStore();

  // Build tree structure from flat task list
  const taskTree = useMemo(() => {
    const taskMap = new Map<string, Task>();
    const rootTasks: Task[] = [];

    // First pass: create map and initialize children arrays
    tasks.forEach((task) => {
      taskMap.set(task.id, { ...task, children: [] });
    });

    // Second pass: build tree structure
    tasks.forEach((task) => {
      const taskNode = taskMap.get(task.id)!;
      
      if (task.parent_id) {
        const parent = taskMap.get(task.parent_id);
        if (parent) {
          parent.children!.push(taskNode);
        } else {
          rootTasks.push(taskNode);
        }
      } else {
        rootTasks.push(taskNode);
      }
    });

    return rootTasks;
  }, [tasks]);

  if (tasks.length === 0) {
    return (
      <div className="task-tree-empty">
        <p>No tasks yet. Create a project and generate a plan to see tasks.</p>
      </div>
    );
  }

  return (
    <div className="task-tree">
      <div className="task-tree-header">
        <h3>Task Tree</h3>
        <div className="task-stats">
          <span className="stat">
            Total: {tasks.length}
          </span>
          <span className="stat">
            Completed: {tasks.filter((t) => t.status === 'completed').length}
          </span>
          <span className="stat">
            In Progress: {tasks.filter((t) => t.status === 'in_progress').length}
          </span>
          <span className="stat">
            Failed: {tasks.filter((t) => t.status === 'failed').length}
          </span>
        </div>
      </div>

      <div className="task-tree-content">
        {taskTree.map((task) => (
          <TaskNode
            key={task.id}
            task={task}
            level={0}
            onTaskClick={onTaskClick}
          />
        ))}
      </div>
    </div>
  );
};
