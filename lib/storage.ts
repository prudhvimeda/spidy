import { ACTIVE_SESSION_KEY, DEFAULT_SETTINGS, STORAGE_KEY } from "@/lib/constants";
import { SessionRecord } from "@/lib/types";
import { getSessionTitle, nowIso, parseJsonSafe, uid } from "@/lib/utils";

export function createEmptySession(): SessionRecord {
  const timestamp = nowIso();
  return {
    id: uid("session"),
    title: "New session",
    createdAt: timestamp,
    updatedAt: timestamp,
    messages: [],
    toolCalls: [],
    settings: DEFAULT_SETTINGS
  };
}

export function loadSessions(): SessionRecord[] {
  if (typeof window === "undefined") {
    return [];
  }

  const raw = window.localStorage.getItem(STORAGE_KEY);
  return parseJsonSafe<SessionRecord[]>(raw ?? "[]", []);
}

export function saveSessions(sessions: SessionRecord[]) {
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
}

export function loadActiveSessionId() {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage.getItem(ACTIVE_SESSION_KEY);
}

export function saveActiveSessionId(id: string) {
  window.localStorage.setItem(ACTIVE_SESSION_KEY, id);
}

export function normalizeSession(session: SessionRecord): SessionRecord {
  return {
    ...session,
    title: getSessionTitle(session.messages) || session.title || "New session",
    updatedAt: session.updatedAt || nowIso(),
    settings: { ...DEFAULT_SETTINGS, ...session.settings }
  };
}
