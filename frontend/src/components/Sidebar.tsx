import { FolderTree, AlertCircle, Plus, Layout, ChevronDown, ChevronRight, Globe, FileText, MoreHorizontal } from "lucide-react"
import { useSession } from "../context/SessionContext"
import type { Finding, Session, Workspace } from "../types"
import { useState, useEffect, useMemo } from "react"
import { SpawnSessionModal } from "./SpawnSessionModal"

interface SidebarProps {
    findings: Finding[]
}

export function Sidebar({ findings }: SidebarProps) {
    const {
        workspaces, activeSessionId, setActiveSessionId,
        activeFile, setActiveFile, addWorkspace, addSession
    } = useSession()

    const [isCreatingWorkspace, setIsCreatingWorkspace] = useState(false)
    const [newWorkspaceName, setNewWorkspaceName] = useState("")
    const [expandedWorkspaces, setExpandedWorkspaces] = useState<Record<string, boolean>>({})
    const [showingAllSessions, setShowingAllSessions] = useState<Record<string, boolean>>({})
    const [isModalOpen, setIsModalOpen] = useState(false)
    const [pendingWorkspaceId, setPendingWorkspaceId] = useState<string | null>(null)
    const [workspaceFiles, setWorkspaceFiles] = useState<string[]>([])
    const [showAllFindings, setShowAllFindings] = useState(false)

    useEffect(() => {
        const fetchFiles = async () => {
            if (!activeSessionId) {
                setWorkspaceFiles([]);
                return;
            }
            try {
                const response = await fetch(`http://localhost:8000/sessions/${activeSessionId}/workspace`);
                if (response.ok) {
                    const data = await response.json();
                    // Basic flattening for now, since we only show a list in Explorer currently
                    const files: string[] = [];
                    const processTree = (node: any, path = "") => {
                        if (node.type === "file") {
                            files.push(path + node.name);
                        } else if (node.type === "directory" && node.children) {
                            node.children.forEach((c: any) => processTree(c, path + node.name + "/"));
                        }
                    };
                    if (Array.isArray(data)) {
                        data.forEach((c: any) => processTree(c));
                    }
                    setWorkspaceFiles(files);
                }
            } catch (error) {
                console.error("Failed to fetch workspace files", error);
            }
        };

        fetchFiles();
        const interval = setInterval(fetchFiles, 5000); // Polling for now
        return () => clearInterval(interval);
    }, [activeSessionId]);

    const handleCreateWorkspace = async (e: React.FormEvent) => {
        e.preventDefault()
        if (newWorkspaceName.trim()) {
            await addWorkspace(newWorkspaceName)
            setNewWorkspaceName("")
            setIsCreatingWorkspace(false)
        }
    }

    const toggleWorkspace = (id: string) => {
        setExpandedWorkspaces(prev => ({ ...prev, [id]: !prev[id] }))
    }

    const toggleShowAllSessions = (id: string) => {
        setShowingAllSessions(prev => ({ ...prev, [id]: !prev[id] }))
    }

    const handleAddSession = (workspaceId: string) => {
        setPendingWorkspaceId(workspaceId)
        setIsModalOpen(true)
    }

    const handleModalSubmit = (name: string, target: string) => {
        if (pendingWorkspaceId) {
            addSession(pendingWorkspaceId, target, name)
            setIsModalOpen(false)
            setPendingWorkspaceId(null)
        }
    }

    // Deduplicate findings: group by detail (which usually contains port/service info)
    const processedFindings = useMemo(() => {
        const uniqueFindings = new Map<string, Finding & { count: number }>();
        findings.forEach(f => {
            const key = `${f.type}-${f.detail}`;
            if (uniqueFindings.has(key)) {
                uniqueFindings.get(key)!.count += 1;
            } else {
                uniqueFindings.set(key, { ...f, count: 1 });
            }
        });
        return Array.from(uniqueFindings.values());
    }, [findings]);

    const displayedFindings = showAllFindings ? processedFindings : processedFindings.slice(0, 20);

    return (
        <div className="pane sidebar flex flex-col h-full bg-[#252526] border-r border-[#333]">
            <div className="panel-header border-b border-[#333] p-2 flex justify-between items-center text-xs font-bold text-gray-400">
                <span className="flex items-center gap-2 tracking-tighter uppercase opacity-80">
                    <Layout size={14} className="text-blue-500" /> HACKER_CORE_V1
                </span>
                <Plus
                    className="cursor-pointer hover:text-white transition-colors"
                    size={14}
                    onClick={() => setIsCreatingWorkspace(true)}
                />
            </div>

            <div className="flex flex-col flex-1 overflow-y-auto custom-scrollbar">
                {/* Workspace Creation Input */}
                {isCreatingWorkspace && (
                    <form onSubmit={handleCreateWorkspace} className="p-2 border-b border-blue-500/30 bg-blue-500/5">
                        <input
                            autoFocus
                            type="text"
                            value={newWorkspaceName}
                            onChange={(e) => setNewWorkspaceName(e.target.value)}
                            onBlur={() => !newWorkspaceName && setIsCreatingWorkspace(false)}
                            placeholder="Workspace Name..."
                            className="w-full bg-[#1e1e1e] border border-[#444] rounded px-2 py-1 text-xs text-white focus:outline-none focus:border-blue-500"
                        />
                    </form>
                )}

                {/* WORKSPACES SECTION */}
                <div className="section mt-2">
                    <div className="px-2 py-1 text-[10px] font-bold text-gray-500 uppercase flex items-center gap-2 opacity-60">
                        <FolderTree size={12} /> WORKSPACES
                    </div>

                    {workspaces.map((ws: Workspace) => (
                        <div key={ws.id} className="flex flex-col">
                            <div
                                className="px-2 py-1.5 flex items-center justify-between hover:bg-[#2a2d2e] cursor-pointer group rounded-sm transition-all duration-150"
                                onClick={() => toggleWorkspace(ws.id)}
                            >
                                <div className="flex items-center gap-2 truncate">
                                    {expandedWorkspaces[ws.id] ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                                    <span className="text-sm text-gray-300 font-medium truncate">{ws.name}</span>
                                </div>
                                <Plus
                                    className="opacity-0 group-hover:opacity-100 hover:text-white transition-opacity"
                                    size={12}
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        handleAddSession(ws.id);
                                    }}
                                />
                            </div>

                            {expandedWorkspaces[ws.id] && (
                                <div className="ml-4 border-l border-[#333]">
                                    {(showingAllSessions[ws.id] ? ws.sessions : ws.sessions.slice(0, 5)).map((session: Session) => (
                                        <div
                                            key={session.session_id}
                                            onClick={() => setActiveSessionId(session.session_id)}
                                            className={`px-3 py-1.5 text-xs cursor-pointer hover:bg-[#2a2d2e] flex items-center gap-2 relative transition-all duration-150 rounded-l-md my-0.5 ${activeSessionId === session.session_id
                                                ? "bg-[#007acc]/20 text-blue-100 border-l-2 border-[#007acc] shadow-[inset_0_0_10px_rgba(0,122,204,0.1)]"
                                                : "text-gray-400"
                                                }`}
                                        >
                                            <div className={`w-1.5 h-1.5 rounded-full ${session.status === 'running' ? 'bg-green-500 animate-pulse' : 'bg-gray-500'}`} />
                                            <span className="font-mono opacity-80">{session.name || session.session_id.slice(0, 6)}</span>
                                            <span className="truncate flex-1 text-gray-500">({session.target})</span>
                                        </div>
                                    ))}

                                    {ws.sessions.length > 5 && (
                                        <div
                                            onClick={() => toggleShowAllSessions(ws.id)}
                                            className="px-8 py-1 text-[10px] text-blue-400 hover:text-blue-300 cursor-pointer font-bold uppercase tracking-widest"
                                        >
                                            {showingAllSessions[ws.id] ? "Show Less" : `See All (${ws.sessions.length})`}
                                        </div>
                                    )}

                                    {ws.sessions.length === 0 && (
                                        <div className="px-6 py-2 text-[10px] text-gray-500 italic">No active sessions</div>
                                    )}

                                    <div
                                        onClick={() => handleAddSession(ws.id)}
                                        className="px-6 py-1.5 text-[10px] text-gray-400 hover:text-white hover:bg-[#2a2d2e] cursor-pointer flex items-center gap-2 border-t border-[#333]/30 mt-1"
                                    >
                                        <Plus size={10} /> SPAWN_NEW_SESSION
                                    </div>
                                </div>
                            )}
                        </div>
                    ))}

                    {workspaces.length === 0 && !isCreatingWorkspace && (
                        <div
                            className="px-4 py-8 flex flex-col items-center justify-center gap-3 text-gray-600 hover:text-gray-400 cursor-pointer border border-dashed border-[#333] m-2 rounded-md hover:border-gray-500 transition-all duration-150"
                            onClick={() => setIsCreatingWorkspace(true)}
                        >
                            <Plus size={24} />
                            <span className="text-xs font-bold uppercase tracking-widest text-center">Spawn New Workspace</span>
                        </div>
                    )}
                </div>

                <div className="section mt-4">
                    <div className="p-2 text-[10px] font-bold text-gray-500 uppercase flex items-center gap-2 opacity-60">
                        <Globe size={12} /> EXPLORER
                    </div>
                    <div className="flex flex-col">
                        {workspaceFiles.length > 0 ? (
                            workspaceFiles.map(file => (
                                <div
                                    key={file}
                                    onClick={() => setActiveFile(file)}
                                    className={`px-4 py-1.5 text-xs cursor-pointer hover:bg-[#2a2d2e] flex items-center gap-2 transition-all duration-150 ${activeFile === file ? 'bg-[#37373d] text-white border-l-2 border-[#007acc]' : 'text-gray-400'}`}
                                >
                                    <FileText size={12} className="opacity-50" />
                                    <span className="truncate">{file}</span>
                                </div>
                            ))
                        ) : (
                            <div className="px-6 py-2 text-[10px] text-gray-500 italic">No files yet</div>
                        )}
                    </div>
                </div>

                <div className="section mt-4 mb-20">
                    <div className="p-2 text-[10px] font-bold text-gray-500 uppercase flex items-center gap-2 opacity-60">
                        <AlertCircle size={12} /> FINDINGS
                    </div>
                    <div className="overflow-y-auto">
                        {processedFindings.length === 0 ? (
                            <div className="px-4 py-2 text-xs text-gray-500 italic">No findings reported</div>
                        ) : (
                            <>
                                {displayedFindings.map((f, idx) => (
                                    <div key={idx} className="px-4 py-2 text-[11px] hover:bg-[#2a2d2e] cursor-pointer border-b border-[#333]/50 transition-all duration-150 m-1 rounded-sm">
                                        <div className="flex justify-between items-start">
                                            <div className={`font-bold uppercase inline-block px-1 rounded text-[9px] mb-1 ${f.severity === 'critical' ? 'bg-red-500/20 text-red-500' :
                                                f.severity === 'high' ? 'bg-orange-500/20 text-orange-500' :
                                                    f.severity === 'medium' ? 'bg-yellow-400/20 text-yellow-500' : 'bg-green-400/20 text-green-500'
                                                }`}>
                                                {f.severity}
                                            </div>
                                            {f.count > 1 && (
                                                <span className="text-[9px] bg-gray-700 text-gray-300 px-1 rounded">x{f.count}</span>
                                            )}
                                        </div>
                                        <div className="text-gray-400 leading-tight mt-0.5">
                                            <span className="text-white font-medium">{f.type}</span>: {f.detail}
                                        </div>
                                    </div>
                                ))}
                                {processedFindings.length > 20 && (
                                    <div
                                        onClick={() => setShowAllFindings(!showAllFindings)}
                                        className="px-4 py-2 text-[10px] text-blue-400 hover:text-blue-300 cursor-pointer flex items-center gap-1 font-bold"
                                    >
                                        <MoreHorizontal size={12} />
                                        {showAllFindings ? "SHOW_LESS" : `SHOW_MORE (${processedFindings.length - 20})`}
                                    </div>
                                )}
                            </>
                        )}
                    </div>
                </div>
            </div>
            <SpawnSessionModal
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                onSubmit={handleModalSubmit}
            />
        </div>
    )
}
