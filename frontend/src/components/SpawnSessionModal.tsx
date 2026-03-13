import React, { useState, useEffect, useRef } from 'react';
import { X, Globe, Terminal } from 'lucide-react';

interface SpawnSessionModalProps {
    isOpen: boolean;
    onClose: () => void;
    onSubmit: (name: string, target: string) => void;
}

export function SpawnSessionModal({ isOpen, onClose, onSubmit }: SpawnSessionModalProps) {
    const [name, setName] = useState('');
    const [target, setTarget] = useState('127.0.0.1');
    const firstInputRef = useRef<HTMLInputElement>(null);

    useEffect(() => {
        if (isOpen) {
            setName('');
            setTarget('127.0.0.1');
            setTimeout(() => {
                firstInputRef.current?.focus();
            }, 100);
        }
    }, [isOpen]);

    useEffect(() => {
        const handleEscape = (e: KeyboardEvent) => {
            if (e.key === 'Escape') onClose();
        };

        if (isOpen) {
            window.addEventListener('keydown', handleEscape);
        }

        return () => {
            window.removeEventListener('keydown', handleEscape);
        };
    }, [isOpen, onClose]);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (target.trim()) {
            onSubmit(name.trim() || `Session_${Math.random().toString(36).substring(7)}`, target.trim());
            onClose();
        }
    };

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm animate-in fade-in duration-200">
            <div
                className="w-full max-w-md bg-[#1e1e1e] border border-[#333] shadow-2xl rounded-lg overflow-hidden animate-in zoom-in-95 duration-200"
                onClick={(e) => e.stopPropagation()}
            >
                <div className="flex items-center justify-between px-4 py-3 bg-[#252526] border-b border-[#333]">
                    <div className="flex items-center gap-2 text-blue-400 font-bold text-xs uppercase tracking-widest">
                        <Terminal size={14} /> SPAWN_NEW_SESSION
                    </div>
                    <button
                        onClick={onClose}
                        className="text-gray-500 hover:text-white transition-colors"
                    >
                        <X size={18} />
                    </button>
                </div>

                <form onSubmit={handleSubmit} className="p-6 space-y-4">
                    <div className="space-y-1.5">
                        <label className="text-[10px] uppercase font-bold text-gray-500 tracking-wider flex items-center gap-2">
                            Session Alias (Optional)
                        </label>
                        <input
                            ref={firstInputRef}
                            type="text"
                            value={name}
                            onChange={(e) => setName(e.target.value)}
                            placeholder="e.g., Initial Scan"
                            className="w-full bg-[#252526] border border-[#333] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500 transition-colors"
                        />
                    </div>

                    <div className="space-y-1.5">
                        <label className="text-[10px] uppercase font-bold text-gray-500 tracking-wider flex items-center gap-2">
                            <Globe size={10} /> Target IP or Domain
                        </label>
                        <input
                            required
                            type="text"
                            value={target}
                            onChange={(e) => setTarget(e.target.value)}
                            placeholder="192.168.1.1 or example.com"
                            className="w-full bg-[#252526] border border-[#333] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500 transition-colors"
                        />
                    </div>

                    <div className="flex items-center justify-end gap-3 mt-8">
                        <button
                            type="button"
                            onClick={onClose}
                            className="px-4 py-2 text-xs font-bold text-gray-400 hover:text-white uppercase transition-colors"
                        >
                            Cancel
                        </button>
                        <button
                            type="submit"
                            className="px-6 py-2 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold uppercase rounded shadow-lg transition-all active:scale-95"
                        >
                            Spawn Session
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}
