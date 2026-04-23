import { ToolDefinition } from "@/lib/types";

export const TOOL_DEFINITIONS: ToolDefinition[] = [
  {
    name: "web_search",
    description: "Search the public web for recent or relevant information.",
    parameters: {
      type: "object",
      properties: {
        query: { type: "string", description: "Search query" }
      },
      required: ["query"],
      additionalProperties: false
    }
  },
  {
    name: "summarize_results",
    description: "Summarize a list of search or research results into concise bullets.",
    parameters: {
      type: "object",
      properties: {
        results: {
          type: "array",
          items: { type: "string" },
          description: "Search snippets or findings to summarize"
        }
      },
      required: ["results"],
      additionalProperties: false
    }
  },
  {
    name: "open_url",
    description: "Inspect a URL through a safe abstraction that returns metadata and a short preview.",
    parameters: {
      type: "object",
      properties: {
        url: { type: "string", description: "Target URL" }
      },
      required: ["url"],
      additionalProperties: false
    }
  },
  {
    name: "memory_store",
    description: "Store a user preference or a session fact for later use.",
    parameters: {
      type: "object",
      properties: {
        key: { type: "string" },
        value: { type: "string" }
      },
      required: ["key", "value"],
      additionalProperties: false
    }
  },
  {
    name: "memory_recall",
    description: "Recall facts previously stored during this session.",
    parameters: {
      type: "object",
      properties: {
        query: { type: "string" }
      },
      required: ["query"],
      additionalProperties: false
    }
  }
];
