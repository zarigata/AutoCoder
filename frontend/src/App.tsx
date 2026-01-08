import { useState, useEffect } from 'react';
import { useProjectStore } from './store/projectStore';
import { useWebSocket } from './hooks/useWebSocket';
import { Dashboard } from './components/Dashboard';
import { TaskTree } from './components/TaskTree';
import { ExecutionControl } from './components/ExecutionControl';
import { LogViewer } from './components/LogViewer';
import { PlanViewer } from './components/PlanViewer';
import { Settings } from './components/Settings/Settings';
import { AftermathDialog } from './components/AftermathDialog/AftermathDialog';
import { TaskEditorAdapter } from './components/TaskEditor/TaskEditorAdapter';
import type { Task } from './store/projectStore';
import './App.css';

function App() {
  const { currentProject, tasks, execution } = useProjectStore();
  const [activeView, setActiveView] = useState<'dashboard' | 'execution'>('dashboard');
  const [showSettings, setShowSettings] = useState(false);
  const [showAftermath, setShowAftermath] = useState(false);
  const [editingTask, setEditingTask] = useState<Task | null>(null);

  // Connect WebSocket when project is selected
  useWebSocket({
    projectId: currentProject?.id || '',
    onMessage: (message) => {
      console.log('WebSocket message:', message);
    },
  });

  // Show aftermath dialog when execution completes
  useEffect(() => {
    if (execution?.status === 'completed' && currentProject) {
      setShowAftermath(true);
    }
  }, [execution?.status, currentProject]);

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-content">
          <h1>🤖 AutoCoder</h1>
          <p>Autonomous Code Generation System</p>
        </div>
        <nav className="header-nav">
          <button
            className={activeView === 'dashboard' ? 'nav-button active' : 'nav-button'}
            onClick={() => setActiveView('dashboard')}
          >
            📊 Dashboard
          </button>
          <button
            className={activeView === 'execution' ? 'nav-button active' : 'nav-button'}
            onClick={() => setActiveView('execution')}
            disabled={!currentProject}
          >
            ⚙️ Execution
          </button>
          <button
            className="nav-button"
            onClick={() => setShowSettings(true)}
          >
            ⚙️ Settings
          </button>
        </nav>
      </header>

      <main className="app-main">
        {activeView === 'dashboard' ? (
          <Dashboard />
        ) : (
          <div className="execution-view">
            <div className="execution-left">
              <div className="execution-section">
                <TaskTree onTaskClick={(task) => setEditingTask(task)} />
              </div>
              <div className="execution-section">
                <LogViewer />
              </div>
            </div>
            <div className="execution-right">
              <div className="execution-section">
                <ExecutionControl />
              </div>
              {currentProject?.status === 'plan_review' && currentProject.plan && (
                <div className="execution-section">
                  <PlanViewer 
                    planJson={currentProject.plan}
                    planMarkdown={currentProject.plan_markdown || ''}
                    taskCount={tasks.length}
                    approved={currentProject.plan_approved || false}
                  />
                </div>
              )}
            </div>
          </div>
        )}
      </main>

      {/* Settings Modal */}
      {showSettings && (
        <Settings onClose={() => setShowSettings(false)} />
      )}

      {/* Aftermath Dialog */}
      {showAftermath && currentProject && execution && (
        <AftermathDialog
          projectId={currentProject.id}
          projectName={currentProject.name}
          tasksCompleted={tasks.filter(t => t.status === 'completed').length}
          tasksTotal={tasks.length}
          executionTime={calculateExecutionTime(execution.started_at, execution.completed_at)}
          onClose={() => setShowAftermath(false)}
          onContinue={(feedback) => {
            console.log('Aftermath feedback:', feedback);
            setShowAftermath(false);
            // Handle next actions based on feedback.nextAction
            if (feedback.nextAction === 'iterate') {
              // TODO: Restart execution with iteration requests
              console.log('Iteration requests:', feedback.iterationRequests);
            }
          }}
        />
      )}

      {/* Task Editor */}
      {editingTask && (
        <TaskEditorAdapter
          task={editingTask}
          allTasks={tasks}
          onClose={() => setEditingTask(null)}
        />
      )}
    </div>
  );
}

// Helper function to calculate execution time
function calculateExecutionTime(startedAt: string, completedAt?: string): string {
  const start = new Date(startedAt);
  const end = completedAt ? new Date(completedAt) : new Date();
  const diffMs = end.getTime() - start.getTime();

  const hours = Math.floor(diffMs / (1000 * 60 * 60));
  const minutes = Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60));
  const seconds = Math.floor((diffMs % (1000 * 60)) / 1000);

  if (hours > 0) {
    return `${hours}h ${minutes}m ${seconds}s`;
  } else if (minutes > 0) {
    return `${minutes}m ${seconds}s`;
  } else {
    return `${seconds}s`;
  }
}

export default App;
