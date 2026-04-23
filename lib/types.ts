export type Role = "user" | "assistant" | "tool" | "system";

export type VoiceState = "idle" | "listening" | "processing" | "speaking" | "error";

export type StatusState = "ok" | "warn" | "error" | "idle";

export interface ChatMessage {
  id: string;
  role: Role;
  content: string;
  timestamp: string;
  name?: string;
  meta?: Record<string, string | number | boolean | null>;
}

export interface ToolCallRecord {
  id: string;
  name: string;
  input: string;
  output: string;
  durationMs: number;
  timestamp: string;
  status: "running" | "done" | "error";
}

export interface LatencyMetrics {
  sttMs: number | null;
  firstTokenMs: number | null;
  responseMs: number | null;
  ttsMs: number | null;
}

export interface StatusMap {
  mic: StatusState;
  stream: StatusState;
  backend: StatusState;
  model: StatusState;
  tts: StatusState;
}

export interface SessionSettings {
  model: string;
  temperature: number;
  autoListen: boolean;
  autoPlayVoice: boolean;
  voiceName: string;
  debugMode: boolean;
  assistantMuted: boolean;
  apiKey: string;
  baseUrl: string;
}

export interface SessionRecord {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  messages: ChatMessage[];
  toolCalls: ToolCallRecord[];
  settings: SessionSettings;
}

export interface AssistantRequest {
  sessionId: string;
  transcript: string;
  history: ChatMessage[];
  settings: SessionSettings;
}

export interface ToolDefinition {
  name: string;
  description: string;
  parameters: {
    type: "object";
    properties: Record<string, unknown>;
    required?: string[];
    additionalProperties?: boolean;
  };
}
