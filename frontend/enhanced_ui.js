/**
 * Enhanced UI Components for Docker and Decisive Loop
 * Displays container status, workspace management, and loop progress
 */

class EnhancedUIManager {
    constructor(backendUrl) {
        this.backendUrl = backendUrl;
        this.currentProject = null;
        this.activeLoop = null;
        this.loopUpdateInterval = null;
    }

    /**
     * Render project workspace panel with Docker integration
     */
    renderProjectWorkspace(project) {
        const workspacePanel = document.getElementById('workspacePanel');
        if (!workspacePanel) return;

        const hasContainer = project.container && project.container.status;
        const isVerified = project.is_verified;

        workspacePanel.innerHTML = `
            <div class="workspace-header">
                <h3>${project.project_name}</h3>
                <span class="project-language">${project.language.toUpperCase()}</span>
                ${isVerified ? '<span class="verified-badge">✓ VERIFIED</span>' : ''}
            </div>

            <div class="workspace-stats">
                <div class="stat-item">
                    <span class="stat-label">Files</span>
                    <span class="stat-value">${project.file_count}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Tests</span>
                    <span class="stat-value">${project.has_tests ? '✓' : '✗'}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">UI</span>
                    <span class="stat-value">${project.has_ui ? '✓' : '✗'}</span>
                </div>
            </div>

            ${hasContainer ? this.renderContainerInfo(project.container) : ''}

            <div class="workspace-actions">
                <button class="action-btn" onclick="enhancedUI.openInFileExplorer('${project.project_id}')">
                    📁 Open Folder
                </button>
                ${hasContainer ? `
                    <button class="action-btn" onclick="enhancedUI.openTerminal('${project.project_id}')">
                        💻 Terminal
                    </button>
                ` : ''}
                ${project.has_ui && hasContainer ? `
                    <button class="action-btn primary" onclick="enhancedUI.openPreview('${project.project_id}')">
                        🚀 Preview UI
                    </button>
                ` : ''}
            </div>

            <div class="workspace-path">
                <small>📂 ${project.workspace_path}</small>
            </div>
        `;
    }

    /**
     * Render Docker container information
     */
    renderContainerInfo(container) {
        const statusColors = {
            'running': '#00ff00',
            'stopped': '#ff0000',
            'creating': '#ffaa00',
            'building': '#00aaff'
        };

        const statusColor = statusColors[container.status] || '#888';

        return `
            <div class="container-info">
                <div class="container-header">
                    <span class="container-icon">🐳</span>
                    <span class="container-status" style="color: ${statusColor}">
                        ${container.status.toUpperCase()}
                    </span>
                </div>

                ${container.preview_url ? `
                    <div class="preview-url">
                        <a href="${container.preview_url}" target="_blank">
                            ${container.preview_url}
                        </a>
                    </div>
                ` : ''}

                ${Object.keys(container.ports || {}).length > 0 ? `
                    <div class="container-ports">
                        <strong>Exposed Ports:</strong>
                        ${Object.entries(container.ports).map(([internal, external]) => 
                            `<span class="port-mapping">${internal} → ${external}</span>`
                        ).join('')}
                    </div>
                ` : ''}
            </div>
        `;
    }

    /**
     * Render decisive loop progress
     */
    renderLoopProgress(loopStatus) {
        const loopPanel = document.getElementById('loopProgressPanel');
        if (!loopPanel) return;

        const progress = loopStatus.completed_tasks / loopStatus.total_tasks * 100;
        const statusColors = {
            'idle': '#888',
            'planning': '#00aaff',
            'executing': '#ffaa00',
            'verifying': '#aa00ff',
            'completed': '#00ff00',
            'failed': '#ff0000'
        };

        loopPanel.innerHTML = `
            <div class="loop-header">
                <h3>Decisive Agent Loop</h3>
                <span class="loop-status" style="color: ${statusColors[loopStatus.status]}">
                    ${loopStatus.status.toUpperCase()}
                </span>
            </div>

            <div class="loop-progress">
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${progress}%"></div>
                </div>
                <div class="progress-text">
                    ${loopStatus.completed_tasks} / ${loopStatus.total_tasks} tasks completed
                </div>
            </div>

            <div class="loop-stats">
                <div class="loop-stat">
                    <span class="stat-icon">🔄</span>
                    <span class="stat-label">Iteration</span>
                    <span class="stat-value">${loopStatus.iteration} / ${loopStatus.max_iterations}</span>
                </div>
                <div class="loop-stat">
                    <span class="stat-icon">📄</span>
                    <span class="stat-label">Files Created</span>
                    <span class="stat-value">${loopStatus.files_created}</span>
                </div>
                <div class="loop-stat">
                    <span class="stat-icon">✓</span>
                    <span class="stat-label">Files Verified</span>
                    <span class="stat-value">${loopStatus.files_verified}</span>
                </div>
                <div class="loop-stat">
                    <span class="stat-icon">⏳</span>
                    <span class="stat-label">Pending</span>
                    <span class="stat-value">${loopStatus.pending_tasks}</span>
                </div>
            </div>

            ${loopStatus.status === 'executing' ? `
                <div class="loop-actions">
                    <button class="action-btn danger" onclick="enhancedUI.stopLoop()">
                        ⏹ Stop Loop
                    </button>
                </div>
            ` : ''}
        `;
    }

    /**
     * Render file tree with verification status
     */
    renderFileTree(files) {
        const fileTreePanel = document.getElementById('fileTree');
        if (!fileTreePanel) return;

        const renderFile = (file, level = 0) => {
            const indent = level * 20;
            const statusIcon = file.status === 'verified' ? '✓' : 
                              file.status === 'failed' ? '✗' : '○';
            const statusColor = file.status === 'verified' ? '#00ff00' : 
                               file.status === 'failed' ? '#ff0000' : '#888';

            return `
                <div class="file-item" style="padding-left: ${indent}px" 
                     onclick="enhancedUI.openFile('${file.path}')">
                    <span class="file-status" style="color: ${statusColor}">${statusIcon}</span>
                    <span class="file-icon">${this.getFileIcon(file.path)}</span>
                    <span class="file-name">${file.name || file.path.split('/').pop()}</span>
                    <span class="file-size">${this.formatFileSize(file.size)}</span>
                </div>
            `;
        };

        const html = files.map(file => renderFile(file)).join('');
        fileTreePanel.innerHTML = html || '<div class="empty-state">No files yet</div>';
    }

    /**
     * Create new project with Docker
     */
    async createProject(name, language = 'python', enableDocker = true, enableUI = false) {
        try {
            const response = await fetch(`${this.backendUrl}/api/v2/projects/create`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    name,
                    language,
                    enable_docker: enableDocker,
                    enable_ui_preview: enableUI
                })
            });

            const result = await response.json();

            if (result.success) {
                this.currentProject = result;
                this.showNotification('Project created successfully!', 'success');
                await this.loadProjectDetails(result.project_id);
            } else {
                this.showNotification('Failed to create project', 'error');
            }

            return result;
        } catch (error) {
            console.error('Create project error:', error);
            this.showNotification('Error creating project', 'error');
            return null;
        }
    }

    /**
     * Load project details
     */
    async loadProjectDetails(projectId) {
        try {
            const response = await fetch(`${this.backendUrl}/api/v2/projects/${projectId}`);
            const result = await response.json();

            if (result.success) {
                this.renderProjectWorkspace(result.project);
                
                // Load files
                const filesResponse = await fetch(`${this.backendUrl}/api/v2/files/list/${projectId}`);
                const filesResult = await filesResponse.json();
                
                if (filesResult.success) {
                    this.renderFileTree(filesResult.files);
                }
            }
        } catch (error) {
            console.error('Load project error:', error);
        }
    }

    /**
     * Start decisive loop execution
     */
    async startDecisiveLoop(projectId, taskDescription) {
        try {
            const response = await fetch(`${this.backendUrl}/api/v2/loop/start`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    project_id: projectId,
                    task_description: taskDescription,
                    use_decisive_loop: true,
                    max_iterations: 50
                })
            });

            const result = await response.json();

            if (result.success) {
                this.activeLoop = result.loop_id;
                this.startLoopMonitoring();
                this.showNotification('Decisive loop started!', 'success');
            }

            return result;
        } catch (error) {
            console.error('Start loop error:', error);
            this.showNotification('Failed to start loop', 'error');
        }
    }

    /**
     * Monitor loop progress
     */
    startLoopMonitoring() {
        if (this.loopUpdateInterval) {
            clearInterval(this.loopUpdateInterval);
        }

        this.loopUpdateInterval = setInterval(async () => {
            if (!this.activeLoop) {
                clearInterval(this.loopUpdateInterval);
                return;
            }

            try {
                const response = await fetch(`${this.backendUrl}/api/v2/loop/status/${this.activeLoop}`);
                const result = await response.json();

                if (result.success) {
                    this.renderLoopProgress(result.status);

                    // Stop monitoring if completed or failed
                    if (['completed', 'failed'].includes(result.status.status)) {
                        clearInterval(this.loopUpdateInterval);
                        this.activeLoop = null;
                        
                        const message = result.status.status === 'completed' 
                            ? 'Loop completed successfully!' 
                            : 'Loop failed';
                        this.showNotification(message, result.status.status === 'completed' ? 'success' : 'error');
                    }
                }
            } catch (error) {
                console.error('Loop monitoring error:', error);
            }
        }, 2000); // Update every 2 seconds
    }

    /**
     * Stop active loop
     */
    async stopLoop() {
        if (!this.activeLoop) return;

        try {
            await fetch(`${this.backendUrl}/api/v2/loop/stop/${this.activeLoop}`, {
                method: 'DELETE'
            });

            clearInterval(this.loopUpdateInterval);
            this.activeLoop = null;
            this.showNotification('Loop stopped', 'info');
        } catch (error) {
            console.error('Stop loop error:', error);
        }
    }

    /**
     * Execute command in Docker container
     */
    async executeInContainer(projectId, command) {
        try {
            const response = await fetch(`${this.backendUrl}/api/v2/docker/execute`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    project_id: projectId,
                    command: command,
                    timeout: 30
                })
            });

            const result = await response.json();
            return result;
        } catch (error) {
            console.error('Execute command error:', error);
            return null;
        }
    }

    /**
     * Open UI preview
     */
    async openPreview(projectId) {
        try {
            const response = await fetch(`${this.backendUrl}/api/v2/docker/start-preview/${projectId}`, {
                method: 'POST'
            });

            const result = await response.json();

            if (result.success && result.preview_url) {
                window.open(result.preview_url, '_blank');
            } else {
                this.showNotification('Preview not available', 'warning');
            }
        } catch (error) {
            console.error('Open preview error:', error);
            this.showNotification('Failed to open preview', 'error');
        }
    }

    /**
     * Open terminal for container
     */
    openTerminal(projectId) {
        // Show terminal panel with container access
        const terminalPanel = document.getElementById('terminalContent');
        if (terminalPanel) {
            terminalPanel.innerHTML = `
                <div class="terminal-header">
                    <span>🐳 Container Terminal - Project: ${projectId}</span>
                </div>
                <div class="terminal-output" id="containerTerminalOutput"></div>
                <div class="terminal-input-area">
                    <input type="text" id="containerTerminalInput" 
                           placeholder="Enter command..." 
                           onkeydown="if(event.key==='Enter') enhancedUI.executeContainerCommand('${projectId}', this.value)">
                </div>
            `;
            
            // Show bottom panel
            document.getElementById('bottomPanel').style.display = 'block';
            document.querySelector('[data-panel="terminal"]').click();
        }
    }

    /**
     * Execute command in container terminal
     */
    async executeContainerCommand(projectId, command) {
        const output = document.getElementById('containerTerminalOutput');
        const input = document.getElementById('containerTerminalInput');

        if (!command.trim()) return;

        // Add command to output
        const cmdLine = document.createElement('div');
        cmdLine.className = 'terminal-line';
        cmdLine.innerHTML = `<span style="color: #00ff00">$</span> ${command}`;
        output.appendChild(cmdLine);

        // Execute
        const result = await this.executeInContainer(projectId, command);

        // Add result
        const resultLine = document.createElement('div');
        resultLine.className = 'terminal-line';
        resultLine.textContent = result?.result?.stdout || result?.result?.stderr || 'Command executed';
        output.appendChild(resultLine);

        output.scrollTop = output.scrollHeight;
        input.value = '';
    }

    /**
     * Open file in editor
     */
    async openFile(filePath) {
        // Implementation depends on your editor setup
        console.log('Opening file:', filePath);
    }

    /**
     * Open project folder in file explorer
     */
    openInFileExplorer(projectId) {
        // This would need backend support to open system file explorer
        this.showNotification('Opening file explorer...', 'info');
    }

    /**
     * Utility: Get file icon based on extension
     */
    getFileIcon(filename) {
        const ext = filename.split('.').pop().toLowerCase();
        const icons = {
            'py': '🐍',
            'js': '📜',
            'ts': '📘',
            'html': '🌐',
            'css': '🎨',
            'json': '📋',
            'md': '📝',
            'txt': '📄',
            'go': '🔵',
            'rs': '🦀',
            'java': '☕'
        };
        return icons[ext] || '📄';
    }

    /**
     * Utility: Format file size
     */
    formatFileSize(bytes) {
        if (!bytes) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
    }

    /**
     * Show notification
     */
    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.textContent = message;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.classList.add('show');
        }, 10);
        
        setTimeout(() => {
            notification.classList.remove('show');
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    }
}

// Global instance
let enhancedUI = null;

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    enhancedUI = new EnhancedUIManager('http://localhost:5123');
});
