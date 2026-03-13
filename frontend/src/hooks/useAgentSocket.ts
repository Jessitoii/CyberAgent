import { useState, useEffect, useRef, useCallback } from "react";
import type { AgentMessage } from "../types";
import { useSession } from "../context/SessionContext";

export function useAgentSocket(sessionId: string | null) {
    const { addMessage, messages: allMessages } = useSession();
    const [isConnected, setIsConnected] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const wsRef = useRef<WebSocket | null>(null);

    const connect = useCallback(() => {
        if (!sessionId) return;

        if (wsRef.current) {
            wsRef.current.close();
        }

        const host = window.location.hostname;
        const wsUrl = `ws://${host}:8000/sessions/${sessionId}/stream`;

        const ws = new WebSocket(wsUrl);
        wsRef.current = ws;

        ws.onopen = () => {
            setIsConnected(true);
            setError(null);
            console.log(`Connected to session ${sessionId}`);
        };

        ws.onmessage = (event) => {
            try {
                const message: AgentMessage = JSON.parse(event.data);
                addMessage(sessionId, message);
            } catch (err) {
                console.error("Failed to parse websocket message", err);
            }
        };

        ws.onerror = () => {
            setError("WebSocket connection failed");
            setIsConnected(false);
        };

        ws.onclose = () => {
            setIsConnected(false);
            console.log(`Connection to session ${sessionId} closed`);
        };
    }, [sessionId, addMessage]);

    useEffect(() => {
        if (sessionId) {
            connect();
        }
        return () => {
            if (wsRef.current) {
                wsRef.current.close();
            }
        };
    }, [sessionId, connect]);

    const sessionMessages = sessionId ? (allMessages[sessionId] || []) : [];

    return { messages: sessionMessages, isConnected, error };
}
