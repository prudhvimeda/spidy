import { cn } from "@/lib/utils";
import { StatusState } from "@/lib/types";

const theme: Record<StatusState, string> = {
  ok: "border-emerald-400/20 bg-emerald-400/10 text-emerald-200",
  warn: "border-amber-400/20 bg-amber-400/10 text-amber-200",
  error: "border-rose-400/20 bg-rose-400/10 text-rose-200",
  idle: "border-slate-400/20 bg-slate-400/10 text-slate-200"
};

export function StatusBadge({ label, state }: { label: string; state: StatusState }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium",
        theme[state]
      )}
    >
      <span className="h-2 w-2 rounded-full bg-current" />
      {label}
    </span>
  );
}
