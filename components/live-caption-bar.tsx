import { AudioLines, LoaderCircle, Mic, Volume2, VolumeX } from "lucide-react";
import { VoiceState } from "@/lib/types";
import { cn } from "@/lib/utils";

function WaveDots({ active }: { active: boolean }) {
  return (
    <div className="flex items-end gap-1">
      {[12, 18, 10, 20, 14].map((height, index) => (
        <span
          key={height}
          className={cn(
            "w-1 rounded-full bg-cyan-300/80 transition-all",
            active ? "animate-pulse" : "opacity-40"
          )}
          style={{ height, animationDelay: `${index * 120}ms` }}
        />
      ))}
    </div>
  );
}

export function LiveCaptionBar({
  voiceState,
  interimTranscript,
  finalTranscript,
  muted,
  onToggleMute
}: {
  voiceState: VoiceState;
  interimTranscript: string;
  finalTranscript: string;
  muted: boolean;
  onToggleMute: () => void;
}) {
  const label =
    voiceState === "listening"
      ? "Listening..."
      : voiceState === "processing"
        ? "Spidy is thinking..."
        : voiceState === "speaking"
          ? "Speaking..."
          : voiceState === "error"
            ? "Voice error"
            : "Ready";

  return (
    <div className="glass panel-border rounded-3xl p-4 shadow-glow">
      <div className="mb-3 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="relative flex h-12 w-12 items-center justify-center rounded-2xl border border-rose-400/20 bg-rose-400/10">
            {voiceState === "processing" ? (
              <LoaderCircle className="h-5 w-5 animate-spin text-cyan-200" />
            ) : voiceState === "speaking" ? (
              <AudioLines className="h-5 w-5 text-cyan-200" />
            ) : (
              <Mic className="h-5 w-5 text-cyan-200" />
            )}
            {voiceState === "listening" ? (
              <span className="pulse-ring absolute inset-0 rounded-2xl border border-rose-300/40" />
            ) : null}
          </div>
          <div>
            <div className="text-sm font-medium text-slate-50">{label}</div>
            <div className="flex items-center gap-3 text-xs text-slate-300/70">
              <WaveDots active={voiceState === "listening" || voiceState === "speaking"} />
              <span>Live transcript rail</span>
            </div>
          </div>
        </div>

        <button
          onClick={onToggleMute}
          className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 transition hover:bg-white/[0.08]"
        >
          {muted ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
        </button>
      </div>

      <div className="min-h-20 rounded-2xl border border-white/10 bg-slate-950/70 p-4 text-sm leading-7 text-slate-100">
        <span className="text-slate-400">Final:</span> {finalTranscript || "Nothing captured yet."}
        <div className="mt-2 text-rose-200/90">
          <span className="text-slate-400">Interim:</span> {interimTranscript || "Waiting for speech..."}
        </div>
      </div>
    </div>
  );
}
