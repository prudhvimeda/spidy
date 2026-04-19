"""
voice_services.py — External STT and TTS Providers
===================================================
Implementation of specific Speech-to-Text and Text-to-Speech clients.
"""

import os
import logging
import httpx
import asyncio
import pyttsx3
from typing import Optional

logger = logging.getLogger(__name__)

class Pyttsx3TTS:
    """
    Offline local TTS engine using pyttsx3.
    Requires no API keys and works for basic voice feedback.
    """
    def __init__(self, rate: int = 175):
        self._engine = pyttsx3.init()
        self._engine.setProperty('rate', rate)

    def speak(self, text: str):
        """Synchronously speaks the text (blocking)."""
        logger.info(f"Local TTS: {text}")
        self._engine.say(text)
        self._engine.runAndWait()

    async def speak_async(self, text: str):
        """Asynchronously speaks text using a thread-safe approach."""
        await asyncio.get_event_loop().run_in_executor(
            None, self.speak, text
        )

class GroqWhisperSTT:
    """
    Speech-to-Text using Groq's high-speed Whisper implementation.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        self.url = "https://api.groq.com/openai/v1/audio/transcriptions"

    async def transcribe(self, audio_data: bytes, mime_type: Optional[str] = None, api_key_override: Optional[str] = None) -> str:
        """
        Send audio to Groq for transcription.
        If the input is already encoded, forwards it directly.
        Otherwise, converts raw PCM to WAV first.
        """
        active_key = api_key_override or self.api_key
        if not active_key:
            return "ERROR: No Groq API key set."

        import io
        import wave

        is_wav = audio_data[:4] == b"RIFF" or mime_type == "audio/wav"
        if is_wav:
            buffer = io.BytesIO(audio_data)
            filename = "audio.wav"
            content_type = "audio/wav"
        elif mime_type:
            buffer = io.BytesIO(audio_data)
            extension = mime_type.split("/")[-1].replace("x-", "")
            filename = f"audio.{extension}"
            content_type = mime_type
        else:
            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)  # 16-bit
                wav.setframerate(16000)
                wav.writeframes(audio_data)
            buffer.seek(0)
            filename = "audio.wav"
            content_type = "audio/wav"

        buffer.seek(0)
        async with httpx.AsyncClient() as client:
            try:
                files = {"file": (filename, buffer, content_type)}
                data = {"model": "whisper-large-v3"}
                headers = {"Authorization": f"Bearer {active_key}"}

                response = await client.post(
                    self.url,
                    headers=headers,
                    files=files,
                    data=data,
                    timeout=30.0,
                )
                response.raise_for_status()
                return response.json().get("text", "")
            except Exception as e:
                logger.error(f"STT Error: {e}")
                return ""

class ElevenLabsTTS:
    """
    High-quality Text-to-Speech using ElevenLabs.
    """

    def __init__(self, api_key: Optional[str] = None, voice_id: Optional[str] = None):
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        # Defaults to customized voice ID from env, or the 'Adam' voice fallback
        self.voice_id = voice_id or os.getenv("ELEVENLABS_VOICE_ID", "pNInz6obpg8nEmeWscHe")
        self.url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}/stream"

    async def generate_audio(self, text: str, api_key_override: Optional[str] = None) -> bytes:
        """
        Sends text to ElevenLabs and streams the audio back in MP3 format.
        If no API key is present, falls back to Local TTS and returns empty bytes.
        """
        active_key = api_key_override or self.api_key
        if not active_key:
            logger.info("No ElevenLabs API key. Returning empty bytes to trigger frontend fallback.")
            return b""

        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": active_key
        }
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.5
            }
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(self.url, headers=headers, json=data, timeout=30.0)
                response.raise_for_status()
                # Return raw binary audio
                return response.content
            except Exception as e:
                logger.error(f"TTS Error: {e}")
                return b""
