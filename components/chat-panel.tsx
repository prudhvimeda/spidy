import { ChatMessage } from "@/lib/types";
import { MessageBubble } from "@/components/message-bubble";

export function ChatPanel({ messages }: { messages: ChatMessage[] }) {
  return (
    <section className="glass panel-border flex min-h-[420px] flex-1 flex-col rounded-3xl p-5 shadow-glow">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <div className="text-xs uppercase tracking-[0.22em] text-rose-200/70">Conversation</div>
          <div className="text-lg font-semibold">Live chat stream</div>
        </div>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto pr-1">
        {messages.length === 0 ? (
          <div className="rounded-3xl border border-dashed border-white/10 bg-white/[0.03] p-8 text-sm leading-7 text-slate-300/80">
            Start speaking or type into the browser’s speech capture flow. Spidy will stream the reply here,
            show tool activity, and optionally read the answer aloud.
          </div>
        ) : (
          messages.map((message) => <MessageBubble key={message.id} message={message} />)
        )}
      </div>
    </section>
  );
}
