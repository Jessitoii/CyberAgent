---
description: Bootstrap the entire hacker-agent project by spawning parallel agents, each responsible for one domain. Run this once at project start.
---

# Workflow: /init-project

## Purpose
Bootstrap the entire hacker-agent project by spawning parallel agents,
each responsible for one domain. Run this once at project start.

## Steps

### 1. Read Contracts First
Before anything else, read `.agent/skills/contracts/SKILL.md`.
This is mandatory. Do not proceed without it.

### 2. Create Project Skeleton
Create the following empty directory structure:
```
hacker-agent/
├── .agent/
├── backend/
│   ├── agent/
│   ├── tools/
│   ├── sessions/
│   └── main.py
├── frontend/
│   └── src/
│       └── components/
├── workspaces/
├── config.py
├── requirements.txt
└── README.md
```