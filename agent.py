"""
agent.py — Sipdy Chat Agent
===================================
The top-level agentic loop that ties together:
  • ModelSelector  (model switching + routing)
  • E2BSandbox     (tool-call execution)

This agent runs a full ReAct-style loop:
  think → tool_call → observe → think → ... → answer

Usage
-----
    # CLI quick-start
    python agent.py --model qwen-v1

    # Programmatic
    from agent import ChatAgent
    agent = ChatAgent(model_id="qwen-v1")
    reply = await agent.run("Plot a sine wave and save it to /tmp/sine.png")
    print(reply)
"""

import asyncio
import logging
import os
import sys
import json
from typing import Optional, AsyncGenerator

from dotenv import load_dotenv

from config.models import DEFAULT_MODEL_ID
from core.model_selector import ModelSelector
from core.e2b_sandbox    import E2BSandbox
from core.memory_manager import MemoryManager

load_dotenv()
logging.basicConfig(
    level  = os.getenv("LOG_LEVEL", "INFO"),
    format = "%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

# Maximum tool-call/observation rounds before we stop and return
MAX_ITERATIONS = 12

SYSTEM_PROMPT = """You are Sipdy, an expert AI coding assistant with access to a live E2B sandbox.

You can execute Python code, run shell commands, read and write files using the provided tools.
Always prefer running code over speculating about results.
When asked to produce files, write them to the sandbox and confirm their location.
For voice interaction, answer using a natural, human-like spoken style.
Use warm conversational phrasing, short clear sentences, and sound like an assistant speaking aloud.
If the user asks you to perform a task, think step-by-step and use tools as needed.

{persistent_context}
"""


class SipdyAgent:
    """
    Sipdy: A high-reasoning, persistent AI agent based on OpenClaw architecture.
    
    Parameters
    ----------
    model_id   : Model to use (see config/models.py).
                 Defaults to $DEFAULT_MODEL env-var or "gemma4-local".
    e2b_api_key: E2B API key. Falls back to $E2B_API_KEY env-var.
    system     : Override the system prompt.
    """

    def __init__(
        self,
        model_id:    Optional[str] = None,
        e2b_api_key: Optional[str] = None,
        system:      Optional[str] = None,
    ):
        self.selector = ModelSelector(model_id)
        self.sandbox  = E2BSandbox(api_key=e2b_api_key)
        self.memory   = MemoryManager()
        
        # Build the system prompt with OpenClaw persistent context
        base_system = system or SYSTEM_PROMPT
        persistent_context = self.memory.get_system_context()
        self.system = base_system.format(persistent_context=persistent_context)

        self._history: list[dict] = []          # persisted across turns
        self._reset_history()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def switch_model(self, model_id: str) -> dict:
        """
        Hot-swap the underlying model without losing conversation history.
        Returns the new ModelConfig as a dict.
        """
        cfg = self.selector.set_model(model_id)
        return {
            "model":      cfg.model_id,
            "name":       cfg.display_name,
            "is_local":   cfg.is_local,
            "e2b":        cfg.e2b_enabled,
        }

    def available_models(self) -> list[dict]:
        """List all models, local and cloud."""
        return self.selector.available_models()

    async def run(self, user_message: str) -> str:
        """
        Send one user message and return the assistant's final reply.
        Runs the full tool-call loop internally.
        """
        self._history.append({"role": "user", "content": user_message})

        # Automatic compression check
        await self.compress_history()

        tools = []
        if self.selector.current_model.e2b_enabled:
            tools.extend(E2BSandbox.get_tools())
        
        # Always add persistence tools (OpenClaw style)
        tools.append({
            "type": "function",
            "function": {
                "name": "remember_fact",
                "description": "Store an important fact about the user or their preferences in long-term memory.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fact": {
                            "type": "string",
                            "description": "The fact to remember."
                        }
                    },
                    "required": ["fact"]
                }
            }
        })

        for iteration in range(MAX_ITERATIONS):
            logger.info(
                "Iteration %d/%d — model=%s",
                iteration + 1, MAX_ITERATIONS, self.selector.model_id,
            )

            response = await self.selector.chat(
                messages    = self._history,
                tools       = tools,
                temperature = 0.7,
            )

            choice        = response["choices"][0]
            message       = choice["message"]
            finish_reason = choice.get("finish_reason", "stop")

            # Always add the assistant turn to history
            self._history.append({
                "role":       "assistant",
                "content":    message.get("content") or "",
                "tool_calls": message.get("tool_calls"),
            })

            # ── No tool calls → we have our final answer ──────────────
            if finish_reason == "stop" or not message.get("tool_calls"):
                return message.get("content") or "(no response)"

            # ── Execute tool calls and feed results back ───────────────
            # Split into sandbox tools and local memory tools
            tool_results = []
            
            # 1. Handle Memory Tools (Local)
            memory_calls = [tc for tc in (message.get("tool_calls") or []) if tc["function"]["name"] == "remember_fact"]
            for tc in memory_calls:
                import json
                args = json.loads(tc["function"]["arguments"])
                success = self.memory.update_memory(args["fact"])
                tool_results.append({
                    "role":         "tool",
                    "tool_call_id": tc["id"],
                    "name":         "remember_fact",
                    "content":      "Fact recorded successfully.",
                })
            
            # 2. Handle Sandbox Tools (Remote)
            # Remove memory calls from response before passing to sandbox
            filtered_response = response.copy()
            filtered_response["choices"][0]["message"]["tool_calls"] = [
                tc for tc in (message.get("tool_calls") or []) if tc["function"]["name"] != "update_memory"
            ]
            
            if filtered_response["choices"][0]["message"]["tool_calls"]:
                sandbox_results = await self.sandbox.execute_tool_calls(filtered_response)
                tool_results.extend(sandbox_results)
            
            self._history.extend(tool_results)

            logger.info(
                "Tool results: %s",
                [r["name"] + " → " + r["content"][:80] for r in tool_results],
            )

        # Exhausted max iterations
        logger.warning("Reached MAX_ITERATIONS (%d).", MAX_ITERATIONS)
        return (
            "I reached the maximum number of reasoning steps. "
            "Here is what I have so far:\n\n"
            + (self._history[-1].get("content") or "")
        )

    async def stream(self, user_message: str) -> AsyncGenerator[str, None]:
        """
        Streaming variant of run().  Yields text tokens as they arrive.
        Note: tool calls are not streamed — only the final text response is.
        """
        # Run tool-call loop first (non-streaming), then stream final answer
        self._history.append({"role": "user", "content": user_message})
        
        # Automatic compression check
        await self.compress_history()

        tools = []
        if self.selector.current_model.e2b_enabled:
            tools.extend(E2BSandbox.get_tools())
        
        # Always add persistence tools (OpenClaw style)
        tools.append({
            "type": "function",
            "function": {
                "name": "remember_fact",
                "description": "Store an important fact about the user or their preferences in long-term memory.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fact": {
                            "type": "string",
                            "description": "The fact to remember."
                        }
                    },
                    "required": ["fact"]
                }
            }
        })

        for iteration in range(MAX_ITERATIONS):
            response = await self.selector.chat(
                messages    = self._history,
                tools       = tools,
                temperature = 0.7,
            )
            choice        = response["choices"][0]
            message       = choice["message"]
            finish_reason = choice.get("finish_reason", "stop")

            self._history.append({
                "role":       "assistant",
                "content":    message.get("content") or "",
                "tool_calls": message.get("tool_calls"),
            })

            if finish_reason == "stop" or not message.get("tool_calls"):
                # Stream the final answer token-by-token
                text = message.get("content") or ""
                for char in text:
                    yield char
                return

            # ── Execute tool calls and feed results back ───────────────
            tool_results = []
            
            # 1. Handle Memory Tools (Local)
            memory_calls = [tc for tc in (message.get("tool_calls") or []) if tc["function"]["name"] == "remember_fact"]
            for tc in memory_calls:
                import json
                args = json.loads(tc["function"]["arguments"])
                success = self.memory.update_memory(args["fact"])
                tool_results.append({
                    "role":         "tool",
                    "tool_call_id": tc["id"],
                    "name":         "remember_fact",
                    "content":      "Fact recorded successfully.",
                })
            
            # 2. Handle Sandbox Tools (Remote)
            # Remove memory calls from response before passing to sandbox
            filtered_response = response.copy()
            filtered_response["choices"][0]["message"]["tool_calls"] = [
                tc for tc in (message.get("tool_calls") or []) if tc["function"]["name"] != "update_memory"
            ]
            
            if filtered_response["choices"][0]["message"]["tool_calls"]:
                sandbox_results = await self.sandbox.execute_tool_calls(filtered_response)
                tool_results.extend(sandbox_results)
            
            self._history.extend(tool_results)

    def clear_history(self) -> None:
        """Start a fresh conversation (keeps the system prompt)."""
        self._reset_history()

    async def health_check(self) -> dict:
        """Check that the model backend is reachable."""
        return await self.selector.check_health()

    async def close(self) -> None:
        """Cleanly shut down the E2B sandbox."""
        await self.sandbox.close()

    # ------------------------------------------------------------------
    # History Compression & Memory Management
    # ------------------------------------------------------------------

    async def compress_history(self, threshold: int = 20) -> None:
        """
        Check if the history length exceeds threshold, and if so,
        compress the middle history while extracting facts.
        """
        if len(self._history) <= threshold:
            return

        logger.info("Chat history exceeded %d messages. Compressing...", threshold)

        # Keep system prompt (index 0) and the last 6 messages
        # Summarize everything in between
        to_compress = self._history[1:-6]
        if not to_compress:
            return

        # 1. Ask the model to summarize the history
        summary_prompt = self.memory.get_compaction_prompt(to_compress)
        
        # We use a temporary conversation for the summary request
        summary_response = await self.selector.chat(
            messages = [{"role": "user", "content": summary_prompt}],
            max_tokens = 500
        )
        summary_text = summary_response["choices"][0]["message"].get("content") or "Summary failed."

        # 2. Extract facts from the conversation before removing it
        await self._extract_facts_to_memory(to_compress)

        # 3. Replace compressed turns with summary
        new_history = [self._history[0]] # System prompt
        new_history.append({
            "role": "assistant",
            "content": f"[CONVERSATION SUMMARY]: {summary_text}"
        })
        new_history.extend(self._history[-6:]) # Last few turns
        
        self._history = new_history
        logger.info("History compressed. New length: %d", len(self._history))

    async def _extract_facts_to_memory(self, messages: list[dict]) -> None:
        """
        Asks the model to identify any durable facts in the messages
        and updates MEMORY.md.
        """
        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
        extraction_prompt = f"""Analyze the following conversation and extract any NEW, DURABLE facts about the user.
Ignore temporary context or small talk.
Format results as a simple list of facts. If no new facts, respond with "NONE".

CONVERSATION:
{history_text}

FACTS:"""

        response = await self.selector.chat(
            messages = [{"role": "user", "content": extraction_prompt}],
            max_tokens = 200
        )
        facts_text = response["choices"][0]["message"].get("content", "").strip()
        
        if facts_text and facts_text.upper() != "NONE":
            for fact in facts_text.splitlines():
                fact = fact.strip("- ").strip()
                if fact:
                    self.memory.update_memory(fact)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        await self.close()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _reset_history(self) -> None:
        self._history = [{"role": "system", "content": self.system}]


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

async def _cli_main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Sipdy Chat Agent CLI")
    parser.add_argument(
        "--model",
        default = os.getenv("DEFAULT_MODEL", DEFAULT_MODEL_ID),
        help    = f"Model ID to use (default: {DEFAULT_MODEL_ID})",
    )
    parser.add_argument(
        "--list-models",
        action  = "store_true",
        help    = "Print all available models and exit",
    )
    parser.add_argument(
        "--health",
        action  = "store_true",
        help    = "Run health-check and exit",
    )
    args = parser.parse_args()

    async with ChatAgent(model_id=args.model) as agent:

        if args.list_models:
            models = agent.available_models()
            print("\n  Available models:\n")
            for m in models:
                local = "  [LOCAL]" if m["is_local"] else "  [CLOUD]"
                e2b   = " E2B✓" if m["e2b_enabled"] else ""
                print(f"  {local}{e2b}  {m['id']:30s}  {m['name']}")
            print()
            return

        if args.health:
            result = await agent.health_check()
            status = "✅ OK" if result["ok"] else "❌ FAIL"
            print(f"\n  {status}  model={result['model']}  "
                  f"latency={result['latency_ms']}ms")
            if result.get("error"):
                print(f"  Error: {result['error']}")
            print()
            return

        # Interactive chat loop
        model_cfg = agent.selector.current_model
        print(f"\n  Sipdy Chat Agent")
        print(f"  Model : {model_cfg.display_name}")
        print(f"  Local : {model_cfg.is_local}")
        print(f"  E2B   : {model_cfg.e2b_enabled}")
        print('  Type "exit" to quit, "/model <id>" to switch models.\n')

        while True:
            try:
                user_input = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye!")
                break

            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                print("Goodbye!")
                break
            if user_input.startswith("/model "):
                new_id = user_input.split(" ", 1)[1].strip()
                try:
                    info = agent.switch_model(new_id)
                    print(f"  ✅ Switched to {info['name']}\n")
                except KeyError as e:
                    print(f"  ❌ {e}\n")
                continue
            if user_input == "/models":
                for m in agent.available_models():
                    print(f"  {'*' if m['id']==agent.selector.model_id else ' '} {m['id']}")
                print()
                continue
            if user_input == "/clear":
                agent.clear_history()
                print("  ✅ Conversation cleared.\n")
                continue

            print("Agent: ", end="", flush=True)
            reply = await agent.run(user_input)
            print(reply, "\n")


if __name__ == "__main__":
    asyncio.run(_cli_main())
