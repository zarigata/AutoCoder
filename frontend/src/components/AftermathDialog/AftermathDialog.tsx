/**
 * Aftermath Dialog Component
 *
 * Post-completion feedback dialog that appears when a project execution completes.
 * Allows users to provide feedback and decide next actions.
 */

import { useState } from 'react';
import './AftermathDialog.css';

interface AftermathDialogProps {
  projectId: string;
  projectName: string;
  tasksCompleted: number;
  tasksTotal: number;
  executionTime: string;
  onClose: () => void;
  onContinue: (feedback: AftermathFeedback) => void;
}

interface AftermathFeedback {
  satisfaction: 1 | 2 | 3 | 4 | 5;
  feedback: string;
  nextAction: 'complete' | 'iterate' | 'review';
  iterationRequests?: string;
}

export function AftermathDialog({
  projectId,
  projectName,
  tasksCompleted,
  tasksTotal,
  executionTime,
  onClose,
  onContinue,
}: AftermathDialogProps) {
  const [satisfaction, setSatisfaction] = useState<1 | 2 | 3 | 4 | 5>(5);
  const [feedback, setFeedback] = useState('');
  const [nextAction, setNextAction] = useState<'complete' | 'iterate' | 'review'>('complete');
  const [iterationRequests, setIterationRequests] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const satisfactionLabels = {
    1: '😞 Needs Work',
    2: '😐 Below Expectations',
    3: '🙂 Acceptable',
    4: '😊 Good',
    5: '🎉 Excellent',
  };

  const handleSubmit = async () => {
    setIsSubmitting(true);

    const feedbackData: AftermathFeedback = {
      satisfaction,
      feedback,
      nextAction,
      iterationRequests: nextAction === 'iterate' ? iterationRequests : undefined,
    };

    try {
      // Submit feedback to backend
      await fetch(`/api/v1/projects/${projectId}/aftermath`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(feedbackData),
      });

      onContinue(feedbackData);
    } catch (error) {
      console.error('Failed to submit aftermath feedback:', error);
      alert('Failed to submit feedback. Please try again.');
      setIsSubmitting(false);
    }
  };

  const completionRate = (tasksCompleted / tasksTotal) * 100;

  return (
    <div className="aftermath-overlay">
      <div className="aftermath-dialog">
        <div className="aftermath-header">
          <h2>🎯 Project Execution Complete!</h2>
          <button className="close-button" onClick={onClose}>×</button>
        </div>

        <div className="aftermath-content">
          {/* Project Summary */}
          <div className="project-summary">
            <h3>{projectName}</h3>
            <div className="summary-stats">
              <div className="stat">
                <span className="stat-label">Tasks Completed</span>
                <span className="stat-value">
                  {tasksCompleted} / {tasksTotal}
                  <span className="completion-badge">{completionRate.toFixed(0)}%</span>
                </span>
              </div>
              <div className="stat">
                <span className="stat-label">Execution Time</span>
                <span className="stat-value">{executionTime}</span>
              </div>
            </div>
          </div>

          {/* Satisfaction Rating */}
          <div className="feedback-section">
            <label>How satisfied are you with the results?</label>
            <div className="satisfaction-selector">
              {[1, 2, 3, 4, 5].map((level) => (
                <button
                  key={level}
                  className={`satisfaction-button ${satisfaction === level ? 'selected' : ''}`}
                  onClick={() => setSatisfaction(level as any)}
                  title={satisfactionLabels[level as keyof typeof satisfactionLabels]}
                >
                  <span className="satisfaction-emoji">
                    {level === 1 && '😞'}
                    {level === 2 && '😐'}
                    {level === 3 && '🙂'}
                    {level === 4 && '😊'}
                    {level === 5 && '🎉'}
                  </span>
                  <span className="satisfaction-label">
                    {satisfactionLabels[level as keyof typeof satisfactionLabels]}
                  </span>
                </button>
              ))}
            </div>
          </div>

          {/* Feedback Text */}
          <div className="feedback-section">
            <label>Additional Feedback (Optional)</label>
            <textarea
              className="feedback-textarea"
              placeholder="Share your thoughts about the execution, quality, or any issues encountered..."
              value={feedback}
              onChange={(e) => setFeedback(e.target.value)}
              rows={4}
            />
          </div>

          {/* Next Action */}
          <div className="feedback-section">
            <label>What would you like to do next?</label>
            <div className="next-action-options">
              <button
                className={`action-option ${nextAction === 'complete' ? 'selected' : ''}`}
                onClick={() => setNextAction('complete')}
              >
                <span className="action-icon">✅</span>
                <div className="action-text">
                  <strong>Mark as Complete</strong>
                  <p>Accept the results and close the project</p>
                </div>
              </button>

              <button
                className={`action-option ${nextAction === 'iterate' ? 'selected' : ''}`}
                onClick={() => setNextAction('iterate')}
              >
                <span className="action-icon">🔄</span>
                <div className="action-text">
                  <strong>Request Improvements</strong>
                  <p>Continue execution with refinements</p>
                </div>
              </button>

              <button
                className={`action-option ${nextAction === 'review' ? 'selected' : ''}`}
                onClick={() => setNextAction('review')}
              >
                <span className="action-icon">👀</span>
                <div className="action-text">
                  <strong>Review Results</strong>
                  <p>Manually inspect before deciding</p>
                </div>
              </button>
            </div>
          </div>

          {/* Iteration Requests (only if iterate selected) */}
          {nextAction === 'iterate' && (
            <div className="feedback-section iteration-requests">
              <label>What improvements would you like?</label>
              <textarea
                className="feedback-textarea"
                placeholder="Describe specific changes, refinements, or additional features you'd like..."
                value={iterationRequests}
                onChange={(e) => setIterationRequests(e.target.value)}
                rows={6}
              />
              <small className="help-text">
                💡 The execution will continue with your feedback to improve the results
              </small>
            </div>
          )}
        </div>

        <div className="aftermath-footer">
          <button className="button-secondary" onClick={onClose}>
            Close
          </button>
          <button
            className="button-primary"
            onClick={handleSubmit}
            disabled={isSubmitting || (nextAction === 'iterate' && !iterationRequests.trim())}
          >
            {isSubmitting && '⏳ Submitting...'}
            {!isSubmitting && nextAction === 'complete' && '✅ Mark Complete'}
            {!isSubmitting && nextAction === 'iterate' && '🔄 Continue with Improvements'}
            {!isSubmitting && nextAction === 'review' && '👀 Review Results'}
          </button>
        </div>
      </div>
    </div>
  );
}
