"""
e2b_sandbox.py — E2B Code-Execution Integration
================================================
Gives any chat model (cloud or local) the ability to execute code
inside an E2B cloud sandbox and read back the output.

How it works
------------
1. The agent calls `get_tools()` to get the tool definitions to inject
   into the model's prompt.
2. The model returns a response with `finish_reason == "tool_calls"`.
3. The agent calls `execute_tool_calls(response)` which dispatches each
   requested tool to the sandbox and returns the tool-result messages
   to append to the conversation.
4. The conversation continues until `finish_reason == "stop"`.

Supported tools
---------------
  run_python_code   — Execute arbitrary Python in the sandbox
  run_shell_command — Run a shell command and capture stdout/stderr
  read_file         — Read a file from the sandbox filesystem
  write_file        — Write a file to the sandbox filesystem
  list_directory    — List files in a sandbox directory

All tools are defined in OpenAI tool-call format so they work with
Gemma 4 / Ollama, Gemini, Claude, and GPT-4 without modification.
"""

import json
import logging
import asyncio
from typing import Any, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Tool definitions (OpenAI function-calling schema)
# ---------------------------------------------------------------------------

E2B_TOOLS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "run_python_code",
            "description": (
                "Execute Python code inside a secure E2B cloud sandbox. "
                "The sandbox has internet access and common packages pre-installed "
                "(numpy, pandas, matplotlib, requests, etc.). "
                "Use this for any computation, data analysis, or code that needs to run."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "The Python code to execute. "
                                       "Use print() to capture output.",
                    },
                    "timeout": {
                        "type": "integer",
                        "description": "Execution timeout in seconds (default 30).",
                        "default": 30,
                    },
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_shell_command",
            "description": (
                "Run a shell command in the E2B sandbox and return stdout + stderr. "
                "The sandbox runs Linux (Debian). "
                "Use for pip install, file operations, curl, etc."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The shell command to execute.",
                    },
                    "timeout": {
                        "type": "integer",
                        "description": "Timeout in seconds (default 30).",
                        "default": 30,
                    },
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file from the sandbox filesystem.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Absolute path to the file in the sandbox.",
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file in the sandbox filesystem.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Absolute path to write to in the sandbox.",
                    },
                    "content": {
                        "type": "string",
                        "description": "The file content to write.",
                    },
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List all files and folders in a sandbox directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Directory path to list (default '/').",
                        "default": "/",
                    }
                },
                "required": [],
            },
        },
    },
]


# ---------------------------------------------------------------------------
# E2B Sandbox Manager
# ---------------------------------------------------------------------------

class E2BSandbox:
    """
    Manages one E2B sandbox session for the lifetime of a conversation.

    The sandbox is created lazily on the first tool call and is kept
    alive for subsequent calls so state (installed packages, files) is
    preserved across turns.

    Parameters
    ----------
    api_key   : E2B API key (falls back to env-var E2B_API_KEY)
    template  : E2B sandbox template name — "code-interpreter-v1" by default
    timeout_s : Sandbox lifetime in seconds (max 3600)
    """

    def __init__(
        self,
        api_key:   Optional[str] = None,
        template:  str = "code-interpreter-v1",
        timeout_s: int = 300,
    ):
        import os
        self.api_key   = api_key or os.getenv("E2B_API_KEY", "")
        self.template  = template
        self.timeout_s = timeout_s
        self._sandbox  = None   # lazily initialised

    # ------------------------------------------------------------------
    # Tool registry
    # ------------------------------------------------------------------

    @staticmethod
    def get_tools() -> list[dict]:
        """
        Return the list of E2B tool definitions to pass to the model.

        Example usage
        -------------
            response = await selector.chat(
                messages = conversation,
                tools    = E2BSandbox.get_tools(),
            )
        """
        return E2B_TOOLS

    # ------------------------------------------------------------------
    # Agentic loop helper
    # ------------------------------------------------------------------

    async def execute_tool_calls(
        self, response: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """
        Given a model response dict (OpenAI format), execute every
        tool_call it requested and return a list of tool-result messages
        ready to be appended to the conversation.

        Parameters
        ----------
        response : The raw model response dict (from ModelSelector.chat)

        Returns
        -------
        List of {"role": "tool", "tool_call_id": ..., "content": ...} dicts
        """
        choices = response.get("choices", [])
        if not choices:
            return []

        message    = choices[0].get("message", {})
        tool_calls = message.get("tool_calls") or []

        if not tool_calls:
            return []

        # Dispatch all tool calls concurrently
        tasks = [
            self._dispatch(tc["id"], tc["function"]["name"], tc["function"]["arguments"])
            for tc in tool_calls
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        tool_messages = []
        for tc, result in zip(tool_calls, results):
            if isinstance(result, Exception):
                content = f"ERROR: {result}"
                logger.error("Tool '%s' raised: %s", tc["function"]["name"], result)
            else:
                content = result

            tool_messages.append({
                "role":         "tool",
                "tool_call_id": tc["id"],
                "name":         tc["function"]["name"],
                "content":      content,
            })

        return tool_messages

    # ------------------------------------------------------------------
    # Individual tool dispatchers
    # ------------------------------------------------------------------

    async def _dispatch(
        self, call_id: str, name: str, arguments_json: str
    ) -> str:
        try:
            args = json.loads(arguments_json)
        except json.JSONDecodeError as exc:
            return f"ERROR: Could not parse tool arguments: {exc}"

        sandbox = await self._get_sandbox()

        if name == "run_python_code":
            return await self._run_python(sandbox, args)
        elif name == "run_shell_command":
            return await self._run_shell(sandbox, args)
        elif name == "read_file":
            return await self._read_file(sandbox, args)
        elif name == "write_file":
            return await self._write_file(sandbox, args)
        elif name == "list_directory":
            return await self._list_directory(sandbox, args)
        else:
            return f"ERROR: Unknown tool '{name}'"

    async def _run_python(self, sandbox, args: dict) -> str:
        code    = args["code"]
        timeout = args.get("timeout", 30)
        logger.info("E2B ▶ run_python_code (%d chars)", len(code))
        try:
            execution = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: sandbox.run_code(code, timeout=timeout)
            )
            parts = []
            if execution.logs.stdout:
                parts.append("STDOUT:\n" + "\n".join(execution.logs.stdout))
            if execution.logs.stderr:
                parts.append("STDERR:\n" + "\n".join(execution.logs.stderr))
            if execution.error:
                parts.append(f"ERROR:\n{execution.error.name}: {execution.error.value}")
            if execution.results:
                for r in execution.results:
                    if hasattr(r, "text") and r.text:
                        parts.append("RESULT:\n" + r.text)
            return "\n\n".join(parts) if parts else "(no output)"
        except Exception as exc:
            return f"EXECUTION ERROR: {exc}"

    async def _run_shell(self, sandbox, args: dict) -> str:
        command = args["command"]
        timeout = args.get("timeout", 30)
        logger.info("E2B ▶ run_shell_command: %s", command)
        try:
            proc = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: sandbox.process.start_and_wait(
                    command, timeout=timeout
                )
            )
            parts = []
            if proc.stdout:
                parts.append("STDOUT:\n" + proc.stdout)
            if proc.stderr:
                parts.append("STDERR:\n" + proc.stderr)
            parts.append(f"EXIT CODE: {proc.exit_code}")
            return "\n\n".join(parts)
        except Exception as exc:
            return f"SHELL ERROR: {exc}"

    async def _read_file(self, sandbox, args: dict) -> str:
        path = args["path"]
        logger.info("E2B ▶ read_file: %s", path)
        try:
            content = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: sandbox.filesystem.read(path)
            )
            return content
        except Exception as exc:
            return f"FILE READ ERROR: {exc}"

    async def _write_file(self, sandbox, args: dict) -> str:
        path    = args["path"]
        content = args["content"]
        logger.info("E2B ▶ write_file: %s (%d bytes)", path, len(content))
        try:
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: sandbox.filesystem.write(path, content)
            )
            return f"File written successfully: {path}"
        except Exception as exc:
            return f"FILE WRITE ERROR: {exc}"

    async def _list_directory(self, sandbox, args: dict) -> str:
        path = args.get("path", "/")
        logger.info("E2B ▶ list_directory: %s", path)
        try:
            entries = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: sandbox.filesystem.list(path)
            )
            lines = [f"{'[DIR] ' if e.is_dir else '[FILE]'} {e.name}" for e in entries]
            return f"Contents of {path}:\n" + "\n".join(lines)
        except Exception as exc:
            return f"LIST ERROR: {exc}"

    # ------------------------------------------------------------------
    # Sandbox lifecycle
    # ------------------------------------------------------------------

    async def _get_sandbox(self):
        """Return the live sandbox, creating it if necessary."""
        if self._sandbox is None:
            self._sandbox = await self._create_sandbox()
        return self._sandbox

    async def _create_sandbox(self):
        if not self.api_key:
            logger.warning(
                "E2B_API_KEY is not set. Cloud sandbox features (run_python, run_shell, etc.) will be disabled. "
                "Sign up at https://e2b.dev if you need code execution."
            )
            return None
        logger.info("Creating E2B sandbox (template=%s)…", self.template)
        try:
            from e2b_code_interpreter import Sandbox
            sandbox = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: Sandbox(
                    api_key  = self.api_key,
                    timeout  = self.timeout_s,
                )
            )
            logger.info("E2B sandbox created (id=%s)", sandbox.sandbox_id)
            return sandbox
        except ImportError:
            raise ImportError(
                "e2b-code-interpreter is not installed. "
                "Run: pip install e2b-code-interpreter"
            )

    async def close(self) -> None:
        """Kill the sandbox when the conversation ends."""
        if self._sandbox is not None:
            try:
                await asyncio.get_event_loop().run_in_executor(
                    None, self._sandbox.close
                )
                logger.info("E2B sandbox closed.")
            except Exception:
                pass
            self._sandbox = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        await self.close()
