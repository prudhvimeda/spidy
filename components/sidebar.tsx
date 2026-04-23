"use client";

import { MessageSquarePlus, Trash2 } from "lucide-react";
import { SessionRecord } from "@/lib/types";
import { cn, formatTime, truncate } from "@/lib/utils";

export function Sidebar({
  sessions,
  activeSessionId,
  onSelect,
  onCreate,
  onClear
}: {
  sessions: SessionRecord[];
  activeSessionId: string;
  onSelect: (id: string) => void;
  onCreate: () => void;
  onClear: () => void;
}) {
  return (
    <aside className="glass panel-border flex h-full w-full max-w-xs flex-col rounded-3xl p-4 shadow-glow">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <div className="text-xs uppercase tracking-[0.22em] text-rose-200/70">Sessions</div>
          <div className="text-lg font-semibold">Spidy history</div>
        </div>
        <button
          onClick={onCreate}
          className="rounded-2xl border border-rose-400/20 bg-rose-400/10 p-2 text-rose-100 transition hover:bg-rose-400/20"
          aria-label="Create session"
        >
          <MessageSquarePlus className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-2 overflow-y-auto pr-1">
        {sessions.map((session) => (
          <button
            key={session.id}
            onClick={() => onSelect(session.id)}
            className={cn(
              "w-full rounded-2xl border p-3 text-left transition",
              session.id === activeSessionId
                ? "border-rose-400/30 bg-rose-400/10"
                : "border-white/5 bg-white/[0.03] hover:border-white/10 hover:bg-white/[0.05]"
            )}
          >
            <div className="mb-1 text-sm font-medium">{truncate(session.title, 28)}</div>
            <div className="text-xs text-slate-300/70">
              {session.messages.length} messages • {formatTime(session.updatedAt)}
            </div>
          </button>
        ))}
      </div>

      <button
        onClick={onClear}
        className="mt-4 inline-flex items-center justify-center gap-2 rounded-2xl border border-rose-400/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-100 transition hover:bg-rose-400/20"
      >
        <Trash2 className="h-4 w-4" />
        Clear conversation
      </button>
    </aside>
  );
}
