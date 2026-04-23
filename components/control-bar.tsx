import { Keyboard, Mic, MicOff, OctagonX, Play, Square } from "lucide-react";
import { VoiceState } from "@/lib/types";
import { cn } from "@/lib/utils";

export function ControlBar({
  voiceState,
  autoListen,
  disabled,
  onToggleListen,
  onSubmitManualStop,
  onInterrupt
}: {
  voiceState: VoiceState;
  autoListen: boolean;
  disabled: boolean;
  onToggleListen: () => void;
  onSubmitManualStop: () => void;
  onInterrupt: () => void;
}) {
  const active = voiceState === "listening";

  return (
    <div className="glass panel-border flex flex-wrap items-center gap-3 rounded-3xl p-4 shadow-glow">
      <button
        onClick={onToggleListen}
        disabled={disabled}
        className={cn(
          "inline-flex items-center gap-2 rounded-2xl px-5 py-3 text-sm font-medium transition",
          active
            ? "bg-rose-500 text-white hover:bg-rose-400"
            : "bg-cyan-400/90 text-slate-950 hover:bg-cyan-300",
          disabled && "cursor-not-allowed opacity-50"
        )}
      >
        {active ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
        {active ? "Stop capture" : autoListen ? "Start auto listen" : "Push to talk"}
      </button>

      <button
        onClick={onSubmitManualStop}
        disabled={!active}
        className="inline-flex items-center gap-2 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-sm transition hover:bg-white/[0.08] disabled:opacity-40"
      >
        <Square className="h-4 w-4" />
        Finalize transcript
      </button>

      <button
        onClick={onInterrupt}
        className="inline-flex items-center gap-2 rounded-2xl border border-amber-400/20 bg-amber-400/10 px-4 py-3 text-sm text-amber-100 transition hover:bg-amber-400/20"
      >
        <OctagonX className="h-4 w-4" />
        Interrupt
      </button>

      <div className="ml-auto flex items-center gap-2 rounded-2xl border border-white/10 bg-white/[0.03] px-3 py-2 text-xs text-slate-300">
        <Keyboard className="h-4 w-4 text-cyan-200" />
        Hold Space for quick talk
      </div>

      <div className="rounded-2xl border border-white/10 bg-white/[0.03] px-3 py-2 text-xs text-slate-300">
        {voiceState === "speaking" ? (
          <span className="inline-flex items-center gap-2">
            <Play className="h-4 w-4 text-cyan-200" />
            Playing voice response
          </span>
        ) : (
          "Voice controls ready"
        )}
      </div>
    </div>
  );
}
