import { NextResponse } from "next/server";
import { spidyMcpServer } from "@/lib/agent/mcp-server";

export async function GET() {
  return NextResponse.json({
    ok: true,
    backend: "ready",
    modelConfigured: Boolean(process.env.OPENAI_API_KEY),
    toolServer: {
      name: spidyMcpServer.name,
      version: spidyMcpServer.version,
      tools: spidyMcpServer.listTools().map((tool) => tool.name)
    }
  });
}
