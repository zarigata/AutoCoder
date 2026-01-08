/**
 * Project Creation Modal - Create new autonomous coding projects
 * Implements the flow from core.md specification
 */

import React, { useState } from 'react';
import './ProjectCreationModal.css';

interface ProjectCreationModalProps {
  onClose: () => void;
  onCreate: (projectData: ProjectData) => Promise<void>;
}

export interface ProjectData {
  name: string;
  requirements: string;
  mode: 'scratch' | 'template';
  template?: string;
  techStack?: string[];
  deployment?: string;
  constraints?: string;
}

export const ProjectCreationModal: React.FC<ProjectCreationModalProps> = ({
  onClose,
  onCreate,
}) => {
  const [mode, setMode] = useState<'scratch' | 'template'>('scratch');
  const [name, setName] = useState('');
  const [requirements, setRequirements] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [techStack, setTechStack] = useState<string[]>([]);
  const [deployment, setDeployment] = useState('auto-detect');
  const [constraints, setConstraints] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');

  const techStackOptions = [
    'Python',
    'JavaScript/TypeScript',
    'Rust',
    'Java/Kotlin',
    'C#',
  ];

  const handleTechStackToggle = (tech: string) => {
    setTechStack((prev) =>
      prev.includes(tech) ? prev.filter((t) => t !== tech) : [...prev, tech]
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    // Validation
    if (!name.trim()) {
      setError('Project name is required');
      return;
    }
    if (!requirements.trim()) {
      setError('Requirements are required');
      return;
    }

    setIsSubmitting(true);

    try {
      const projectData: ProjectData = {
        name: name.trim(),
        requirements: requirements.trim(),
        mode,
        techStack: techStack.length > 0 ? techStack : undefined,
        deployment: deployment !== 'auto-detect' ? deployment : undefined,
        constraints: constraints.trim() || undefined,
      };

      await onCreate(projectData);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create project');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) {
      onClose();
    }
  };

  return (
    <div className="modal-backdrop" onClick={handleBackdropClick}>
      <div className="modal-container">
        <div className="modal-header">
          <h2>Create New Project</h2>
          <p>Start from scratch or use a template to get started quickly</p>
          <button className="modal-close" onClick={onClose} aria-label="Close">
            ✕
          </button>
        </div>

        <div className="project-modes">
          <div
            className={`mode-card ${mode === 'scratch' ? 'selected' : ''}`}
            onClick={() => setMode('scratch')}
            role="button"
            tabIndex={0}
          >
            <div className="mode-icon">✨</div>
            <h3>Start from Scratch</h3>
            <p>Custom project with your requirements</p>
          </div>

          <div
            className={`mode-card ${mode === 'template' ? 'selected' : ''}`}
            onClick={() => setMode('template')}
            role="button"
            tabIndex={0}
          >
            <div className="mode-icon">📋</div>
            <h3>Use Template</h3>
            <p>REST API, Web App, CLI Tool, etc.</p>
            <div className="badge">Coming Soon</div>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="project-form">
          {error && (
            <div className="error-message">
              <span className="error-icon">⚠️</span>
              {error}
            </div>
          )}

          <div className="form-group">
            <label htmlFor="project-name">
              Project Name <span className="required">*</span>
            </label>
            <input
              type="text"
              id="project-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="My Awesome Project"
              disabled={isSubmitting}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="requirements">
              Requirements <span className="required">*</span>
            </label>
            <textarea
              id="requirements"
              value={requirements}
              onChange={(e) => setRequirements(e.target.value)}
              placeholder={
                mode === 'scratch'
                  ? `Describe what you want to build...\n\nExample: Build a REST API for managing tasks with user authentication, PostgreSQL database, and Docker deployment.`
                  : 'Describe specific requirements for this template...'
              }
              disabled={isSubmitting}
              rows={6}
              required
            />
          </div>

          <div className="advanced-toggle">
            <button
              type="button"
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="toggle-button"
            >
              {showAdvanced ? '▼' : '▶'} Advanced Options
            </button>
          </div>

          {showAdvanced && (
            <div className="advanced-options">
              <div className="form-group">
                <label>Tech Stack</label>
                <div className="checkbox-group">
                  {techStackOptions.map((tech) => (
                    <label key={tech} className="checkbox-label">
                      <input
                        type="checkbox"
                        checked={techStack.includes(tech)}
                        onChange={() => handleTechStackToggle(tech)}
                        disabled={isSubmitting}
                      />
                      <span>{tech}</span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="form-group">
                <label htmlFor="deployment">Deployment Target</label>
                <select
                  id="deployment"
                  value={deployment}
                  onChange={(e) => setDeployment(e.target.value)}
                  disabled={isSubmitting}
                >
                  <option value="auto-detect">Auto-detect</option>
                  <option value="docker">Docker</option>
                  <option value="aws">AWS</option>
                  <option value="gcp">GCP</option>
                  <option value="azure">Azure</option>
                  <option value="local">Local</option>
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="constraints">Constraints (optional)</label>
                <textarea
                  id="constraints"
                  value={constraints}
                  onChange={(e) => setConstraints(e.target.value)}
                  placeholder="e.g., Must use PostgreSQL, No external dependencies, etc."
                  disabled={isSubmitting}
                  rows={3}
                />
              </div>
            </div>
          )}

          <div className="form-actions">
            <button
              type="button"
              className="button button-secondary"
              onClick={onClose}
              disabled={isSubmitting}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="button button-primary"
              disabled={isSubmitting || mode === 'template'}
            >
              {isSubmitting ? 'Creating...' : 'Create Project'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
