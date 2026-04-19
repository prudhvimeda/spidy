"""
voice_agent.py — Main Voice Assistant Entry Point
==================================================
Ties together the ChatAgent, VoiceEngine, and VoiceServices
to create a real-time, persistent voice assistant.
"""

import asyncio
import logging
import os
import signal
from dotenv import load_dotenv

from agent import SipdyAgent
from core.voice_engine import VoiceEngine
from core.voice_services import GroqWhisperSTT, ElevenLabsTTS

load_dotenv()

# Setup logging
logging.basicConfig(
    level  = os.getenv("LOG_LEVEL", "INFO"),
    format = "%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

class VoiceAssistant:
    """
    Orchestrates the voice interaction loop for Sipdy.
    """

    def __init__(self, model_id=None):
        self.agent    = SipdyAgent(model_id=model_id)
        self.engine   = VoiceEngine()
        self.stt      = GroqWhisperSTT()
        self.tts      = ElevenLabsTTS()
        self._running = False

    async def start(self):
        """Starts the assistant loop."""
        print("\n  ==========================================")
        print("  [SIPDY] AI VOICE ASSISTANT")
        print(f"  [BRAIN] Model: {self.agent.selector.model_id}")
        print("  ==========================================\n")
        print("  Ready! Speak into your microphone.\n")

        self._running = True
        self.engine.start_listening(self._on_speech_captured)

        # Keep the main loop alive
        try:
            while self._running:
                await asyncio.sleep(0.1)
        except asyncio.CancelledError:
            pass
        finally:
            await self.stop()

    async def _on_speech_captured(self, audio_data: bytes):
        """Callback triggered when the user stops speaking."""
        # Note: This is called via asyncio.run_coroutine_threadsafe from VoiceEngine
        
        logger.info("Transcribing...")
        text = await self.stt.transcribe(audio_data)
        
        if not text.strip():
            logger.info("No speech detected.")
            return

        print(f"\n🗣️  You: {text}")
        print("🤖 Thinking...", end="", flush=True)

        # Sentence-level streaming for low latency
        full_response = ""
        sentence_buffer = ""
        
        async for token in self.agent.stream(text):
            print(token, end="", flush=True)
            full_response += token
            sentence_buffer += token
            
            # Check for sentence completion (simple heuristic)
            if any(punct in sentence_buffer for punct in (".", "?", "!")):
                # Generate and play this sentence chunk
                chunk_to_speak = sentence_buffer.strip()
                sentence_buffer = ""
                
                if chunk_to_speak:
                    # In a production app, we'd use a background task for TTS playback
                    # to avoid blocking the text generation.
                    audio_chunk = await self.tts.generate_audio(chunk_to_speak)
                    if audio_chunk:
                        self.engine.play_audio(audio_chunk)
        
        # Final cleanup for any leftover text
        if sentence_buffer.strip():
            audio_chunk = await self.tts.generate_audio(sentence_buffer.strip())
            if audio_chunk:
                self.engine.play_audio(audio_chunk)

        print("\n")

    async def stop(self):
        """Shuts down all components."""
        self._running = False
        self.engine.stop_listening()
        await self.engine.close()
        await self.agent.close()
        logger.info("Assistant shut down.")

if __name__ == "__main__":
    assistant = VoiceAssistant()
    
    # Handle graceful exit (platform compatible)
    if os.name != "nt":
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, lambda: asyncio.ensure_future(assistant.stop()))
    
    try:
        asyncio.run(assistant.start())
    except Exception as e:
        logger.error(f"Fatal error: {e}")
