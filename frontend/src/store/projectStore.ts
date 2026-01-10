/**
 * Project Store - Zustand state management for projects
 * Manages project data, execution state, and real-time updates
 */

import { create } from 'zustand';
import { devtools } from 'zustand/middleware';

export interface Task {
  id: string;
  name: string;
  description: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed' | 'blocked';
  task_type: string;
  dependencies: string[];
  parent_id?: string;
  children?: Task[];
  progress?: number;
  error?: string;
  started_at?: string;
  completed_at?: string;
}

export interface Project {
  id: string;
  name: string;
  description: string;
  status: 'planning' | 'plan_review' | 'executing' | 'completed' | 'failed' | 'paused';
  requirements: string;
  created_at: string;
  updated_at: string;
  // Plan data (optional depending on status)
  plan?: any; // backend returns structured plan object
  plan_markdown?: string;
  plan_approved?: boolean;
}

export interface Execution {
  id: string;
  project_id: string;
  status: 'running' | 'paused' | 'stopped' | 'completed' | 'failed';
  current_task_id?: string;
  progress: number;
  started_at: string;
  completed_at?: string;
  error?: string;
}

interface ProjectState {
  // Data
  projects: Project[];
  currentProject: Project | null;
  tasks: Task[];
  execution: Execution | null;
  
  // Loading states
  loading: boolean;
  error: string | null;
  
  // Actions
  setProjects: (projects: Project[]) => void;
  setCurrentProject: (project: Project | null) => void;
  setTasks: (tasks: Task[]) => void;
  setExecution: (execution: Execution | null) => void;
  updateTask: (taskId: string, updates: Partial<Task>) => void;
  updateExecution: (updates: Partial<Execution>) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  
  // API actions
  fetchProjects: () => Promise<void>;
  fetchProject: (projectId: string) => Promise<void>;
  fetchTasks: (projectId: string) => Promise<void>;
  createProject: (data: { name: string; description: string; requirements: string }) => Promise<Project>;
  startExecution: (projectId: string) => Promise<void>;
  pauseExecution: (executionId: string) => Promise<void>;
  resumeExecution: (executionId: string) => Promise<void>;
  stopExecution: (executionId: string) => Promise<void>;
}

// Use relative URL so it goes through nginx proxy
const API_BASE = '/api/v1';

export const useProjectStore = create<ProjectState>()(
  devtools(
    (set) => ({
      // Initial state
      projects: [],
      currentProject: null,
      tasks: [],
      execution: null,
      loading: false,
      error: null,

      // Setters
      setProjects: (projects) => set({ projects }),
      setCurrentProject: (project) => set({ currentProject: project }),
      setTasks: (tasks) => set({ tasks }),
      setExecution: (execution) => set({ execution }),
      setLoading: (loading) => set({ loading }),
      setError: (error) => set({ error }),

      updateTask: (taskId, updates) => {
        set((state) => ({
          tasks: state.tasks.map((task) =>
            task.id === taskId ? { ...task, ...updates } : task
          ),
        }));
      },

      updateExecution: (updates) => {
        set((state) => ({
          execution: state.execution ? { ...state.execution, ...updates } : null,
        }));
      },

      // API actions
      fetchProjects: async () => {
        set({ loading: true, error: null });
        try {
          const response = await fetch(`${API_BASE}/projects`);
          if (!response.ok) throw new Error('Failed to fetch projects');
          const projects = await response.json();
          set({ projects, loading: false });
        } catch (error) {
          set({ error: (error as Error).message, loading: false });
        }
      },

      fetchProject: async (projectId: string) => {
        set({ loading: true, error: null });
        try {
          const response = await fetch(`${API_BASE}/projects/${projectId}`);
          if (!response.ok) throw new Error('Failed to fetch project');
          const project = await response.json();
          set({ currentProject: project, loading: false });
        } catch (error) {
          set({ error: (error as Error).message, loading: false });
        }
      },

      fetchTasks: async (projectId: string) => {
        set({ loading: true, error: null });
        try {
          const response = await fetch(`${API_BASE}/projects/${projectId}/tasks`);
          if (!response.ok) throw new Error('Failed to fetch tasks');
          const tasks = await response.json();
          set({ tasks, loading: false });
        } catch (error) {
          set({ error: (error as Error).message, loading: false });
        }
      },

      createProject: async (data) => {
        set({ loading: true, error: null });
        try {
          const response = await fetch(`${API_BASE}/projects`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
          });
          if (!response.ok) throw new Error('Failed to create project');
          const project = await response.json();
          set((state) => ({
            projects: [...state.projects, project],
            currentProject: project,
            loading: false,
          }));
          return project;
        } catch (error) {
          set({ error: (error as Error).message, loading: false });
          throw error;
        }
      },

      startExecution: async (projectId: string) => {
        set({ loading: true, error: null });
        try {
          const response = await fetch(`${API_BASE}/projects/${projectId}/execute`, {
            method: 'POST',
          });
          if (!response.ok) throw new Error('Failed to start execution');
          const execution = await response.json();
          set({ execution, loading: false });
        } catch (error) {
          set({ error: (error as Error).message, loading: false });
        }
      },

      pauseExecution: async (executionId: string) => {
        try {
          const response = await fetch(`${API_BASE}/executions/${executionId}/pause`, {
            method: 'POST',
          });
          if (!response.ok) throw new Error('Failed to pause execution');
          set((state) => ({
            execution: state.execution ? { ...state.execution, status: 'paused' } : null,
          }));
        } catch (error) {
          set({ error: (error as Error).message });
        }
      },

      resumeExecution: async (executionId: string) => {
        try {
          const response = await fetch(`${API_BASE}/executions/${executionId}/resume`, {
            method: 'POST',
          });
          if (!response.ok) throw new Error('Failed to resume execution');
          set((state) => ({
            execution: state.execution ? { ...state.execution, status: 'running' } : null,
          }));
        } catch (error) {
          set({ error: (error as Error).message });
        }
      },

      stopExecution: async (executionId: string) => {
        try {
          const response = await fetch(`${API_BASE}/executions/${executionId}/stop`, {
            method: 'POST',
          });
          if (!response.ok) throw new Error('Failed to stop execution');
          set((state) => ({
            execution: state.execution ? { ...state.execution, status: 'stopped' } : null,
          }));
        } catch (error) {
          set({ error: (error as Error).message });
        }
      },
    }),
    { name: 'ProjectStore' }
  )
);
