"""
model_selector.py — Model Selection & Routing
===============================================
Central entry-point for choosing which backend handles each inference call.

Usage
-----
    from core.model_selector import ModelSelector

    selector = ModelSelector()
    selector.set_model("gemma4-local")          # switch to local Gemma 4
    response = await selector.chat(messages)    # routes to the right backend
"""

import os
import logging
import asyncio
import ctypes
from typing import Any, Optional

from config.models import (
    ModelConfig,
    ModelProvider,
    DEFAULT_MODEL_ID,
    get_model,
    list_models,
)
from core.local_inference import LocalInferenceClient
from core.cloud_inference import CloudInferenceClient

logger = logging.getLogger(__name__)


class ModelSelector:
    """
    Manages model selection and transparently routes chat requests to
    either the local Ollama/vLLM/LM-Studio backend or a cloud API.

    The caller never has to know which backend is active.
    """

    def __init__(self, model_id: Optional[str] = None):
        self._system_ram_gb: Optional[float] = self._detect_system_ram_gb()
        self._model_id: str = model_id or os.getenv("DEFAULT_MODEL", DEFAULT_MODEL_ID)
        self._config: ModelConfig = self._select_best_model(self._model_id)
        self._local_client: Optional[LocalInferenceClient] = None
        self._cloud_client: Optional[CloudInferenceClient] = None
        self._rebuild_client()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def current_model(self) -> ModelConfig:
        return self._config

    @property
    def model_id(self) -> str:
        return self._model_id

    def set_model(self, model_id: str) -> ModelConfig:
        """
        Switch to a different model.
        Returns the new ModelConfig so callers can introspect features.
        """
        new_config = self._select_best_model(model_id)
        self._model_id = new_config.model_id
        self._config   = new_config
        self._rebuild_client()
        logger.info("Model switched → %s (%s)", new_config.display_name, model_id)
        return new_config

    def available_models(
        self,
        local_only:  bool = False,
        e2b_capable: bool = False,
    ) -> list[dict[str, Any]]:
        """
        Return a UI-friendly list of models.

        Parameters
        ----------
        local_only  : only include models that run on localhost
        e2b_capable : only include models that can drive E2B tool calls
        """
        models = list_models(local_only=local_only, e2b_only=e2b_capable)
        return [
            {
                "id":           m.model_id,
                "name":         m.display_name,
                "provider":     m.provider.value,
                "is_local":     m.is_local,
                "e2b_enabled":  m.e2b_enabled,
                "description":  m.description,
                "features": {
                    "tool_calls":  m.features.supports_tool_calls,
                    "images":      m.features.supports_images,
                    "thinking":    m.features.supports_thinking,
                    "max_tokens":  m.features.max_tokens,
                },
            }
            for m in models
        ]

    async def chat(
        self,
        messages:     list[dict],
        tools:        Optional[list[dict]] = None,
        temperature:  float = 0.7,
        max_tokens:   Optional[int] = None,
        stream:       bool = False,
        **kwargs,
    ) -> dict[str, Any]:
        """
        Send a chat request through whichever backend is currently active.

        Parameters
        ----------
        messages    : OpenAI-style message list
                      [{"role": "user", "content": "Hello"}]
        tools       : OpenAI-style tool/function definitions (optional)
        temperature : sampling temperature
        max_tokens  : cap on generated tokens; defaults to model max
        stream      : if True, returns an async generator instead of a dict
        **kwargs    : passed through to the underlying client

        Returns
        -------
        OpenAI-style response dict with at minimum:
            {"choices": [{"message": {"role": "assistant", "content": "..."}}]}
        """
        if not self._config.features.supports_tool_calls and tools:
            logger.warning(
                "Model '%s' does not declare tool-call support; "
                "tools will be stripped.", self._model_id
            )
            tools = None

        max_tokens = max_tokens or self._config.features.max_tokens

        if self._config.is_local:
            return await self._local_client.chat(
                messages    = messages,
                tools       = tools,
                temperature = temperature,
                max_tokens  = max_tokens,
                stream      = stream,
                **kwargs,
            )
        else:
            return await self._cloud_client.chat(
                messages    = messages,
                tools       = tools,
                temperature = temperature,
                max_tokens  = max_tokens,
                stream      = stream,
                **kwargs,
            )

    async def check_health(self) -> dict[str, Any]:
        """
        Verify the active backend is reachable.
        Returns {"ok": bool, "model": str, "latency_ms": float, "error": str|None}
        """
        import time
        t0 = time.monotonic()
        try:
            if self._config.is_local:
                ok, error = await self._local_client.ping()
            else:
                ok, error = await self._cloud_client.ping()
            latency = (time.monotonic() - t0) * 1000
            return {
                "ok":         ok,
                "model":      self._model_id,
                "latency_ms": round(latency, 1),
                "error":      error,
            }
        except Exception as exc:
            latency = (time.monotonic() - t0) * 1000
            return {
                "ok":         False,
                "model":      self._model_id,
                "latency_ms": round(latency, 1),
                "error":      str(exc),
            }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _select_best_model(self, model_id: str) -> ModelConfig:
        requested = get_model(model_id)
        if self._is_model_usable(requested):
            return requested

        fallback = self._find_fallback_model(requested)
        if fallback.model_id != requested.model_id:
            logger.warning(
                "Requested model '%s' is not suitable for this system; "
                "falling back to '%s'.",
                requested.model_id,
                fallback.model_id,
            )
            self._model_id = fallback.model_id
        else:
            logger.warning(
                "Requested model '%s' is not suitable and no compatible "
                "fallback was found.",
                requested.model_id,
            )
        return fallback

    def _is_model_usable(self, cfg: ModelConfig) -> bool:
        if cfg.min_ram_gb > 0 and self._system_ram_gb is not None:
            if self._system_ram_gb < cfg.min_ram_gb:
                logger.debug(
                    "Model '%s' requires %.1f GB RAM but system has %.1f GB.",
                    cfg.model_id,
                    cfg.min_ram_gb,
                    self._system_ram_gb,
                )
                return False

        if cfg.api_key_env and not os.getenv(cfg.api_key_env):
            logger.debug(
                "Model '%s' requires env var %s and it is not set.",
                cfg.model_id,
                cfg.api_key_env,
            )
            return False

        return True

    def _find_fallback_model(self, requested: ModelConfig) -> ModelConfig:
        candidates = [
            m for m in list_models()
            if m.model_id != requested.model_id
        ]

        # Prefer models with the same locality and lower resource needs.
        candidates.sort(key=lambda m: (not m.is_local, m.min_ram_gb))

        for candidate in candidates:
            if self._is_model_usable(candidate):
                return candidate

        return requested

    def _detect_system_ram_gb(self) -> Optional[float]:
        try:
            import psutil
            return psutil.virtual_memory().total / 2**30
        except Exception:
            pass

        try:
            if os.name == "posix":
                pages = os.sysconf("SC_PHYS_PAGES")
                page_size = os.sysconf("SC_PAGE_SIZE")
                return pages * page_size / 2**30
        except Exception:
            pass

        try:
            if os.name == "nt":
                class MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]

                memory_status = MEMORYSTATUSEX()
                memory_status.dwLength = ctypes.sizeof(memory_status)
                ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory_status))
                return memory_status.ullTotalPhys / 2**30
        except Exception:
            pass

        return None

    def _rebuild_client(self) -> None:
        """Instantiate (or re-use) the right client for the current config."""
        cfg = self._config
        if cfg.is_local:
            self._local_client = LocalInferenceClient(cfg)
            self._cloud_client = None
        else:
            self._cloud_client = CloudInferenceClient(cfg)
            self._local_client = None
        logger.debug(
            "Client rebuilt for '%s' → %s @ %s",
            cfg.model_id, cfg.provider.value, cfg.base_url,
        )
