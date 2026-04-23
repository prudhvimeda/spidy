import { TOOL_DEFINITIONS } from "@/lib/agent/tools";

export interface McpToolServer {
  name: string;
  version: string;
  listTools(): typeof TOOL_DEFINITIONS;
}

export const spidyMcpServer: McpToolServer = {
  name: "spidy-local-tools",
  version: "1.0.0",
  listTools() {
    return TOOL_DEFINITIONS;
  }
};
