import { createContext, useContext, useState, useEffect } from "react";
import type { ReactNode } from "react";
import type { AgentMessage, Session, Workspace } from "../types";

interface SessionContextType {
    activeSessionId: string | null;
    setActiveSessionId: (id: string | null) => void;
    activeWorkspaceId: string | null;
    setActiveWorkspaceId: (id: string | null) => void;
    activeFile: string | null;
    setActiveFile: (file: string | null) => void;
    workspaces: Workspace[];
    setWorkspaces: (workspaces: Workspace[]) => void;
    messages: Record<string, AgentMessage[]>;
    addMessage: (sessionId: string, message: AgentMessage) => void;
    clearMessages: (sessionId: string) => void;
    addWorkspace: (name: string) => Promise<void>;
    addSession: (workspaceId: string, target: string, name?: string) => Promise<void>;
}

const SessionContext = createContext<SessionContextType | undefined>(undefined);

export function SessionProvider({ children }: { children: ReactNode }) {
    const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
    const [activeWorkspaceId, setActiveWorkspaceId] = useState<string | null>(null);
    const [activeFile, setActiveFile] = useState<string | null>(null);

    // Clear active file when session changes
    useEffect(() => {
        setActiveFile(null);
    }, [activeSessionId]);

    const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
    const [messages, setMessages] = useState<Record<string, AgentMessage[]>>({});

    const addMessage = (sessionId: string, message: AgentMessage) => {
        setMessages(prev => ({
            ...prev,
            [sessionId]: [...(prev[sessionId] || []), message]
        }));
    };

    const clearMessages = (sessionId: string) => {
        setMessages(prev => ({
            ...prev,
            [sessionId]: []
        }));
    };

    const addWorkspace = async (name: string) => {
        const newWorkspace: Workspace = {
            id: Math.random().toString(36).substring(7),
            name,
            sessions: [],
            created_at: new Date().toISOString()
        };
        setWorkspaces(prev => [...prev, newWorkspace]);
        setActiveWorkspaceId(newWorkspace.id);
    };

    const addSession = async (workspaceId: string, target: string, name?: string) => {
        // In a real app, this would be an API call
        // POST /sessions
        try {
            const response = await fetch('http://localhost:8000/sessions', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ target, workspace_id: workspaceId, name })
            });

            if (response.ok) {
                const data = await response.json();
                const sessionWithWorkspace: Session = { ...data, workspace_id: workspaceId };

                setWorkspaces(prev => prev.map(ws => {
                    if (ws.id === workspaceId) {
                        return { ...ws, sessions: [...ws.sessions, sessionWithWorkspace] };
                    }
                    return ws;
                }));

                setActiveSessionId(sessionWithWorkspace.session_id);
            }
        } catch (error) {
            console.error("Failed to create session", error);
            // Fallback for demo if backend is not running
            const mockSession: Session = {
                session_id: `session_${Math.random().toString(36).substring(7)}`,
                name,
                target,
                status: "idle",
                created_at: new Date().toISOString(),
                workspace_path: `/workspaces/${workspaceId}`,
                workspace_id: workspaceId
            };
            setWorkspaces(prev => prev.map(ws => {
                if (ws.id === workspaceId) {
                    return { ...ws, sessions: [...ws.sessions, mockSession] };
                }
                return ws;
            }));
            setActiveSessionId(mockSession.session_id);
        }
    };

    return (
        <SessionContext.Provider value={{
            activeSessionId, setActiveSessionId,
            activeWorkspaceId, setActiveWorkspaceId,
            activeFile, setActiveFile,
            workspaces, setWorkspaces,
            messages, addMessage, clearMessages,
            addWorkspace, addSession
        }}>
            {children}
        </SessionContext.Provider>
    );
}

export function useSession() {
    const context = useContext(SessionContext);
    if (context === undefined) {
        throw new Error("useSession must be used within a SessionProvider");
    }
    return context;
}
