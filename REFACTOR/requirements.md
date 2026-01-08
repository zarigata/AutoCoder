# Requirements Clarifications & Validation

This document captures all clarified requirements from the validation process. It should be read in conjunction with spec:239555f7-7d67-4360-bd72-e944a23373b1/961abfc9-909a-4a81-926b-7cd7f59209a7 (Epic Brief) and spec:239555f7-7d67-4360-bd72-e944a23373b1/aac8e5f9-fb36-4618-9c2f-a406278494ae (Core Flows).

## Agent Coordination & Assignment

### How Agents Are Assigned to Tasks

**Decision**: The Orchestrator analyzes task descriptions and assigns agents based on keywords and patterns.

**Implementation Details**:

- **Database-related keywords** ("database", "schema", "migration", "SQL", "query") → Database Design Agent
- **Security keywords** ("security", "auth", "vulnerability", "encryption", "HTTPS") → Security Agent  
- **Testing keywords** ("test", "coverage", "validation", "assert") → Tester Agent
- **Deployment keywords** ("deploy", "docker", "kubernetes", "CI/CD") → DevOps Agent
- **Performance keywords** ("optimize", "performance", "cache", "bottleneck") → Performance Agent
- **Documentation keywords** ("document", "README", "API docs", "comments") → Documentation Agent
- **UI keywords** ("frontend", "UI", "component", "responsive") → UI/UX Agent
- **Architecture keywords** ("design", "architecture", "pattern", "structure") → Architecture Agent

**Multiple Agent Assignment**: Tasks can require multiple agents. For example, "Implement secure user authentication with database" would assign:

1. Architecture Agent (design the auth system)
2. Security Agent (ensure secure implementation)
3. Database Agent (design user schema)
4. Coder Agent (implement the code)
5. Tester Agent (write tests)

---

## Error Handling & Self-Healing

### Self-Healing Thresholds

**Decision**: Error handling depends on severity - critical errors ask immediately, minor errors retry more.

**Error Classification**:


| Severity     | Examples                                                                       | Behavior                                  |
| ------------ | ------------------------------------------------------------------------------ | ----------------------------------------- |
| **Critical** | Compilation failures, security vulnerabilities, data loss risks, syntax errors | Ask user immediately, do not retry        |
| **Major**    | Test failures, API errors, integration issues                                  | Retry up to 3 times, then ask user        |
| **Minor**    | Linting issues, formatting problems, documentation gaps                        | Retry up to 5 times, auto-fix if possible |


**Self-Healing Flow**:

```mermaid
flowchart TD
    A[Error Detected] --> B{Classify Severity}
    B -->|Critical| C[Pause Execution]
    C --> D[Notify User Immediately]
    D --> E[Wait for User Decision]
    
    B -->|Major| F[Attempt Fix]
    F --> G{Retry Count < 3?}
    G -->|Yes| H[Debugger Analyzes]
    H --> I[Coder Generates Fix]
    I --> J[Tester Validates]
    J --> K{Fix Works?}
    K -->|Yes| L[Continue Execution]
    K -->|No| F
    G -->|No| C
    
    B -->|Minor| M[Attempt Auto-Fix]
    M --> N{Retry Count < 5?}
    N -->|Yes| H
    N -->|No| O[Log Warning & Continue]
```

### Rollback Capabilities

**Decision**: Full git-like history - users can rollback to any point in execution.

**Implementation**:

- Every code change is committed to a local git repository
- Checkpoints created every 5 minutes during execution
- Users can rollback to:
  - Any task completion point
  - Any checkpoint
  - Any specific commit
- Rollback UI shows timeline with:
  - Timestamp
  - Task/phase name
  - Changes made
  - Preview of code state

---

## Code Quality & Review

### Multi-Agent Code Review Criteria

**Decision**: Security must be 100%, others ≥70%.

**Pass/Fail Thresholds**:


| Agent                   | Threshold        | What It Measures                                                               |
| ----------------------- | ---------------- | ------------------------------------------------------------------------------ |
| **Security Agent**      | 100% (MUST PASS) | Zero vulnerabilities, all security best practices followed, no secrets in code |
| **Performance Agent**   | ≥70%             | No critical bottlenecks, reasonable efficiency, acceptable response times      |
| **Tester Agent**        | ≥70%             | All tests pass, coverage targets met, edge cases handled                       |
| **Documentation Agent** | ≥70%             | Adequate documentation coverage, clear comments, API docs present              |


**Review Process**:

1. Coder agent completes code
2. All review agents run in parallel
3. Each agent provides score (0-100%) and detailed feedback
4. If ANY agent fails threshold:
  - Code is rejected
  - Feedback is sent to Coder agent
  - Coder fixes issues
  - Review repeats
5. If all agents pass:
  - Code is committed to git
  - Execution continues

### Test Coverage Requirements

**Decision**: 100% coverage for all code including UI (use E2E tests for UI).

**Coverage Strategy**:

- **Backend Code**: Unit tests for all functions/methods
- **API Endpoints**: Integration tests for all endpoints
- **Database Operations**: Tests for all queries and migrations
- **UI Components**: E2E tests using tools like Playwright/Cypress
- **Business Logic**: 100% branch coverage
- **Error Handling**: Tests for all error paths

**Measurement**: Coverage is measured using standard tools (pytest-cov for Python, Istanbul for JavaScript, etc.)

---

## Language & Technology Selection

### Programming Language Selection

**Decision**: User can specify in requirements text, otherwise system asks during plan generation.

**Selection Process**:

1. **Explicit Specification**: User writes "Build a Python FastAPI..." → Python selected
2. **Framework Detection**: User mentions "React" → JavaScript/TypeScript selected
3. **No Specification**: During plan generation, Architecture agent asks:
  - "Which programming language would you like to use?"
  - Options presented based on project type
  - User selects, plan continues

**Language Detection Keywords**:

- **Python**: "Python", "FastAPI", "Django", "Flask", "pip"
- **JavaScript/TypeScript**: "JavaScript", "TypeScript", "React", "Vue", "Angular", "Node.js", "npm"
- **Rust**: "Rust", "Actix", "Rocket", "Axum", "cargo"
- **Java/Kotlin**: "Java", "Kotlin", "Spring Boot", "Micronaut", "maven"
- **C#**: "C#", "CSharp", ".NET", "ASP.NET"

### Project Templates

**Decision**: No templates initially - focus on custom projects first.

**Rationale**: 

- Custom projects provide maximum flexibility
- Templates can be added in future iterations
- Focus on making custom project creation smooth first
- Templates would be Phase 13+ feature

---

## Session Management & Persistence

### Browser Close Behavior

**Decision**: User gets warning before closing, must explicitly choose to continue or stop.

**Implementation**:

- Browser `beforeunload` event triggers warning dialog
- Warning message: "Execution in progress. What would you like to do?"
- Options:
  - **Continue in Background**: Execution continues on server, user can reconnect later
  - **Pause Execution**: Execution pauses, resumes when user returns
  - **Stop Execution**: Execution stops, can restart from last checkpoint
- If user force-closes without choosing, default to "Continue in Background"

### Reconnection Behavior

When user returns after closing browser:

1. System detects existing execution for user's projects
2. Dashboard shows "Execution in Progress" badge on project card
3. User clicks project → automatically reconnects to execution view
4. All state restored (agent activity, task progress, logs)

---

## User Intervention & Chat Interface

### Chat Interface Capabilities

**Decision**: Hybrid - natural language with auto-complete suggestions for common commands.

**Command Structure**:

**Structured Commands** (with `/` prefix):

- `/pause` - Pause execution
- `/resume` - Resume execution
- `/skip` - Skip current task
- `/retry` - Retry current task
- `/rollback [checkpoint]` - Rollback to checkpoint
- `/status` - Show detailed status
- `/help` - Show available commands

**Natural Language** (no prefix):

- "Why is this task taking so long?"
- "Use JWT instead of sessions"
- "Skip the documentation for now"
- "What's the current progress?"

**Auto-Complete**:

- As user types, suggestions appear
- Suggestions include both commands and common phrases
- Example: User types "skip" → suggests "/skip" and "Skip the current task"

**LLM Processing**:

- Natural language is processed by LLM to understand intent
- LLM can ask clarifying questions if intent is unclear
- LLM translates intent into system actions

---

## Multi-Project Management

### Concurrent Execution Limits

**Decision**: Yes, but limit to 3 concurrent executions to manage resources.

**Resource Management**:

- Maximum 3 projects can execute simultaneously
- Additional projects are queued
- Queue is FIFO (first in, first out)
- User can reorder queue
- Dashboard shows:
  - Executing projects (up to 3)
  - Queued projects
  - Completed projects

**Resource Allocation**:

- Each executing project gets:
  - Dedicated agent instances
  - Separate LLM request queue
  - Isolated workspace
  - Independent git repository

---

## Success Metrics & Measurement

### Code Generation Success Rate

**Decision**: Project completes AND passes quality thresholds AND user doesn't report issues = success.

**Success Criteria** (all must be true):

1. **Execution Completes**: All tasks finish without unrecoverable errors
2. **Quality Thresholds Met**:
  - Security: 100%
  - Performance: ≥70%
  - Tests: ≥70%
  - Documentation: ≥70%
3. **User Validation**: User doesn't report issues within 7 days of completion
4. **Functional Validation**: Generated code runs without errors

**Measurement**:

- Track all projects over 30-day rolling window
- Calculate: (Successful Projects / Total Projects) × 100%
- Target: >95%

### Performance Benchmarks

**Decision**: Code compiles without errors, all APIs are operational, UI is functional, and user confirms "OK" in completion survey.

**Performance Validation**:

**Compilation Check**:

- Code must compile/build without errors
- All dependencies must resolve
- No syntax errors

**API Operational Check**:

- All API endpoints respond
- Health checks pass
- Database connections work
- Authentication works

**UI Functional Check**:

- All pages load
- No console errors
- Forms submit successfully
- Navigation works

**User Confirmation**:

- Completion survey asks: "Does the generated project meet your requirements?"
- User must answer "Yes" for project to count as successful
- If "No", user provides feedback for improvement

---

## Backward Compatibility & Migration

### Migration Strategy

**Decision**: Side-by-side support - both old and new project formats work simultaneously.

**Implementation**:

- Old projects (phases 1-6) continue to work unchanged
- New projects use refactored system (phases 1-12)
- Database schema supports both formats
- API endpoints versioned (v1 for old, v2 for new)
- UI detects project version and shows appropriate interface

**No Forced Migration**:

- Users are not required to migrate existing projects
- Old projects remain fully functional
- Users can create new projects with new system
- Migration is optional and user-initiated

**Optional Migration Path** (future feature):

- User can click "Upgrade Project" on old project
- System creates new project with same requirements
- Old project remains as backup
- User reviews and approves migration

---

## Configuration & Settings

### LLM Provider Changes During Execution

**Decision**: Settings locked during execution - must pause to change.

**Implementation**:

- Settings page shows lock icon during execution
- Tooltip: "Settings locked during execution. Pause project to change settings."
- If user tries to change settings:
  - Warning dialog: "This will pause execution. Continue?"
  - If user confirms:
    - Execution pauses
    - Settings unlock
    - User makes changes
    - User must manually resume execution

**Rationale**:

- Prevents inconsistency (different LLMs mid-task)
- Ensures reproducibility
- Avoids context loss between LLM providers

---

## MCP Integration Capabilities

### MCP Capability Standards

**Decision**: Match capabilities of existing tools (e.g., File System MCP = basic fs operations like Node.js fs module).

**MCP Capability Matrix**:


| MCP                 | Equivalent Tool                   | Core Capabilities                                          |
| ------------------- | --------------------------------- | ---------------------------------------------------------- |
| **File System**     | Node.js `fs` module               | read, write, mkdir, rm, ls, stat, watch                    |
| **Terminal**        | Node.js `child_process`           | exec, spawn, kill, env vars, stdout/stderr streaming       |
| **Database**        | Database CLIs (psql, mysql, etc.) | connect, query, migrate, inspect schema, backup            |
| **API Testing**     | curl/httpie                       | GET, POST, PUT, DELETE, headers, auth, response validation |
| **Code Analysis**   | ESLint, Pylint, etc.              | lint, format, analyze complexity, detect code smells       |
| **Package Manager** | npm, pip, cargo, maven            | install, uninstall, update, audit, list dependencies       |


**Implementation Approach**:

- Each MCP wraps existing tools where possible
- Provides consistent interface across tools
- Handles errors and edge cases
- Streams output for long-running operations

---

## Summary of Key Decisions


| Area                    | Decision                           | Impact                                      |
| ----------------------- | ---------------------------------- | ------------------------------------------- |
| **Agent Assignment**    | Keyword/pattern-based              | Orchestrator logic, task metadata           |
| **Self-Healing**        | Severity-based retry limits        | Error handling, user interruption frequency |
| **Code Review**         | Security 100%, others ≥70%         | Quality gates, review process               |
| **Language Selection**  | User specifies or system asks      | Plan generation flow                        |
| **Templates**           | None initially                     | Simplified initial release                  |
| **Browser Close**       | Warning with explicit choice       | Session management, WebSocket handling      |
| **Chat Interface**      | Hybrid natural language + commands | LLM integration, command parsing            |
| **Concurrent Projects** | Limit to 3                         | Resource allocation, queue management       |
| **Rollback**            | Full git-like history              | Storage requirements, UI complexity         |
| **Success Measurement** | Complete + quality + no issues     | Metrics tracking, validation process        |
| **Test Coverage**       | 100% including UI                  | Testing strategy, E2E test requirements     |
| **Performance**         | Compiles + APIs work + user OK     | Validation process, completion survey       |
| **Migration**           | Side-by-side support               | Database schema, API versioning             |
| **LLM Provider Change** | Locked during execution            | Settings UI, execution control              |
| **MCP Capabilities**    | Match existing tools               | MCP implementation, tool wrapping           |


---

## Validation Status

✅ **Problem Definition & Context**: Clear and complete

- Problem articulated with specific blocking issues
- User personas defined
- Success criteria measurable and testable

✅ **User Experience Requirements**: Comprehensive and actionable

- All primary flows documented
- Decision points clarified
- Edge cases addressed
- Error scenarios defined

✅ **Functional Requirements Quality**: Specific and unambiguous

- Requirements focus on behavior (WHAT)
- Terminology consistent
- Complex requirements broken down
- All requirements testable/verifiable

**Requirements are ready for technical planning phase.**

---

## References

- **Epic Brief**: spec:239555f7-7d67-4360-bd72-e944a23373b1/961abfc9-909a-4a81-926b-7cd7f59209a7
- **Core Flows**: spec:239555f7-7d67-4360-bd72-e944a23373b1/aac8e5f9-fb36-4618-9c2f-a406278494ae
- **Epic**: epic:239555f7-7d67-4360-bd72-e944a23373b1
- **Workflow**: workflow:271192ed-bf0b-4f43-9915-d77b9e7dbb04

---

**Status**: Validated & Approved  
**Last Updated**: 2026-01-07