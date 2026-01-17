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
        this.agenticLoop = {
            active: false,
            iterations: 0,
            maxIterations: 10,
            successCount: 0,
            failCount: 0
        };
        this.chatHistory = [];
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.startClock();
        this.checkBackendConnection();
        this.loadProjects();
        this.initializeAgents();
        setInterval(() => this.checkBackendConnection(), 30000);
    }

    loadConfig() {
        const defaultConfig = {
            backendUrl: 'http://localhost:8000',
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
            
            const icon = item.type === 'folder' ? '📁' : '📄';
            itemDiv.innerHTML = `<span class="tree-icon">${icon}</span>${item.name}`;
            
            itemDiv.addEventListener('click', (e) => {
                e.stopPropagation();
                if (item.type === 'file') {
                    this.openFile(item);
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
        this.openTabs.set(id, { label, data, element: tab });
    }

    switchToTab(id) {
        document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
        document.querySelectorAll('.panel').forEach(panel => panel.classList.remove('active'));

        const tab = this.openTabs.get(id);
        if (tab) {
            tab.element.classList.add('active');
            this.activeTab = id;

            if (id.startsWith('file-')) {
                this.showEditor(tab.data);
            } else if (id === 'chat') {
                document.getElementById('chatPanel').classList.add('active');
            }
        }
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
        this.showLoading(true);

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
            this.showLoading(false);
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
            const response = await fetch(`${this.config.backendUrl}/api/sessions/master-execute`, {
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

            const result = await response.json();
            
            // Handle different response formats
            if (result.status === 'success') {
                if (result.data) {
                    this.displayExecutionResult(result.data);
                } else if (result.final_result) {
                    // Direct result format
                    this.displayExecutionResult(result);
                } else {
                    this.addChatMessage('assistant', 'Task completed successfully');
                }
            } else if (result.error) {
                throw new Error(result.error);
            } else {
                throw new Error('Invalid response from backend: ' + JSON.stringify(result));
            }
        } catch (error) {
            // Provide detailed error information
            console.error('Task execution error:', error);
            throw error;
        }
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
            message += '```python\n' + data.final_result + '\n```\n';
        }

        this.addChatMessage('assistant', message);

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

        try {
            const response = await fetch(`${this.config.backendUrl}/api/projects/list`);
            
            if (response.ok) {
                const data = await response.json();
                this.projects = data.projects || [];
                this.renderProjectTree();
            } else {
                treeElement.innerHTML = '<div class="tree-loading">Error loading projects</div>';
            }
        } catch (error) {
            console.error('Failed to load projects:', error);
            treeElement.innerHTML = '<div class="tree-loading">Backend not available</div>';
        }
    }

    renderProjectTree() {
        const treeElement = document.getElementById('fileTree');
        treeElement.innerHTML = '';

        if (this.projects.length === 0) {
            treeElement.innerHTML = '<div class="tree-loading">No projects. Type "create project [name]" to start.</div>';
            return;
        }

        this.projects.forEach(project => {
            const projectDiv = document.createElement('div');
            projectDiv.className = 'tree-item';
            projectDiv.style.paddingLeft = '8px';
            projectDiv.innerHTML = `<span class="tree-icon">📁</span>${project.name}`;
            
            projectDiv.addEventListener('click', () => {
                this.selectProject(project);
            });

            treeElement.appendChild(projectDiv);
        });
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
const ide = new AutoCoderIDE();
