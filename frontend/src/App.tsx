import { useState } from 'react';
import { useProjectStore } from './store/projectStore';
import { useWebSocket } from './hooks/useWebSocket';
import { Dashboard } from './components/Dashboard';
import { TaskTree } from './components/TaskTree';
import { ExecutionControl } from './components/ExecutionControl';
import { LogViewer } from './components/LogViewer';
import { PlanViewer } from './components/PlanViewer';
import './App.css';

function App() {
  const { currentProject, tasks } = useProjectStore();
  const [activeView, setActiveView] = useState<'dashboard' | 'execution'>('dashboard');

  // Connect WebSocket when project is selected
  useWebSocket({
    projectId: currentProject?.id || '',
    onMessage: (message) => {
      console.log('WebSocket message:', message);
    },
  });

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
        </nav>
      </header>

      <main className="app-main">
        {activeView === 'dashboard' ? (
          <Dashboard />
        ) : (
          <div className="execution-view">
            <div className="execution-left">
              <div className="execution-section">
                <TaskTree />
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
    </div>
  );
}

export default App;
