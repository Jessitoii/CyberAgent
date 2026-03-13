---
description: Implement the VSCode-like frontend: session sidebar, chat panel, terminal panel, Monaco editor, findings panel.
---

# Workflow: /build-frontend

## Purpose
Implement the VSCode-like frontend: session sidebar, chat panel,
terminal panel, Monaco editor, findings panel.

## Required Skills
Read in this order before writing any code:
1. `.agent/skills/contracts/SKILL.md`

## Stack
- React + TypeScript
- Monaco Editor (findings/reports/exploits viewer)
- Xterm.js (tool output terminal)
- react-resizable-panels (split layout)
- Native WebSocket (no socket.io)

## Layout
```
┌──────────┬─────────────────────┬────────────────┐
│ SIDEBAR  │    CHAT PANEL       │   TERMINAL     │
│          │                     │   (Xterm.js)   │
│ Sessions │  think/act stream   │                │
│ Explorer │                     ├────────────────┤
│ Findings │                     │   EDITOR       │
│          │                     │   (Monaco)     │
└──────────┴─────────────────────┴────────────────┘
```

## Steps

### 1. useAgentSocket.ts hook
- Connects to `WS /sessions/{id}/stream`
- Parses typed messages per contracts
- Dispatches to correct panel based on message type:
  - `think/act/done` → ChatPanel
  - `observe` + terminal → TerminalPanel
  - `observe` + editor → EditorPanel
  - `finding` → Sidebar findings list

### 2. Sidebar.tsx
- Session list with status indicators (🟢 running / ⚪ idle)
- File explorer tree from `GET /sessions/{id}/workspace`
- Findings list grouped by severity
- "New Session" button

### 3. ChatPanel.tsx
- Renders think/act/observe/done messages as a feed
- THINK → grey bubble
- ACT → blue badge with tool name
- DONE → green summary box

### 4. TerminalPanel.tsx
- Xterm.js instance per session
- Streams `observe` + `terminal` messages as raw output

### 5. EditorPanel.tsx
- Monaco Editor instance
- Opens files from workspace explorer on click
- Auto-refreshes when workspace notifies file change
- Syntax highlight: Python, JSON, Markdown, txt

## Done Condition
- Layout renders correctly
- WebSocket connects and routes messages to correct panels
- Clicking a file in explorer opens it in Monaco
- Terminal renders nmap output correctly
```