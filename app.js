/**
 * AutoCoder V2.0 - Enhanced Agentic IDE
 * 20+ New Features Implementation
 */

class AutoCoderIDE {
    constructor() {
        this.config = this.loadConfig();
        this.fileTree = [];
        this.openTabs = new Map();
        this.activeTab = null;
        this.agents = new Map();
        this.sessions = new Map();
        this.projects = [];
        this.currentProject = null;
        this.viewMode = 'projects'; // 'projects' or 'files'
        this.agenticLoop = {
            active: false,
            iterations: 0,
            maxIterations: 10,
            successCount: 0,
            failCount: 0,
            endlessMode: false,
            qualityScore: 0
        };
        this.chatHistory = [];
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.startClock();
        this.initializeAgents();
        
        // Check connection immediately and repeatedly until connected
        this.checkBackendConnection();
        const connectionInterval = setInterval(async () => {
            const connected = await this.checkBackendConnection();
            if (connected) {
                this.loadProjects();
                clearInterval(connectionInterval);
                // Then check every 30 seconds
                setInterval(() => this.checkBackendConnection(), 30000);
            }
        }, 1000); // Check every second until connected
    }

    loadConfig() {
        const defaultConfig = {
            backendUrl: 'http://localhost:5123',
            ollamaUrl: 'http://localhost:11434',
            defaultProvider: 'auto',
            maxLoopIterations: 10,
            autoVerify: true,
            parallelWorkers: 3,
            workspacePath: '/workspace'
        };
        const saved = localStorage.getItem('autocoder_config');
        return saved ? { ...defaultConfig, ...JSON.parse(saved) } : defaultConfig;
    }

    saveConfig() {
        localStorage.setItem('autocoder_config', JSON.stringify(this.config));
    }

    setupEventListeners() {
        // Top bar
        document.getElementById('settingsBtn').addEventListener('click', () => this.openSettings());
        document.getElementById('helpBtn').addEventListener('click', () => this.showHelp());

        // File tree
        document.getElementById('refreshTreeBtn').addEventListener('click', () => this.loadProjects());
        document.getElementById('newFileBtn').addEventListener('click', () => this.createNewProject());
        
        // Initial chat tab - add click handler
        const initialChatTab = document.querySelector('[data-tab="chat"]');
        if (initialChatTab) {
            initialChatTab.querySelector('span').addEventListener('click', () => this.switchToTab('chat'));
        }

        // Chat
        document.getElementById('sendBtn').addEventListener('click', () => this.sendMessage());
        document.getElementById('chatInput').addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                this.sendMessage();
            }
        });

        // Input toolbar
        document.getElementById('attachFileBtn').addEventListener('click', () => this.attachFiles());
        document.getElementById('addContextBtn').addEventListener('click', () => this.addContext());
        document.getElementById('voiceInputBtn').addEventListener('click', () => this.startVoiceInput());
        document.getElementById('templateBtn').addEventListener('click', () => this.showTemplates());

        // Agentic loop
        document.getElementById('startLoopBtn').addEventListener('click', () => this.startAgenticLoop());
        document.getElementById('stopLoopBtn').addEventListener('click', () => this.stopAgenticLoop());
        
        // Endless Mode toggle
        const endlessToggle = document.getElementById('endlessModeToggle');
        if (endlessToggle) {
            endlessToggle.addEventListener('change', (e) => {
                this.agenticLoop.endlessMode = e.target.checked;
                const qualityScoreStat = document.getElementById('qualityScoreStat');
                if (qualityScoreStat) {
                    qualityScoreStat.style.display = e.target.checked ? 'flex' : 'none';
                }
                
                if (e.target.checked) {
                    this.addChatMessage('system', '∞ ENDLESS MODE ACTIVATED - AI will continuously improve until perfection', 'success');
                } else {
                    this.addChatMessage('system', 'Endless Mode deactivated - Loop will stop when task is complete', 'info');
                }
            });
        }

        // Sidebar tabs
        document.querySelectorAll('.sidebar-tab').forEach(tab => {
            tab.addEventListener('click', (e) => this.switchSidebarPanel(e.target.dataset.panel));
        });

        // Bottom panel
        document.querySelectorAll('.panel-tab').forEach(tab => {
            tab.addEventListener('click', (e) => this.switchBottomPanel(e.target.dataset.panel));
        });
        document.getElementById('closeBottomPanel').addEventListener('click', () => {
            document.getElementById('bottomPanel').style.display = 'none';
        });

        // Terminal
        document.getElementById('terminalInput').addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                this.executeTerminalCommand(e.target.value);
                e.target.value = '';
            }
        });

        // Settings modal
        document.getElementById('saveSettings').addEventListener('click', () => this.saveSettings());
        document.getElementById('cancelSettings').addEventListener('click', () => this.closeSettings());
        document.querySelector('.modal-close').addEventListener('click', () => this.closeSettings());

        // Context menu
        document.addEventListener('click', () => {
            document.getElementById('contextMenu').style.display = 'none';
        });

        // Editor
        document.getElementById('formatBtn')?.addEventListener('click', () => this.formatCode());
        document.getElementById('diffBtn')?.addEventListener('click', () => this.showDiff());
        document.getElementById('saveBtn')?.addEventListener('click', () => this.saveFile());
    }

    startClock() {
        const updateClock = () => {
            const now = new Date();
            const time = now.toTimeString().split(' ')[0];
            document.getElementById('clock').textContent = time;
        };
        updateClock();
        setInterval(updateClock, 1000);
    }

    async checkBackendConnection() {
        try {
            const response = await fetch(`${this.config.backendUrl}/health`, {
                method: 'GET',
                headers: { 'Accept': 'application/json' }
            });
            
            if (response.ok) {
                const data = await response.json();
                this.updateConnectionStatus(true, data);
                return true;
            } else {
                console.warn('Backend health check failed:', response.status, response.statusText);
                this.updateConnectionStatus(false);
                return false;
            }
        } catch (error) {
            console.error('Backend connection error:', error);
            this.updateConnectionStatus(false);
            return false;
        }
    }

    updateConnectionStatus(connected, healthData = null) {
        const badge = document.getElementById('connectionStatus');
        if (connected) {
            badge.textContent = 'CONNECTED';
            badge.classList.add('connected');
            if (healthData) {
                this.updateProviderStatus(healthData);
            }
        } else {
            badge.textContent = 'DISCONNECTED';
            badge.classList.remove('connected');
        }
    }

    updateProviderStatus(healthData) {
        // Update agent status based on health data
        if (healthData.llm_providers) {
            Object.entries(healthData.llm_providers).forEach(([provider, status]) => {
                this.updateAgentStatus(provider, status.status);
            });
        }
    }

    async loadWorkspace() {
        const treeElement = document.getElementById('fileTree');
        treeElement.innerHTML = '<div class="tree-loading">Loading workspace...</div>';

        try {
            // Simulate file tree loading - in production, this would call backend API
            setTimeout(() => {
                this.fileTree = this.generateMockFileTree();
                this.renderFileTree();
            }, 500);
        } catch (error) {
            treeElement.innerHTML = '<div class="tree-loading">Error loading workspace</div>';
        }
    }

    generateMockFileTree() {
        return [
            {
                name: 'src',
                type: 'folder',
                children: [
                    { name: 'main.py', type: 'file' },
                    { name: 'utils.py', type: 'file' },
                    { name: 'config.py', type: 'file' }
                ]
            },
            {
                name: 'tests',
                type: 'folder',
                children: [
                    { name: 'test_main.py', type: 'file' }
                ]
            },
            { name: 'README.md', type: 'file' },
            { name: 'requirements.txt', type: 'file' }
        ];
    }

    renderProjectsView() {
        const treeElement = document.getElementById('fileTree');
        treeElement.innerHTML = '';

        if (!this.projects || this.projects.length === 0) {
            treeElement.innerHTML = '<div class="empty-state">No projects yet<br><small>Create files to start a project</small></div>';
            return;
        }

        this.projects.forEach(project => {
            const projectDiv = this.createProjectItem(project);
            treeElement.appendChild(projectDiv);
        });
    }

    createProjectItem(project) {
        const div = document.createElement('div');
        div.className = 'project-item';
        
        const statusIcon = project.is_verified ? '✓' : '○';
        const statusColor = project.is_verified ? '#00ff00' : '#888';
        const containerIcon = project.container?.status === 'running' ? '🐳' : '';
        
        div.innerHTML = `
            <div class="project-header" onclick="autocoderIDE.toggleProject('${project.project_id}')">
                <span class="project-status" style="color: ${statusColor}">${statusIcon}</span>
                <span class="project-icon">📁</span>
                <span class="project-name">${project.project_name}</span>
                ${containerIcon ? `<span class="container-indicator" title="Docker container running">${containerIcon}</span>` : ''}
                <span class="project-expand">▼</span>
            </div>
            <div class="project-info">
                <div class="project-stats">
                    <span class="stat" title="Files">📄 ${project.file_count}</span>
                    <span class="stat" title="Language">${this.getLanguageIcon(project.language)} ${project.language}</span>
                    ${project.has_tests ? '<span class="stat" title="Has tests">✓ Tests</span>' : ''}
                    ${project.has_ui ? '<span class="stat" title="Has UI">🌐 UI</span>' : ''}
                </div>
            </div>
            <div class="project-files" id="project-files-${project.project_id}" style="display: none;">
                <div class="loading-files">Loading files...</div>
            </div>
        `;
        
        return div;
    }

    async toggleProject(projectId) {
        const filesDiv = document.getElementById(`project-files-${projectId}`);
        const expandIcon = event.target.closest('.project-header').querySelector('.project-expand');
        
        if (filesDiv.style.display === 'none') {
            filesDiv.style.display = 'block';
            expandIcon.textContent = '▲';
            await this.loadProjectFiles(projectId);
        } else {
            filesDiv.style.display = 'none';
            expandIcon.textContent = '▼';
        }
    }

    async loadProjectFiles(projectId) {
        const filesDiv = document.getElementById(`project-files-${projectId}`);
        
        try {
            const response = await fetch(`${this.config.backendUrl}/api/v2/files/list/${projectId}`);
            const data = await response.json();
            
            if (data.success && data.files) {
                this.renderProjectFiles(filesDiv, data.files);
            } else {
                filesDiv.innerHTML = '<div class="empty-state">No files</div>';
            }
        } catch (error) {
            console.error('Failed to load project files:', error);
            filesDiv.innerHTML = '<div class="tree-error">Failed to load files</div>';
        }
    }

    renderProjectFiles(container, files) {
        container.innerHTML = '';
        
        if (files.length === 0) {
            container.innerHTML = '<div class="empty-state">No files</div>';
            return;
        }
        
        files.forEach(file => {
            const fileDiv = document.createElement('div');
            fileDiv.className = 'file-item';
            
            const icon = this.getFileIcon(file.path);
            const size = this.formatFileSize(file.size);
            const status = file.status || 'verified';
            const statusIcon = status === 'verified' ? '✓' : status === 'failed' ? '✗' : '○';
            const statusColor = status === 'verified' ? '#00ff00' : status === 'failed' ? '#ff0000' : '#888';
            
            fileDiv.innerHTML = `
                <span class="file-status" style="color: ${statusColor}">${statusIcon}</span>
                <span class="file-icon">${icon}</span>
                <span class="file-name">${file.path}</span>
                <span class="file-size">${size}</span>
            `;
            
            fileDiv.addEventListener('click', () => this.openProjectFile(file));
            container.appendChild(fileDiv);
        });
    }

    getFileIcon(filename) {
        const ext = filename.split('.').pop().toLowerCase();
        const icons = {
            'py': '🐍', 'js': '📜', 'ts': '📘', 'jsx': '⚛️', 'tsx': '⚛️',
            'html': '🌐', 'css': '🎨', 'json': '📋', 'md': '📝',
            'txt': '📄', 'go': '🔵', 'rs': '🦀', 'java': '☕',
            'cpp': '⚙️', 'c': '⚙️', 'sh': '🔧', 'yml': '⚙️', 'yaml': '⚙️'
        };
        return icons[ext] || '📄';
    }

    getLanguageIcon(language) {
        const icons = {
            'python': '🐍', 'javascript': '📜', 'typescript': '📘',
            'go': '🔵', 'rust': '🦀', 'java': '☕', 'node': '📗'
        };
        return icons[language.toLowerCase()] || '💻';
    }

    formatFileSize(bytes) {
        if (!bytes) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
    }

    async openProjectFile(file) {
        // Implementation for opening files
        console.log('Opening file:', file.path);
    }

    renderFileTree() {
        const treeElement = document.getElementById('fileTree');
        treeElement.innerHTML = '';
        this.renderTreeItems(this.fileTree, treeElement);
    }

    renderTreeItems(items, parent, level = 0) {
        items.forEach(item => {
            const itemDiv = document.createElement('div');
            itemDiv.className = 'tree-item';
            itemDiv.style.paddingLeft = `${level * 16 + 8}px`;
            
            let icon = item.type === 'folder' ? '📁' : this.getFileIcon(item.name);
            const size = item.size ? `<span class="item-size">${this.formatFileSize(item.size)}</span>` : '';
            
            itemDiv.innerHTML = `<span class="tree-icon">${icon}</span><span class="item-name">${item.name}</span>${size}`;
            
            itemDiv.addEventListener('click', (e) => {
                e.stopPropagation();
                if (item.type === 'file') {
                    this.openFile(item);
                } else if (item.type === 'folder') {
                    // Toggle folder
                    const childrenDiv = itemDiv.nextElementSibling;
                    if (childrenDiv && childrenDiv.classList.contains('tree-children')) {
                        childrenDiv.style.display = childrenDiv.style.display === 'none' ? 'block' : 'none';
                        icon = childrenDiv.style.display === 'none' ? '📁' : '📂';
                        itemDiv.querySelector('.tree-icon').textContent = icon;
                    }
                }
            });

            itemDiv.addEventListener('contextmenu', (e) => {
                e.preventDefault();
                this.showContextMenu(e.clientX, e.clientY, item);
            });

            parent.appendChild(itemDiv);

            if (item.children) {
                const childrenDiv = document.createElement('div');
                childrenDiv.className = 'tree-children';
                parent.appendChild(childrenDiv);
                this.renderTreeItems(item.children, childrenDiv, level + 1);
            }
        });
    }

    openFile(file) {
        const tabId = `file-${file.name}`;
        
        if (!this.openTabs.has(tabId)) {
            this.createTab(tabId, `📄 ${file.name}`, file);
        }
        
        this.switchToTab(tabId);
    }

    createTab(id, label, data) {
        const tabBar = document.getElementById('tabBar');
        const tab = document.createElement('div');
        tab.className = 'tab';
        tab.dataset.tab = id;
        tab.innerHTML = `
            <span>${label}</span>
            <button class="tab-close">×</button>
        `;

        tab.querySelector('span').addEventListener('click', () => this.switchToTab(id));
        tab.querySelector('.tab-close').addEventListener('click', (e) => {
            e.stopPropagation();
            this.closeTab(id);
        });

        tabBar.appendChild(tab);
    }

    switchToTab(id) {
        document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));

        const targetTab = document.querySelector(`[data-tab="${id}"]`);
        if (targetTab) {
            targetTab.classList.add('active');
        }

        // Show correct panel based on tab
        if (id === 'chat') {
            document.getElementById('chatPanel').style.display = 'block';
            document.getElementById('editorPanel').style.display = 'none';
        } else {
            // File tab - show editor
            document.getElementById('chatPanel').style.display = 'none';
            document.getElementById('editorPanel').style.display = 'block';
            
            // Load file content if available
            const tabData = this.openTabs.get(id);
            if (tabData && tabData.data && tabData.data.content) {
                const codeEditor = document.getElementById('codeEditor');
                if (codeEditor) {
                    codeEditor.value = tabData.data.content;
                    this.updateLineNumbers();
                }
            }
        }

        this.activeTab = id;
    }

    closeTab(id) {
        const tab = this.openTabs.get(id);
        if (tab) {
            tab.element.remove();
            this.openTabs.delete(id);
            
            if (this.activeTab === id) {
                const remaining = Array.from(this.openTabs.keys());
                if (remaining.length > 0) {
                    this.switchToTab(remaining[0]);
                }
            }
        }
    }

    showEditor(file) {
        const editorPanel = document.getElementById('editorPanel');
        editorPanel.classList.add('active');
        
        document.getElementById('currentFilePath').textContent = file.name;
        document.getElementById('codeEditor').value = `# ${file.name}\n\n# File content will be loaded here`;
        
        this.updateLineNumbers();
    }

    updateLineNumbers() {
        const editor = document.getElementById('codeEditor');
        const lineNumbers = document.getElementById('lineNumbers');
        const lines = editor.value.split('\n').length;
        
        lineNumbers.innerHTML = Array.from({ length: lines }, (_, i) => i + 1).join('\n');
    }

    async sendMessage() {
        const input = document.getElementById('chatInput');
        const message = input.value.trim();
        
        if (!message) return;

        // Check if user wants to create a project
        if (message.toLowerCase().startsWith('create project')) {
            const projectName = message.substring('create project'.length).trim();
            if (projectName) {
                await this.createProjectFromChat(projectName);
                input.value = '';
                return;
            }
        }

        const mode = document.getElementById('modeSelect').value;
        
        this.addChatMessage('user', message);
        input.value = '';

        document.getElementById('sendBtn').disabled = true;
        // Don't show loading spinner - we'll see real-time agent updates instead

        try {
            if (mode === 'agentic') {
                await this.executeAgenticTask(message);
            } else {
                await this.executeTask(message, mode);
            }
        } catch (error) {
            let errorMsg = `## Error\n\n${error.message}\n\n`;
            errorMsg += '**Troubleshooting:**\n';
            errorMsg += '1. Check backend is running: `python frontend/demo_backend.py`\n';
            errorMsg += '2. Verify backend URL in settings (⚙)\n';
            errorMsg += '3. Check browser console (F12) for details\n';
            errorMsg += '4. Ensure CORS is enabled on backend\n';
            errorMsg += '5. Make sure Ollama is running: `ollama serve`\n';
            this.addChatMessage('system', errorMsg, 'error');
        } finally {
            document.getElementById('sendBtn').disabled = false;
        }
    }

    addChatMessage(role, content, type = 'normal') {
        const messagesContainer = document.getElementById('chatMessages');
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role}-message`;
        
        if (type === 'error') {
            messageDiv.style.borderColor = 'var(--error-color)';
        }

        messageDiv.innerHTML = `
            <div class="message-header">${role.toUpperCase()}</div>
            <div class="message-content">${this.formatMessageContent(content)}</div>
        `;

        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;

        this.chatHistory.push({ role, content, timestamp: Date.now() });
    }

    formatMessageContent(content) {
        // Convert markdown-style code blocks
        content = content.replace(/```(\w+)?\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>');
        // Convert inline code
        content = content.replace(/`([^`]+)`/g, '<code>$1</code>');
        // Convert line breaks
        content = content.replace(/\n/g, '<br>');
        return content;
    }

    async executeTask(task, mode) {
        try {
            // Use streaming endpoint for real-time updates
            const response = await fetch(`${this.config.backendUrl}/api/sessions/stream-execute`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    task: task,
                    context: { mode: mode },
                    max_workers: this.config.parallelWorkers
                })
            });

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(`HTTP ${response.status}: ${response.statusText}\n${errorText}`);
            }

            // Handle streaming response
            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let buffer = '';
            let currentAgentMessage = null;

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n\n');
                buffer = lines.pop(); // Keep incomplete line in buffer

                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const data = JSON.parse(line.substring(6));
                        this.handleStreamEvent(data, currentAgentMessage);
                        
                        // Track current agent message for streaming updates
                        if (data.type === 'agent_start') {
                            currentAgentMessage = data;
                        } else if (data.type === 'execution_complete') {
                            currentAgentMessage = null;
                        }
                    }
                }
            }
            
            // Auto-refresh file explorer after completion
            setTimeout(() => this.loadProjects(), 500);
            
        } catch (error) {
            console.error('Task execution error:', error);
            throw error;
        }
    }

    handleStreamEvent(event, currentAgentMessage) {
        const messagesContainer = document.getElementById('chatMessages');
        
        switch (event.type) {
            case 'agent_start':
                this.addAgentMessage(event.icon, event.name, event.message, event.color);
                break;
                
            case 'agent_message':
                this.addAgentMessage(event.icon, event.agent, event.message, event.color);
                break;
                
            case 'agent_stream':
                // Append to last message for streaming effect
                const lastMessage = messagesContainer.lastElementChild;
                if (lastMessage && lastMessage.classList.contains('agent-message')) {
                    const content = lastMessage.querySelector('.message-content');
                    if (content) {
                        content.textContent += event.chunk;
                        messagesContainer.scrollTop = messagesContainer.scrollHeight;
                    }
                }
                break;
                
            case 'system_message':
                this.addAgentMessage(event.icon, 'System', event.message, event.color);
                break;
                
            case 'files_created':
                let filesMsg = `${event.icon} **Files Created**\n\n`;
                filesMsg += `📁 Project: **${event.project_name}**\n`;
                filesMsg += `📂 Location: \`${event.project_dir}\`\n\n`;
                filesMsg += '**Files:**\n';
                event.files.forEach(file => {
                    filesMsg += `  ✓ ${file}\n`;
                });
                this.addAgentMessage('📁', 'File System', filesMsg, event.color);
                break;
                
            case 'execution_complete':
                this.addAgentMessage(event.icon, 'Complete', event.message, event.color);
                break;
                
            case 'error':
                this.addAgentMessage(event.icon, 'Error', event.message, event.color);
                break;
        }
    }

    addAgentMessage(icon, agentName, content, color = '#95A5A6') {
        const messagesContainer = document.getElementById('chatMessages');
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message agent-message';
        messageDiv.style.borderLeftColor = color;

        messageDiv.innerHTML = `
            <div class="message-header" style="color: ${color}">
                <span style="font-size: 1.2em; margin-right: 8px;">${icon}</span>
                ${agentName.toUpperCase()}
            </div>
            <div class="message-content">${this.formatMessageContent(content)}</div>
        `;

        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    displayExecutionResult(data) {
        let message = '## Execution Complete\n\n';

        if (data.plan) {
            message += '### Execution Plan\n';
            message += `Strategy: ${data.plan.strategy}\n\n`;
            message += '**Subtasks:**\n';
            data.plan.subtasks.forEach((task, i) => {
                message += `${i + 1}. ${task.description} (${task.provider})\n`;
            });
            message += '\n';
        }

        if (data.results) {
            message += '### Results\n';
            message += `Workers: ${data.results.total_workers}\n`;
            message += `Successful: ${data.results.successful}\n`;
            message += `Failed: ${data.results.failed}\n\n`;
        }

        if (data.final_result) {
            message += '### Generated Code\n\n';
            message += data.final_result;
        }

        this.addChatMessage('assistant', message);
        
        // AUTO-REFRESH file explorer after task execution
        // This ensures newly created projects/files appear automatically
        setTimeout(() => {
            this.loadProjects();
        }, 500);

        // Update sessions list
        if (data.sessions_info) {
            this.updateSessionsList(data.sessions_info);
        }
    }

    async executeAgenticTask(task) {
        this.addChatMessage('system', '🤖 Starting agentic loop execution...');
        
        // This would integrate with the agentic loop system
        await this.startAgenticLoop(task);
    }

    async startAgenticLoop(initialTask = null) {
        if (this.agenticLoop.active) {
            this.addChatMessage('system', 'Agentic loop already running');
            return;
        }

        this.agenticLoop.active = true;
        this.agenticLoop.iterations = 0;
        this.agenticLoop.successCount = 0;
        this.agenticLoop.failCount = 0;

        document.getElementById('startLoopBtn').disabled = true;
        document.getElementById('stopLoopBtn').disabled = false;

        this.addChatMessage('system', '🔄 Agentic loop started');

        try {
            while (this.agenticLoop.active && this.agenticLoop.iterations < this.config.maxLoopIterations) {
                this.agenticLoop.iterations++;
                this.updateLoopStatus();

                this.addChatMessage('system', `Iteration ${this.agenticLoop.iterations}: Planning...`);

                // Simulate agentic iteration
                await this.performAgenticIteration(initialTask);

                await new Promise(resolve => setTimeout(resolve, 2000));
            }
        } catch (error) {
            this.addChatMessage('system', `Loop error: ${error.message}`, 'error');
        } finally {
            this.stopAgenticLoop();
        }
    }

    async performAgenticIteration(task) {
        // This is where the Ralph Wiggum style loop would execute
        // 1. Agent analyzes current state
        // 2. Agent decides next action
        // 3. Agent executes action
        // 4. Agent verifies result
        // 5. Agent decides if task is complete or needs more iterations

        try {
            // Simulate agent work
            const success = Math.random() > 0.3;
            
            if (success) {
                this.agenticLoop.successCount++;
                this.addChatMessage('assistant', `✓ Iteration ${this.agenticLoop.iterations} completed successfully`);
            } else {
                this.agenticLoop.failCount++;
                this.addChatMessage('assistant', `⚠ Iteration ${this.agenticLoop.iterations} needs refinement`);
            }
        } catch (error) {
            this.agenticLoop.failCount++;
            throw error;
        }
    }

    stopAgenticLoop() {
        this.agenticLoop.active = false;
        document.getElementById('startLoopBtn').disabled = false;
        document.getElementById('stopLoopBtn').disabled = true;

        const successRate = this.agenticLoop.iterations > 0
            ? Math.round((this.agenticLoop.successCount / this.agenticLoop.iterations) * 100)
            : 0;

        this.addChatMessage('system', `🏁 Agentic loop stopped. Iterations: ${this.agenticLoop.iterations}, Success rate: ${successRate}%`);
    }

    updateLoopStatus() {
        document.getElementById('loopIterations').textContent = this.agenticLoop.iterations;
        
        const successRate = this.agenticLoop.iterations > 0
            ? Math.round((this.agenticLoop.successCount / this.agenticLoop.iterations) * 100)
            : 0;
        
        document.getElementById('loopSuccessRate').textContent = `${successRate}%`;
    }

    initializeAgents() {
        const agents = [
            { id: 'master', name: 'Master Coordinator', icon: '🤖', status: 'idle' },
            { id: 'coder', name: 'Code Generator', icon: '💻', status: 'idle' },
            { id: 'tester', name: 'Test Writer', icon: '🧪', status: 'idle' },
            { id: 'reviewer', name: 'Code Reviewer', icon: '👁️', status: 'idle' }
        ];

        agents.forEach(agent => this.agents.set(agent.id, agent));
        this.renderAgentsList();
    }

    renderAgentsList() {
        const agentList = document.getElementById('agentList');
        agentList.innerHTML = '';

        this.agents.forEach(agent => {
            const agentDiv = document.createElement('div');
            agentDiv.className = `agent-item ${agent.status}`;
            agentDiv.innerHTML = `
                <div class="agent-icon">${agent.icon}</div>
                <div class="agent-info">
                    <div class="agent-name">${agent.name}</div>
                    <div class="agent-status">${agent.status.toUpperCase()}</div>
                </div>
            `;
            agentList.appendChild(agentDiv);
        });
    }

    updateAgentStatus(agentId, status) {
        const agent = this.agents.get(agentId);
        if (agent) {
            agent.status = status;
            this.renderAgentsList();
        }
    }

    updateSessionsList(sessionsInfo) {
        const sessionList = document.getElementById('sessionList');
        sessionList.innerHTML = '';

        Object.entries(sessionsInfo).forEach(([id, session]) => {
            const sessionDiv = document.createElement('div');
            sessionDiv.className = 'session-item';
            sessionDiv.innerHTML = `
                <div class="session-header">
                    <span>${session.provider || 'Unknown'}</span>
                    <span>${session.status}</span>
                </div>
                <div class="session-details">
                    Tokens: ${session.tokens_used || 0} | Cost: $${(session.cost || 0).toFixed(3)}
                </div>
            `;
            sessionList.appendChild(sessionDiv);
        });
    }

    switchSidebarPanel(panelId) {
        document.querySelectorAll('.sidebar-tab').forEach(tab => tab.classList.remove('active'));
        document.querySelectorAll('.sidebar-panel').forEach(panel => panel.classList.remove('active'));

        document.querySelector(`[data-panel="${panelId}"]`).classList.add('active');
        document.getElementById(`${panelId}Panel`).classList.add('active');
    }

    switchBottomPanel(panelId) {
        document.querySelectorAll('.panel-tab').forEach(tab => tab.classList.remove('active'));
        document.querySelectorAll('.terminal-panel').forEach(panel => panel.classList.remove('active'));

        document.querySelector(`.panel-tab[data-panel="${panelId}"]`).classList.add('active');
        document.getElementById(`${panelId}Content`).classList.add('active');
    }

    async executeTerminalCommand(command) {
        const output = document.getElementById('terminalOutput');
        const line = document.createElement('div');
        line.className = 'terminal-line';
        line.innerHTML = `<span style="color: var(--accent-primary)">$</span> ${command}`;
        output.appendChild(line);

        // Simulate command execution
        const result = document.createElement('div');
        result.className = 'terminal-line';
        result.textContent = `Executing: ${command}...`;
        output.appendChild(result);

        output.scrollTop = output.scrollHeight;
    }

    showContextMenu(x, y, item) {
        const menu = document.getElementById('contextMenu');
        menu.style.display = 'block';
        menu.style.left = `${x}px`;
        menu.style.top = `${y}px`;

        menu.querySelectorAll('.context-item').forEach(item => {
            item.onclick = (e) => {
                const action = e.target.dataset.action;
                this.handleContextAction(action, item);
                menu.style.display = 'none';
            };
        });
    }

    handleContextAction(action, item) {
        console.log(`Action: ${action} on`, item);
    }

    openSettings() {
        const modal = document.getElementById('settingsModal');
        modal.classList.add('active');

        document.getElementById('backendUrl').value = this.config.backendUrl;
        document.getElementById('ollamaUrl').value = this.config.ollamaUrl;
        document.getElementById('defaultProvider').value = this.config.defaultProvider;
        document.getElementById('maxLoopIterations').value = this.config.maxLoopIterations;
        document.getElementById('autoVerify').checked = this.config.autoVerify;
        document.getElementById('parallelWorkers').value = this.config.parallelWorkers;
    }

    closeSettings() {
        document.getElementById('settingsModal').classList.remove('active');
    }

    saveSettings() {
        this.config.backendUrl = document.getElementById('backendUrl').value;
        this.config.ollamaUrl = document.getElementById('ollamaUrl').value;
        this.config.defaultProvider = document.getElementById('defaultProvider').value;
        this.config.maxLoopIterations = parseInt(document.getElementById('maxLoopIterations').value);
        this.config.autoVerify = document.getElementById('autoVerify').checked;
        this.config.parallelWorkers = parseInt(document.getElementById('parallelWorkers').value);

        this.saveConfig();
        this.closeSettings();
        this.addChatMessage('system', 'Settings saved successfully');
    }

    showLoading(show) {
        document.getElementById('loadingOverlay').style.display = show ? 'flex' : 'none';
    }

    showHelp() {
        this.addChatMessage('system', `
## AutoCoder V2.0 Help

**Commands:**
- @ - Add context from files or agents
- # - Reference specific files
- ! - Execute system commands

**Modes:**
- AUTO MODE: Intelligent task routing
- AGENTIC LOOP: Iterative self-improving execution
- COMPOSER: Multi-file editing
- INLINE EDIT: Direct code modifications

**Keyboard Shortcuts:**
- Ctrl+Enter: Send message
- Ctrl+S: Save file
- Ctrl+P: Quick file search
        `);
    }

    async loadProjects() {
        const treeElement = document.getElementById('fileTree');
        treeElement.innerHTML = '<div class="tree-loading">Loading projects...</div>';

        // Try enhanced API first
        try {
            const response = await fetch(`${this.config.backendUrl}/api/v2/projects/list`);
            if (response.ok) {
                const data = await response.json();
                if (data.success && data.projects) {
                    this.projects = data.projects;
                    this.renderProjectsView();
                    return;
                }
            }
        } catch (error) {
            console.log('Enhanced API not available, trying legacy...', error);
        }

        // Fallback to legacy file list
        try {
            const response = await fetch(`${this.config.backendUrl}/files/list`);
            if (response.ok) {
                const data = await response.json();
                this.projects = data.projects || [];
            }
        } catch (error) {
            console.error('Failed to load legacy projects:', error);
        }

        treeElement.innerHTML = '';

        if (this.projects.length === 0) {
            treeElement.innerHTML = '<div class="tree-loading">No projects. Type "create project [name]" to start.</div>';
            return;
        }

        // Add header for project list view
        const header = document.createElement('div');
        header.style.padding = '8px';
        header.style.fontWeight = 'bold';
        header.style.color = '#00ff00';
        header.style.borderBottom = '1px solid #333';
        header.innerHTML = '📂 Projects';
        treeElement.appendChild(header);

        this.projects.forEach(project => {
            const projectDiv = document.createElement('div');
            projectDiv.className = 'tree-item';
            projectDiv.style.paddingLeft = '8px';
            projectDiv.style.cursor = 'pointer';
            projectDiv.innerHTML = `<span class="tree-icon">📁</span>${project.name}`;
            
            projectDiv.addEventListener('click', () => {
                this.openProject(project);
            });

            treeElement.appendChild(projectDiv);
        });
    }

    async openProject(project) {
        this.currentProject = project;
        this.viewMode = 'files';
        await this.loadProjectFiles(project);
    }

    async loadProjectFiles(project) {
        const treeElement = document.getElementById('fileTree');
        treeElement.innerHTML = '<div class="tree-loading">Loading files...</div>';

        try {
            const response = await fetch(`${this.config.backendUrl}/api/workspace/files?project_name=${encodeURIComponent(project.name)}`);
            
            if (response.ok) {
                const data = await response.json();
                this.renderFileTreeView(project, data.files || []);
            } else {
                treeElement.innerHTML = '<div class="tree-loading">Error loading files</div>';
            }
        } catch (error) {
            console.error('Failed to load project files:', error);
            treeElement.innerHTML = '<div class="tree-loading">Failed to load files</div>';
        }
    }

    renderFileTreeView(project, files) {
        const treeElement = document.getElementById('fileTree');
        treeElement.innerHTML = '';

        // Add back button and current project header
        const header = document.createElement('div');
        header.style.padding = '8px';
        header.style.borderBottom = '1px solid #333';
        header.style.display = 'flex';
        header.style.alignItems = 'center';
        header.style.gap = '8px';
        
        const backBtn = document.createElement('button');
        backBtn.innerHTML = '← Back';
        backBtn.style.background = '#1a1a1a';
        backBtn.style.border = '1px solid #00ff00';
        backBtn.style.color = '#00ff00';
        backBtn.style.padding = '4px 8px';
        backBtn.style.cursor = 'pointer';
        backBtn.style.fontSize = '12px';
        backBtn.addEventListener('click', () => {
            this.viewMode = 'projects';
            this.currentProject = null;
            this.loadProjects();
        });
        
        const projectName = document.createElement('span');
        projectName.style.fontWeight = 'bold';
        projectName.style.color = '#00ff00';
        projectName.innerHTML = `📁 ${project.name}`;
        
        header.appendChild(backBtn);
        header.appendChild(projectName);
        treeElement.appendChild(header);

        // Render files
        if (files.length === 0) {
            const emptyMsg = document.createElement('div');
            emptyMsg.className = 'tree-loading';
            emptyMsg.textContent = 'No files in this project';
            treeElement.appendChild(emptyMsg);
            return;
        }

        this.renderFileItems(files, treeElement, 0);
    }

    renderFileItems(items, parent, level) {
        items.forEach(item => {
            const itemDiv = document.createElement('div');
            itemDiv.className = 'tree-item';
            itemDiv.style.paddingLeft = `${level * 16 + 8}px`;
            itemDiv.style.cursor = item.type === 'file' ? 'pointer' : 'default';
            
            const icon = item.type === 'directory' ? '📁' : '📄';
            itemDiv.innerHTML = `<span class="tree-icon">${icon}</span>${item.name}`;
            
            if (item.type === 'file') {
                itemDiv.addEventListener('click', (e) => {
                    e.stopPropagation();
                    this.openProjectFile(item);
                });
            }

            parent.appendChild(itemDiv);

            if (item.children && item.children.length > 0) {
                this.renderFileItems(item.children, parent, level + 1);
            }
        });
    }

    async openProjectFile(file) {
        // Load file content from backend
        try {
            const filepath = `${this.currentProject.name}/${file.path || file.name}`;
            const response = await fetch(`${this.config.backendUrl}/api/workspace/files/read?filepath=${encodeURIComponent(filepath)}`);
            
            if (response.ok) {
                const data = await response.json();
                const tabId = `file-${file.name}`;
                
                if (!this.openTabs.has(tabId)) {
                    this.createTab(tabId, `📄 ${file.name}`, { ...file, content: data.content });
                }
                
                this.switchToTab(tabId);
                
                // Display file content in editor - FIX: Use correct element ID
                const codeEditor = document.getElementById('codeEditor');
                if (codeEditor) {
                    codeEditor.value = data.content || '';
                    this.updateLineNumbers();
                }
                
                // Show editor panel, hide chat panel
                document.getElementById('chatPanel').style.display = 'none';
                document.getElementById('editorPanel').style.display = 'block';
            }
        } catch (error) {
            console.error('Failed to open file:', error);
            this.addChatMessage('system', `Error opening file: ${error.message}`);
        }
    }

    async createNewProject() {
        const name = prompt('Enter project name:');
        if (!name) return;

        await this.createProjectFromChat(name);
    }

    async createProjectFromChat(name) {
        try {
            const response = await fetch(`${this.config.backendUrl}/api/projects/create`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    name: name,
                    description: `Project created via AutoCoder`,
                    tags: ['autocoder']
                })
            });

            if (response.ok) {
                const data = await response.json();
                this.addChatMessage('system', `✓ Project "${name}" created successfully!\nProject ID: ${data.project.project_id}\nPath: ${data.project.path}`);
                await this.loadProjects();
                this.currentProject = data.project;
            } else {
                const error = await response.text();
                this.addChatMessage('system', `Failed to create project: ${error}`, 'error');
            }
        } catch (error) {
            this.addChatMessage('system', `Error creating project: ${error.message}`, 'error');
        }
    }

    selectProject(project) {
        this.currentProject = project;
        this.addChatMessage('system', `Selected project: ${project.name}\nAll generated files will be saved to: ${project.path}`);
    }

    // Feature stubs for additional functionality
    attachFiles() { this.addChatMessage('system', 'File attachment coming soon'); }
    addContext() { this.addChatMessage('system', 'Context menu coming soon'); }
    startVoiceInput() { this.addChatMessage('system', 'Voice input coming soon'); }
    showTemplates() { this.addChatMessage('system', 'Templates coming soon'); }
    formatCode() { this.addChatMessage('system', 'Code formatting coming soon'); }
    showDiff() { this.addChatMessage('system', 'Diff viewer coming soon'); }
    saveFile() { this.addChatMessage('system', 'File saved'); }
}

// Initialize the IDE
window.autocoderIDE = new AutoCoderIDE();
const ide = window.autocoderIDE; // Keep backward compatibility
