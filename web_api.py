"""
web_api.py — Sipdy Web Bridge
==============================
FastAPI server that acts as a bridge between the SipdyAgent and the web UI.
"""

import os
import json
import logging
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Dict

from agent import SipdyAgent
from config.models import DEFAULT_MODEL_ID
from core.voice_services import GroqWhisperSTT, ElevenLabsTTS

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Sipdy API")

# Initialize services
agent = SipdyAgent(model_id=os.getenv("DEFAULT_MODEL", DEFAULT_MODEL_ID))
stt = GroqWhisperSTT()
tts = ElevenLabsTTS() # Uses local fallback if API key is missing

# WebSocket Manager to broadcast events to the UI
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        stale = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                stale.append(connection)
        for connection in stale:
            self.disconnect(connection)

manager = ConnectionManager()

# ---------------------------------------------------------------------------
# API Models
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str

class HealthResponse(BaseModel):
    ok: bool
    model: str
    latency_ms: float
    error: str | None = None

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.post("/chat")
async def chat_endpoint(request: ChatRequest, req: Request):
    """Sync endpoint for quick chat tests."""
    start_time = asyncio.get_event_loop().time()
    
    groq_key = req.headers.get("X-Groq-Key")

    try:
        response = await agent.run(request.message, api_key_override=groq_key)
        # Ensure response is a plain string to avoid JSON serialization issues
        if not isinstance(response, str):
            response = str(response)
    except Exception as e:
        logger.error(f"Agent run error: {e}")
        response = "I encountered an error processing your request. Please try again."

    end_time = asyncio.get_event_loop().time()
    latency_ms = (end_time - start_time) * 1000

    try:
        status = await agent.health_check()
        await manager.broadcast(
            json.dumps({
                "type": "latencies",
                "values": {
                    "llm": round(latency_ms, 1),
                    "stt": status.get("stt_latency", 0),
                    "tts": status.get("tts_latency", 0)
                }
            })
        )
        await manager.broadcast(json.dumps({"type": "log", "content": f"Thought processed in {round(latency_ms)}ms"}))
    except Exception:
        logger.exception("Failed to broadcast status update.")

    return {"response": response}

@app.post("/speech")
async def speech_endpoint(req: Request, file: UploadFile = File(...)):
    """Accept recorded browser audio and return a text transcription."""
    start_time = asyncio.get_event_loop().time()
    audio_bytes = await file.read()
    
    groq_key = req.headers.get("X-Groq-Key")
    transcript = await stt.transcribe(audio_bytes, mime_type=file.content_type, api_key_override=groq_key)
    end_time = asyncio.get_event_loop().time()
    
    stt_latency = round((end_time - start_time) * 1000, 1)

    try:
        await manager.broadcast(json.dumps({
            "type": "latencies",
            "values": {"stt": stt_latency}
        }))
        await manager.broadcast(json.dumps({"type": "log", "content": f"Neural transcription complete ({stt_latency}ms)."}))
    except Exception:
        logger.exception("Failed to broadcast speech upload event.")

    return {"text": transcript}
    
@app.post("/tts")
async def tts_endpoint(request: ChatRequest, req: Request):
    """Convert text to speech and return audio stream."""
    start_time = asyncio.get_event_loop().time()
    
    eleven_key = req.headers.get("X-ElevenLabs-Key")
    audio_data = await tts.generate_audio(request.message, api_key_override=eleven_key)
    end_time = asyncio.get_event_loop().time()
    
    tts_latency = round((end_time - start_time) * 1000, 1)
    
    try:
        await manager.broadcast(json.dumps({
            "type": "latencies",
            "values": {"tts": tts_latency}
        }))
        await manager.broadcast(json.dumps({"type": "log", "content": f"Neural narration generated ({tts_latency}ms)."}))
    except Exception:
        logger.exception("Failed to broadcast TTS event.")

    from fastapi.responses import Response
    return Response(content=audio_data, media_type="audio/mpeg")

@app.get("/health", response_model=HealthResponse)
async def health_endpoint():
    """Return current model health and latency."""
    return await agent.health_check()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket for real-time interaction, tool logs, 
    and status updates.
    """
    await manager.connect(websocket)
    try:
        await manager.broadcast(json.dumps({"type": "log", "content": "Neural Link Established."}))
        await manager.broadcast(json.dumps({"type": "status", "model": agent.selector.model_id, "latency_ms": 0.0, "ok": True, "error": None}))
        while True:
            data = await websocket.receive_text()
            logger.info(f"WS Received: {data}")
            # Potentially handle client-side events here
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Serve the static UI files
# Ensure the 'static' directory exists before running
if not os.path.exists("static"):
    os.makedirs("static")

@app.middleware("http")
async def no_cache_static(request, call_next):
    response = await call_next(request)
    if request.url.path in {"/style.css", "/app.js", "/index.html"} or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
