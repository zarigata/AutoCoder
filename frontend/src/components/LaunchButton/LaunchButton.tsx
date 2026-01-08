/**
 * Launch Button Component - Dramatic execution launch experience
 * Implements the big red button from core.md specification
 */

import React, { useState } from 'react';
import './LaunchButton.css';

interface LaunchButtonProps {
  projectName: string;
  planSummary: {
    phases: number;
    tasks: number;
    agents: number;
    estimatedTime: string;
  };
  onLaunch: () => void;
}

export const LaunchButton: React.FC<LaunchButtonProps> = ({
  projectName,
  planSummary,
  onLaunch,
}) => {
  const [isLaunching, setIsLaunching] = useState(false);
  const [countdown, setCountdown] = useState<number | null>(null);

  const handleLaunch = () => {
    setIsLaunching(true);

    // Countdown from 3
    let count = 3;
    setCountdown(count);

    const interval = setInterval(() => {
      count--;
      if (count > 0) {
        setCountdown(count);
      } else {
        setCountdown(null);
        clearInterval(interval);

        // Trigger launch after a brief moment
        setTimeout(() => {
          onLaunch();
        }, 500);
      }
    }, 1000);
  };

  return (
    <div className="launch-container">
      <div className="launch-content">
        <div className="status-message">
          {isLaunching ? (
            countdown !== null ? (
              <span className="countdown">{countdown}</span>
            ) : (
              <span>🚀 Launching...</span>
            )
          ) : (
            <span>✓ Plan Approved</span>
          )}
        </div>

        <div className="plan-summary-card">
          <h3>Ready to Execute: {projectName}</h3>
          <div className="summary-grid">
            <div className="summary-item">
              <div className="summary-label">Phases</div>
              <div className="summary-value">{planSummary.phases}</div>
            </div>
            <div className="summary-item">
              <div className="summary-label">Tasks</div>
              <div className="summary-value">{planSummary.tasks}</div>
            </div>
            <div className="summary-item">
              <div className="summary-label">Agents</div>
              <div className="summary-value">{planSummary.agents}</div>
            </div>
            <div className="summary-item">
              <div className="summary-label">Est. Time</div>
              <div className="summary-value">{planSummary.estimatedTime}</div>
            </div>
          </div>
        </div>

        <button
          className={`launch-button ${isLaunching ? 'launching' : ''}`}
          onClick={handleLaunch}
          disabled={isLaunching}
        >
          <div className="launch-icon">🚀</div>
          <div className="launch-text">
            {isLaunching ? 'Launching...' : 'Launch Execution'}
          </div>
        </button>

        <div className="warning-text">⚠️ Execution will begin immediately</div>
      </div>
    </div>
  );
};
