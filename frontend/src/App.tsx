import { Panel, PanelGroup, PanelResizeHandle } from "react-resizable-panels"
import { Sidebar } from "./components/Sidebar"
import { ChatPanel } from "./components/ChatPanel"
import { TerminalPanel } from "./components/TerminalPanel"
import { EditorPanel } from "./components/EditorPanel"
import { useAgentSocket } from "./hooks/useAgentSocket"
import { useSession } from "./context/SessionContext"
import type { Finding } from "./types"

function App() {
  const { activeSessionId } = useSession()
  const { messages, isConnected } = useAgentSocket(activeSessionId)

  // Extract findings from messages for the sidebar
  const findings: Finding[] = messages
    .filter(m => m.type === 'finding')
    .map(m => ({
      severity: m.severity || 'medium',
      type: m.detail || 'unknown',
      target: 'remote',
      detail: m.detail || '',
      evidence: '',
      timestamp: new Date().toISOString()
    }))

  return (
    <div className="h-screen w-screen bg-[#1e1e1e] flex flex-col overflow-hidden text-gray-300">
      <PanelGroup direction="horizontal">
        {/* Sidebar */}
        <Panel defaultSize={20} minSize={15} maxSize={30}>
          <Sidebar findings={findings} />
        </Panel>

        <PanelResizeHandle className="w-[1.5px] bg-[#333] hover:bg-blue-600 transition-colors duration-200" />

        {/* Chat / Thought Stream */}
        <Panel defaultSize={30} minSize={20}>
          <ChatPanel messages={messages} />
        </Panel>

        <PanelResizeHandle className="w-[1.5px] bg-[#333] hover:bg-blue-600 transition-colors duration-200" />

        {/* Terminal/Editor View */}
        <Panel defaultSize={50} minSize={30}>
          <PanelGroup direction="vertical">
            <Panel defaultSize={33} minSize={20}>
              <TerminalPanel messages={messages} sessionId={activeSessionId} />
            </Panel>

            <PanelResizeHandle className="h-[1.5px] bg-[#333] hover:bg-blue-600 transition-colors duration-200" />

            {/* Monaco Editor */}
            <Panel defaultSize={67} minSize={30}>
              <EditorPanel messages={messages} />
            </Panel>
          </PanelGroup>
        </Panel>
      </PanelGroup>

      {/* Bottom Status Bar */}
      <div className="h-6 bg-[#007acc] text-white text-[10px] uppercase font-bold px-3 flex items-center justify-between tracking-widest bg-opacity-90 backdrop-blur-sm fixed bottom-0 left-0 right-0 z-50">
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-1.5">
            <div className={`w-2 h-2 rounded-full border border-white/50 ${!activeSessionId ? 'bg-gray-400' : isConnected ? 'bg-green-400 animate-pulse' : 'bg-red-400'
              }`} />
            {!activeSessionId ? 'NO_SESSION_SELECTED' : isConnected ? 'AGENT_READY' : 'OFFLINE_RETRYING'}
          </div>
          <span className="opacity-70 font-mono tracking-tighter">SESSION_ID: {activeSessionId || 'NULL'}</span>
        </div>
        <div className="flex items-center gap-4">
          <span>TARGET: 127.0.0.1 &nbsp; MODUS: AGGRESSIVE_RECON</span>
        </div>
      </div>
    </div>
  )
}

export default App
