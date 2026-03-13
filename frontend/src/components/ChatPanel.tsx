import type { AgentMessage } from "../types"
import { Brain, CheckCircle2, AlertCircle, Send, User } from "lucide-react"
import { useState } from "react"
import { useSession } from "../context/SessionContext"

interface ChatPanelProps {
    messages: AgentMessage[]
}

export function ChatPanel({ messages }: ChatPanelProps) {
    const { activeSessionId, addMessage } = useSession()
    const [input, setInput] = useState("")
    const [isSending, setIsSending] = useState(false)

    const handleSend = async (e?: React.FormEvent) => {
        if (e) e.preventDefault()
        const messageText = input.trim()
        if (!messageText || !activeSessionId || isSending) return

        // Immediately add user message to the UI
        addMessage(activeSessionId, {
            type: "user",
            content: messageText
        });

        setInput("")
        setIsSending(true)
        try {
            console.log(`Sending message to session ${activeSessionId}: ${messageText}`)

            const response = await fetch(`http://localhost:8000/sessions/${activeSessionId}/message`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: messageText })
            })

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}))
                console.error("Failed to send message:", response.status, errorData)
                addMessage(activeSessionId, {
                    type: "error",
                    message: "Failed to send message to backend."
                });
            }
        } catch (error) {
            console.error("Error sending message:", error)
            addMessage(activeSessionId, {
                type: "error",
                message: "Connection error. Failed to send message."
            });
        } finally {
            setIsSending(false)
        }
    }

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSend()
        }
    }

    return (
        <div className="pane chat-panel flex flex-col h-full bg-[#1e1e1e] border-r border-[#333]">
            <div className="panel-header border-b border-[#333] p-2 text-[10px] font-bold text-gray-400 uppercase tracking-widest bg-[#252526]">
                AGENT_COGNITION_STREAM
            </div>
            <div className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar">
                {messages.map((m, idx) => (
                    <div key={idx} className={`flex flex-col gap-2 animate-in fade-in slide-in-from-bottom-2 duration-300 ${m.type === "user" ? "items-end" : "items-start"}`}>
                        {m.type === "user" && (
                            <div className="p-3 rounded-lg bg-blue-600/10 border border-blue-500/30 flex items-start gap-3 shadow-lg max-w-[85%]">
                                <div className="text-sm text-blue-100 leading-relaxed font-sans">
                                    {m.content}
                                </div>
                                <User className="text-blue-400 mt-1 flex-shrink-0" size={16} />
                            </div>
                        )}
                        {m.type === "think" && (
                            <div className="p-3 rounded-lg bg-[#252526] border border-blue-900/20 flex items-start gap-3 shadow-lg max-w-[90%]">
                                <Brain className="text-blue-500 mt-1 flex-shrink-0" size={16} />
                                <div className="text-sm text-gray-300 leading-relaxed font-mono">
                                    {m.content}
                                </div>
                            </div>
                        )}
                        {m.type === "act" && (
                            <div className="flex items-center gap-2 group ml-2">
                                <div className="px-2 py-0.5 rounded text-[9px] font-bold bg-blue-600/20 text-blue-400 border border-blue-500/30 uppercase tracking-wider">
                                    EXECUTE
                                </div>
                                <div className="font-mono text-xs text-blue-300/80 italic">
                                    {m.tool}<span className="text-gray-500">(</span>
                                    <span className="text-blue-200">{JSON.stringify(m.args || {}).length > 50 ? JSON.stringify(m.args || {}).slice(0, 50) + '...' : JSON.stringify(m.args || {})}</span>
                                    <span className="text-gray-500">)</span>
                                </div>
                            </div>
                        )}
                        {m.type === "observe" && m.target === "terminal" && (
                            <div className="flex items-center gap-2 ml-2">
                                <div className="px-2 py-0.5 rounded text-[9px] font-bold bg-purple-600/20 text-purple-400 border border-purple-500/30 uppercase tracking-wider">
                                    OBSERVE
                                </div>
                                <div className="text-[10px] text-gray-500 italic font-mono uppercase tracking-tighter">
                                    [STREAMING_RESULT_CHUNK]
                                </div>
                            </div>
                        )}
                        {m.type === "done" && (
                            <div className="p-4 rounded-lg bg-green-900/10 border border-green-500/30 flex items-start gap-3 shadow-green-900/5 shadow-md max-w-[90%]">
                                <CheckCircle2 className="text-green-500 mt-1 flex-shrink-0" size={18} />
                                <div>
                                    <div className="text-[10px] font-bold text-green-500 uppercase mb-1 tracking-widest">TASK_COMPLETE</div>
                                    <div className="text-sm text-green-100/90 font-medium">
                                        {m.summary}
                                    </div>
                                </div>
                            </div>
                        )}
                        {m.type === "error" && (
                            <div className="p-4 rounded-lg bg-red-900/10 border border-red-500/30 flex items-start gap-3 shadow-red-900/5 shadow-md max-w-[90%]">
                                <AlertCircle className="text-red-500 mt-1 flex-shrink-0" size={18} />
                                <div>
                                    <div className="text-[10px] font-bold text-red-500 uppercase mb-1 tracking-widest">CORE_FAIL</div>
                                    <div className="text-sm text-red-100/90 font-mono">
                                        {m.message}
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>
                ))}
            </div>

            {/* Input area for user */}
            <form onSubmit={handleSend} className="p-4 border-t border-[#333] bg-[#252526]">
                <div className="flex gap-2 items-center">
                    <div className="w-8 h-8 rounded bg-blue-600/20 border border-blue-500/30 flex items-center justify-center text-blue-400">
                        <User size={16} />
                    </div>
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        onKeyDown={handleKeyDown}
                        placeholder={activeSessionId ? "Inject command or instruction..." : "Select a session to start..."}
                        disabled={!activeSessionId || isSending}
                        className="flex-1 bg-[#1e1e1e] border border-[#444] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500 transition-colors disabled:opacity-50"
                    />
                    <button
                        type="submit"
                        disabled={!activeSessionId || !input.trim() || isSending}
                        className="w-10 h-10 rounded bg-blue-600 hover:bg-blue-500 disabled:bg-gray-700 text-white flex items-center justify-center transition-all active:scale-95 shadow-lg"
                    >
                        <Send size={18} className={isSending ? "animate-pulse" : ""} />
                    </button>
                </div>
            </form>
        </div>
    )
}

