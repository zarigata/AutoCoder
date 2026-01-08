## Overview

Implement the agent activity dashboard that shows which agents are working, what they're doing, and their progress in real-time.

## Scope

### In Scope

- Agent activity grid showing all agents
- Real-time status updates (Working, Idle, Reviewing)
- Current task display for each agent
- Progress indicators
- Agent coordination visualization
- WebSocket integration for live updates

### Out of Scope

- Agent configuration/tuning
- Agent performance metrics
- Agent logs (separate from execution logs)

## Features

**Agent Cards**:

- Grid layout showing all 13 agents
- Each card shows:
  - Agent name and icon
  - Current status (Working, Idle, Reviewing)
  - Current task description
  - Progress bar
- Color-coded status (green=working, gray=idle)

**Real-Time Updates**:

- WebSocket connection for live updates
- Agent status changes reflected immediately
- Progress bars update smoothly
- Task descriptions update as agents switch tasks

**Agent Coordination**:

- Show which agents are working together on same task
- Highlight dependencies between agents
- Show agent handoffs (e.g., Coder → Security → Tester)

## Acceptance Criteria

✅ Agent activity grid displays all 13 agents  
✅ Real-time updates work via WebSocket  
✅ Agent status accurate (Working, Idle, Reviewing)  
✅ Current task displayed for each agent  
✅ Progress bars update smoothly  
✅ Agent coordination visible  
✅ Performance optimized (no lag with 13 agents)

## References

- **Core Flows**: spec:239555f7-7d67-4360-bd72-e944a23373b1/aac8e5f9-fb36-4618-9c2f-a406278494ae (Flow 6: Execution Monitoring)
- **Files**: frontend/src/components/AgentActivity/

## Dependencies

- ticket:239555f7-7d67-4360-bd72-e944a23373b1/[Fix Docker & CLI Setup]
- ticket:239555f7-7d67-4360-bd72-e944a23373b1/[Implement Core Agent System]
- ticket:239555f7-7d67-4360-bd72-e944a23373b1/[Implement Support Agents]

## Estimated Effort

1-2 days