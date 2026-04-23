"use client";

import { useState } from "react";
import { AssistantRequest, ToolCallRecord } from "@/lib/types";

interface StreamResult {
  text: string;
  toolCalls: ToolCallRecord[];
  metrics: Record<string, number>;
}

export function useAssistantStream() {
  const [pending, setPending] = useState(false);

  async function start(
    payload: AssistantRequest,
    handlers: {
      onToken: (value: string) => void;
      onToolStart: (value: { id: string; name: string; input: string }) => void;
      onToolEnd: (value: ToolCallRecord) => void;
      onMetric: (key: string, value: number) => void;
    }
  ): Promise<StreamResult> {
    setPending(true);
    const response = await fetch("/api/assistant", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (!response.ok || !response.body) {
      setPending(false);
      const message = await response.text();
      throw new Error(message || "Assistant request failed.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let fullText = "";
    let donePayload: { text: string; toolCalls: ToolCallRecord[] } | null = null;
    const metrics: Record<string, number> = {};

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) {
          break;
        }
        buffer += decoder.decode(value, { stream: true });
        const packets = buffer.split("\n\n");
        buffer = packets.pop() ?? "";

        for (const packet of packets) {
          const eventMatch = packet.match(/event: ([^\n]+)/);
          const dataMatch = packet.match(/data: (.+)$/m);
          if (!eventMatch || !dataMatch) {
            continue;
          }
          const eventName = eventMatch[1];
          const data = JSON.parse(dataMatch[1]) as unknown;
          if (eventName === "token") {
            const value = (data as { value: string }).value;
            fullText += value;
            handlers.onToken(value);
          }
          if (eventName === "tool-start") {
            handlers.onToolStart(data as { id: string; name: string; input: string });
          }
          if (eventName === "tool-end") {
            handlers.onToolEnd(data as ToolCallRecord);
          }
          if (eventName === "metric") {
            const metric = data as { key: string; value: number };
            metrics[metric.key] = metric.value;
            handlers.onMetric(metric.key, metric.value);
          }
          if (eventName === "done") {
            donePayload = data as { text: string; toolCalls: ToolCallRecord[] };
          }
          if (eventName === "error") {
            throw new Error((data as { message: string }).message);
          }
        }
      }
    } finally {
      setPending(false);
    }

    return {
      text: donePayload?.text ?? fullText,
      toolCalls: donePayload?.toolCalls ?? [],
      metrics
    };
  }

  return {
    pending,
    start
  };
}
