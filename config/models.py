"""
models.py — Central Model Registry
===================================
Defines every model the Sipdy Chat Agent can route to.
Add a new model by inserting an entry into MODEL_REGISTRY.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

# Path to local Ollama installation (user moved Ollama to D:\.ollama)
# Set to None to skip executable checks — the LocalInferenceClient talks
# to the Ollama HTTP server at localhost:11434, so the service must be
# running separately (e.g. `D:\.ollama\ollama.exe serve`).
OLLAMA_EXECUTABLE: str | None = r"D:\.ollama\ollama.exe"

class ModelProvider(Enum):
    GOOGLE_CLOUD = "google_cloud"
    ANTHROPIC    = "anthropic"
    OPENAI       = "openai"
    OLLAMA       = "ollama"       # local via Ollama REST
    VLLM         = "vllm"         # local via vLLM OpenAI-compat server
    LM_STUDIO    = "lm_studio"    # local via LM Studio
    GROQ         = "groq"         # Cloud via Groq LPU
    NEW_MODEL    = "new_model"    # Placeholder for new model


# ---------------------------------------------------------------------------
# Data Classes
# ---------------------------------------------------------------------------

@dataclass
class ModelFeatures:
    """Capabilities the model exposes to the agent."""
    supports_tool_calls: bool = True
    supports_images:     bool = False
    supports_thinking:   bool = False
    max_tokens:          int  = 8192
    context_window:      int  = 131_072


@dataclass
class ModelConfig:
    """Full specification for one model entry."""
    model_id:           str
    display_name:       str
    provider:           ModelProvider
    base_url:           str
    # The exact identifier sent to the provider's API
    api_model_name:     str
    # Name of the env-var holding the API key (None = no key needed)
    api_key_env:        Optional[str]   = None
    features:           ModelFeatures   = field(default_factory=ModelFeatures)
    min_ram_gb:         float           = 0.0
    requires_gpu:       bool            = False
    is_local:           bool            = False
    # Whether this model can drive E2B tool calls
    e2b_enabled:        bool            = True
    description:        str             = ""


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

MODEL_REGISTRY: dict[str, ModelConfig] = {

    # ── Cloud: Google ──────────────────────────────────────────────────────
    "gemini-2.5-pro": ModelConfig(
        model_id        = "gemini-2.5-pro",
        display_name    = "Gemini 2.5 Pro",
        provider        = ModelProvider.GOOGLE_CLOUD,
        base_url        = "https://generativelanguage.googleapis.com/v1beta",
        api_model_name  = "gemini-2.5-pro",
        api_key_env     = "GEMINI_API_KEY",
        features        = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = True,
            supports_thinking   = True,
            max_tokens          = 65_536,
            context_window      = 2_097_152,
        ),
        e2b_enabled  = True,
        description  = "Google's flagship reasoning model",
    ),

    "gemini-2.0-flash": ModelConfig(
        model_id       = "gemini-2.0-flash",
        display_name   = "Gemini 2.0 Flash",
        provider       = ModelProvider.GOOGLE_CLOUD,
        base_url       = "https://generativelanguage.googleapis.com/v1beta",
        api_model_name = "gemini-2.0-flash",
        api_key_env    = "GEMINI_API_KEY",
        features       = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = True,
            max_tokens          = 8_192,
            context_window      = 1_048_576,
        ),
        e2b_enabled = True,
        description = "Fast, efficient Gemini model",
    ),

    # ── Cloud: Anthropic ───────────────────────────────────────────────────
    "claude-sonnet-4": ModelConfig(
        model_id       = "claude-sonnet-4",
        display_name   = "Claude Sonnet 4",
        provider       = ModelProvider.ANTHROPIC,
        base_url       = "https://api.anthropic.com/v1",
        api_model_name = "claude-sonnet-4-5",
        api_key_env    = "ANTHROPIC_API_KEY",
        features       = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = True,
            supports_thinking   = True,
            max_tokens          = 64_000,
            context_window      = 200_000,
        ),
        e2b_enabled = True,
        description = "Anthropic's balanced reasoning model",
    ),

    # ── Cloud: Claude Sonnet 4 OPS ─────────────────────────────────────────
    "claude-sonnet-4-ops": ModelConfig(
        model_id       = "claude-sonnet-4-ops",
        display_name   = "Claude Sonnet 4 OPS",
        provider       = ModelProvider.ANTHROPIC,
        base_url       = "https://api.anthropic.com/v1",
        api_model_name = "claude-sonnet-4-5",
        api_key_env    = "ANTHROPIC_API_KEY",
        features       = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = True,
            supports_thinking   = True,
            max_tokens          = 64_000,
            context_window      = 200_000,
        ),
        e2b_enabled = True,
        description = "Claude Sonnet 4 configured for agentic OpenClaw-style tool operations.",
    ),

    # ── Cloud: Qwen (OpenAI-compatible) ────────────────────────────────────
    "qwen-v1": ModelConfig(
        model_id       = "qwen-v1",
        display_name   = "Qwen V1",
        provider       = ModelProvider.OPENAI,
        base_url       = "https://api.qwen.com/v1",
        api_model_name = "qwen-v1",
        api_key_env    = "QWEN_API_KEY",
        features       = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = False,
            supports_thinking   = True,
            max_tokens          = 8_192,
            context_window      = 196_608,
        ),
        e2b_enabled = True,
        description = "Qwen model served via OpenAI-compatible cloud API.",
    ),

    # ── Local: Qwen via Ollama (user-provided local runtime) ──────────────
    # Ensure your local Ollama server is running (default port 11434)
    "qwen-local-ollama": ModelConfig(
        model_id       = "qwen-local-ollama",
        display_name   = "Qwen V1 (Local · Ollama)",
        provider       = ModelProvider.OLLAMA,
        base_url       = "http://localhost:11434/v1",
        api_model_name = "qwen-v1",
        api_key_env    = None,
        features       = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = False,
            supports_thinking   = True,
            max_tokens          = 8_192,
            context_window      = 196_608,
        ),
        min_ram_gb  = 8.0,
        is_local    = True,
        e2b_enabled = True,
        description = "Qwen V1 served locally via Ollama (use local runtime, no cloud API key required).",
    ),

    # ── Local: Gemma 4 via Ollama ──────────────────────────────────────────
    #
    #   Pull with:  ollama pull gemma4:e2b
    #   The :e2b tag is the function-calling optimised variant published by
    #   Google & the Ollama community.  Swap for gemma4:27b if you prefer
    #   the raw checkpoint.
    #
    "gemma4-local": ModelConfig(
        model_id       = "gemma4-local",
        display_name   = "Gemma 4 (Local · Ollama)",
        provider       = ModelProvider.OLLAMA,
        base_url       = "http://localhost:11434/v1",   # OpenAI-compat endpoint
        api_model_name = "gemma4:e2b",
        api_key_env    = None,                          # no key needed for local
        features       = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = True,
            supports_thinking   = False,
            max_tokens          = 8_192,
            context_window      = 128_000,
        ),
        min_ram_gb  = 16.0,
        is_local    = True,
        e2b_enabled = True,
        description = "Gemma 4 (e2b variant) running locally via Ollama — "
                      "zero latency, zero cost, full tool-calling support.",
    ),

    # ── Local: Gemma 4 via LM Studio ──────────────────────────────────────
    "gemma4-lmstudio": ModelConfig(
        model_id       = "gemma4-lmstudio",
        display_name   = "Gemma 4 (Local · LM Studio)",
        provider       = ModelProvider.LM_STUDIO,
        base_url       = "http://localhost:1234/v1",    # LM Studio default port
        api_model_name = "gemma-4-it",                 # match the loaded model name in LM Studio
        api_key_env    = None,
        features       = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = False,
            max_tokens          = 8_192,
            context_window      = 128_000,
        ),
        min_ram_gb   = 16.0,
        is_local      = True,
        e2b_enabled   = True,
        description   = "Gemma 4 running locally via LM Studio",
    ),

    # ── Local: Gemma 4 via vLLM ───────────────────────────────────────────
    "gemma4-vllm": ModelConfig(
        model_id       = "gemma4-vllm",
        display_name   = "Gemma 4 (Local · vLLM)",
        provider       = ModelProvider.VLLM,
        base_url       = "http://localhost:8000/v1",
        api_model_name = "google/gemma-4-27b-it",
        api_key_env    = None,
        features       = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = False,
            max_tokens          = 8_192,
            context_window      = 128_000,
        ),
        min_ram_gb   = 12.0,
        is_local      = True,
        e2b_enabled   = True,
        description   = "Gemma 4 27B served via vLLM on localhost:8000",
    ),

    # ── Cloud: Groq ─────────────────────────────────────────────────────────
    "llama3-70b": ModelConfig(
        model_id       = "llama3-70b",
        display_name   = "Llama 3 70B (Groq)",
        provider       = ModelProvider.GROQ,
        base_url       = "https://api.groq.com/openai/v1",
        api_model_name = "llama-3.3-70b-versatile",
        api_key_env    = "GROQ_API_KEY",
        features       = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = False,
            max_tokens          = 8192,
            context_window      = 8192,
        ),
        e2b_enabled = True,
        description = "Ultra-fast inference via Groq LPU — ideal for voice.",
    ),

    "llama3-8b": ModelConfig(
        model_id       = "llama3-8b",
        display_name   = "Llama 3 8B (Groq)",
        provider       = ModelProvider.GROQ,
        base_url       = "https://api.groq.com/openai/v1",
        api_model_name = "llama-3.1-8b-instant",
        api_key_env    = "GROQ_API_KEY",
        features       = ModelFeatures(
            supports_tool_calls = True,
            supports_images     = False,
            max_tokens          = 8192,
            context_window      = 8192,
        ),
        e2b_enabled = True,
        description = "Instantaneous inference via Groq LPU.",
    ),
}

# Default model used when no selection has been made
DEFAULT_MODEL_ID = "llama3-70b"


def get_model(model_id: str) -> ModelConfig:
    """Retrieve a ModelConfig by ID, raising KeyError with a helpful message."""
    if model_id not in MODEL_REGISTRY:
        available = ", ".join(MODEL_REGISTRY.keys())
        raise KeyError(
            f"Unknown model '{model_id}'. Available: {available}"
        )
    return MODEL_REGISTRY[model_id]


def list_models(local_only: bool = False, e2b_only: bool = False) -> list[ModelConfig]:
    """Return filtered list of models."""
    models = list(MODEL_REGISTRY.values())
    if local_only:
        models = [m for m in models if m.is_local]
    if e2b_only:
        models = [m for m in models if m.e2b_enabled]
    return models
