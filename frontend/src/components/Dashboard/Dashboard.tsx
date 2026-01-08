/**
 * Dashboard Component - Project overview and quick actions
 * Shows project list, statistics, and quick access
 */

import React, { useEffect, useState } from 'react';
import { useProjectStore } from '../../store/projectStore';
import { ProjectCreationModal, ProjectData } from '../ProjectCreationModal';
import './Dashboard.css';

export const Dashboard: React.FC = () => {
  const { projects, fetchProjects, setCurrentProject, createProject, loading } = useProjectStore();
  const [showCreateModal, setShowCreateModal] = useState(false);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'planning': return '#ff9800';
      case 'plan_review': return '#2196f3';
      case 'executing': return '#4caf50';
      case 'completed': return '#8bc34a';
      case 'failed': return '#f44336';
      case 'paused': return '#9e9e9e';
      default: return '#9e9e9e';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'planning': return '📝';
      case 'plan_review': return '👀';
      case 'executing': return '⚙️';
      case 'completed': return '✅';
      case 'failed': return '❌';
      case 'paused': return '⏸️';
      default: return '📋';
    }
  };

  const stats = {
    total: projects.length,
    executing: projects.filter(p => p.status === 'executing').length,
    completed: projects.filter(p => p.status === 'completed').length,
    failed: projects.filter(p => p.status === 'failed').length,
  };

  const handleCreateProject = async (projectData: ProjectData) => {
    // Build description from project data
    let description = projectData.requirements;

    if (projectData.techStack && projectData.techStack.length > 0) {
      description += `\n\nTech Stack: ${projectData.techStack.join(', ')}`;
    }

    if (projectData.deployment && projectData.deployment !== 'auto-detect') {
      description += `\nDeployment: ${projectData.deployment}`;
    }

    if (projectData.constraints) {
      description += `\n\nConstraints: ${projectData.constraints}`;
    }

    await createProject({
      name: projectData.name,
      description: description,
      requirements: projectData.requirements,
    });

    await fetchProjects();
  };

  if (loading) {
    return (
      <div className="dashboard-loading">
        <div className="spinner-large"></div>
        <p>Loading projects...</p>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h2>AutoCoder Dashboard</h2>
        <p className="dashboard-subtitle">Autonomous Code Generation System</p>
      </div>

      <div className="dashboard-stats">
        <div className="stat-card">
          <div className="stat-icon">📊</div>
          <div className="stat-content">
            <div className="stat-value">{stats.total}</div>
            <div className="stat-label">Total Projects</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">⚙️</div>
          <div className="stat-content">
            <div className="stat-value">{stats.executing}</div>
            <div className="stat-label">Executing</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">✅</div>
          <div className="stat-content">
            <div className="stat-value">{stats.completed}</div>
            <div className="stat-label">Completed</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">❌</div>
          <div className="stat-content">
            <div className="stat-value">{stats.failed}</div>
            <div className="stat-label">Failed</div>
          </div>
        </div>
      </div>

      <div className="projects-section">
        <div className="section-header">
          <h3>Recent Projects</h3>
          <button className="create-button" onClick={() => setShowCreateModal(true)}>
            + New Project
          </button>
        </div>

        {projects.length === 0 ? (
          <div className="projects-empty">
            <div className="empty-icon">📁</div>
            <h4>No projects yet</h4>
            <p>Create your first autonomous coding project to get started</p>
            <button className="create-button-large" onClick={() => setShowCreateModal(true)}>
              Create Your First Project
            </button>
          </div>
        ) : (
          <div className="projects-grid">
            {projects.map((project) => (
              <div
                key={project.id}
                className="project-card"
                onClick={() => setCurrentProject(project)}
              >
                <div className="project-header">
                  <div className="project-icon">{getStatusIcon(project.status)}</div>
                  <div
                    className="project-status"
                    style={{ background: getStatusColor(project.status) }}
                  >
                    {project.status}
                  </div>
                </div>

                <h4 className="project-name">{project.name}</h4>
                <p className="project-description">{project.description}</p>

                <div className="project-footer">
                  <span className="project-date">
                    {new Date(project.created_at).toLocaleDateString()}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Project Creation Modal */}
      {showCreateModal && (
        <ProjectCreationModal
          onClose={() => setShowCreateModal(false)}
          onCreate={handleCreateProject}
        />
      )}
    </div>
  );
};
