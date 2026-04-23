import { Copy, Wrench } from "lucide-react";
import { ChatMessage } from "@/lib/types";
import { cn, formatTime } from "@/lib/utils";

const roleTheme = {
  user: "border-cyan-400/20 bg-cyan-400/10",
  assistant: "border-violet-400/20 bg-violet-400/10",
  tool: "border-amber-400/20 bg-amber-400/10",
  system: "border-slate-400/20 bg-slate-400/10"
};

export function MessageBubble({ message }: { message: ChatMessage }) {
  async function copyMessage() {
    await navigator.clipboard.writeText(message.content);
  }

  return (
    <div className={cn("rounded-3xl border p-4", roleTheme[message.role])}>
      <div className="mb-3 flex items-center justify-between gap-4">
        <div className="flex items-center gap-2 text-xs uppercase tracking-[0.18em] text-slate-200/80">
          {message.role === "tool" ? <Wrench className="h-4 w-4" /> : null}
          <span>{message.role}</span>
          {message.name ? <span className="text-cyan-200/70">{message.name}</span> : null}
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-300/60">
          <span>{formatTime(message.timestamp)}</span>
          <button
            onClick={copyMessage}
            className="rounded-full border border-white/10 p-1 transition hover:bg-white/10"
            aria-label="Copy message"
          >
            <Copy className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
      <div className="whitespace-pre-wrap text-sm leading-7 text-slate-50">{message.content}</div>
    </div>
  );
}
