/**
 * TaskEditor Adapter
 *
 * Bridges the interface differences between the TaskEditor component
 * and the projectStore Task interface.
 */

import { useState } from 'react';
import { TaskEditor } from './TaskEditor';
import { Task as StoreTask, useProjectStore } from '../../store/projectStore';

interface TaskEditorAdapterProps {
  task: StoreTask;
  allTasks: StoreTask[];
  onClose: () => void;
}

// Convert store Task to TaskEditor Task
function toEditorTask(storeTask: StoreTask): any {
  return {
    id: storeTask.id,
    title: storeTask.name,
    description: storeTask.description,
    status: storeTask.status,
    priority: extractPriority(storeTask.task_type) as 'low' | 'medium' | 'high' | 'critical',
    taskType: storeTask.task_type,
    dependencies: storeTask.dependencies,
    subtasks: storeTask.children?.map(toEditorTask) || [],
  };
}

// Convert TaskEditor Task back to store Task updates
function toStoreTaskUpdates(editorTask: any): Partial<StoreTask> {
  return {
    name: editorTask.title,
    description: editorTask.description,
    status: editorTask.status,
    task_type: editorTask.taskType,
    dependencies: editorTask.dependencies,
  };
}

// Extract priority from task_type (fallback logic)
function extractPriority(taskType: string): string {
  // Since the store doesn't have priority, we'll infer it from task type
  const criticalTypes = ['manual_intervention', 'request_secrets'];
  const highTypes = ['debugging', 'testing'];
  const lowTypes = ['research'];

  if (criticalTypes.includes(taskType)) return 'critical';
  if (highTypes.includes(taskType)) return 'high';
  if (lowTypes.includes(taskType)) return 'low';
  return 'medium';
}

export function TaskEditorAdapter({ task, allTasks, onClose }: TaskEditorAdapterProps) {
  const { updateTask } = useProjectStore();

  const handleSave = (updatedTask: any) => {
    // Convert editor task back to store format
    const updates = toStoreTaskUpdates(updatedTask);

    // Update in the store
    updateTask(task.id, updates);

    // Close the editor
    onClose();
  };

  const handleAddSubtask = async (parentId: string, subtask: Partial<any>) => {
    // TODO: Implement subtask creation via API
    console.log('Add subtask:', parentId, subtask);

    // For now, we'll need to call the backend API to create a subtask
    // This would typically be:
    // await fetch(`/api/v1/tasks/${parentId}/subtasks`, {
    //   method: 'POST',
    //   body: JSON.stringify(subtask),
    // });

    // After successful creation, the WebSocket will update the store
    alert('Subtask creation requires backend API implementation');
  };

  return (
    <TaskEditor
      task={toEditorTask(task)}
      onSave={handleSave}
      onCancel={onClose}
      onAddSubtask={handleAddSubtask}
      allTasks={allTasks.map(toEditorTask)}
    />
  );
}
