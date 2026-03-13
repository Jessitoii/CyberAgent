import { useEffect, useRef } from "react"
import { Terminal } from "@xterm/xterm"
import { FitAddon } from "@xterm/addon-fit"
import "@xterm/xterm/css/xterm.css"
import type { AgentMessage } from "../types"

interface TerminalPanelProps {
    messages: AgentMessage[]
    sessionId: string | null
}

export function TerminalPanel({ messages, sessionId }: TerminalPanelProps) {
    const terminalRef = useRef<HTMLDivElement>(null)
    const xtermRef = useRef<Terminal | null>(null)
    const fitAddonRef = useRef<FitAddon | null>(null)
    const lastSessionIdRef = useRef<string | null>(null)

    useEffect(() => {
        if (!terminalRef.current) return

        const term = new Terminal({
            theme: {
                background: "#000000",
                foreground: "#cccccc",
                cursor: "#007acc",
                selectionBackground: "rgba(0, 122, 204, 0.45)",
            },
            fontSize: 12,
            fontFamily: "Menlo, Monaco, 'Courier New', monospace",
            cursorBlink: true,
            scrollback: 5000,
        })

        const fitAddon = new FitAddon()
        term.loadAddon(fitAddon)
        term.open(terminalRef.current)
        fitAddon.fit()

        xtermRef.current = term
        fitAddonRef.current = fitAddon

        // Initial message
        term.writeln("\x1b[32m[+] Terminal initialized and connected to agent stream...\x1b[39m")

        const handleResize = () => fitAddon.fit()
        window.addEventListener("resize", handleResize)

        return () => {
            window.removeEventListener("resize", handleResize)
            term.dispose()
        }
    }, [])

    // Clear terminal on session switch
    useEffect(() => {
        if (sessionId !== lastSessionIdRef.current) {
            if (xtermRef.current) {
                xtermRef.current.clear();
                xtermRef.current.writeln(`\x1b[36m[*] Switched to session: ${sessionId}\x1b[39m`);

                // Repopulate with messages from the current session if needed?
                // The current component approach only streams new messages.
                // To "reload", we should iterate through all existing messages.
                messages.forEach(m => {
                    if (m.type === 'observe' && m.target === 'terminal' && m.output) {
                        xtermRef.current?.write(m.output)
                    } else if (m.type === 'act') {
                        xtermRef.current?.writeln(`\r\n\x1b[34m[*] Running tool: ${m.tool}...\x1b[39m`)
                    }
                });
            }
            lastSessionIdRef.current = sessionId;
            lastProcessedIndexRef.current = messages.length;
        }
    }, [sessionId, messages]);

    // Stream in new messages
    const lastProcessedIndexRef = useRef<number>(0);
    useEffect(() => {
        if (xtermRef.current) {
            // Only process messages added since last time
            if (messages.length < lastProcessedIndexRef.current) {
                // If messages were cleared/replaced, reset pointer (already handled by sessionId effect but good to have)
                lastProcessedIndexRef.current = 0;
            }

            for (let i = lastProcessedIndexRef.current; i < messages.length; i++) {
                const m = messages[i];
                if (m.type === 'observe' && m.target === 'terminal' && m.output) {
                    xtermRef.current.write(m.output)
                } else if (m.type === 'act') {
                    xtermRef.current.writeln(`\r\n\x1b[34m[*] Running tool: ${m.tool}...\x1b[39m`)
                }
            }
            lastProcessedIndexRef.current = messages.length;
        }
    }, [messages])

    return (
        <div className="pane terminal-panel flex flex-col h-full bg-black">
            <div className="panel-header border-b border-[#333] p-2 text-xs font-bold text-gray-500 bg-[#1a1a1a]">
                TERMINAL EXPLOIT_LOG
            </div>
            <div className="flex-1 min-h-0 relative">
                <div ref={terminalRef} className="absolute inset-0 p-2" />
            </div>
        </div>
    )
}
