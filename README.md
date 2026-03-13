# Hacker Agent

An autonomous, multi-session hacker agent with a VSCode-like UI.

## Project Structure
- `backend/agent/` → orchestrator, memory, planner
- `backend/tools/` → all tool implementations
- `backend/sessions/` → session & workspace management
- `workspaces/` → runtime generated, never committed to git

## Setup
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the backend:
   ```bash
   uvicorn backend.main:app --reload
   ```
