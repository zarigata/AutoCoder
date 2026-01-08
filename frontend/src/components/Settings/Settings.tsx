/**
 * Settings Component
 *
 * Provides configuration interface for:
 * - LLM providers and API keys
 * - Git automation settings
 * - MCP server management
 * - Workspace preferences
 */

import { useState, useEffect } from 'react';
import './Settings.css';

interface LLMSettings {
  anthropicApiKey: string;
  googleApiKey: string;
  ollamaBaseUrl: string;
  preferredProvider: 'claude' | 'gemini' | 'ollama';
  costOptimization: boolean;
}

interface GitSettings {
  username: string;
  email: string;
  autoCommit: boolean;
  autoPush: boolean;
  pushInterval: number; // minutes
}

interface MCPSettings {
  enabledServers: string[];
  chromeAnalyzer: boolean;
  databaseManager: boolean;
  apiTester: boolean;
  codeAnalyzer: boolean;
  packageManager: boolean;
  fileSystem: boolean;
  terminal: boolean;
}

interface WorkspaceSettings {
  rootPath: string;
  maxExecutionTime: number; // hours
  checkpointInterval: number; // minutes
}

interface SettingsProps {
  onClose: () => void;
}

export function Settings({ onClose }: SettingsProps) {
  const [activeTab, setActiveTab] = useState<'llm' | 'git' | 'mcp' | 'workspace'>('llm');
  const [llmSettings, setLLMSettings] = useState<LLMSettings>({
    anthropicApiKey: '',
    googleApiKey: '',
    ollamaBaseUrl: 'http://localhost:11434',
    preferredProvider: 'ollama',
    costOptimization: true,
  });

  const [gitSettings, setGitSettings] = useState<GitSettings>({
    username: '',
    email: '',
    autoCommit: true,
    autoPush: false,
    pushInterval: 30,
  });

  const [mcpSettings, setMCPSettings] = useState<MCPSettings>({
    enabledServers: [],
    chromeAnalyzer: true,
    databaseManager: true,
    apiTester: true,
    codeAnalyzer: true,
    packageManager: true,
    fileSystem: true,
    terminal: true,
  });

  const [workspaceSettings, setWorkspaceSettings] = useState<WorkspaceSettings>({
    rootPath: '~/autocoder-workspace',
    maxExecutionTime: 24,
    checkpointInterval: 15,
  });

  const [saveStatus, setSaveStatus] = useState<'idle' | 'saving' | 'saved' | 'error'>('idle');

  // Load settings on mount
  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      // TODO: Load from API
      const response = await fetch('/api/v1/settings');
      if (response.ok) {
        const data = await response.json();
        if (data.llm) setLLMSettings(data.llm);
        if (data.git) setGitSettings(data.git);
        if (data.mcp) setMCPSettings(data.mcp);
        if (data.workspace) setWorkspaceSettings(data.workspace);
      }
    } catch (error) {
      console.error('Failed to load settings:', error);
    }
  };

  const saveSettings = async () => {
    setSaveStatus('saving');
    try {
      const response = await fetch('/api/v1/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          llm: llmSettings,
          git: gitSettings,
          mcp: mcpSettings,
          workspace: workspaceSettings,
        }),
      });

      if (response.ok) {
        setSaveStatus('saved');
        setTimeout(() => setSaveStatus('idle'), 2000);
      } else {
        setSaveStatus('error');
      }
    } catch (error) {
      console.error('Failed to save settings:', error);
      setSaveStatus('error');
    }
  };

  const testConnection = async (provider: string) => {
    try {
      const response = await fetch(`/api/v1/llm/test/${provider}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(llmSettings),
      });

      if (response.ok) {
        alert(`✅ ${provider} connection successful!`);
      } else {
        alert(`❌ ${provider} connection failed`);
      }
    } catch (error) {
      alert(`❌ Connection test failed: ${error}`);
    }
  };

  return (
    <div className="settings-overlay" onClick={onClose}>
      <div className="settings-container" onClick={(e) => e.stopPropagation()}>
        <div className="settings-header">
          <h1>⚙️ Settings</h1>
          <div className="settings-header-buttons">
            <button
              className={`save-button ${saveStatus}`}
              onClick={saveSettings}
              disabled={saveStatus === 'saving'}
            >
              {saveStatus === 'saving' && '💾 Saving...'}
              {saveStatus === 'saved' && '✅ Saved!'}
              {saveStatus === 'error' && '❌ Error'}
              {saveStatus === 'idle' && '💾 Save Settings'}
            </button>
            <button className="close-button" onClick={onClose}>×</button>
          </div>
        </div>

      <div className="settings-tabs">
        <button
          className={`tab ${activeTab === 'llm' ? 'active' : ''}`}
          onClick={() => setActiveTab('llm')}
        >
          🤖 LLM Providers
        </button>
        <button
          className={`tab ${activeTab === 'git' ? 'active' : ''}`}
          onClick={() => setActiveTab('git')}
        >
          📦 Git Automation
        </button>
        <button
          className={`tab ${activeTab === 'mcp' ? 'active' : ''}`}
          onClick={() => setActiveTab('mcp')}
        >
          🔌 MCP Servers
        </button>
        <button
          className={`tab ${activeTab === 'workspace' ? 'active' : ''}`}
          onClick={() => setActiveTab('workspace')}
        >
          📁 Workspace
        </button>
      </div>

      <div className="settings-content">
        {activeTab === 'llm' && (
          <div className="settings-panel">
            <h2>LLM Provider Settings</h2>

            <div className="setting-group">
              <label>Preferred Provider</label>
              <select
                value={llmSettings.preferredProvider}
                onChange={(e) => setLLMSettings({
                  ...llmSettings,
                  preferredProvider: e.target.value as any
                })}
              >
                <option value="ollama">Ollama (Local, Free)</option>
                <option value="claude">Claude (Anthropic)</option>
                <option value="gemini">Gemini (Google)</option>
              </select>
            </div>

            <div className="setting-group">
              <label>
                <input
                  type="checkbox"
                  checked={llmSettings.costOptimization}
                  onChange={(e) => setLLMSettings({
                    ...llmSettings,
                    costOptimization: e.target.checked
                  })}
                />
                Enable Cost Optimization (prefer local Ollama models)
              </label>
            </div>

            <h3>Claude (Anthropic)</h3>
            <div className="setting-group">
              <label>API Key</label>
              <input
                type="password"
                placeholder="sk-ant-..."
                value={llmSettings.anthropicApiKey}
                onChange={(e) => setLLMSettings({
                  ...llmSettings,
                  anthropicApiKey: e.target.value
                })}
              />
              <button onClick={() => testConnection('claude')}>
                Test Connection
              </button>
            </div>

            <h3>Gemini (Google)</h3>
            <div className="setting-group">
              <label>API Key</label>
              <input
                type="password"
                placeholder="AIza..."
                value={llmSettings.googleApiKey}
                onChange={(e) => setLLMSettings({
                  ...llmSettings,
                  googleApiKey: e.target.value
                })}
              />
              <button onClick={() => testConnection('gemini')}>
                Test Connection
              </button>
            </div>

            <h3>Ollama (Local)</h3>
            <div className="setting-group">
              <label>Base URL</label>
              <input
                type="text"
                placeholder="http://localhost:11434"
                value={llmSettings.ollamaBaseUrl}
                onChange={(e) => setLLMSettings({
                  ...llmSettings,
                  ollamaBaseUrl: e.target.value
                })}
              />
              <button onClick={() => testConnection('ollama')}>
                Test Connection
              </button>
            </div>
          </div>
        )}

        {activeTab === 'git' && (
          <div className="settings-panel">
            <h2>Git Automation Settings</h2>

            <div className="setting-group">
              <label>Git Username</label>
              <input
                type="text"
                placeholder="John Doe"
                value={gitSettings.username}
                onChange={(e) => setGitSettings({
                  ...gitSettings,
                  username: e.target.value
                })}
              />
            </div>

            <div className="setting-group">
              <label>Git Email</label>
              <input
                type="email"
                placeholder="john@example.com"
                value={gitSettings.email}
                onChange={(e) => setGitSettings({
                  ...gitSettings,
                  email: e.target.value
                })}
              />
            </div>

            <div className="setting-group">
              <label>
                <input
                  type="checkbox"
                  checked={gitSettings.autoCommit}
                  onChange={(e) => setGitSettings({
                    ...gitSettings,
                    autoCommit: e.target.checked
                  })}
                />
                Auto-commit after milestones
              </label>
            </div>

            <div className="setting-group">
              <label>
                <input
                  type="checkbox"
                  checked={gitSettings.autoPush}
                  onChange={(e) => setGitSettings({
                    ...gitSettings,
                    autoPush: e.target.checked
                  })}
                />
                Auto-push to remote repository
              </label>
            </div>

            {gitSettings.autoPush && (
              <div className="setting-group">
                <label>Push Interval (minutes)</label>
                <input
                  type="number"
                  min="5"
                  max="180"
                  value={gitSettings.pushInterval}
                  onChange={(e) => setGitSettings({
                    ...gitSettings,
                    pushInterval: parseInt(e.target.value)
                  })}
                />
              </div>
            )}
          </div>
        )}

        {activeTab === 'mcp' && (
          <div className="settings-panel">
            <h2>MCP Server Configuration</h2>
            <p className="mcp-description">
              Model Context Protocol servers provide specialized tools for autonomous agents.
            </p>

            <div className="mcp-list">
              <div className="mcp-item">
                <label>
                  <input
                    type="checkbox"
                    checked={mcpSettings.chromeAnalyzer}
                    onChange={(e) => setMCPSettings({
                      ...mcpSettings,
                      chromeAnalyzer: e.target.checked
                    })}
                  />
                  <strong>Chrome Analyzer</strong>
                </label>
                <p>Monitor Chrome browser state and processes</p>
              </div>

              <div className="mcp-item">
                <label>
                  <input
                    type="checkbox"
                    checked={mcpSettings.databaseManager}
                    onChange={(e) => setMCPSettings({
                      ...mcpSettings,
                      databaseManager: e.target.checked
                    })}
                  />
                  <strong>Database Manager</strong>
                </label>
                <p>PostgreSQL, MySQL, SQLite, MongoDB operations</p>
              </div>

              <div className="mcp-item">
                <label>
                  <input
                    type="checkbox"
                    checked={mcpSettings.apiTester}
                    onChange={(e) => setMCPSettings({
                      ...mcpSettings,
                      apiTester: e.target.checked
                    })}
                  />
                  <strong>API Testing</strong>
                </label>
                <p>HTTP client with validation and performance testing</p>
              </div>

              <div className="mcp-item">
                <label>
                  <input
                    type="checkbox"
                    checked={mcpSettings.codeAnalyzer}
                    onChange={(e) => setMCPSettings({
                      ...mcpSettings,
                      codeAnalyzer: e.target.checked
                    })}
                  />
                  <strong>Code Analysis</strong>
                </label>
                <p>Linting, formatting, complexity analysis, security scanning</p>
              </div>

              <div className="mcp-item">
                <label>
                  <input
                    type="checkbox"
                    checked={mcpSettings.packageManager}
                    onChange={(e) => setMCPSettings({
                      ...mcpSettings,
                      packageManager: e.target.checked
                    })}
                  />
                  <strong>Package Manager</strong>
                </label>
                <p>npm, pip, cargo, poetry dependency management</p>
              </div>

              <div className="mcp-item">
                <label>
                  <input
                    type="checkbox"
                    checked={mcpSettings.fileSystem}
                    onChange={(e) => setMCPSettings({
                      ...mcpSettings,
                      fileSystem: e.target.checked
                    })}
                  />
                  <strong>File System</strong>
                </label>
                <p>Sandboxed file operations within workspace</p>
              </div>

              <div className="mcp-item">
                <label>
                  <input
                    type="checkbox"
                    checked={mcpSettings.terminal}
                    onChange={(e) => setMCPSettings({
                      ...mcpSettings,
                      terminal: e.target.checked
                    })}
                  />
                  <strong>Terminal</strong>
                </label>
                <p>Safe command execution with validation</p>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'workspace' && (
          <div className="settings-panel">
            <h2>Workspace Settings</h2>

            <div className="setting-group">
              <label>Workspace Root Path</label>
              <input
                type="text"
                placeholder="~/autocoder-workspace"
                value={workspaceSettings.rootPath}
                onChange={(e) => setWorkspaceSettings({
                  ...workspaceSettings,
                  rootPath: e.target.value
                })}
              />
              <small>All generated projects will be created here</small>
            </div>

            <div className="setting-group">
              <label>Maximum Execution Time (hours)</label>
              <input
                type="number"
                min="1"
                max="168"
                value={workspaceSettings.maxExecutionTime}
                onChange={(e) => setWorkspaceSettings({
                  ...workspaceSettings,
                  maxExecutionTime: parseInt(e.target.value)
                })}
              />
              <small>Maximum time an autonomous execution can run</small>
            </div>

            <div className="setting-group">
              <label>Checkpoint Interval (minutes)</label>
              <input
                type="number"
                min="5"
                max="60"
                value={workspaceSettings.checkpointInterval}
                onChange={(e) => setWorkspaceSettings({
                  ...workspaceSettings,
                  checkpointInterval: parseInt(e.target.value)
                })}
              />
              <small>How often to save execution state for recovery</small>
            </div>
          </div>
        )}
      </div>
      </div>
    </div>
  );
}
