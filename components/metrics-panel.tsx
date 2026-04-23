import { ActivitySquare, Bug, Clock3, SearchCode } from "lucide-react";
import { LatencyMetrics, ToolCallRecord } from "@/lib/types";
import { formatTime } from "@/lib/utils";

function MetricCard({ label, value }: { label: string; value: number | null }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-4">
      <div className="text-xs uppercase tracking-[0.18em] text-slate-400">{label}</div>
      <div className="mt-2 text-2xl font-semibold text-slate-50">{value !== null ? `${value} ms` : "--"}</div>
    </div>
  );
}

export function MetricsPanel({
  metrics,
  toolCalls,
  logs,
  debugMode
}: {
  metrics: LatencyMetrics;
  toolCalls: ToolCallRecord[];
  logs: string[];
  debugMode: boolean;
}) {
  return (
    <aside className="glass panel-border flex h-full w-full max-w-sm flex-col rounded-3xl p-4 shadow-glow">
      <div className="mb-4 flex items-center gap-2">
        <ActivitySquare className="h-5 w-5 text-cyan-200" />
        <div>
          <div className="text-xs uppercase tracking-[0.22em] text-rose-200/70">Metrics</div>
          <div className="text-lg font-semibold">Observability</div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <MetricCard label="STT latency" value={metrics.sttMs} />
        <MetricCard label="First token" value={metrics.firstTokenMs} />
        <MetricCard label="Full response" value={metrics.responseMs} />
        <MetricCard label="TTS latency" value={metrics.ttsMs} />
      </div>

      <div className="mt-5 rounded-2xl border border-white/10 bg-white/[0.03] p-4">
        <div className="mb-3 flex items-center gap-2 text-sm font-medium">
          <SearchCode className="h-4 w-4 text-cyan-200" />
          Tool execution
        </div>
        <div className="max-h-64 space-y-3 overflow-y-auto pr-1">
          {toolCalls.length === 0 ? (
            <div className="text-sm text-slate-300/70">No tool activity yet.</div>
          ) : (
            [...toolCalls].reverse().map((call) => (
              <div key={call.id} className="rounded-2xl border border-white/10 bg-slate-950/30 p-3 text-sm">
                <div className="flex items-center justify-between gap-2">
                  <div className="font-medium text-slate-50">{call.name}</div>
                  <div className="text-xs text-slate-400">
                    <Clock3 className="mr-1 inline h-3 w-3" />
                    {call.durationMs} ms
                  </div>
                </div>
                <div className="mt-1 text-xs text-slate-400">{formatTime(call.timestamp)}</div>
                <div className="mt-2 line-clamp-3 text-xs leading-6 text-slate-300">{call.output}</div>
              </div>
            ))
          )}
        </div>
      </div>

      {debugMode ? (
        <div className="mt-5 flex min-h-0 flex-1 flex-col rounded-2xl border border-white/10 bg-white/[0.03] p-4">
          <div className="mb-3 flex items-center gap-2 text-sm font-medium">
            <Bug className="h-4 w-4 text-cyan-200" />
            Developer logs
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto rounded-2xl bg-slate-950/50 p-3 font-mono text-xs leading-6 text-slate-300">
            {logs.length === 0 ? "No logs yet." : logs.join("\n")}
          </div>
        </div>
      ) : null}
    </aside>
  );
}
