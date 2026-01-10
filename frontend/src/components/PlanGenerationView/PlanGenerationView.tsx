/**
 * Plan Generation View - Animated messaging board showing agents planning
 * Implements the visualization from core.md specification
 */

import React, { useState, useEffect } from 'react';
import './PlanGenerationView.css';

interface PlanGenerationViewProps {
  projectId: string;
  projectName: string;
  onComplete: () => void;
}

interface AgentMessage {
  id: string;
  agent: {
    name: string;
    icon: string;
    color: string;
  };
  message: string;
  timestamp: number;
}

const AGENTS = {
  planner: {
    name: 'Planner Agent',
    icon: '🧠',
    color: '#3498db',
  },
  architect: {
    name: 'Architecture Agent',
    icon: '🏗️',
    color: '#9b59b6',
  },
  database: {
    name: 'Database Agent',
    icon: '💾',
    color: '#e74c3c',
  },
  security: {
    name: 'Security Agent',
    icon: '🔒',
    color: '#e67e22',
  },
};

export const PlanGenerationView: React.FC<PlanGenerationViewProps> = ({
  projectId,
  projectName,
  onComplete,
}) => {
  const [messages, setMessages] = useState<AgentMessage[]>([]);
  const [progress, setProgress] = useState(0);
  const [stage, setStage] = useState('Analyzing requirements...');

  useEffect(() => {
    // Simulate plan generation with agent messages
    const sequence = [
      {
        delay: 500,
        agent: AGENTS.planner,
        message: 'Analyzing requirements and breaking down into phases...',
        progress: 10,
        stage: 'Analyzing requirements...',
      },
      {
        delay: 2000,
        agent: AGENTS.architect,
        message: 'Designing system architecture... Recommending FastAPI + PostgreSQL + Docker',
        progress: 25,
        stage: 'Designing architecture...',
      },
      {
        delay: 2500,
        agent: AGENTS.database,
        message: 'Planning database schema and migrations...',
        progress: 40,
        stage: 'Planning database...',
      },
      {
        delay: 2000,
        agent: AGENTS.security,
        message: 'Reviewing security requirements and authentication strategy...',
        progress: 55,
        stage: 'Security review...',
      },
      {
        delay: 2000,
        agent: AGENTS.planner,
        message: 'Creating task breakdown: 4 phases, 23 tasks identified',
        progress: 70,
        stage: 'Creating task breakdown...',
      },
      {
        delay: 1500,
        agent: AGENTS.architect,
        message: 'Validating architecture decisions and dependencies...',
        progress: 85,
        stage: 'Validation...',
      },
      {
        delay: 1500,
        agent: AGENTS.planner,
        message: 'Plan complete! Ready for review.',
        progress: 100,
        stage: 'Complete!',
      },
    ];

    let currentDelay = 0;
    const timeouts: ReturnType<typeof setTimeout>[] = [];

    sequence.forEach((step, index) => {
      currentDelay += step.delay;

      const timeout = setTimeout(() => {
        setMessages((prev) => [
          ...prev,
          {
            id: `msg-${index}`,
            agent: step.agent,
            message: step.message,
            timestamp: Date.now(),
          },
        ]);
        setProgress(step.progress);
        setStage(step.stage);

        // Complete after last message
        if (index === sequence.length - 1) {
          setTimeout(() => {
            onComplete();
          }, 1000);
        }
      }, currentDelay);

      timeouts.push(timeout);
    });

    // Cleanup
    return () => {
      timeouts.forEach((timeout) => clearTimeout(timeout));
    };
  }, [projectId, onComplete]);

  return (
    <div className="plan-generation-view">
      <div className="plan-generation-header">
        <h2>Generating Plan: {projectName}</h2>
      </div>

      <div className="messaging-board">
        <div className="messages-container">
          {messages.map((msg) => (
            <div key={msg.id} className="agent-message">
              <div
                className="agent-avatar"
                style={{ background: msg.agent.color }}
              >
                {msg.agent.icon}
              </div>
              <div className="message-bubble">
                <div className="agent-name">{msg.agent.name}</div>
                <div className="message-text">{msg.message}</div>
              </div>
            </div>
          ))}
        </div>

        <div className="progress-section">
          <div className="progress-bar">
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{ width: `${progress}%` }}
              />
            </div>
            <div className="progress-label">
              {stage} {progress}% complete
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
