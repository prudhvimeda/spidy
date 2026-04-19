"""
voice_engine.py — Voice I/O Orchestrator
========================================
Handles audio capture, STT (Speech-to-Text), and TTS (Text-to-Speech)
to enable real-time voice interaction.
"""

import sys
import logging
import asyncio
import queue
import time
import math
import struct
from typing import Optional, Callable

logger = logging.getLogger(__name__)

try:
    import pyaudio
except ImportError:
    pyaudio = None
    logger.warning("pyaudio not installed. Voice features will be disabled.")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
CHUNK        = 1024
FORMAT       = 16 # pyaudio.paInt16
CHANNELS     = 1
RATE         = 16000 # Standard for many STT engines
VAD_THRESHOLD = 500  # RMS threshold for speech detection
SILENCE_DURATION = 1.0 # Seconds of silence before ending speech

class VoiceEngine:
    """
    Main orchestrator for audio input/output.
    
    This class is designed to be provider-agnostic. You can plug in 
    different STT/TTS implementations.
    """

    def __init__(self):
        self.pa = pyaudio.PyAudio() if pyaudio else None
        self._input_stream  = None
        self._output_stream = None
        self._is_listening  = False
        
        # VAD state
        self._audio_buffer = b""
        self._last_speech_time = 0
        self._is_speaking = False

    # ------------------------------------------------------------------
    # Audio Stream Management
    # ------------------------------------------------------------------

    def start_listening(self, on_speech_end: Callable[[bytes], None]):
        """
        Starts the microphone input stream and monitors for speech vs silence.
        Calls `on_speech_end` with the full captured audio buffer once
        silence is detected.
        """
        if not self.pa:
            return
            
        logger.info("🎤 Listening...")
        self._is_listening = True
        self._audio_buffer = b""
        self._last_speech_time = time.time()
        self._is_speaking = False
        
        self._input_stream = self.pa.open(
            format   = 16, # paInt16
            channels = CHANNELS,
            rate     = RATE,
            input    = True,
            frames_per_buffer = CHUNK,
            stream_callback   = self._get_input_callback(on_speech_end)
        )
        self._input_stream.start_stream()

    def stop_listening(self):
        """Stops the mic."""
        if self._input_stream:
            self._input_stream.stop_stream()
            self._input_stream.close()
            self._input_stream = None
        self._is_listening = False
        logger.info("🎤 Voice input stream stopped.")

    def play_audio(self, audio_data: bytes):
        """
        Plays raw audio data through the speakers.
        Assumes audio_data is in the same format (16kHz, mono, int16).
        """
        if not self.pa:
            return

        if not self._output_stream:
            self._output_stream = self.pa.open(
                format   = 16, # paInt16
                channels = CHANNELS,
                rate     = RATE,
                output   = True
            )

        self._output_stream.write(audio_data)

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _get_input_callback(self, user_callback):
        def callback(in_data, frame_count, time_info, status):
            if not self._is_listening:
                return (None, 0)

            # Calculate RMS to detect volume
            count = len(in_data) / 2
            format = "%dh" % (count)
            shorts = struct.unpack(format, in_data)
            sum_squares = sum(s**2 for s in shorts)
            rms = math.sqrt(sum_squares / count) if count > 0 else 0

            self._audio_buffer += in_data

            if rms > VAD_THRESHOLD:
                if not self._is_speaking:
                    logger.debug("Speech detected...")
                self._is_speaking = True
                self._last_speech_time = time.time()
            else:
                # Silence detected
                if self._is_speaking and (time.time() - self._last_speech_time > SILENCE_DURATION):
                    logger.info("Silence detected. Processing speech...")
                    # Capture buffer and reset
                    captured = self._audio_buffer
                    self._audio_buffer = b""
                    self._is_speaking = False
                    # Call the callback (needs to be non-blocking or handled elsewhere)
                    asyncio.run_coroutine_threadsafe(
                        self._handle_speech_end(user_callback, captured),
                        asyncio.get_event_loop()
                    )

            return (None, 0)
        return callback

    async def _handle_speech_end(self, callback, audio_data):
        """Asynchronously triggers the user callback."""
        if asyncio.iscoroutinefunction(callback):
            await callback(audio_data)
        else:
            callback(audio_data)

    async def close(self):
        """Cleanly shut down PyAudio."""
        self.stop_listening()
        if self._output_stream:
            self._output_stream.stop_stream()
            self._output_stream.close()
        if self.pa:
            self.pa.terminate()

# ---------------------------------------------------------------------------
# Simple CLI Test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Test local loopback
    logging.basicConfig(level=logging.INFO)
    engine = VoiceEngine()
    
    print("\n  Voice Engine Loopback Test")
    print("  Speak into your mic. You should hear yourself (with delay).\n")
    print("  Press Ctrl+C to stop.\n")
    
    try:
        engine.start_listening(lambda data: engine.play_audio(data))
        while True:
            import time
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        asyncio.run(engine.close())
