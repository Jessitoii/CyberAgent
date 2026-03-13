---
description: Implement all tool classes: shell, browser, code executor, and exploit tools.
---

# Workflow: /build-tools

## Purpose
Implement all tool classes: shell, browser, code executor, and exploit tools.

## Required Skills
Read in this order before writing any code:
1. `.agent/skills/contracts/SKILL.md`
2. `.agent/skills/tools/SKILL.md`
3. `.agent/skills/security/SKILL.md`

## Steps

### 1. base.py
- `BaseTool` abstract class per contracts
- `ToolResult` dataclass per contracts
- `Finding` dataclass per contracts

### 2. shell_tools.py
Tools to implement:
- `NmapTool` → port scanning
- `SqlmapTool` → SQL injection testing
- `CurlTool` → HTTP requests
- `WhoIsTool` → domain recon

Each tool must:
- Run command async via `asyncio.subprocess`
- Save raw output to `scans/`
- Save artifact to `artifacts/`
- Extract findings and return structured ToolResult

### 3. browser_tools.py
Tools to implement:
- `PageScraperTool` → full page content via Playwright
- `TechFingerprintTool` → detect frameworks, libraries, server
- `FormFinderTool` → discover all forms and inputs

### 4. code_executor.py
- `CodeExecutorTool` → runs arbitrary Python in Docker sandbox
- Spawns isolated container per execution
- Hard timeout: 30 seconds
- Kills container after execution regardless of outcome
- Returns stdout + stderr as output

### 5. exploit_tools.py
Tools to implement:
- `PathTraversalTool`
- `XSSTool`
- `SQLiManualTool`
- `AuthBypassTool`

All exploit tools run exclusively through `code_executor.py` sandbox.
Never execute exploit code directly on host.

## Done Condition
- All tools inherit BaseTool correctly
- NmapTool runs and produces an artifact
- CodeExecutorTool spawns and kills a Docker container