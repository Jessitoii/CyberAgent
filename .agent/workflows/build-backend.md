---
description: Implement the FastAPI backend: server, session management, workspace management, WebSocket streaming.
---

# Workflow: /build-backend

## Purpose
Implement the FastAPI backend: server, session management, workspace management, WebSocket streaming.

## Required Skills
Read in this order before writing any code:
1. `.agent/skills/contracts/SKILL.md`
2. `.agent/skills/fastapi/SKILL.md`
3. `.agent/skills/workspace/SKILL.md`

## Steps

### 1. main.py
- FastAPI app with CORS
- Mount all routers
- WebSocket handler that streams agent steps
- Uvicorn entry point

### 2. session_manager.py
- `create_session(session_id)` → spawns workspace, returns Session
- `get_session(session_id)` → returns Session or 404
- `terminate_session(session_id)` → kills agent loop, keeps workspace
- In-memory session store (dict)

### 3. workspace_manager.py
- `create(session_id)` → creates full directory tree per contracts
- `write(session_id, path, content)` → writes file + notifies frontend
- `tree(session_id)` → returns file tree for explorer panel
- `read(session_id, path)` → returns file content for Monaco

### 4. ws_handler.py
- One WebSocket channel per session
- Receives agent steps as typed messages per contracts
- Streams to frontend in real-time

## Done Condition
- `uvicorn backend.main:app` starts without errors
- `POST /sessions` creates a workspace directory
- `WS /sessions/{id}/stream` accepts connection