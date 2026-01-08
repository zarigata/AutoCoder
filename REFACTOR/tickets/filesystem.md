## Overview

Implement two critical MCPs: File System Operations and Terminal/Shell Execution.

## Scope

### In Scope

- File System Operations MCP (equivalent to Node.js fs module)
- Terminal/Shell Execution MCP (equivalent to child_process)
- MCP registry integration
- Error handling and security

### Out of Scope

- Other MCPs (Database, API Testing, Code Analysis, Package Manager) - separate ticket

## MCP Specifications

**File System Operations MCP**:

- **Capabilities**: read, write, mkdir, rm, ls, stat, watch
- **Equivalent**: Node.js `fs` module
- **Operations**:
  - Read file contents
  - Write file contents
  - Create directories
  - Delete files/directories
  - List directory contents
  - Get file stats (size, modified date, permissions)
  - Watch files for changes
- **Security**: Restrict to workspace directory only

**Terminal/Shell Execution MCP**:

- **Capabilities**: exec, spawn, kill, env vars, stdout/stderr streaming
- **Equivalent**: Node.js `child_process` module
- **Operations**:
  - Execute shell commands
  - Spawn processes
  - Kill processes
  - Set environment variables
  - Stream stdout/stderr
  - Get exit codes
- **Security**: Whitelist allowed commands, timeout limits

## Acceptance Criteria

✅ File System MCP supports all operations (read, write, mkdir, rm, ls, stat, watch)  
✅ Terminal MCP supports command execution with streaming output  
✅ Both MCPs registered in MCP registry  
✅ Security restrictions enforced (workspace-only, command whitelist)  
✅ Error handling robust (timeouts, permissions, etc.)  
✅ Agents can use MCPs via Orchestrator  
✅ MCP operations logged and traceable

## References

- **Epic Brief**: spec:239555f7-7d67-4360-bd72-e944a23373b1/961abfc9-909a-4a81-926b-7cd7f59209a7 (MCP Integrations Required)
- **Requirements**: spec:239555f7-7d67-4360-bd72-e944a23373b1/bcc51910-dbc4-4ffa-9293-bbccb3d3399b (MCP Integration Capabilities)
- **Files**: file:backend/app/mcp/servers/

## Dependencies

- ticket:239555f7-7d67-4360-bd72-e944a23373b1/[Fix Docker & CLI Setup]

## Estimated Effort

1-2 days (per MCP, can be parallelized)