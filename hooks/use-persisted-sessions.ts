"use client";

import { useEffect, useMemo, useState } from "react";
import { createEmptySession, loadActiveSessionId, loadSessions, normalizeSession, saveActiveSessionId, saveSessions } from "@/lib/storage";
import { ChatMessage, SessionRecord, SessionSettings, ToolCallRecord } from "@/lib/types";
import { getSessionTitle, nowIso } from "@/lib/utils";

export function usePersistedSessions() {
  const [sessions, setSessions] = useState<SessionRecord[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string>("");
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    const stored = loadSessions().map(normalizeSession);
    const initialSessions = stored.length ? stored : [createEmptySession()];
    const activeId = loadActiveSessionId() ?? initialSessions[0].id;
    setSessions(initialSessions);
    setActiveSessionId(activeId);
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) {
      return;
    }
    saveSessions(sessions);
    saveActiveSessionId(activeSessionId);
  }, [sessions, activeSessionId, hydrated]);

  const activeSession = useMemo(() => {
    return sessions.find((session) => session.id === activeSessionId) ?? sessions[0] ?? null;
  }, [sessions, activeSessionId]);

  function ensureActiveSession() {
    if (activeSession) {
      return activeSession.id;
    }
    const fresh = createEmptySession();
    setSessions([fresh]);
    setActiveSessionId(fresh.id);
    return fresh.id;
  }

  function updateSession(
    sessionId: string,
    updater: (session: SessionRecord) => SessionRecord
  ) {
    setSessions((current) =>
      current.map((session) => {
        if (session.id !== sessionId) {
          return session;
        }
        const next = updater(session);
        return normalizeSession({
          ...next,
          title: getSessionTitle(next.messages) || next.title,
          updatedAt: nowIso()
        });
      })
    );
  }

  function createSession() {
    const fresh = createEmptySession();
    setSessions((current) => [fresh, ...current]);
    setActiveSessionId(fresh.id);
  }

  function clearActiveSession() {
    const id = ensureActiveSession();
    updateSession(id, (session) => ({
      ...session,
      messages: [],
      toolCalls: []
    }));
  }

  function appendMessage(sessionId: string, message: ChatMessage) {
    updateSession(sessionId, (session) => ({
      ...session,
      messages: [...session.messages, message]
    }));
  }

  function replaceAssistantDraft(sessionId: string, messageId: string, content: string) {
    updateSession(sessionId, (session) => ({
      ...session,
      messages: session.messages.map((message) =>
        message.id === messageId ? { ...message, content } : message
      )
    }));
  }

  function appendToolCall(sessionId: string, record: ToolCallRecord) {
    updateSession(sessionId, (session) => {
      const existing = session.toolCalls.filter((entry) => entry.id !== record.id);
      return {
        ...session,
        toolCalls: [...existing, record]
      };
    });
  }

  function updateSettings(sessionId: string, settings: SessionSettings) {
    updateSession(sessionId, (session) => ({
      ...session,
      settings
    }));
  }

  return {
    hydrated,
    sessions,
    activeSession,
    activeSessionId,
    setActiveSessionId,
    createSession,
    clearActiveSession,
    appendMessage,
    replaceAssistantDraft,
    appendToolCall,
    updateSettings
  };
}
