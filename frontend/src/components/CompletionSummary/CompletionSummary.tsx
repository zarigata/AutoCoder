/**
 * Completion Summary - Celebration and results page after project completion
 * Shows metrics, quality scores, and action buttons
 * Implements the completion flow from core.md specification
 */

import React from 'react';
import './CompletionSummary.css';

interface QualityScore {
  name: string;
  icon: string;
  score: number;
  color: string;
}

interface CompletionSummaryProps {
  projectName: string;
  projectPath: string;
  metrics: {
    totalTime: string;
    tasksCompleted: number;
    totalTasks: number;
    linesOfCode: number;
    testCoverage: number;
    securityScore: string;
    performanceScore: number;
  };
  qualityScores: QualityScore[];
  onViewCode: () => void;
  onOpenIDE: () => void;
  onDeploy: () => void;
  onDownload: () => void;
  onCreateAnother: () => void;
}

export const CompletionSummary: React.FC<CompletionSummaryProps> = ({
  projectName,
  projectPath,
  metrics,
  qualityScores,
  onViewCode,
  onOpenIDE,
  onDeploy,
  onDownload,
  onCreateAnother,
}) => {
  return (
    <div className="completion-summary-container">
      <div className="completion-content">
        <div className="success-header">
          <div className="success-icon">🎉</div>
          <h2>Project Complete!</h2>
          <p>{projectName} has been successfully generated</p>
          <p className="project-path">📁 {projectPath}</p>
        </div>

        <div className="metrics-section">
          <h3>Project Metrics</h3>
          <div className="metrics-grid">
            <div className="metric-card">
              <div className="metric-icon">⏱️</div>
              <div className="metric-content">
                <div className="metric-value">{metrics.totalTime}</div>
                <div className="metric-label">Total Time</div>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon">✅</div>
              <div className="metric-content">
                <div className="metric-value">
                  {metrics.tasksCompleted}/{metrics.totalTasks}
                </div>
                <div className="metric-label">Tasks Complete</div>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon">📝</div>
              <div className="metric-content">
                <div className="metric-value">
                  {metrics.linesOfCode.toLocaleString()}
                </div>
                <div className="metric-label">Lines of Code</div>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon">🧪</div>
              <div className="metric-content">
                <div className="metric-value">{metrics.testCoverage}%</div>
                <div className="metric-label">Test Coverage</div>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon">🔒</div>
              <div className="metric-content">
                <div className="metric-value">{metrics.securityScore}</div>
                <div className="metric-label">Security Score</div>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon">⚡</div>
              <div className="metric-content">
                <div className="metric-value">{metrics.performanceScore}/100</div>
                <div className="metric-label">Performance</div>
              </div>
            </div>
          </div>
        </div>

        <div className="quality-section">
          <h3>Quality Scores</h3>
          <div className="quality-scores">
            {qualityScores.map((score) => (
              <div key={score.name} className="quality-score-item">
                <div className="score-header">
                  <span className="score-icon">{score.icon}</span>
                  <span className="score-name">{score.name}</span>
                </div>
                <div className="score-bar-container">
                  <div className="score-bar">
                    <div
                      className="score-fill"
                      style={{
                        width: `${score.score}%`,
                        background: score.color,
                      }}
                    />
                  </div>
                  <span className="score-percentage">{score.score}%</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="actions-section">
          <h3>What's Next?</h3>
          <div className="action-buttons">
            <button className="action-button primary" onClick={onViewCode}>
              <span className="button-icon">📂</span>
              <span>View Code</span>
            </button>

            <button className="action-button primary" onClick={onOpenIDE}>
              <span className="button-icon">💻</span>
              <span>Open in IDE</span>
            </button>

            <button className="action-button success" onClick={onDeploy}>
              <span className="button-icon">🚀</span>
              <span>Deploy</span>
            </button>

            <button className="action-button secondary" onClick={onDownload}>
              <span className="button-icon">⬇️</span>
              <span>Download</span>
            </button>
          </div>
        </div>

        <div className="next-project-section">
          <button className="create-another-button" onClick={onCreateAnother}>
            + Create Another Project
          </button>
        </div>

        <div className="completion-footer">
          <p className="generated-by">
            🤖 Generated with <strong>AutoCoder</strong>
          </p>
        </div>
      </div>
    </div>
  );
};
