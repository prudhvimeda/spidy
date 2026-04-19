"""
cloud_inference.py — Cloud Model Request Handler
=================================================
Handles inference for cloud-hosted models (Gemini, Claude, OpenAI).
Uses the openai Python package for any OpenAI-compatible endpoint
(Gemini via openai compat shim, Anthropic via native client).
"""

import os
import logging
from typing import Any, AsyncGenerator, Optional, Tuple

from config.models import ModelConfig, ModelProvider

logger = logging.getLogger(__name__)


class CloudInferenceClient:
    """
    Routes to the right SDK based on ModelConfig.provider:
      - GOOGLE_CLOUD → openai package pointed at the Gemini v1beta endpoint
      - ANTHROPIC    → anthropic.AsyncAnthropic
      - OPENAI       → openai.AsyncOpenAI (default)
    """

    def __init__(self, config: ModelConfig):
        self.config   = config
        self._client  = self._build_client(config)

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
        **kwargs
    ) -> dict[str, Any]:
        if self.config.provider == ModelProvider.ANTHROPIC:
            return await self._anthropic_chat(
                messages, tools, temperature, max_tokens, stream, **kwargs
            )
        # Google Cloud & OpenAI share the openai-compat path
        return await self._openai_compat_chat(
            messages, tools, temperature, max_tokens, stream, **kwargs
        )

    async def ping(self) -> Tuple[bool, Optional[str]]:
        """Minimal reachability check — send a tiny prompt."""
        try:
            await self.chat(
                messages    = [{"role": "user", "content": "ping"}],
                max_tokens  = 1,
                temperature = 0,
            )
            return True, None
        except Exception as exc:
            return False, str(exc)

    # ------------------------------------------------------------------
    # Backend implementations
    # ------------------------------------------------------------------

    async def _openai_compat_chat(
        self,
        messages:    list[dict],
        tools:       Optional[list[dict]],
        temperature: float,
        max_tokens:  int,
        **kwargs,
    ) -> dict[str, Any]:
        """Works for both OpenAI and Gemini (via their openai-compat shim)."""
        from openai import AsyncOpenAI
        
        api_key_override = kwargs.pop("api_key_override", None)

        if api_key_override:
            client = AsyncOpenAI(api_key=api_key_override, base_url=self.config.base_url)
        else:
            client: AsyncOpenAI = self._client  # type: ignore[assignment]

        create_kwargs: dict[str, Any] = dict(
            model       = self.config.api_model_name,
            messages    = messages,
            temperature = temperature,
            max_tokens  = max_tokens,
            stream      = stream,
            **kwargs,
        )
        if tools:
            create_kwargs["tools"]       = tools
            create_kwargs["tool_choice"] = "auto"

        logger.debug(
            "→ CLOUD [%s] %d messages, tools=%s",
            self.config.api_model_name, len(messages),
            [t["function"]["name"] for t in (tools or [])],
        )

        response = await client.chat.completions.create(**create_kwargs)

        if stream:
            return response  # type: ignore[return-value]  # async generator

        # Convert Pydantic model → plain dict so callers get a uniform type
        return response.model_dump()

    async def _anthropic_chat(
        self,
        messages:    list[dict],
        tools:       Optional[list[dict]],
        temperature: float,
        max_tokens:  int,
        stream:      bool,
        **kwargs,
    ) -> dict[str, Any]:
        """Native Anthropic SDK — converts to/from OpenAI message format."""
        from anthropic import AsyncAnthropic

        client: AsyncAnthropic = self._client  # type: ignore[assignment]

        # --- Convert OpenAI-style messages to Anthropic format ----
        system_prompt = ""
        anthropic_messages = []
        for msg in messages:
            role    = msg["role"]
            content = msg.get("content", "")
            if role == "system":
                system_prompt += content + "\n"
            elif role in ("user", "assistant"):
                anthropic_messages.append({"role": role, "content": content})
            elif role == "tool":
                # Tool result in Anthropic format
                anthropic_messages.append({
                    "role":    "user",
                    "content": [{
                        "type":        "tool_result",
                        "tool_use_id": msg.get("tool_call_id", ""),
                        "content":     content,
                    }],
                })

        # --- Convert OpenAI tool defs → Anthropic tool defs --------
        anthropic_tools = []
        if tools:
            for t in tools:
                fn = t["function"]
                anthropic_tools.append({
                    "name":         fn["name"],
                    "description":  fn.get("description", ""),
                    "input_schema": fn.get("parameters", {"type": "object", "properties": {}}),
                })

        create_kwargs: dict[str, Any] = dict(
            model      = self.config.api_model_name,
            messages   = anthropic_messages,
            max_tokens = max_tokens,
            **kwargs,
        )
        if system_prompt.strip():
            create_kwargs["system"] = system_prompt.strip()
        if anthropic_tools:
            create_kwargs["tools"] = anthropic_tools

        response = await client.messages.create(**create_kwargs)

        # --- Normalize back to OpenAI-style dict --------------------
        tool_calls = []
        text_content = ""
        for block in response.content:
            if block.type == "text":
                text_content += block.text
            elif block.type == "tool_use":
                import json
                tool_calls.append({
                    "id":   block.id,
                    "type": "function",
                    "function": {
                        "name":      block.name,
                        "arguments": json.dumps(block.input),
                    },
                })

        finish_reason = "stop"
        if response.stop_reason == "tool_use":
            finish_reason = "tool_calls"

        message: dict[str, Any] = {
            "role":    "assistant",
            "content": text_content,
        }
        if tool_calls:
            message["tool_calls"] = tool_calls

        return {
            "id":      response.id,
            "object":  "chat.completion",
            "model":   self.config.api_model_name,
            "choices": [{
                "index":         0,
                "message":       message,
                "finish_reason": finish_reason,
            }],
            "usage": {
                "prompt_tokens":     response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
            },
        }

    # ------------------------------------------------------------------
    # Client factory
    # ------------------------------------------------------------------

    @staticmethod
    def _build_client(config: ModelConfig):
        api_key = (
            os.getenv(config.api_key_env, "") if config.api_key_env else "no-key"
        )

        if config.provider == ModelProvider.ANTHROPIC:
            from anthropic import AsyncAnthropic
            return AsyncAnthropic(api_key=api_key)

        # Google Cloud Gemini via openai-compat shim
        if config.provider == ModelProvider.GOOGLE_CLOUD:
            from openai import AsyncOpenAI
            return AsyncOpenAI(
                api_key  = api_key,
                base_url = f"{config.base_url}/openai/",
            )

        # Vanilla OpenAI or Groq
        from openai import AsyncOpenAI
        return AsyncOpenAI(
            api_key  = api_key,
            base_url = config.base_url,
        )
