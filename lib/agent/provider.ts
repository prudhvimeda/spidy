import { ChatMessage, SessionSettings } from "@/lib/types";

interface ProviderInput {
  messages: Array<Record<string, unknown>>;
  tools?: Array<Record<string, unknown>>;
  temperature: number;
  model: string;
  stream?: boolean;
  apiKey?: string;
  baseUrl?: string;
}

export function toProviderMessages(history: ChatMessage[], systemPrompt: string) {
  const base = [{ role: "system", content: systemPrompt }];
  return [
    ...base,
    ...history.map((message) => {
      if (message.role === "tool") {
        return {
          role: "tool",
          content: message.content,
          name: message.name
        };
      }

      return {
        role: message.role,
        content: message.content,
        name: message.name
      };
    })
  ];
}

export async function createChatCompletion(
  input: ProviderInput,
  signal?: AbortSignal
) {
  const apiKey = input.apiKey || process.env.OPENAI_API_KEY;
  const baseUrl = input.baseUrl || process.env.OPENAI_BASE_URL || "https://api.openai.com/v1";

  if (!apiKey) {
    return null;
  }

  const response = await fetch(`${baseUrl}/chat/completions`, {
    method: "POST",
    signal,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${apiKey}`
    },
    body: JSON.stringify({
      model: input.model,
      messages: input.messages,
      tools: input.tools,
      tool_choice: input.tools ? "auto" : undefined,
      temperature: input.temperature,
      stream: Boolean(input.stream)
    })
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Provider error ${response.status}: ${errorText}`);
  }

  return response;
}

export function getEffectiveModel(settings: SessionSettings) {
  return settings.model || process.env.OPENAI_MODEL || "gpt-4.1-mini";
}
