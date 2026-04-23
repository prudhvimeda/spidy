import { recallMemory, storeMemory } from "@/lib/agent/memory-store";
import { openUrl, webSearch } from "@/lib/agent/research";
import { TOOL_DEFINITIONS } from "@/lib/agent/tools";
import { SPIDY_SYSTEM_PROMPT } from "@/lib/constants";
import { createChatCompletion, getEffectiveModel, toProviderMessages } from "@/lib/agent/provider";
import { ChatMessage, SessionSettings, ToolCallRecord } from "@/lib/types";
import { nowIso, truncate, uid } from "@/lib/utils";

type EventWriter = (event: string, data: unknown) => void;
type ProviderMessage = Record<string, unknown>;

function parseToolArgs(value: unknown) {
  if (typeof value !== "string") {
    return {};
  }

  try {
    return JSON.parse(value) as Record<string, unknown>;
  } catch {
    return {};
  }
}

async function runTool(sessionId: string, name: string, args: Record<string, unknown>) {
  switch (name) {
    case "web_search": {
      return webSearch(String(args.query ?? ""));
    }
    case "summarize_results": {
      const results = Array.isArray(args.results) ? args.results.map(String) : [];
      return results.length
        ? results.map((result, index) => `${index + 1}. ${truncate(result, 180)}`).join("\n")
        : "No results to summarize.";
    }
    case "open_url": {
      return openUrl(String(args.url ?? ""));
    }
    case "memory_store": {
      return storeMemory(sessionId, String(args.key ?? ""), String(args.value ?? ""));
    }
    case "memory_recall": {
      return recallMemory(sessionId, String(args.query ?? ""));
    }
    default:
      throw new Error(`Unknown tool: ${name}`);
  }
}

async function readStreamResponse(
  response: Response,
  writer: EventWriter,
  startedAt: number
) {
  const reader = response.body?.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let fullText = "";
  let firstTokenSent = false;

  if (!reader) {
    return "";
  }

  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }

    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() ?? "";

    for (const chunk of chunks) {
      const lines = chunk.split("\n");
      for (const line of lines) {
        if (!line.startsWith("data: ")) {
          continue;
        }
        const payload = line.slice(6).trim();
        if (payload === "[DONE]") {
          continue;
        }
        try {
          const parsed = JSON.parse(payload) as {
            choices?: Array<{
              delta?: { content?: string };
            }>;
          };
          const delta = parsed.choices?.[0]?.delta?.content;
          if (!delta) {
            continue;
          }
          if (!firstTokenSent) {
            writer("metric", { key: "firstTokenMs", value: Date.now() - startedAt });
            firstTokenSent = true;
          }
          fullText += delta;
          writer("token", { value: delta });
        } catch {
          continue;
        }
      }
    }
  }

  return fullText;
}

async function streamMockResponse(text: string, writer: EventWriter, startedAt: number) {
  const parts = text.split(/(\s+)/).filter(Boolean);
  let full = "";
  let firstTokenSent = false;
  for (const part of parts) {
    await new Promise((resolve) => setTimeout(resolve, 28));
    if (!firstTokenSent) {
      writer("metric", { key: "firstTokenMs", value: Date.now() - startedAt });
      firstTokenSent = true;
    }
    full += part;
    writer("token", { value: part });
  }
  return full;
}

function buildFallbackAnswer(transcript: string, toolCalls: ToolCallRecord[]) {
  const latestTool = toolCalls.at(-1);
  const toolLine = latestTool
    ? `I used ${latestTool.name} to help with this request.`
    : "I handled this in local fallback mode.";
  return `${toolLine} Here’s the short answer: ${truncate(
    transcript,
    180
  )}. If you add an OpenAI-compatible API key, I’ll switch from mock reasoning to live model responses automatically.`;
}

export async function runAgentStream({
  sessionId,
  transcript,
  history,
  settings,
  writer,
  signal
}: {
  sessionId: string;
  transcript: string;
  history: ChatMessage[];
  settings: SessionSettings;
  writer: EventWriter;
  signal?: AbortSignal;
}) {
  const model = getEffectiveModel(settings);
  const providerMessages = toProviderMessages(history, SPIDY_SYSTEM_PROMPT);
  const toolRecords: ToolCallRecord[] = [];
  let workingMessages: ProviderMessage[] = [...providerMessages];
  let remainingSteps = 4;

  while (remainingSteps > 0) {
    remainingSteps -= 1;
    const completion = await createChatCompletion(
      {
        model,
        messages: workingMessages,
        tools: TOOL_DEFINITIONS.map((tool) => ({
          type: "function",
          function: {
            name: tool.name,
            description: tool.description,
            parameters: tool.parameters
          }
        })),
        temperature: settings.temperature,
        apiKey: settings.apiKey,
        baseUrl: settings.baseUrl
      },
      signal
    );

    if (!completion) {
      break;
    }

    const payload = (await completion.json()) as {
      choices?: Array<{
        message?: {
          content?: string;
          tool_calls?: Array<{
            id?: string;
            function?: { name?: string; arguments?: string };
          }>;
        };
      }>;
    };

    const message = payload.choices?.[0]?.message;
    const toolCalls = message?.tool_calls ?? [];

    if (toolCalls.length === 0) {
      workingMessages.push({
        role: "assistant",
        content: message?.content ?? ""
      });
      break;
    }

    workingMessages.push({
      role: "assistant",
      content: message?.content ?? "",
      tool_calls: toolCalls
    });

    for (const toolCall of toolCalls) {
      const toolName = toolCall.function?.name ?? "unknown";
      const toolId = toolCall.id ?? uid("tool");
      const args = parseToolArgs(toolCall.function?.arguments);
      const startedAt = Date.now();
      writer("tool-start", { id: toolId, name: toolName, input: JSON.stringify(args) });

      try {
        const output = await runTool(sessionId, toolName, args);
        const durationMs = Date.now() - startedAt;
        const record: ToolCallRecord = {
          id: toolId,
          name: toolName,
          input: JSON.stringify(args),
          output: typeof output === "string" ? output : JSON.stringify(output),
          durationMs,
          timestamp: nowIso(),
          status: "done"
        };
        toolRecords.push(record);
        writer("tool-end", record);
        workingMessages.push({
          role: "tool",
          tool_call_id: toolId,
          content: record.output
        });
      } catch (error) {
        const durationMs = Date.now() - startedAt;
        const record: ToolCallRecord = {
          id: toolId,
          name: toolName,
          input: JSON.stringify(args),
          output: error instanceof Error ? error.message : "Tool execution failed.",
          durationMs,
          timestamp: nowIso(),
          status: "error"
        };
        toolRecords.push(record);
        writer("tool-end", record);
        workingMessages.push({
          role: "tool",
          tool_call_id: toolId,
          content: `Error: ${record.output}`
        });
      }
    }
  }

  const startedAt = Date.now();
  const finalStream = await createChatCompletion(
    {
      model,
      messages: workingMessages,
      temperature: settings.temperature,
      stream: true,
      apiKey: settings.apiKey,
      baseUrl: settings.baseUrl
    },
    signal
  );

  if (finalStream) {
    const text = await readStreamResponse(finalStream, writer, startedAt);
    return { text, toolRecords };
  }

  const fallback = buildFallbackAnswer(transcript, toolRecords);
  const text = await streamMockResponse(fallback, writer, startedAt);
  return { text, toolRecords };
}
