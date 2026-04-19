"""
local_inference.py — Local Model Request Handler
=================================================
Handles inference for any model running on localhost:
  • Ollama  (OpenAI-compatible  /v1  endpoint)
  • LM Studio (identical API shape to Ollama)
  • vLLM    (OpenAI-compatible  /v1  endpoint)

All three expose the same OpenAI Chat Completions API, so one client
covers them all.  The only difference is the base_url and api_model_name
stored in the ModelConfig.
"""

import json
import logging
import asyncio
from typing import Any, AsyncGenerator, Optional, Tuple

import httpx

from config.models import ModelConfig

logger = logging.getLogger(__name__)

# How long to wait for the local server to respond (seconds)
HEALTH_TIMEOUT  = 5.0
REQUEST_TIMEOUT = 120.0


class LocalInferenceClient:
    """
    Thin async wrapper around the OpenAI-compatible REST API exposed by
    Ollama, LM Studio, and vLLM.

    Tool calls are sent in OpenAI format and returned verbatim — the
    E2BSandbox class in e2b_sandbox.py handles the execution loop.
    """

    def __init__(self, config: ModelConfig):
        self.config = config
        self._http  = httpx.AsyncClient(
            base_url = config.base_url,
            timeout  = httpx.Timeout(REQUEST_TIMEOUT, connect=10.0),
            headers  = {
                "Content-Type": "application/json",
                # Ollama / vLLM / LM Studio ignore unknown headers
                "X-Model-Source": "sipdy-local",
            },
        )

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    async def chat(
        self,
        messages:    list[dict],
        tools:       Optional[list[dict]] = None,
        temperature: float = 0.7,
        max_tokens:  int   = 8192,
        stream:      bool  = False,
        **kwargs,
    ) -> dict[str, Any]:
        """
        POST /v1/chat/completions

        Returns an OpenAI-style response dict.
        If stream=True, returns an async generator of delta chunks.
        """
        payload = self._build_payload(
            messages    = messages,
            tools       = tools,
            temperature = temperature,
            max_tokens  = max_tokens,
            stream      = stream,
            **kwargs,
        )

        if stream:
            return self._stream_chat(payload)   # returns async generator

        logger.debug(
            "→ LOCAL [%s] %d messages, tools=%s",
            self.config.api_model_name, len(messages),
            [t["function"]["name"] for t in (tools or [])],
        )

        response = await self._http.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()

        logger.debug(
            "← LOCAL [%s] finish_reason=%s",
            self.config.api_model_name,
            data["choices"][0].get("finish_reason"),
        )
        return data

    async def ping(self) -> Tuple[bool, Optional[str]]:
        """
        Quick health-check against the local server.
        Returns (True, None) on success or (False, error_message) on failure.
        """
        try:
            # Ollama  → GET /api/tags
            # vLLM    → GET /v1/models
            # LM Studio → GET /v1/models
            # We try /v1/models first (works on all three with a redirect on Ollama)
            r = await self._http.get(
                "/models",
                timeout = HEALTH_TIMEOUT,
            )
            if r.status_code == 200:
                return True, None
            return False, f"HTTP {r.status_code}"
        except httpx.ConnectError:
            return False, (
                f"Cannot reach local server at {self.config.base_url}. "
                f"Is {self.config.provider.value} running?"
            )
        except Exception as exc:
            return False, str(exc)

    async def list_local_models(self) -> list[str]:
        """Return model names available on the local server."""
        try:
            r = await self._http.get("/models", timeout=HEALTH_TIMEOUT)
            r.raise_for_status()
            data = r.json()
            # OpenAI shape: {"data": [{"id": "..."}, ...]}
            return [m["id"] for m in data.get("data", [])]
        except Exception as exc:
            logger.warning("Could not list local models: %s", exc)
            return []

    async def aclose(self) -> None:
        await self._http.aclose()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_payload(
        self,
        messages:    list[dict],
        tools:       Optional[list[dict]],
        temperature: float,
        max_tokens:  int,
        stream:      bool,
        **kwargs,
    ) -> dict:
        payload: dict[str, Any] = {
            "model":       self.config.api_model_name,
            "messages":    messages,
            "temperature": temperature,
            "max_tokens":  max_tokens,
            "stream":      stream,
        }

        # Attach tool definitions in OpenAI format.
        # Gemma 4 / Ollama use the same schema as OpenAI tool_choice.
        if tools:
            payload["tools"]       = tools
            payload["tool_choice"] = "auto"

        # Pass any provider-specific overrides
        payload.update(kwargs)
        return payload

    async def _stream_chat(
        self, payload: dict
    ) -> AsyncGenerator[dict, None]:
        """
        Yield SSE delta chunks in OpenAI streaming format.
        Consumers should accumulate content themselves.
        """
        async with self._http.stream(
            "POST", "/chat/completions", json=payload
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                raw = line[len("data: "):]
                if raw.strip() == "[DONE]":
                    break
                try:
                    yield json.loads(raw)
                except json.JSONDecodeError:
                    logger.warning("Bad SSE chunk: %s", raw)
