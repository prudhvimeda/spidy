"""
memory_manager.py — OpenClaw persistence layer
==============================================
Handles reading and writing to USER.md and MEMORY.md to provide
the agent with persistent long-term memory and identity.
"""

import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class MemoryManager:
    """
    Manages local file-based persistent memory.
    """

    def __init__(self, workspace_root: str = "."):
        self.root = Path(workspace_root)
        self.user_file = self.root / "USER.md"
        self.memory_file = self.root / "MEMORY.md"

    def get_system_context(self) -> str:
        """
        Reads USER.md and MEMORY.md and returns a formatted string
        to be injected into the agent's system prompt.
        """
        context = []
        
        if self.user_file.exists():
            context.append("### USER PROFILE & PREFERENCES (USER.md)")
            context.append(self.user_file.read_text(encoding="utf-8"))
        
        if self.memory_file.exists():
            context.append("\n### LONG-TERM MEMORY & FACTS (MEMORY.md)")
            context.append(self.memory_file.read_text(encoding="utf-8"))
            
        return "\n".join(context) if context else ""

    def update_memory(self, fact: str) -> bool:
        """
        Appends a new fact to the MEMORY.md file.
        In a full OpenClaw implementation, this would involve smarter 
        editing/compaction, but for now we'll append to the 'General Facts' section.
        """
        if not self.memory_file.exists():
            logger.error("MEMORY.md not found.")
            return False

        try:
            content = self.memory_file.read_text(encoding="utf-8")
            
            # Simple logic: find the 'General Facts' section and insert after it
            marker = "## General Facts"
            if marker in content:
                # Find the next line or end of section
                lines = content.splitlines()
                for i, line in enumerate(lines):
                    if marker in line:
                        # Insert at i+1
                        lines.insert(i + 1, f"- {fact}")
                        break
                new_content = "\n".join(lines)
            else:
                # Fallback to simple append
                new_content = content + f"\n\n- {fact}"
                
            self.memory_file.write_text(new_content, encoding="utf-8")
            logger.info("Memory updated with new fact.")
            return True
        except Exception as e:
            logger.error(f"Failed to update MEMORY.md: {e}")
            return False

    def get_compaction_prompt(self, messages_to_compress: list[dict]) -> str:
        """
        Creates a prompt for the model to summarize a set of messages
        while preserving all technical decisions and newly learned facts.
        """
        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in messages_to_compress])
        return f"""The following is a portion of a conversation that is being compressed to save space. 
Please summarize the key points, technical decisions, and any facts learned about the user.
Preserve the 'essence' of the interaction so the assistant doesn't lose context.

CONVERSATION TO SUMMARIZE:
{history_text}

SUMMARY:"""
