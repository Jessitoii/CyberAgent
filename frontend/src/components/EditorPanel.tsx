import Editor from "@monaco-editor/react"
import { useState, useEffect } from "react"
import type { AgentMessage } from "../types"
import { useSession } from "../context/SessionContext"

interface EditorPanelProps {
    messages: AgentMessage[]
}

export function EditorPanel({ messages }: EditorPanelProps) {
    const { activeFile } = useSession()
    const [content, setContent] = useState<string>("// Select a file to view or wait for agent updates...")

    const language = activeFile?.endsWith('.json') ? 'json' : 'python'
    const fileName = activeFile || "no_file_selected"

    useEffect(() => {
        if (activeFile) {
            // In a real app, this would be a fetch: GET /sessions/{id}/workspace/file?path={activeFile}
            // For now, we show mock content or keep existing if it's the same file
            if (activeFile.endsWith('.py')) {
                setContent("# Python script for " + activeFile + "\nimport os\n\ndef main():\n    print('Exploring " + activeFile + "')\n\nif __name__ == '__main__':\n    main()")
            } else if (activeFile.endsWith('.json')) {
                setContent("{\n  \"file\": \"" + activeFile + "\",\n  \"status\": \"analyzed\",\n  \"findings\": []\n}")
            } else {
                setContent("// Viewing: " + activeFile + "\n// Remote content loaded via agent sync...")
            }
        }
    }, [activeFile])

    useEffect(() => {
        // If the tool updates a file, show it in the editor
        const lastMsg = messages[messages.length - 1]
        if (lastMsg?.type === 'observe' && lastMsg.target === 'editor' && lastMsg.output) {
            setContent(lastMsg.output)
        }
    }, [messages])

    return (
        <div className="pane editor-panel flex flex-col h-full bg-[#1e1e1e] border-t border-[#333]">
            <div className="panel-header border-b border-[#333] p-2 flex justify-between items-center bg-[#252526]">
                <div className="flex items-center gap-2">
                    <span className="text-gray-400 font-mono italic">{fileName}</span>
                </div>
                <div className="text-[10px] text-blue-400 uppercase font-bold tracking-widest px-2 py-0.5 border border-blue-700/50 rounded bg-blue-800/10 animate-pulse">
                    EDIT_MODE
                </div>
            </div>
            <div className="flex-1 overflow-hidden">
                <Editor
                    height="100%"
                    defaultLanguage={language}
                    theme="vs-dark"
                    value={content}
                    onChange={(value) => setContent(value || "")}
                    options={{
                        readOnly: false,
                        minimap: { enabled: true },
                        fontSize: 13,
                        lineHeight: 1.6,
                        scrollbar: {
                            vertical: 'visible',
                            useShadows: false,
                            verticalScrollbarSize: 10,
                        },
                        padding: { top: 12, bottom: 12 },
                        cursorBlinking: "smooth",
                        fontFamily: "'Fira Code', 'Cascadia Code', Menlo, Monaco, 'Courier New', monospace",
                    }}
                />
            </div>
        </div>
    )
}
