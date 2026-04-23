import { ChatMessage, SessionRecord } from "@/lib/types";

export function cn(...parts: Array<string | false | null | undefined>) {
  return parts.filter(Boolean).join(" ");
}

export function uid(prefix = "id") {
  return `${prefix}_${Math.random().toString(36).slice(2, 10)}`;
}

export function nowIso() {
  return new Date().toISOString();
}

export function formatTime(iso: string) {
  return new Intl.DateTimeFormat([], {
    hour: "2-digit",
    minute: "2-digit"
  }).format(new Date(iso));
}

export function getSessionTitle(messages: ChatMessage[]) {
  const firstUser = messages.find((message) => message.role === "user");
  return firstUser ? truncate(firstUser.content, 36) : "New session";
}

export function truncate(value: string, max = 120) {
  return value.length > max ? `${value.slice(0, max - 1)}…` : value;
}

export function exportTranscript(session: SessionRecord) {
  const body = session.messages
    .map((message) => {
      const name = message.name ? ` (${message.name})` : "";
      return `[${message.timestamp}] ${message.role}${name}: ${message.content}`;
    })
    .join("\n\n");
  const blob = new Blob([body], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${session.title.toLowerCase().replace(/\s+/g, "-") || "spidy-session"}.txt`;
  link.click();
  URL.revokeObjectURL(url);
}

export function parseJsonSafe<T>(value: string, fallback: T): T {
  try {
    return JSON.parse(value) as T;
  } catch {
    return fallback;
  }
}
