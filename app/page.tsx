"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { ChatPanel } from "@/components/chat-panel";
import { ControlBar } from "@/components/control-bar";
import { LiveCaptionBar } from "@/components/live-caption-bar";
import { MetricsPanel } from "@/components/metrics-panel";
import { SettingsModal } from "@/components/settings-modal";
import { Sidebar } from "@/components/sidebar";
import { TopBar } from "@/components/top-bar";
import { useAssistantStream } from "@/hooks/use-assistant-stream";
import { usePersistedSessions } from "@/hooks/use-persisted-sessions";
import { useSpeechRecognition } from "@/hooks/use-speech-recognition";
import { useSpeechSynthesis } from "@/hooks/use-speech-synthesis";
import { ChatMessage, LatencyMetrics, StatusMap, VoiceState } from "@/lib/types";
import { exportTranscript, nowIso, uid } from "@/lib/utils";

const initialMetrics: LatencyMetrics = {
  sttMs: null,
  firstTokenMs: null,
  responseMs: null,
  ttsMs: null
};

const initialStatus: StatusMap = {
  mic: "idle",
  stream: "idle",
  backend: "idle",
  model: "idle",
  tts: "idle"
};

export default function HomePage() {
  const {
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
  } = usePersistedSessions();
  const speech = useSpeechRecognition();
  const tts = useSpeechSynthesis();
  const assistant = useAssistantStream();
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [voiceState, setVoiceState] = useState<VoiceState>("idle");
  const [finalTranscript, setFinalTranscript] = useState("");
  const [metrics, setMetrics] = useState<LatencyMetrics>(initialMetrics);
  const [status, setStatus] = useState<StatusMap>(initialStatus);
  const [logs, setLogs] = useState<string[]>([]);

  const sessionSettings = activeSession?.settings;
  const messages = useMemo(() => activeSession?.messages ?? [], [activeSession?.messages]);
  const toolCalls = useMemo(() => activeSession?.toolCalls ?? [], [activeSession?.toolCalls]);

  useEffect(() => {
    let cancelled = false;
    fetch("/api/health")
      .then((response) => response.json())
      .then((data: { ok: boolean; modelConfigured: boolean }) => {
        if (cancelled) {
          return;
        }
        setStatus((current) => ({
          ...current,
          backend: data.ok ? "ok" : "error",
          model: data.modelConfigured ? "ok" : "warn",
          tts: tts.supported ? "ok" : "warn",
          mic: speech.supported ? "ok" : "warn"
        }));
      })
      .catch(() => {
        if (!cancelled) {
          setStatus((current) => ({ ...current, backend: "error" }));
        }
      });
    return () => {
      cancelled = true;
    };
  }, [speech.supported, tts.supported]);

  const pushLog = useCallback((message: string) => {
    setLogs((current) => [`[${new Date().toLocaleTimeString()}] ${message}`, ...current].slice(0, 200));
  }, []);

  const submitTranscript = useCallback(async (transcript: string) => {
    if (!activeSession || !sessionSettings) {
      return;
    }
    const clean = transcript.trim();
    if (!clean) {
      setVoiceState("error");
      pushLog("Empty transcript rejected.");
      return;
    }

    const userMessage: ChatMessage = {
      id: uid("msg"),
      role: "user",
      content: clean,
      timestamp: nowIso()
    };
    const assistantMessageId = uid("msg");
    let assistantDraft = "";
    appendMessage(activeSession.id, userMessage);
    appendMessage(activeSession.id, {
      id: assistantMessageId,
      role: "assistant",
      content: "",
      timestamp: nowIso(),
      meta: { streaming: true }
    });

    setFinalTranscript(clean);
    setVoiceState("processing");
    setStatus((current) => ({ ...current, stream: "ok" }));
    const startedAt = performance.now();
    setMetrics((current) => ({ ...current, firstTokenMs: null, responseMs: null }));
    pushLog(`Submitting transcript: ${clean}`);

    try {
      const result = await assistant.start(
        {
          sessionId: activeSession.id,
          transcript: clean,
          history: [...messages, userMessage],
          settings: sessionSettings
        },
        {
          onToken: (value) => {
            assistantDraft += value;
            replaceAssistantDraft(activeSession.id, assistantMessageId, assistantDraft);
          },
          onToolStart: (value) => {
            appendToolCall(activeSession.id, {
              id: value.id,
              name: value.name,
              input: value.input,
              output: "Running...",
              durationMs: 0,
              timestamp: nowIso(),
              status: "running"
            });
            pushLog(`Tool start: ${value.name}`);
          },
          onToolEnd: (value) => {
            appendToolCall(activeSession.id, value);
            pushLog(`Tool end: ${value.name} (${value.durationMs} ms)`);
          },
          onMetric: (key, value) => {
            setMetrics((current) => ({ ...current, [key]: value }));
          }
        }
      );

      replaceAssistantDraft(activeSession.id, assistantMessageId, result.text);
      const responseMs = Math.round(performance.now() - startedAt);
      setMetrics((current) => ({ ...current, responseMs }));
      pushLog(`Assistant response completed in ${responseMs} ms.`);

      if (sessionSettings.autoPlayVoice && !sessionSettings.assistantMuted) {
        setVoiceState("speaking");
        tts.speak(result.text, sessionSettings.voiceName, {
          onStart: (latencyMs) => setMetrics((current) => ({ ...current, ttsMs: latencyMs })),
          onEnd: () => setVoiceState("idle")
        });
      } else {
        setVoiceState("idle");
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : "Assistant request failed.";
      replaceAssistantDraft(activeSession.id, assistantMessageId, `Error: ${message}`);
      setVoiceState("error");
      setStatus((current) => ({ ...current, stream: "error" }));
      pushLog(message);
    }
  }, [
    activeSession,
    appendMessage,
    appendToolCall,
    assistant,
    messages,
    pushLog,
    replaceAssistantDraft,
    sessionSettings,
    tts
  ]);

  const finalizeListening = useCallback(() => {
    speech.stop();
    setVoiceState("processing");
  }, [speech]);

  const startListening = useCallback(() => {
    const sttStartedAt = performance.now();
    setStatus((current) => ({ ...current, mic: "ok" }));
    setVoiceState("listening");
    speech.start((transcript) => {
      setMetrics((current) => ({ ...current, sttMs: Math.round(performance.now() - sttStartedAt) }));
      void submitTranscript(transcript);
    });
  }, [speech, submitTranscript]);

  const toggleListening = useCallback(() => {
    if (voiceState === "listening") {
      finalizeListening();
      return;
    }
    if (!speech.supported) {
      setVoiceState("error");
      setStatus((current) => ({ ...current, mic: "warn" }));
      pushLog("Speech recognition unsupported in this browser.");
      return;
    }
    startListening();
  }, [finalizeListening, pushLog, speech.supported, startListening, voiceState]);

  function interrupt() {
    speech.abort();
    tts.cancel();
    setVoiceState("idle");
    pushLog("Voice interaction interrupted.");
  }

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.code === "Space" && !event.repeat && voiceState === "idle") {
        event.preventDefault();
        toggleListening();
      }
    }
    function onKeyUp(event: KeyboardEvent) {
      if (event.code === "Space" && voiceState === "listening" && !(sessionSettings?.autoListen ?? false)) {
        event.preventDefault();
        finalizeListening();
      }
    }
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
    };
  }, [finalizeListening, sessionSettings?.autoListen, toggleListening, voiceState]);

  const transcriptLabel = useMemo(() => {
    return speech.interimTranscript;
  }, [speech.interimTranscript]);

  if (!hydrated || !activeSession || !sessionSettings) {
    return <main className="min-h-screen bg-ink" />;
  }

  return (
    <main className="relative min-h-screen bg-noise px-4 py-4 text-slate-50 md:px-6">
      <div className="thread-grid pointer-events-none absolute inset-0 opacity-40" />
      <div className="mx-auto flex max-w-[1800px] flex-col gap-4">
        <TopBar status={status} settings={sessionSettings} onOpenSettings={() => setSettingsOpen(true)} />

        <div className="grid gap-4 xl:grid-cols-[280px_minmax(0,1fr)_360px]">
          <Sidebar
            sessions={sessions}
            activeSessionId={activeSessionId}
            onSelect={setActiveSessionId}
            onCreate={createSession}
            onClear={clearActiveSession}
          />

          <div className="flex min-h-[80vh] flex-col gap-4">
            <ChatPanel messages={messages} />
            <ControlBar
              voiceState={voiceState}
              autoListen={sessionSettings.autoListen}
              disabled={assistant.pending}
              onToggleListen={toggleListening}
              onSubmitManualStop={finalizeListening}
              onInterrupt={interrupt}
            />
            <div className="flex flex-wrap gap-3">
              <button
                onClick={() => exportTranscript(activeSession)}
                className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-sm transition hover:bg-white/[0.08]"
              >
                Export transcript
              </button>
              <button
                onClick={() => {
                  if (messages.length > 0) {
                    const latestUser = [...messages].reverse().find((message) => message.role === "user");
                    if (latestUser) {
                      void submitTranscript(latestUser.content);
                    }
                  }
                }}
                className="rounded-2xl border border-cyan-400/20 bg-cyan-400/10 px-4 py-3 text-sm text-cyan-50 transition hover:bg-cyan-400/20"
              >
                Retry latest request
              </button>
            </div>
            <LiveCaptionBar
              voiceState={voiceState}
              interimTranscript={transcriptLabel}
              finalTranscript={finalTranscript}
              muted={sessionSettings.assistantMuted}
              onToggleMute={() =>
                updateSettings(activeSession.id, {
                  ...sessionSettings,
                  assistantMuted: !sessionSettings.assistantMuted
                })
              }
            />
          </div>

          <MetricsPanel
            metrics={metrics}
            toolCalls={toolCalls}
            logs={logs}
            debugMode={sessionSettings.debugMode}
          />
        </div>
      </div>

      <SettingsModal
        open={settingsOpen}
        settings={sessionSettings}
        voices={tts.voices}
        onChange={(value) => updateSettings(activeSession.id, value)}
        onClose={() => setSettingsOpen(false)}
      />
    </main>
  );
}
