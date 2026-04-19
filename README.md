<div align="center">

<img src="static/spider.png" width="120" alt="Spidy Logo" style="border-radius: 50%;"/>

# 🕷️ SPIDY — AI Voice Assistant

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green?logo=fastapi)](https://fastapi.tiangolo.com)
[![Groq](https://img.shields.io/badge/Groq-Whisper%20STT-orange)](https://groq.com)
[![ElevenLabs](https://img.shields.io/badge/ElevenLabs-TTS-purple)](https://elevenlabs.io)
[![License](https://img.shields.io/badge/License-MIT-yellow)](#license)

**Spider-themed AI Voice Assistant with a real-time SPIDER_OS neural interface.**  
Talk to Spidy using your voice or text. Powered by Groq LPU fast inference, ElevenLabs TTS, persistent memory, and an E2B code sandbox.

**🎯 [CLICK HERE FOR LIVE DEMO](https://metal-needles-thank.loca.lt)** *(Bring Your Own Key built-in)*

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2Fprudhvimeda%2Fspidy)

[**Features**](#-features) · [**Setup**](#-setup) · [**API Keys**](#-getting-your-api-keys)

</div>

---

## ✨ Features

- 🎙️ **Voice Input** — Real-time speech-to-text via Groq Whisper (ultra-fast)
- 🔊 **Voice Output** — ElevenLabs high-quality TTS (falls back to browser TTS if no key)
- 🧠 **Persistent Memory** — Spidy remembers facts about you across conversations
- ⚡ **Fast Inference** — Groq-hosted Llama 3 70B with LPU acceleration
- 🛠️ **Code Execution** — E2B sandbox for running Python code in the cloud
- 🕸️ **SPIDER_OS UI** — iOS 26-inspired liquid glass neural dashboard
- 🔐 **BYOK (Bring Your Own Key)** — Safe for public demos; visitors input their own keys via the UI Settings.
- 🔌 **WebSocket Real-time** — Live latency metrics and neural activity feed
- 🤖 **Multi-model** — Swap between Groq, Gemini, Claude, Ollama (local), and more

---

## 🚀 Quick Start

### 1. Clone the repo
```bash
git clone https://github.com/prudhvimeda/spidy.git
cd spidy
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure API Keys
```bash
# Copy the example env file
cp .env.example .env
```

Now open `.env` and fill in your keys *(see [Getting Your API Keys](#-getting-your-api-keys) below)*:

```env
GROQ_API_KEY=your_groq_key_here
ELEVENLABS_API_KEY=your_elevenlabs_key_here      # Optional (browser TTS fallback)
ELEVENLABS_VOICE_ID=your_custom_voice_id_here    # Optional
E2B_API_KEY=your_e2b_key_here                    # Optional (code execution sandbox)
```

### 4. Run Spidy
```bash
python run_sipdy.py
```

The browser will open automatically at **http://localhost:8000** 🚀

---

## ☁️ Deploying to Vercel

Spidy is configured to seamlessly deploy to **Vercel Serverless Functions**.

1. Fork this repository or click the **Deploy with Vercel** button above.
2. In your Vercel Dashboard, ensure the **Framework Preset** is set to `Other`.
3. Add your Environment Variables (`GROQ_API_KEY`, etc.).
4. Click Deploy!

> **Note on Vercel:** Vercel does not support WebSockets on serverless functions. The real-time log feed UI will automatically fail gracefully and keep the app functional using HTTP fallback. Vercel's free tier has a 10s execution timeout; if you hit timeout errors during voice generation, consider hosting on a service like [Render](https://render.com).

---

## 🔑 Getting Your API Keys

All keys below have **free tiers** — you can run Spidy at zero cost!

| Service | Used For | Get Key | Free? |
|---------|----------|---------|-------|
| **Groq** | LLM inference + Whisper STT | [console.groq.com](https://console.groq.com) | ✅ Free |
| **ElevenLabs** | Voice TTS output | [elevenlabs.io](https://elevenlabs.io) | ✅ Free tier |
| **E2B** | Python code sandbox | [e2b.dev/dashboard](https://e2b.dev/dashboard) | ✅ Free tier |
| **Gemini** | Alternative LLM | [aistudio.google.com](https://aistudio.google.com) | ✅ Free |
| **Anthropic** | Claude models | [console.anthropic.com](https://console.anthropic.com) | 💳 Paid |

> **No ElevenLabs key?** No problem — Spidy automatically falls back to your browser's built-in Web Speech API for voice output.

---

## 🎙️ Using a Custom Voice (Optional)

To give Spidy any custom voice (e.g. Andrew Garfield / Spider-Man style):

1. Go to [ElevenLabs Voice Lab](https://elevenlabs.io/voice-lab)
2. Create an **Instant Voice Clone** by uploading a clean audio sample
3. Copy the **Voice ID** from your library
4. Paste it in `.env`:
   ```env
   ELEVENLABS_VOICE_ID=your_voice_id_here
   ```

---

## 🗂️ Project Structure

```
spidy/
├── agent.py              # Core Spidy AI agent (ReAct loop, memory, tools)
├── web_api.py            # FastAPI server — REST + WebSocket bridge
├── voice_agent.py        # Terminal voice assistant entry point
├── run_sipdy.py          # Unified launcher (web + voice)
│
├── core/
│   ├── model_selector.py # Multi-model routing (Groq, Gemini, Claude, Ollama)
│   ├── cloud_inference.py# Cloud LLM clients
│   ├── local_inference.py# Local Ollama / vLLM / LM Studio support
│   ├── voice_engine.py   # Microphone capture + VAD
│   ├── voice_services.py # Groq Whisper STT + ElevenLabs TTS
│   ├── memory_manager.py # Persistent memory (MEMORY.md)
│   └── e2b_sandbox.py    # E2B cloud code execution
│
├── config/
│   └── models.py         # All supported model definitions
│
├── static/               # SPIDER_OS Web UI
│   ├── index.html        # iOS 26-style neural dashboard
│   ├── style.css         # Liquid glass design system
│   ├── app.js            # WebSocket + voice + chat logic
│   └── spider.png        # Spider orb image
│
├── .env.example          # Copy this → .env and fill in your keys
├── requirements.txt      # Python dependencies
└── MEMORY.md             # Spidy's persistent user memory (auto-managed)
```

---

## ⚙️ Model Options

Edit `DEFAULT_MODEL` in your `.env` to switch the default AI brain:

| Model ID | Provider | Notes |
|----------|----------|-------|
| `llama3-70b` | Groq | ⭐ **Recommended** — ultra-fast, free |
| `llama3-8b` | Groq | Fastest option |
| `gemini-2.5-pro` | Google | Best for complex reasoning |
| `claude-sonnet-4` | Anthropic | Best for writing |
| `gemma4-local` | Ollama (local) | Fully offline, needs GPU |

---

## 🖥️ SPIDER_OS Interface

The web dashboard features:
- **Top bar** — Live LLM / STT / TTS latency chips
- **Left panel** — Neural history log (real-time events)
- **Center** — Interactive spider orb (click to toggle voice)
- **Right panel** — System diagnostics with animated latency bars
- **Bottom bar** — Dynamic Island-style input with Voice / Text modes

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI + Uvicorn |
| LLM | Groq LPU (Llama 3) / Gemini / Claude / Ollama |
| STT | Groq Whisper Large v3 |
| TTS | ElevenLabs / Web Speech API fallback |
| Code Sandbox | E2B Cloud |
| Memory | Markdown-based persistent memory |
| Frontend | Vanilla JS + CSS (iOS 26 liquid glass design) |
| Real-time | WebSocket |

---

## 📝 License

MIT License — free to use, modify, and distribute.

---

<div align="center">
Built with 🕷️ by <a href="https://github.com/prudhvimeda">prudhvimeda</a>
</div>
