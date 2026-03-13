export type Severity = "critical" | "high" | "medium" | "low";

export interface Finding {
    severity: Severity;
    type: string;
    target: string;
    detail: string;
    evidence: string;
    timestamp: string;
}

export interface AgentMessage {
    type: "think" | "act" | "observe" | "finding" | "done" | "error" | "user";
    content?: string;
    tool?: string;
    args?: Record<string, any>;
    output?: string;
    target?: "terminal" | "editor";
    severity?: Severity;
    detail?: string;
    summary?: string;
    message?: string;
}

export interface Session {
    session_id: string;
    name?: string;
    target: string;
    status: "idle" | "running" | "done" | "error";
    created_at: string;
    workspace_path: string;
    workspace_id: string;
}

export interface Workspace {
    id: string;
    name: string;
    sessions: Session[];
    created_at: string;
}
