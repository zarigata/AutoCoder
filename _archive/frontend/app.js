// Configuration
let config = {
    backendUrl: 'http://localhost:8000',
    ollamaUrl: 'http://localhost:11434',
    ollamaModel: 'qwen2.5-coder:7b',
    ollamaTimeout: 300,
    claudeKey: '',
    claudeModel: 'claude-3-5-sonnet-20240620',
    geminiKey: '',
    geminiModel: 'gemini-1.5-flash',
    openaiKey: '',
    openaiModel: 'gpt-4-turbo-preview',
    ragEnabled: true,
    ragVectorDb: 'chromadb',
    ragEmbedding: 'sentence-transformers/all-MiniLM-L6-v2',
    ragTopK: 5,
    agentParallel: true,
    agentMaxParallel: 3,
    agentMaxIterations: 50,
    agentTimeout: 600
};

// State
let currentExecution = null;
let ws = null;
let projects = [];
let agents = [];

// Load config from localStorage
function loadConfig() {
    const saved = localStorage.getItem('autocoder_config');
    if (saved) {
        config = { ...config, ...JSON.parse(saved) };
        applyConfigToUI();
    }
}

// Save config to localStorage
function saveConfig() {
    localStorage.setItem('autocoder_config', JSON.stringify(config));
    log('CONFIG SAVED', 'success');
}

// Apply config to UI
function applyConfigToUI() {
    document.getElementById('ollama-url').value = config.ollamaUrl;
    document.getElementById('ollama-model').value = config.ollamaModel;
    document.getElementById('ollama-timeout').value = config.ollamaTimeout;
    document.getElementById('claude-key').value = config.claudeKey;
    document.getElementById('claude-model').value = config.claudeModel;
    document.getElementById('gemini-key').value = config.geminiKey;
    document.getElementById('gemini-model').value = config.geminiModel;
    document.getElementById('openai-key').value = config.openaiKey;
    document.getElementById('openai-model').value = config.openaiModel;
    document.getElementById('rag-enabled').checked = config.ragEnabled;
    document.getElementById('rag-vectordb').value = config.ragVectorDb;
    document.getElementById('rag-embedding').value = config.ragEmbedding;
    document.getElementById('rag-topk').value = config.ragTopK;
    document.getElementById('agent-parallel').checked = config.agentParallel;
    document.getElementById('agent-max-parallel').value = config.agentMaxParallel;
    document.getElementById('agent-max-iterations').value = config.agentMaxIterations;
    document.getElementById('agent-timeout').value = config.agentTimeout;
    document.getElementById('backend-url').value = config.backendUrl;
}

// Logging
function log(message, type = 'info') {
    const timestamp = new Date().toISOString().substring(11, 19);
    const logEntry = `[${timestamp}] ${message}`;
    
    const logsOutput = document.getElementById('logs-output');
    const logDiv = document.createElement('div');
    logDiv.className = `log-entry ${type}`;
    logDiv.textContent = logEntry;
    logsOutput.appendChild(logDiv);
    logsOutput.scrollTop = logsOutput.scrollHeight;
    
    console.log(logEntry);
}

// Navigation
function setupNavigation() {
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const page = btn.dataset.page;
            
            document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
            document.getElementById(`page-${page}`).classList.add('active');
            
            log(`NAVIGATED TO ${page.toUpperCase()}`, 'info');
        });
    });
}

// Status checking
async function checkStatus() {
    try {
        const response = await fetch(`${config.backendUrl}/health`);
        const data = await response.json();
        
        document.getElementById('status-backend').textContent = 'ONLINE';
        document.getElementById('status-backend').classList.add('online');
        document.getElementById('connectionStatus').textContent = 'CONNECTED';
        document.getElementById('connectionStatus').classList.add('connected');
        document.getElementById('connectionStatus').classList.remove('disconnected');
        
        const llmProviders = data.llm_providers || {};
        updateProviderStatus('ollama', llmProviders.ollama);
        updateProviderStatus('claude', llmProviders.claude);
        updateProviderStatus('gemini', llmProviders.gemini);
        
        const ragStatus = data.rag_enabled ? 'ENABLED' : 'DISABLED';
        document.getElementById('status-rag').textContent = ragStatus;
        document.getElementById('status-rag').classList.toggle('online', data.rag_enabled);
        
        log('BACKEND CONNECTION ESTABLISHED', 'success');
        
        await loadAvailableModels();
        
    } catch (error) {
        document.getElementById('status-backend').textContent = 'OFFLINE';
        document.getElementById('status-backend').classList.remove('online');
        document.getElementById('connectionStatus').textContent = 'DISCONNECTED';
        document.getElementById('connectionStatus').classList.remove('connected');
        document.getElementById('connectionStatus').classList.add('disconnected');
        
        log(`BACKEND CONNECTION FAILED: ${error.message}`, 'error');
    }
}

function updateProviderStatus(provider, isHealthy) {
    const statusEl = document.getElementById(`status-${provider}`);
    if (statusEl) {
        statusEl.textContent = isHealthy ? 'ONLINE' : 'OFFLINE';
        statusEl.classList.toggle('online', isHealthy);
        statusEl.classList.remove('unknown');
    }
}

// Load available models
async function loadAvailableModels() {
    try {
        const response = await fetch(`${config.backendUrl}/api/models`);
        const data = await response.json();
        
        const modelSelect = document.getElementById('model-select');
        modelSelect.innerHTML = '<option value="auto">AUTO SELECT</option>';
        
        for (const [provider, models] of Object.entries(data.models)) {
            if (models && models.length > 0) {
                const optgroup = document.createElement('optgroup');
                optgroup.label = provider.toUpperCase();
                
                models.forEach(model => {
                    const option = document.createElement('option');
                    option.value = `${provider}:${model}`;
                    option.textContent = model;
                    optgroup.appendChild(option);
                });
                
                modelSelect.appendChild(optgroup);
            }
        }
        
        log('MODELS LOADED', 'success');
    } catch (error) {
        log(`FAILED TO LOAD MODELS: ${error.message}`, 'error');
    }
}

// Provider selection
function setupProviderSelection() {
    const providerSelect = document.getElementById('provider-select');
    const modelSelect = document.getElementById('model-select');
    
    providerSelect.addEventListener('change', async () => {
        const provider = providerSelect.value;
        
        if (provider === 'auto') {
            await loadAvailableModels();
        } else {
            try {
                const response = await fetch(`${config.backendUrl}/api/models`);
                const data = await response.json();
                
                modelSelect.innerHTML = '<option value="auto">AUTO SELECT</option>';
                
                const models = data.models[provider] || [];
                models.forEach(model => {
                    const option = document.createElement('option');
                    option.value = `${provider}:${model}`;
                    option.textContent = model;
                    modelSelect.appendChild(option);
                });
            } catch (error) {
                log(`FAILED TO LOAD ${provider.toUpperCase()} MODELS`, 'error');
            }
        }
    });
}

// Temperature slider
function setupTemperatureSlider() {
    const slider = document.getElementById('temperature');
    const value = document.getElementById('temperature-value');
    
    slider.addEventListener('input', () => {
        value.textContent = slider.value;
    });
}

// Code generation
async function executeTask() {
    const taskInput = document.getElementById('task-input');
    const task = taskInput.value.trim();
    
    if (!task) {
        log('NO TASK PROVIDED', 'error');
        return;
    }
    
    const generateBtn = document.getElementById('generate-btn');
    const stopBtn = document.getElementById('stop-btn');
    const output = document.getElementById('output');
    
    generateBtn.disabled = true;
    stopBtn.disabled = false;
    
    output.textContent = 'INITIALIZING AUTOCODER...\n\n';
    
    document.getElementById('progress-container').classList.remove('hidden');
    document.getElementById('no-progress').classList.add('hidden');
    
    const provider = document.getElementById('provider-select').value;
    const model = document.getElementById('model-select').value;
    const temperature = parseFloat(document.getElementById('temperature').value);
    const autoPlan = document.getElementById('auto-plan').checked;
    
    log(`EXECUTING TASK: ${task.substring(0, 50)}...`, 'info');
    
    try {
        const response = await fetch(`${config.backendUrl}/api/tasks`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                description: task,
                auto_plan: autoPlan,
                context: {
                    provider: provider !== 'auto' ? provider : null,
                    model: model !== 'auto' ? model : null,
                    temperature: temperature
                }
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const result = await response.json();
        
        updateProgress(100, 'EXECUTION COMPLETE');
        
        output.textContent = '=== AUTOCODER EXECUTION RESULT ===\n\n';
        output.textContent += `STATUS: ${result.status.toUpperCase()}\n\n`;
        
        if (result.results) {
            for (const [taskId, taskResult] of Object.entries(result.results)) {
                output.textContent += `\n--- ${taskId.toUpperCase()} ---\n`;
                output.textContent += `STATUS: ${taskResult.status.toUpperCase()}\n\n`;
                
                if (taskResult.output) {
                    if (typeof taskResult.output === 'object') {
                        if (taskResult.output.code) {
                            output.textContent += 'GENERATED CODE:\n\n';
                            output.textContent += taskResult.output.code + '\n';
                        } else {
                            output.textContent += JSON.stringify(taskResult.output, null, 2) + '\n';
                        }
                    } else {
                        output.textContent += taskResult.output + '\n';
                    }
                }
                
                if (taskResult.error) {
                    output.textContent += `\nERROR: ${taskResult.error}\n`;
                }
            }
        }
        
        output.textContent += '\n\n=== EXECUTION COMPLETE ===';
        
        log('TASK COMPLETED SUCCESSFULLY', 'success');
        
        saveProject(task, result);
        
    } catch (error) {
        output.textContent = `ERROR: ${error.message}\n\n`;
        output.textContent += 'TROUBLESHOOTING:\n';
        output.textContent += '1. CHECK BACKEND IS RUNNING: python -m autocoder.server.main\n';
        output.textContent += '2. VERIFY BACKEND URL IN SETTINGS\n';
        output.textContent += '3. CHECK OLLAMA IS RUNNING: ollama serve\n';
        output.textContent += '4. VERIFY API KEYS IN SETTINGS\n';
        
        log(`TASK FAILED: ${error.message}`, 'error');
    } finally {
        generateBtn.disabled = false;
        stopBtn.disabled = true;
    }
}

function updateProgress(percent, text) {
    document.getElementById('progress-fill').style.width = `${percent}%`;
    document.getElementById('progress-text').textContent = text;
}

function updateAgentActivity(agents) {
    const container = document.getElementById('agent-activity');
    container.innerHTML = '';
    
    agents.forEach(agent => {
        const div = document.createElement('div');
        div.className = 'agent-item';
        div.innerHTML = `
            <span class="agent-name">${agent.name}</span>
            <span class="agent-status ${agent.status}">${agent.status.toUpperCase()}</span>
        `;
        container.appendChild(div);
    });
}

// Clear output
function clearOutput() {
    document.getElementById('output').textContent = 'OUTPUT CLEARED\n\nREADY FOR NEW TASK';
    document.getElementById('progress-container').classList.add('hidden');
    document.getElementById('no-progress').classList.remove('hidden');
    log('OUTPUT CLEARED', 'info');
}

// Projects
function saveProject(task, result) {
    const project = {
        id: Date.now(),
        task: task,
        result: result,
        timestamp: new Date().toISOString(),
        status: result.status
    };
    
    projects.unshift(project);
    localStorage.setItem('autocoder_projects', JSON.stringify(projects));
    
    log('PROJECT SAVED', 'success');
}

function loadProjects() {
    const saved = localStorage.getItem('autocoder_projects');
    if (saved) {
        projects = JSON.parse(saved);
    }
    renderProjects();
}

function renderProjects() {
    const container = document.getElementById('projects-list');
    
    if (projects.length === 0) {
        container.innerHTML = '<div class="empty-state">NO PROJECTS YET</div>';
        return;
    }
    
    container.innerHTML = '';
    
    projects.forEach(project => {
        const div = document.createElement('div');
        div.className = 'project-item';
        div.innerHTML = `
            <div class="project-header">
                <span class="project-title">PROJECT #${project.id}</span>
                <span class="project-date">${new Date(project.timestamp).toLocaleString()}</span>
            </div>
            <div class="project-description">${project.task.substring(0, 100)}...</div>
            <div class="project-status">STATUS: ${project.status.toUpperCase()}</div>
        `;
        
        div.addEventListener('click', () => {
            document.getElementById('task-input').value = project.task;
            document.querySelector('[data-page="generate"]').click();
            log(`LOADED PROJECT #${project.id}`, 'info');
        });
        
        container.appendChild(div);
    });
}

// Agents
function loadAgents() {
    agents = [
        { name: 'PLANNER', type: 'BUILT-IN', description: 'BREAKS DOWN COMPLEX TASKS INTO STEPS' },
        { name: 'CODER', type: 'BUILT-IN', description: 'WRITES AND EDITS CODE' },
        { name: 'TESTER', type: 'BUILT-IN', description: 'CREATES AND RUNS TESTS' },
        { name: 'DEBUGGER', type: 'BUILT-IN', description: 'IDENTIFIES AND FIXES BUGS' },
        { name: 'RESEARCHER', type: 'BUILT-IN', description: 'SEARCHES DOCUMENTATION AND WEB' }
    ];
    
    const saved = localStorage.getItem('autocoder_custom_agents');
    if (saved) {
        agents = [...agents, ...JSON.parse(saved)];
    }
    
    renderAgents();
}

function renderAgents() {
    const container = document.getElementById('agents-list');
    container.innerHTML = '';
    
    agents.forEach(agent => {
        const div = document.createElement('div');
        div.className = 'agent-card';
        div.innerHTML = `
            <div class="agent-header">
                <span class="agent-title">${agent.name}</span>
                <span class="agent-type">${agent.type}</span>
            </div>
            <div class="agent-description">${agent.description}</div>
        `;
        container.appendChild(div);
    });
}

function showAgentCreator() {
    document.getElementById('agent-creator').style.display = 'block';
    log('AGENT CREATOR OPENED', 'info');
}

function hideAgentCreator() {
    document.getElementById('agent-creator').style.display = 'none';
    document.getElementById('agent-name').value = '';
    document.getElementById('agent-description').value = '';
}

async function generateAgent() {
    const name = document.getElementById('agent-name').value.trim();
    const description = document.getElementById('agent-description').value.trim();
    
    if (!name || !description) {
        log('AGENT NAME AND DESCRIPTION REQUIRED', 'error');
        return;
    }
    
    log('GENERATING AGENT...', 'info');
    
    try {
        const response = await fetch(`${config.backendUrl}/api/tasks`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                description: `Create a custom agent named ${name} that ${description}`,
                auto_plan: false
            })
        });
        
        const result = await response.json();
        
        const agent = {
            name: name.toUpperCase(),
            type: 'CUSTOM',
            description: description.toUpperCase(),
            code: result.results ? JSON.stringify(result.results) : ''
        };
        
        agents.push(agent);
        
        const customAgents = agents.filter(a => a.type === 'CUSTOM');
        localStorage.setItem('autocoder_custom_agents', JSON.stringify(customAgents));
        
        renderAgents();
        hideAgentCreator();
        
        log(`AGENT ${name.toUpperCase()} CREATED`, 'success');
        
    } catch (error) {
        log(`AGENT CREATION FAILED: ${error.message}`, 'error');
    }
}

// Settings
function setupSettings() {
    document.getElementById('save-settings-btn').addEventListener('click', () => {
        config.ollamaUrl = document.getElementById('ollama-url').value;
        config.ollamaModel = document.getElementById('ollama-model').value;
        config.ollamaTimeout = parseInt(document.getElementById('ollama-timeout').value);
        config.claudeKey = document.getElementById('claude-key').value;
        config.claudeModel = document.getElementById('claude-model').value;
        config.geminiKey = document.getElementById('gemini-key').value;
        config.geminiModel = document.getElementById('gemini-model').value;
        config.openaiKey = document.getElementById('openai-key').value;
        config.openaiModel = document.getElementById('openai-model').value;
        config.ragEnabled = document.getElementById('rag-enabled').checked;
        config.ragVectorDb = document.getElementById('rag-vectordb').value;
        config.ragEmbedding = document.getElementById('rag-embedding').value;
        config.ragTopK = parseInt(document.getElementById('rag-topk').value);
        config.agentParallel = document.getElementById('agent-parallel').checked;
        config.agentMaxParallel = parseInt(document.getElementById('agent-max-parallel').value);
        config.agentMaxIterations = parseInt(document.getElementById('agent-max-iterations').value);
        config.agentTimeout = parseInt(document.getElementById('agent-timeout').value);
        config.backendUrl = document.getElementById('backend-url').value;
        
        saveConfig();
        checkStatus();
    });
    
    document.getElementById('test-connection-btn').addEventListener('click', checkStatus);
    
    document.getElementById('reset-settings-btn').addEventListener('click', () => {
        localStorage.removeItem('autocoder_config');
        loadConfig();
        log('SETTINGS RESET TO DEFAULTS', 'warning');
    });
}

// Clock
function updateClock() {
    const now = new Date();
    const time = now.toTimeString().substring(0, 8);
    document.getElementById('currentTime').textContent = time;
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    log('AUTOCODER V2.0 INITIALIZING...', 'info');
    
    loadConfig();
    setupNavigation();
    setupProviderSelection();
    setupTemperatureSlider();
    setupSettings();
    loadProjects();
    loadAgents();
    
    document.getElementById('generate-btn').addEventListener('click', executeTask);
    document.getElementById('clear-btn').addEventListener('click', clearOutput);
    document.getElementById('create-agent-btn').addEventListener('click', showAgentCreator);
    document.getElementById('cancel-agent-btn').addEventListener('click', hideAgentCreator);
    document.getElementById('generate-agent-btn').addEventListener('click', generateAgent);
    document.getElementById('clear-logs-btn').addEventListener('click', () => {
        document.getElementById('logs-output').innerHTML = '';
        log('LOGS CLEARED', 'info');
    });
    
    updateClock();
    setInterval(updateClock, 1000);
    
    checkStatus();
    setInterval(checkStatus, 30000);
    
    log('AUTOCODER V2.0 READY', 'success');
    log('SYSTEM INITIALIZED', 'success');
    
    document.getElementById('footer-info').textContent = 'AUTONOMOUS CODING SYSTEM';
});
