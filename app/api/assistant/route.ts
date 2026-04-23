import { NextRequest } from "next/server";
import { runAgentStream } from "@/lib/agent/runtime";
import { limitRequest } from "@/lib/rate-limit";
import { AssistantRequest } from "@/lib/types";
import { nowIso } from "@/lib/utils";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const forwarded = request.headers.get("x-forwarded-for") ?? "local";
  if (!limitRequest(forwarded)) {
    return new Response(JSON.stringify({ error: "Too many requests. Slow down a bit." }), {
      status: 429,
      headers: { "Content-Type": "application/json" }
    });
  }

  let body: AssistantRequest;
  try {
    body = (await request.json()) as AssistantRequest;
  } catch {
    return new Response(JSON.stringify({ error: "Invalid request body." }), {
      status: 400,
      headers: { "Content-Type": "application/json" }
    });
  }

  const transcript = body.transcript?.trim();
  if (!transcript) {
    return new Response(JSON.stringify({ error: "Empty transcript." }), {
      status: 400,
      headers: { "Content-Type": "application/json" }
    });
  }

  const encoder = new TextEncoder();
  const stream = new ReadableStream({
    async start(controller) {
      const writer = (event: string, data: unknown) => {
        controller.enqueue(encoder.encode(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`));
      };

      writer("status", {
        state: "started",
        timestamp: nowIso()
      });

      try {
        const result = await runAgentStream({
          sessionId: body.sessionId,
          transcript,
          history: body.history,
          settings: body.settings,
          writer,
          signal: request.signal
        });

        writer("done", {
          text: result.text,
          toolCalls: result.toolRecords
        });
      } catch (error) {
        writer("error", {
          message: error instanceof Error ? error.message : "Unknown assistant error."
        });
      } finally {
        controller.close();
      }
    }
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive"
    }
  });
}
