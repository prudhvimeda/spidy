# Spidy

Spidy is a production-style, browser-first AI voice assistant built with Next.js, TypeScript, and Tailwind. It supports live browser speech capture, streaming assistant responses, text-to-speech playback, session persistence, tool execution, latency metrics, and a pluggable OpenClaw-style agent loop.

![Spidy UI Preview](./public/spidy-ui-preview.svg)

## Live Deployment

- Public app: deploy this repo to Vercel or another Next.js host
- Zero-secret mode: if the host has no `OPENAI_API_KEY`, users can paste their own OpenAI-compatible API key in Spidy settings and use the app immediately from that browser
- Managed-secret mode: set `OPENAI_API_KEY` on the host and users can use the app without entering a key

## Features

- Real-time browser voice input with push-to-talk and optional auto-listen behavior
- Interim and final live transcript captions
- Streaming assistant response captions over SSE
- Browser text-to-speech playback with mute and interrupt controls
- Session persistence with history restore on refresh
- Bring-your-own API key support for public deployments
- Tool registry with `web_search`, `summarize_results`, `open_url`, `memory_store`, and `memory_recall`
- Multi-step tool orchestration loop with safe tool boundaries
- MCP-style tool server module for future extension
- Latency cards for STT, first token, full response, and TTS
- Health/status indicators for mic, backend, model, stream, and TTS
- Developer logs panel and export transcript support
- OpenAI-compatible backend provider abstraction with mock fallback mode

## Stack

- Next.js App Router
- React 19
- TypeScript
- Tailwind CSS
- Browser Web Speech APIs for STT and TTS fallback
- Next.js API route + SSE for streaming

## Setup

1. Install dependencies:

```bash
npm install
```

2. Copy environment variables:

```bash
cp .env.example .env.local
```

3. Add your provider settings to `.env.local`:

```env
OPENAI_API_KEY=your_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4.1-mini
NEXT_PUBLIC_APP_NAME=Spidy
NEXT_PUBLIC_DEFAULT_TEMPERATURE=0.5
NEXT_PUBLIC_DEFAULT_BASE_URL=https://api.openai.com/v1
```

4. Run the app:

```bash
npm run dev
```

5. Open [http://localhost:3000](http://localhost:3000)

## Voice behavior

- `Space` starts push-to-talk when idle.
- Releasing `Space` finalizes capture when auto-listen is off.
- The app uses browser speech recognition where available.
- If speech recognition or provider-backed AI is unavailable, Spidy falls back gracefully and still demonstrates the full app flow.

## Deploy to Vercel

1. Import the GitHub repo into Vercel
2. Add optional environment variables:

```env
OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4.1-mini
NEXT_PUBLIC_DEFAULT_BASE_URL=https://api.openai.com/v1
NEXT_PUBLIC_DEFAULT_TEMPERATURE=0.5
```

3. Deploy
4. If no server key is configured, open Spidy settings in the deployed app and paste your own OpenAI-compatible API key

## Provider architecture

The backend uses an OpenAI-compatible `/chat/completions` interface. The provider can be swapped by changing:

- `OPENAI_BASE_URL`
- `OPENAI_MODEL`
- request headers or payload handling in [`lib/agent/provider.ts`](/Users/prudhvinarayanameda/Documents/Codex/2026-04-23-you-are-a-senior-full-stack/lib/agent/provider.ts)

## Tool architecture

Tool definitions live in [`lib/agent/tools.ts`](/Users/prudhvinarayanameda/Documents/Codex/2026-04-23-you-are-a-senior-full-stack/lib/agent/tools.ts), and the MCP-style server shim lives in [`lib/agent/mcp-server.ts`](/Users/prudhvinarayanameda/Documents/Codex/2026-04-23-you-are-a-senior-full-stack/lib/agent/mcp-server.ts).

The execution loop in [`lib/agent/runtime.ts`](/Users/prudhvinarayanameda/Documents/Codex/2026-04-23-you-are-a-senior-full-stack/lib/agent/runtime.ts):

1. Sends system prompt + history to the model
2. Accepts function/tool calls
3. Executes tools in a controlled registry
4. Feeds tool outputs back to the model
5. Streams the final answer back to the client

## Safety notes

- No secrets are hardcoded
- Tool inputs are sanitized
- Requests are rate-limited in-memory
- Empty transcripts and malformed requests return safe errors
- Tool outputs are treated as untrusted text

## Known constraints

- Browser speech recognition support depends on the user’s browser
- The included `web_search` and `open_url` adapters are safe mock implementations by default; replace them with production providers when ready
- Session persistence is client-side localStorage by design for a lightweight demo-first setup
