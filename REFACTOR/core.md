# Core User Flows

This document defines all user flows for the refactored AutoCoder system, capturing the complete user journey from initial setup through project completion.

## Overview

AutoCoder provides two primary interfaces:

- **Web UI**: Visual, interactive interface for guided autonomous code generation
- **CLI**: Scriptable, flag-based interface optimized for power users and automation

Both interfaces support the same core workflows but with interface-appropriate interactions.

---

## Flow 1: Initial Setup & Onboarding

**Description**: First-time user experience when starting AutoCoder

**Trigger**: User starts AutoCoder for the first time (via Docker or local dev)

**Flow**:

1. User starts AutoCoder (`./scripts/start.sh` or `docker-compose up`)
2. System starts with default configuration (Ollama if available, otherwise prompts for API keys)
3. Browser opens automatically to `http://localhost:5173`
4. User sees Dashboard with welcome state (no projects yet)
5. Dashboard shows:
  - Welcome message: "Welcome to AutoCoder 🤖"
  - Quick explanation: "Autonomous code generation powered by AI"
  - Empty state with "Create your first project" call-to-action
  - Settings link in header (if user wants to configure LLM providers)

**Exit**: User is on Dashboard, ready to create first project

**Notes**:

- No forced setup wizard - user can start immediately with defaults
- Configuration is optional and accessible anytime via Settings
- System auto-detects available LLM providers (Ollama, Claude, Gemini)

```wireframe
<!DOCTYPE html>
<html>
<head>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; }
.header { background: #2c3e50; color: white; padding: 1rem 2rem; display: flex; justify-content: space-between; align-items: center; }
.header h1 { font-size: 1.5rem; }
.header-nav { display: flex; gap: 1rem; }
.header-btn { background: #3498db; color: white; border: none; padding: 0.5rem 1rem; border-radius: 4px; cursor: pointer; font-size: 0.9rem; }
.main { max-width: 1200px; margin: 2rem auto; padding: 0 2rem; }
.welcome { background: white; border-radius: 8px; padding: 3rem; text-align: center; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
.welcome h2 { font-size: 2rem; margin-bottom: 1rem; }
.welcome p { color: #666; font-size: 1.1rem; margin-bottom: 2rem; }
.empty-state { margin: 2rem 0; }
.empty-icon { font-size: 4rem; margin-bottom: 1rem; }
.create-btn-large { background: #27ae60; color: white; border: none; padding: 1rem 2rem; border-radius: 8px; font-size: 1.1rem; cursor: pointer; }
.settings-link { color: #3498db; text-decoration: none; font-size: 0.9rem; }
</style>
</head>
<body>
  <header class="header">
    <div>
      <h1>🤖 AutoCoder</h1>
    </div>
    <nav class="header-nav">
      <button class="header-btn" data-element-id="create-project-header">+ New Project</button>
      <button class="header-btn" data-element-id="settings-btn">⚙️ Settings</button>
    </nav>
  </header>
  
  <main class="main">
    <div class="welcome">
      <h2>Welcome to AutoCoder 🤖</h2>
      <p>Autonomous code generation powered by AI</p>
      
      <div class="empty-state">
        <div class="empty-icon">📁</div>
        <h3>No projects yet</h3>
        <p style="color: #999; margin: 1rem 0;">Create your first autonomous coding project to get started</p>
        <button class="create-btn-large" data-element-id="create-first-project">Create Your First Project</button>
      </div>
      
      <p style="margin-top: 2rem;">
        <a href="#" class="settings-link" data-element-id="configure-llm">Configure LLM Providers</a>
      </p>
    </div>
  </main>
</body>
</html>
```

---

## Flow 2: Project Creation (Web UI)

**Description**: Creating a new autonomous coding project via Web UI

**Trigger**: User clicks "New Project" button in header (always visible)

**Flow**:

1. User clicks "+ New Project" button in header
2. Modal/page opens with project creation form
3. Form shows two main options side-by-side:
  - **Start from Scratch** (custom project)
  - **Use Template** (pre-configured project types)
4. User selects "Start from Scratch" or chooses a template
5. Form shows minimal fields:
  - Project Name (required)
  - Requirements (required, textarea with examples)
6. "Advanced Options" expandable section available:
  - Tech Stack (multi-select: Python, JavaScript, Rust, Java, C#)
  - Framework preferences
  - Deployment target (Docker, Cloud, Local)
  - Constraints (optional text)
7. User fills form and clicks "Create Project"
8. System creates project and navigates to Project Details page
9. Project Details page shows:
  - Project info (name, requirements, status)
  - Prominent "Generate Plan" button
  - Empty state message: "Ready to generate your project plan"

**Exit**: User is on Project Details page with "Generate Plan" button

```wireframe
<!DOCTYPE html>
<html>
<head>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: rgba(0,0,0,0.5); }
.modal { background: white; max-width: 800px; margin: 2rem auto; border-radius: 12px; padding: 2rem; }
.modal-header { margin-bottom: 2rem; }
.modal-header h2 { font-size: 1.8rem; margin-bottom: 0.5rem; }
.modal-header p { color: #666; }
.options { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 2rem; }
.option-card { border: 2px solid #ddd; border-radius: 8px; padding: 1.5rem; cursor: pointer; text-align: center; }
.option-card:hover { border-color: #3498db; background: #f8f9fa; }
.option-card.selected { border-color: #3498db; background: #e3f2fd; }
.form-group { margin-bottom: 1.5rem; }
.form-group label { display: block; font-weight: 600; margin-bottom: 0.5rem; }
.form-group input, .form-group textarea { width: 100%; padding: 0.75rem; border: 1px solid #ddd; border-radius: 4px; font-size: 1rem; }
.form-group textarea { min-height: 120px; font-family: inherit; }
.advanced-toggle { color: #3498db; cursor: pointer; margin: 1rem 0; }
.advanced-options { display: none; border-top: 1px solid #eee; padding-top: 1rem; margin-top: 1rem; }
.advanced-options.expanded { display: block; }
.form-actions { display: flex; gap: 1rem; justify-content: flex-end; margin-top: 2rem; }
.btn { padding: 0.75rem 1.5rem; border: none; border-radius: 4px; font-size: 1rem; cursor: pointer; }
.btn-primary { background: #27ae60; color: white; }
.btn-secondary { background: #95a5a6; color: white; }
</style>
</head>
<body>
  <div class="modal">
    <div class="modal-header">
      <h2>Create New Project</h2>
      <p>Start from scratch or use a template to get started quickly</p>
    </div>
    
    <div class="options">
      <div class="option-card selected" data-element-id="option-scratch">
        <div style="font-size: 2rem; margin-bottom: 0.5rem;">✨</div>
        <h3>Start from Scratch</h3>
        <p style="color: #666; font-size: 0.9rem;">Custom project with your requirements</p>
      </div>
      <div class="option-card" data-element-id="option-template">
        <div style="font-size: 2rem; margin-bottom: 0.5rem;">📋</div>
        <h3>Use Template</h3>
        <p style="color: #666; font-size: 0.9rem;">REST API, Web App, CLI Tool, etc.</p>
      </div>
    </div>
    
    <form>
      <div class="form-group">
        <label for="project-name">Project Name *</label>
        <input type="text" id="project-name" placeholder="My Awesome Project" data-element-id="project-name-input" />
      </div>
      
      <div class="form-group">
        <label for="requirements">Requirements *</label>
        <textarea id="requirements" placeholder="Describe what you want to build...&#10;&#10;Example: Build a REST API for managing tasks with user authentication, PostgreSQL database, and Docker deployment." data-element-id="requirements-input"></textarea>
      </div>
      
      <div class="advanced-toggle" data-element-id="advanced-toggle">
        ▶ Advanced Options
      </div>
      
      <div class="advanced-options" data-element-id="advanced-options">
        <div class="form-group">
          <label>Tech Stack</label>
          <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
            <label style="display: inline-flex; align-items: center; gap: 0.25rem;">
              <input type="checkbox" /> Python
            </label>
            <label style="display: inline-flex; align-items: center; gap: 0.25rem;">
              <input type="checkbox" /> JavaScript/TypeScript
            </label>
            <label style="display: inline-flex; align-items: center; gap: 0.25rem;">
              <input type="checkbox" /> Rust
            </label>
            <label style="display: inline-flex; align-items: center; gap: 0.25rem;">
              <input type="checkbox" /> Java/Kotlin
            </label>
            <label style="display: inline-flex; align-items: center; gap: 0.25rem;">
              <input type="checkbox" /> C#
            </label>
          </div>
        </div>
        
        <div class="form-group">
          <label for="deployment">Deployment Target</label>
          <select id="deployment" style="width: 100%; padding: 0.75rem; border: 1px solid #ddd; border-radius: 4px;">
            <option>Auto-detect</option>
            <option>Docker</option>
            <option>AWS</option>
            <option>GCP</option>
            <option>Azure</option>
            <option>Local</option>
          </select>
        </div>
        
        <div class="form-group">
          <label for="constraints">Constraints (optional)</label>
          <textarea id="constraints" placeholder="e.g., Must use PostgreSQL, No external dependencies, etc." style="min-height: 80px;"></textarea>
        </div>
      </div>
      
      <div class="form-actions">
        <button type="button" class="btn btn-secondary" data-element-id="cancel-btn">Cancel</button>
        <button type="submit" class="btn btn-primary" data-element-id="create-btn">Create Project</button>
      </div>
    </form>
  </div>
</body>
</html>
```

---

## Flow 3: Project Creation (CLI)

**Description**: Creating a new project via CLI (optimized for scripting)

**Trigger**: User runs `autocoder create` command

**Flow**:

1. User runs command with flags:
  ```
   autocoder create \
     --name "My API" \
     --requirements "Build a REST API with auth" \
     --tech-stack python \
     --framework fastapi \
     --deploy docker
  ```
2. System creates project immediately (no interactive prompts)
3. CLI outputs:
  ```
   ✓ Project created: my-api (ID: abc123)

   Next steps:
     autocoder plan generate abc123
     autocoder plan approve abc123
     autocoder run abc123
  ```
4. User can optionally use interactive mode:
  ```
   autocoder create --interactive
  ```
   Which prompts for each field with smart defaults

**Exit**: Project created, CLI shows next commands

**Notes**:

- CLI is optimized for scripting (all flags, no prompts by default)
- Interactive mode available for guided experience
- Output is parseable (JSON with `--json` flag)

---

## Flow 4: Plan Generation & Review

**Description**: Generating and reviewing the project plan

**Trigger**: User clicks "Generate Plan" button on Project Details page

**Flow**:

1. User clicks "Generate Plan" button
2. System transitions to Plan Generation view
3. Animated visualization appears showing "agent messaging board":
  - Multiple agent avatars (Planner, Architect, etc.)
  - Speech bubbles appearing with agent thoughts
  - Messages like:
    - Planner: "Analyzing requirements..."
    - Architect: "Designing system architecture..."
    - Planner: "Breaking down into phases..."
    - Architect: "Selecting tech stack: FastAPI + PostgreSQL"
  - Progress indicator showing stages
4. When complete, view transitions to Plan Review interface
5. Plan Review shows:
  - Tree/hierarchical view on left (phases → tasks)
  - Details panel on right (selected phase/task details)
  - Each phase/task is expandable/collapsible
  - Comment button on each task for feedback
6. User can:
  - Expand/collapse phases and tasks
  - Click task to see details
  - Add comments/feedback on any task
  - Click "Regenerate with Feedback" to update plan
7. When satisfied, user clicks "Approve Plan" button

**Exit**: Plan approved, ready for execution

```wireframe
<!DOCTYPE html>
<html>
<head>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; }
.header { background: #2c3e50; color: white; padding: 1rem 2rem; }
.header h2 { font-size: 1.3rem; }
.messaging-board { max-width: 800px; margin: 2rem auto; background: white; border-radius: 12px; padding: 2rem; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
.agent-message { display: flex; gap: 1rem; margin-bottom: 1.5rem; animation: slideIn 0.3s ease-out; }
@keyframes slideIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
.agent-avatar { width: 48px; height: 48px; border-radius: 50%; background: #3498db; display: flex; align-items: center; justify-content: center; font-size: 1.5rem; flex-shrink: 0; }
.message-bubble { background: #f0f0f0; padding: 1rem; border-radius: 12px; flex: 1; }
.agent-name { font-weight: 600; margin-bottom: 0.25rem; color: #2c3e50; }
.message-text { color: #555; }
.progress-bar { margin-top: 2rem; }
.progress-track { background: #e0e0e0; height: 8px; border-radius: 4px; overflow: hidden; }
.progress-fill { background: #27ae60; height: 100%; width: 60%; transition: width 0.3s; }
.progress-label { text-align: center; margin-top: 0.5rem; color: #666; }
</style>
</head>
<body>
  <header class="header">
    <h2>Generating Plan: My Awesome Project</h2>
  </header>
  
  <div class="messaging-board">
    <div class="agent-message">
      <div class="agent-avatar">🧠</div>
      <div class="message-bubble">
        <div class="agent-name">Planner Agent</div>
        <div class="message-text">Analyzing requirements and breaking down into phases...</div>
      </div>
    </div>
    
    <div class="agent-message">
      <div class="agent-avatar" style="background: #9b59b6;">🏗️</div>
      <div class="message-bubble">
        <div class="agent-name">Architecture Agent</div>
        <div class="message-text">Designing system architecture... Recommending FastAPI + PostgreSQL + Docker</div>
      </div>
    </div>
    
    <div class="agent-message">
      <div class="agent-avatar">🧠</div>
      <div class="message-bubble">
        <div class="agent-name">Planner Agent</div>
        <div class="message-text">Creating task breakdown: 4 phases, 23 tasks identified</div>
      </div>
    </div>
    
    <div class="progress-bar">
      <div class="progress-track">
        <div class="progress-fill"></div>
      </div>
      <div class="progress-label">Generating plan... 60% complete</div>
    </div>
  </div>
</body>
</html>
```

```wireframe
<!DOCTYPE html>
<html>
<head>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; }
.header { background: #2c3e50; color: white; padding: 1rem 2rem; display: flex; justify-content: space-between; align-items: center; }
.header h2 { font-size: 1.3rem; }
.approve-btn { background: #27ae60; color: white; border: none; padding: 0.75rem 1.5rem; border-radius: 4px; cursor: pointer; font-size: 1rem; }
.plan-view { display: grid; grid-template-columns: 350px 1fr; height: calc(100vh - 80px); }
.tree-panel { background: white; border-right: 1px solid #ddd; overflow-y: auto; padding: 1rem; }
.details-panel { background: #fafafa; overflow-y: auto; padding: 2rem; }
.phase { margin-bottom: 0.5rem; }
.phase-header { padding: 0.75rem; background: #e3f2fd; border-radius: 4px; cursor: pointer; display: flex; justify-content: space-between; align-items: center; }
.phase-header:hover { background: #bbdefb; }
.phase-title { font-weight: 600; }
.task-list { margin-left: 1rem; margin-top: 0.5rem; }
.task { padding: 0.5rem; margin-bottom: 0.25rem; background: #f5f5f5; border-radius: 4px; cursor: pointer; display: flex; justify-content: space-between; align-items: center; }
.task:hover { background: #e0e0e0; }
.task.selected { background: #fff3cd; border-left: 3px solid #ffc107; }
.comment-btn { background: #3498db; color: white; border: none; padding: 0.25rem 0.5rem; border-radius: 3px; font-size: 0.8rem; cursor: pointer; }
.detail-header { margin-bottom: 1.5rem; }
.detail-header h3 { font-size: 1.5rem; margin-bottom: 0.5rem; }
.detail-section { background: white; padding: 1.5rem; border-radius: 8px; margin-bottom: 1rem; }
.detail-section h4 { margin-bottom: 0.75rem; color: #2c3e50; }
</style>
</head>
<body>
  <header class="header">
    <h2>Review Plan: My Awesome Project</h2>
    <button class="approve-btn" data-element-id="approve-plan-btn">Approve Plan</button>
  </header>
  
  <div class="plan-view">
    <div class="tree-panel">
      <div class="phase">
        <div class="phase-header" data-element-id="phase-1">
          <span class="phase-title">▼ Phase 1: Foundation</span>
          <span style="color: #666; font-size: 0.9rem;">5 tasks</span>
        </div>
        <div class="task-list">
          <div class="task selected" data-element-id="task-1-1">
            <span>Setup project structure</span>
            <button class="comment-btn" data-element-id="comment-1-1">💬</button>
          </div>
          <div class="task" data-element-id="task-1-2">
            <span>Configure database</span>
            <button class="comment-btn">💬</button>
          </div>
          <div class="task" data-element-id="task-1-3">
            <span>Setup Docker</span>
            <button class="comment-btn">💬</button>
          </div>
        </div>
      </div>
      
      <div class="phase">
        <div class="phase-header" data-element-id="phase-2">
          <span class="phase-title">▶ Phase 2: Core Features</span>
          <span style="color: #666; font-size: 0.9rem;">8 tasks</span>
        </div>
      </div>
      
      <div class="phase">
        <div class="phase-header" data-element-id="phase-3">
          <span class="phase-title">▶ Phase 3: Testing</span>
          <span style="color: #666; font-size: 0.9rem;">6 tasks</span>
        </div>
      </div>
      
      <div class="phase">
        <div class="phase-header" data-element-id="phase-4">
          <span class="phase-title">▶ Phase 4: Deployment</span>
          <span style="color: #666; font-size: 0.9rem;">4 tasks</span>
        </div>
      </div>
    </div>
    
    <div class="details-panel">
      <div class="detail-header">
        <h3>Setup project structure</h3>
        <p style="color: #666;">Phase 1: Foundation • Task 1 of 5</p>
      </div>
      
      <div class="detail-section">
        <h4>Description</h4>
        <p>Create the initial project structure with proper directory organization, configuration files, and dependency management setup.</p>
      </div>
      
      <div class="detail-section">
        <h4>Agents Involved</h4>
        <div style="display: flex; gap: 0.5rem;">
          <span style="background: #e3f2fd; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.9rem;">🏗️ Architecture</span>
          <span style="background: #e3f2fd; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.9rem;">💻 Coder</span>
        </div>
      </div>
      
      <div class="detail-section">
        <h4>Dependencies</h4>
        <p style="color: #666;">None (first task)</p>
      </div>
      
      <div class="detail-section">
        <h4>Add Feedback</h4>
        <textarea placeholder="Add your comments or suggestions for this task..." style="width: 100%; min-height: 80px; padding: 0.75rem; border: 1px solid #ddd; border-radius: 4px; font-family: inherit;"></textarea>
        <button style="background: #3498db; color: white; border: none; padding: 0.5rem 1rem; border-radius: 4px; margin-top: 0.5rem; cursor: pointer;" data-element-id="add-feedback-btn">Add Feedback</button>
      </div>
    </div>
  </div>
</body>
</html>
```

---

## Flow 5: Plan Approval & Launch

**Description**: Approving the plan and launching execution

**Trigger**: User clicks "Approve Plan" button

**Flow**:

1. User clicks "Approve Plan" button
2. Dramatic transition animation
3. Large red "LAUNCH" button appears (nuke-style):
  - Big red circular button
  - Pulsing glow effect
  - "LAUNCH EXECUTION" text
  - Warning-style design (like launching something important)
4. User clicks "LAUNCH" button
5. Button animates (countdown effect or similar)
6. System starts execution
7. View transitions to Execution Monitoring dashboard

**Exit**: Execution started, user is on Execution Monitoring view

```wireframe
<!DOCTYPE html>
<html>
<head>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #1a1a1a; display: flex; align-items: center; justify-content: center; height: 100vh; }
.launch-container { text-align: center; }
.status-message { color: #27ae60; font-size: 1.5rem; margin-bottom: 2rem; animation: fadeIn 0.5s; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
.launch-button { width: 200px; height: 200px; border-radius: 50%; background: radial-gradient(circle, #e74c3c, #c0392b); border: 4px solid #fff; cursor: pointer; display: flex; flex-direction: column; align-items: center; justify-content: center; box-shadow: 0 0 40px rgba(231, 76, 60, 0.6); animation: pulse 2s infinite; transition: transform 0.2s; }
.launch-button:hover { transform: scale(1.05); }
@keyframes pulse { 0%, 100% { box-shadow: 0 0 40px rgba(231, 76, 60, 0.6); } 50% { box-shadow: 0 0 60px rgba(231, 76, 60, 0.9); } }
.launch-icon { font-size: 3rem; margin-bottom: 0.5rem; }
.launch-text { color: white; font-weight: bold; font-size: 1.2rem; text-transform: uppercase; }
.warning-text { color: #f39c12; margin-top: 2rem; font-size: 0.9rem; }
.plan-summary { background: rgba(255,255,255,0.1); color: white; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem; max-width: 500px; }
.plan-summary h3 { margin-bottom: 1rem; }
.plan-stat { display: flex; justify-content: space-between; margin-bottom: 0.5rem; }
</style>
</head>
<body>
  <div class="launch-container">
    <div class="status-message">✓ Plan Approved</div>
    
    <div class="plan-summary">
      <h3>Ready to Execute</h3>
      <div class="plan-stat">
        <span>Phases:</span>
        <span>4</span>
      </div>
      <div class="plan-stat">
        <span>Tasks:</span>
        <span>23</span>
      </div>
      <div class="plan-stat">
        <span>Agents:</span>
        <span>8</span>
      </div>
      <div class="plan-stat">
        <span>Est. Time:</span>
        <span>~45 minutes</span>
      </div>
    </div>
    
    <div class="launch-button" data-element-id="launch-button">
      <div class="launch-icon">🚀</div>
      <div class="launch-text">Launch<br/>Execution</div>
    </div>
    
    <div class="warning-text">⚠️ Execution will begin immediately</div>
  </div>
</body>
</html>
```

---

## Flow 6: Execution Monitoring

**Description**: Monitoring autonomous execution in real-time

**Trigger**: Execution starts after launch

**Flow**:

1. View transitions to Execution Monitoring dashboard
2. Dashboard shows Agent Activity view:
  - Grid of agent cards showing current activity
  - Each card shows:
    - Agent name and icon
    - Current status (Working, Idle, Reviewing)
    - Current task
    - Progress indicator
  - Real-time updates as agents work
3. Below agent grid, task progress list shows:
  - All tasks with status (Pending, In Progress, Complete, Failed)
  - Current task highlighted
  - Expandable to see details
4. Log stream at bottom shows detailed activity
5. Control panel on right shows:
  - Pause/Resume/Stop buttons
  - Chat interface for intervention
  - Quick stats (tasks complete, time elapsed, etc.)

**Exit**: Execution completes or user intervenes

```wireframe
<!DOCTYPE html>
<html>
<head>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; }
.header { background: #2c3e50; color: white; padding: 1rem 2rem; }
.header h2 { font-size: 1.3rem; }
.execution-view { display: grid; grid-template-columns: 1fr 350px; height: calc(100vh - 80px); }
.main-panel { overflow-y: auto; padding: 1.5rem; }
.control-panel { background: white; border-left: 1px solid #ddd; display: flex; flex-direction: column; }
.agent-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
.agent-card { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
.agent-card.working { border-left: 4px solid #27ae60; }
.agent-card.idle { border-left: 4px solid #95a5a6; }
.agent-header { display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem; }
.agent-icon { font-size: 2rem; }
.agent-info h4 { font-size: 1rem; margin-bottom: 0.25rem; }
.agent-status { font-size: 0.85rem; color: #27ae60; font-weight: 600; }
.agent-task { color: #666; font-size: 0.9rem; margin-bottom: 0.75rem; }
.agent-progress { background: #e0e0e0; height: 4px; border-radius: 2px; overflow: hidden; }
.agent-progress-fill { background: #27ae60; height: 100%; width: 60%; transition: width 0.3s; }
.task-list { background: white; border-radius: 8px; padding: 1.5rem; }
.task-list h3 { margin-bottom: 1rem; }
.task-item { padding: 0.75rem; border-left: 3px solid #ddd; margin-bottom: 0.5rem; display: flex; justify-content: space-between; align-items: center; }
.task-item.complete { border-color: #27ae60; background: #f0f9f4; }
.task-item.in-progress { border-color: #3498db; background: #e3f2fd; }
.controls { padding: 1.5rem; border-bottom: 1px solid #ddd; }
.control-buttons { display: flex; gap: 0.5rem; margin-bottom: 1rem; }
.control-btn { flex: 1; padding: 0.75rem; border: none; border-radius: 4px; cursor: pointer; font-size: 0.9rem; }
.btn-pause { background: #f39c12; color: white; }
.btn-stop { background: #e74c3c; color: white; }
.stats { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
.stat { text-align: center; padding: 0.5rem; background: #f5f5f5; border-radius: 4px; }
.stat-value { font-size: 1.5rem; font-weight: bold; color: #2c3e50; }
.stat-label { font-size: 0.8rem; color: #666; }
.chat-interface { flex: 1; display: flex; flex-direction: column; padding: 1.5rem; }
.chat-messages { flex: 1; overflow-y: auto; margin-bottom: 1rem; }
.chat-input { display: flex; gap: 0.5rem; }
.chat-input input { flex: 1; padding: 0.75rem; border: 1px solid #ddd; border-radius: 4px; }
.chat-input button { padding: 0.75rem 1rem; background: #3498db; color: white; border: none; border-radius: 4px; cursor: pointer; }
</style>
</head>
<body>
  <header class="header">
    <h2>Executing: My Awesome Project</h2>
  </header>
  
  <div class="execution-view">
    <div class="main-panel">
      <div class="agent-grid">
        <div class="agent-card working">
          <div class="agent-header">
            <div class="agent-icon">💻</div>
            <div class="agent-info">
              <h4>Coder Agent</h4>
              <div class="agent-status">● Working</div>
            </div>
          </div>
          <div class="agent-task">Implementing user authentication module</div>
          <div class="agent-progress">
            <div class="agent-progress-fill"></div>
          </div>
        </div>
        
        <div class="agent-card working">
          <div class="agent-header">
            <div class="agent-icon">🔒</div>
            <div class="agent-info">
              <h4>Security Agent</h4>
              <div class="agent-status">● Working</div>
            </div>
          </div>
          <div class="agent-task">Reviewing authentication code for vulnerabilities</div>
          <div class="agent-progress">
            <div class="agent-progress-fill" style="width: 40%;"></div>
          </div>
        </div>
        
        <div class="agent-card idle">
          <div class="agent-header">
            <div class="agent-icon">🧪</div>
            <div class="agent-info">
              <h4>Tester Agent</h4>
              <div class="agent-status" style="color: #95a5a6;">○ Idle</div>
            </div>
          </div>
          <div class="agent-task">Waiting for code completion...</div>
          <div class="agent-progress">
            <div class="agent-progress-fill" style="width: 0%;"></div>
          </div>
        </div>
        
        <div class="agent-card idle">
          <div class="agent-header">
            <div class="agent-icon">📚</div>
            <div class="agent-info">
              <h4>Documentation Agent</h4>
              <div class="agent-status" style="color: #95a5a6;">○ Idle</div>
            </div>
          </div>
          <div class="agent-task">Waiting for code completion...</div>
          <div class="agent-progress">
            <div class="agent-progress-fill" style="width: 0%;"></div>
          </div>
        </div>
      </div>
      
      <div class="task-list">
        <h3>Task Progress</h3>
        <div class="task-item complete">
          <span>✓ Setup project structure</span>
          <span style="color: #27ae60; font-size: 0.9rem;">Complete</span>
        </div>
        <div class="task-item complete">
          <span>✓ Configure database</span>
          <span style="color: #27ae60; font-size: 0.9rem;">Complete</span>
        </div>
        <div class="task-item in-progress">
          <span>⚙️ Implement authentication</span>
          <span style="color: #3498db; font-size: 0.9rem;">In Progress</span>
        </div>
        <div class="task-item">
          <span>○ Create API endpoints</span>
          <span style="color: #999; font-size: 0.9rem;">Pending</span>
        </div>
        <div class="task-item">
          <span>○ Write tests</span>
          <span style="color: #999; font-size: 0.9rem;">Pending</span>
        </div>
      </div>
    </div>
    
    <div class="control-panel">
      <div class="controls">
        <div class="control-buttons">
          <button class="control-btn btn-pause" data-element-id="pause-btn">⏸️ Pause</button>
          <button class="control-btn btn-stop" data-element-id="stop-btn">⏹️ Stop</button>
        </div>
        <div class="stats">
          <div class="stat">
            <div class="stat-value">3/23</div>
            <div class="stat-label">Tasks</div>
          </div>
          <div class="stat">
            <div class="stat-value">12m</div>
            <div class="stat-label">Elapsed</div>
          </div>
          <div class="stat">
            <div class="stat-value">4</div>
            <div class="stat-label">Active Agents</div>
          </div>
          <div class="stat">
            <div class="stat-value">~33m</div>
            <div class="stat-label">Remaining</div>
          </div>
        </div>
      </div>
      
      <div class="chat-interface">
        <h4 style="margin-bottom: 1rem;">Chat with System</h4>
        <div class="chat-messages">
          <div style="background: #e3f2fd; padding: 0.75rem; border-radius: 8px; margin-bottom: 0.5rem;">
            <div style="font-size: 0.85rem; color: #666; margin-bottom: 0.25rem;">System</div>
            <div>Started execution of Phase 1</div>
          </div>
        </div>
        <div class="chat-input">
          <input type="text" placeholder="Ask a question or give instruction..." data-element-id="chat-input" />
          <button data-element-id="chat-send">Send</button>
        </div>
      </div>
    </div>
  </div>
</body>
</html>
```

---

## Flow 7: User Intervention

**Description**: User intervenes during execution via chat

**Trigger**: User types message in chat interface

**Flow**:

1. User types question or instruction in chat input
2. Examples:
  - "Skip the current task"
  - "Why is authentication taking so long?"
  - "Use JWT instead of sessions"
  - "Pause after this task"
3. System responds in chat with:
  - Acknowledgment of request
  - Explanation if question
  - Confirmation if action
4. System executes user's instruction
5. Execution continues with modifications

**Exit**: Execution continues with user's changes applied

**Notes**:

- Chat is always available during execution
- System can ask clarifying questions
- User can give high-level instructions, system figures out details

---

## Flow 8: Error Recovery & Self-Healing

**Description**: System automatically detects and fixes errors

**Trigger**: Error occurs during execution

**Flow**:

1. Error occurs (e.g., test fails, code doesn't compile)
2. System automatically:
  - Debugger agent analyzes error
  - Identifies root cause
  - Coder agent generates fix
  - Tester agent validates fix
3. Small notification toast appears:
  - "Error detected and fixed automatically"
  - "View details" link
4. User can click "View details" to see:
  - What error occurred
  - How it was fixed
  - Option to rollback if needed
5. Execution continues automatically

**Exit**: Error fixed, execution continues

**Notes**:

- Most errors are fixed silently
- User is notified but not interrupted
- Full details available in logs
- Rollback option always available

---

## Flow 9: Multi-Agent Code Review

**Description**: Multiple agents review code before committing

**Trigger**: Code generation completes for a task

**Flow**:

1. Coder agent completes code
2. System triggers multi-agent review:
  - Security agent scans for vulnerabilities
  - Performance agent checks efficiency
  - Tester agent generates and runs tests
3. Review panel shows in execution view:
  - Summary scores for each agent
  - Overall pass/fail status
  - Expandable sections for details
4. If all reviews pass:
  - Code is committed automatically
  - Execution continues
5. If reviews fail:
  - Issues are shown
  - Coder agent fixes issues
  - Review repeats

**Exit**: Code reviewed and committed, or fixes in progress

**Notes**:

- Review happens automatically
- User sees summary but doesn't need to act
- Can expand to see detailed feedback
- System handles fixes automatically

---

## Flow 10: Project Completion

**Description**: Project execution completes successfully

**Trigger**: All tasks complete

**Flow**:

1. Final task completes
2. System generates completion report
3. View transitions to Completion Summary page
4. Summary shows:
  - Success message with celebration animation
  - Key metrics:
    - Total time taken
    - Tasks completed
    - Lines of code generated
    - Test coverage
    - Security score
    - Performance score
  - Quality scores from each agent
  - Generated artifacts:
    - Source code location
    - Documentation
    - Tests
    - Deployment files
5. Action buttons:
  - "View Code" - Browse generated code
  - "Open in IDE" - Launch in VS Code/IDE
  - "Deploy" - Deploy to cloud
  - "Download" - Download as ZIP
  - "Create Another Project" - Start new project

**Exit**: User views code, deploys, or creates new project

```wireframe
<!DOCTYPE html>
<html>
<head>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; display: flex; align-items: center; justify-content: center; }
.completion-container { max-width: 800px; background: white; border-radius: 16px; padding: 3rem; box-shadow: 0 20px 60px rgba(0,0,0,0.3); }
.success-header { text-align: center; margin-bottom: 2rem; }
.success-icon { font-size: 4rem; margin-bottom: 1rem; animation: bounce 1s; }
@keyframes bounce { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-20px); } }
.success-header h2 { font-size: 2rem; color: #27ae60; margin-bottom: 0.5rem; }
.success-header p { color: #666; }
.metrics-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; margin-bottom: 2rem; }
.metric-card { background: #f8f9fa; padding: 1.5rem; border-radius: 8px; text-align: center; }
.metric-value { font-size: 2rem; font-weight: bold; color: #2c3e50; margin-bottom: 0.25rem; }
.metric-label { color: #666; font-size: 0.9rem; }
.quality-scores { background: #f8f9fa; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem; }
.quality-scores h3 { margin-bottom: 1rem; }
.score-item { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem; }
.score-bar { flex: 1; height: 8px; background: #e0e0e0; border-radius: 4px; margin: 0 1rem; overflow: hidden; }
.score-fill { height: 100%; background: #27ae60; }
.actions { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem; }
.action-btn { padding: 1rem; border: none; border-radius: 8px; font-size: 1rem; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 0.5rem; transition: transform 0.2s; }
.action-btn:hover { transform: translateY(-2px); }
.btn-primary { background: #3498db; color: white; }
.btn-success { background: #27ae60; color: white; }
.btn-secondary { background: #95a5a6; color: white; }
</style>
</head>
<body>
  <div class="completion-container">
    <div class="success-header">
      <div class="success-icon">🎉</div>
      <h2>Project Complete!</h2>
      <p>My Awesome Project has been successfully generated</p>
    </div>
    
    <div class="metrics-grid">
      <div class="metric-card">
        <div class="metric-value">45m</div>
        <div class="metric-label">Total Time</div>
      </div>
      <div class="metric-card">
        <div class="metric-value">23/23</div>
        <div class="metric-label">Tasks Complete</div>
      </div>
      <div class="metric-card">
        <div class="metric-value">3,247</div>
        <div class="metric-label">Lines of Code</div>
      </div>
      <div class="metric-card">
        <div class="metric-value">100%</div>
        <div class="metric-label">Test Coverage</div>
      </div>
      <div class="metric-card">
        <div class="metric-value">A+</div>
        <div class="metric-label">Security Score</div>
      </div>
      <div class="metric-card">
        <div class="metric-value">98/100</div>
        <div class="metric-label">Performance</div>
      </div>
    </div>
    
    <div class="quality-scores">
      <h3>Quality Scores</h3>
      <div class="score-item">
        <span>🔒 Security</span>
        <div class="score-bar"><div class="score-fill" style="width: 95%;"></div></div>
        <span>95%</span>
      </div>
      <div class="score-item">
        <span>⚡ Performance</span>
        <div class="score-bar"><div class="score-fill" style="width: 98%;"></div></div>
        <span>98%</span>
      </div>
      <div class="score-item">
        <span>🧪 Test Coverage</span>
        <div class="score-bar"><div class="score-fill" style="width: 100%;"></div></div>
        <span>100%</span>
      </div>
      <div class="score-item">
        <span>📚 Documentation</span>
        <div class="score-bar"><div class="score-fill" style="width: 92%;"></div></div>
        <span>92%</span>
      </div>
    </div>
    
    <div class="actions">
      <button class="action-btn btn-primary" data-element-id="view-code-btn">
        📂 View Code
      </button>
      <button class="action-btn btn-primary" data-element-id="open-ide-btn">
        💻 Open in IDE
      </button>
      <button class="action-btn btn-success" data-element-id="deploy-btn">
        🚀 Deploy
      </button>
      <button class="action-btn btn-secondary" data-element-id="download-btn">
        ⬇️ Download
      </button>
    </div>
    
    <div style="text-align: center; margin-top: 2rem;">
      <button style="background: #3498db; color: white; border: none; padding: 0.75rem 1.5rem; border-radius: 4px; cursor: pointer;" data-element-id="new-project-btn">
        + Create Another Project
      </button>
    </div>
  </div>
</body>
</html>
```

---

## Flow 11: Configuration Management

**Description**: Managing system configuration and settings

**Trigger**: User clicks "Settings" in header menu

**Flow**:

1. User clicks "Settings" button in header
2. Settings page opens with sections:
  - **LLM Providers**:
    - Configure API keys (Claude, Gemini)
    - Ollama model selection
    - Provider preferences and routing
  - **Workspace**:
    - Workspace directory location
    - Project storage settings
  - **Execution**:
    - Max retries
    - Checkpoint interval
    - Timeout settings
  - **Git**:
    - Auto-commit settings
    - Auto-push settings
    - Git credentials
  - **Preferences**:
    - Theme (light/dark)
    - Notification settings
    - Default tech stacks
3. User modifies settings
4. Clicks "Save Settings"
5. System validates and saves
6. Confirmation message appears
7. User returns to previous view

**Exit**: Settings saved, user returns to previous view

---

## CLI-Specific Flows

### CLI Project Creation (Optimized)

**Non-Interactive Mode** (scriptable):

```bash
# All flags, no prompts
autocoder create \
  --name "My API" \
  --requirements "Build REST API with auth" \
  --tech-stack python \
  --framework fastapi \
  --deploy docker \
  --auto-approve  # Skip plan approval

# Output: Project ID for scripting
abc123
```

**Interactive Mode** (guided):

```bash
autocoder create --interactive

# Prompts with smart defaults:
Project name: My API
Requirements: Build REST API with auth
Tech stack (Python/JS/Rust/Java/C#): Python
Framework (FastAPI/Django/Flask): FastAPI
Deploy target (Docker/AWS/GCP/Local): Docker

✓ Project created: abc123
```

### CLI Execution Monitoring

```bash
# Start execution
autocoder run abc123

# Watch mode (live updates)
autocoder run abc123 --watch

# Output:
⚙️  Executing: My API
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 1: Foundation
  ✓ Setup project structure
  ✓ Configure database
  ⚙️  Implement authentication (60%)
  ○ Create API endpoints
  ○ Write tests

Agents Active: 4
Tasks: 3/23 complete
Time: 12m elapsed, ~33m remaining

Press Ctrl+C to stop watching (execution continues)
```

### CLI Intervention

```bash
# Pause execution
autocoder pause abc123

# Resume execution
autocoder resume abc123

# Stop execution
autocoder stop abc123

# Get status
autocoder status abc123

# View logs
autocoder logs abc123 --follow
```

---

## State Transitions

```mermaid
stateDiagram-v2
    [*] --> Created: Create Project
    Created --> Planning: Generate Plan
    Planning --> AwaitingApproval: Plan Generated
    AwaitingApproval --> Planning: Reject/Regenerate
    AwaitingApproval --> ReadyToLaunch: Approve Plan
    ReadyToLaunch --> Executing: Launch
    Executing --> Paused: User Pauses
    Paused --> Executing: User Resumes
    Executing --> Healing: Error Detected
    Healing --> Executing: Error Fixed
    Executing --> Completed: All Tasks Done
    Executing --> Failed: Unrecoverable Error
    Completed --> [*]
    Failed --> [*]
```

---

## Key UX Principles

### Progressive Disclosure

- Start simple, expand as needed
- Advanced options hidden by default
- Power features available but not overwhelming

### Guided Autonomy

- System works autonomously
- User can intervene anytime
- Clear next steps always suggested

### Visibility of System Status

- Always show what's happening
- Agent activity visible
- Progress indicators everywhere

### Error Prevention & Recovery

- Automatic error detection
- Self-healing without interruption
- User can review and rollback

### Aesthetic & Engaging

- Animated visualizations (messaging board, launch button)
- Celebration on completion
- Professional but fun

### Consistency

- Same patterns across flows
- Predictable interactions
- Clear visual hierarchy

---

## References

- **Epic Brief**: spec:239555f7-7d67-4360-bd72-e944a23373b1/961abfc9-909a-4a81-926b-7cd7f59209a7
- **Current UI**: file:frontend/src/App.tsx, file:frontend/src/components/Dashboard/Dashboard.tsx
- **Current API**: file:backend/app/api/v1/projects.py
- **Workflow**: workflow:271192ed-bf0b-4f43-9915-d77b9e7dbb04

---

**Epic**: epic:239555f7-7d67-4360-bd72-e944a23373b1  
**Status**: Draft - Awaiting Approval  
**Last Updated**: 2026-01-07