"use client";

import { Bot, Mic, PlugZap, Volume2 } from "lucide-react";
import { SessionSettings, StatusMap } from "@/lib/types";
import { StatusBadge } from "@/components/status-badge";
import { SpidyLogo } from "@/components/spidy-logo";

export function TopBar({
  status,
  settings,
  onOpenSettings
}: {
  status: StatusMap;
  settings: SessionSettings;
  onOpenSettings: () => void;
}) {
  return (
    <div className="glass panel-border flex flex-wrap items-center justify-between gap-3 rounded-3xl px-5 py-4 shadow-glow">
      <div className="flex items-center gap-4">
        <div className="hero-web rounded-3xl border border-rose-400/20 bg-black/30 p-2">
          <SpidyLogo className="h-14 w-14" />
        </div>
        <div>
          <div className="text-xs uppercase tracking-[0.26em] text-rose-200/70">Voice Agent</div>
          <div className="flex items-center gap-3">
            <h1 className="text-3xl font-semibold text-gradient">Spidy</h1>
          <span className="rounded-full border border-white/10 bg-white/[0.05] px-3 py-1 text-xs text-slate-300">
            OpenClaw-style loop
          </span>
        </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge label="Mic" state={status.mic} />
        <StatusBadge label="Stream" state={status.stream} />
        <StatusBadge label="Backend" state={status.backend} />
        <StatusBadge label="Model" state={status.model} />
        <StatusBadge label="TTS" state={status.tts} />
      </div>

      <div className="flex items-center gap-2 text-sm text-slate-300">
        <span className="inline-flex items-center gap-2 rounded-full border border-white/10 px-3 py-1">
          <Bot className="h-4 w-4 text-cyan-300" />
          {settings.model}
        </span>
        <span className="inline-flex items-center gap-2 rounded-full border border-white/10 px-3 py-1">
          <Mic className="h-4 w-4 text-cyan-300" />
          {settings.autoListen ? "Auto listen" : "Push to talk"}
        </span>
        <span className="inline-flex items-center gap-2 rounded-full border border-white/10 px-3 py-1">
          <Volume2 className="h-4 w-4 text-cyan-300" />
          {settings.assistantMuted ? "Muted" : "Voice on"}
        </span>
        <button
          onClick={onOpenSettings}
          className="inline-flex items-center gap-2 rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1 text-cyan-100 transition hover:bg-cyan-400/20"
        >
          <PlugZap className="h-4 w-4" />
          Settings
        </button>
      </div>
    </div>
  );
}
