---
description: Implement the ReAct loop, orchestrator, memory, and planner.
---

# Workflow: /build-agent-core

## Purpose
Implement the ReAct loop, orchestrator, memory, and planner.

## Required Skills
Read in this order before writing any code:
1. `.agent/skills/contracts/SKILL.md`
2. `.agent/skills/agent-core/SKILL.md`

## Steps

### 1. orchestrator.py
- Async ReAct loop
- Injects `workspace_context` before every LLM call
- Routes tool calls to Tool Router
- Emits typed WebSocket messages per contracts
- Stops on DONE or max steps reached

### 2. memory.py
- `add_step(session_id, step)` → appends to context.json
- `get_recent(session_id, n)` → returns last N steps
- `add_finding(session_id, finding)` → appends to findings.json
- `get_findings(session_id)` → returns all findings

### 3. planner.py
- `decompose(goal)` → calls LLM, returns ordered task list
- `save_plan(session_id, tasks)` → writes to .agent/plan.json
- `tick(session_id, task)` → marks task complete
- `replan(session_id, reason)` → re-decomposes on dead end

### 4. tool_router.py
- Registry of all available tools
- `route(tool_name, args)` → finds and calls correct tool
- Returns ToolResult per contracts

## Done Condition
- Orchestrator runs a full Think→Act→Observe cycle
- Memory persists findings to disk
- Planner produces a valid task list for a sample goal