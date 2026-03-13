# Hacker Agent — Project Rules

## Project Overview
An autonomous, multi-session hacker agent with a VSCode-like UI.
Each session has its own isolated workspace, context, and memory.
The agent operates fully autonomously — it never asks, it acts.

## Stack
- Backend: Python 3.12, FastAPI, asyncio
- Agent Core: Hand-written ReAct loop (no LangChain, no frameworks)
- LLM: Claude API (native tool use)
- UI: Antigravity (current editor)
- Execution: Docker sandbox for exploit code

## Architecture Principles
- Every tool inherits from `BaseTool` abstract class
- Every session has an isolated workspace directory
- Every tool output is written to the workspace as an artifact
- Agent never asks the user for confirmation — it decides and acts
- LLM only receives context relevant to the current task (no full history dump)

## Conventions
- All prompts and markdown files are written in English
- Snake_case for files and variables
- Async-first: every tool and handler must be async
- Tool calls always produce an artifact in workspace/artifacts/

## Project Structure
- `backend/agent/` → orchestrator, memory, planner
- `backend/tools/` → all tool implementations
- `backend/sessions/` → session & workspace management
- `workspaces/` → runtime generated, never committed to git

## Security Constraints
- Exploit tools run exclusively inside Docker sandbox containers
- No tool may touch production IP ranges
- Every tool call leaves an artifact as evidence