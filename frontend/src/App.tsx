import { useState, useEffect } from 'react';
import { useProjectStore } from './store/projectStore';
import { useWebSocket } from './hooks/useWebSocket';
import { Sidebar } from './components/Sidebar/Sidebar';
import { Dashboard } from './components/Dashboard';
import { TaskTree } from './components/TaskTree';
import { ExecutionControl } from './components/ExecutionControl';
import { LogViewer } from './components/LogViewer';
import { ChatInterface } from './components/ChatInterface/ChatInterface';
import { PlanReviewInterface } from './components/PlanReviewInterface/PlanReviewInterface';
import { AgentActivityDashboard } from './components/AgentActivityDashboard/AgentActivityDashboard';
import { Settings } from './components/Settings/Settings';
import './App.css';

interface Message {
  id: string;
  sender: 'user' | 'system' | 'agent';
  content: string;
  timestamp: Date;
  agentName?: string;
}

function App() {
  const { currentProject, tasks, execution, loading } = useProjectStore();
  const [activeView, setActiveView] = useState('dashboard');

  // Mock State for features
  const [messages, setMessages] = useState<Message[]>([
    { id: '1', sender: 'system', content: 'Welcome to AutoCoder v2.0', timestamp: new Date() }
  ]);

  useWebSocket({
    projectId: currentProject?.id || '',
    onMessage: (message) => {
      console.log('WebSocket message:', message);
      if (message.type === 'chat') {
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          sender: message.sender || 'system',
          content: message.content,
          timestamp: new Date(),
          agentName: message.agentName
        }]);
      }
    },
  });

  const handleSendMessage = (content: string) => {
    setMessages(prev => [...prev, {
      id: Date.now().toString(),
      sender: 'user',
      content,
      timestamp: new Date()
    }]);
    console.log('Sending message:', content);
  };

  const renderContent = () => {
    switch (activeView) {
      case 'dashboard':
        return <Dashboard />;

      case 'execution':
        return (
          <div className="execution-view">
            <div className="execution-left">
              <div className="execution-section">
                <TaskTree onTaskClick={() => { }} />
              </div>
              <div className="execution-section">
                <LogViewer />
              </div>
            </div>
            <div className="execution-right">
              <div className="execution-section">
                <ExecutionControl />
              </div>
            </div>
          </div>
        );

      case 'planning':
        if (!currentProject) {
          return (
            <div className="empty-state">
              <h3>No Project Selected</h3>
              <p>Please select or create a project in the Dashboard first.</p>
            </div>
          );
        }

        // Map store plan data to component props
        const rawPlan = currentProject.plan as any || {};
        const phases = (rawPlan.phases || []).map((p: any, idx: number) => ({
          id: p.id || `phase-${idx}`,
          name: p.phase_name || p.name || `Phase ${idx + 1}`,
          description: p.description || '',
          tasks: (p.tasks || []).map((t: any) => ({
            id: t.task_id || t.id,
            name: t.title || t.name,
            description: t.description,
            agents: t.agents || [],
            dependencies: t.dependencies || [],
            estimatedTime: t.estimated_time
          }))
        }));

        return (
          <PlanReviewInterface
            projectName={currentProject.name}
            plan={{
              phases: phases,
              totalTasks: rawPlan.totalTasks || 0,
              estimatedTime: rawPlan.estimatedTime || 'Unknown'
            }}
            onApprove={() => console.log('Approve Plan')}
            onReject={() => console.log('Reject Plan')}
            onAddFeedback={(p, t, f) => console.log('Feedback:', p, t, f)}
          />
        );

      case 'monitoring':
        // Mock agents data
        const agents = [
          { id: '1', name: 'Architect', icon: '🏗️', status: 'working', currentTask: 'Analyzing Requirements', progress: 45, color: '#ff9800' },
          { id: '2', name: 'Coder', icon: '💻', status: 'idle', progress: 0, color: '#2196f3' },
          { id: '3', name: 'Tester', icon: '🧪', status: 'idle', progress: 0, color: '#4caf50' },
        ] as any[];

        const mappedTasks = tasks.map(t => ({
          ...t,
          status: (t.status === 'running' ? 'in_progress' : t.status) as any
        }));

        return (
          <AgentActivityDashboard
            projectId={currentProject?.id || ''}
            agents={agents}
            tasks={mappedTasks}
            onPause={() => console.log('Pause')}
            onStop={() => console.log('Stop')}
          />
        );

      case 'chat':
        return (
          <ChatInterface
            projectId={currentProject?.id || ''}
            messages={messages}
            onSendMessage={handleSendMessage}
          />
        );

      case 'settings':
        return <Settings onClose={() => setActiveView('dashboard')} />;

      default:
        return <Dashboard />;
    }
  };

  return (
    <div className="app">
      <Sidebar activeView={activeView} onViewChange={setActiveView} />
      <main className="app-main">
        <div className="view-container">
          {renderContent()}
        </div>
      </main>
    </div>
  );
}

export default App;
