"""Read/append helpers for the agent's persistent memory file (memory/AGENTS.md).

The memory file is plain markdown so it stays human-readable and editable. It has
two managed sections, `## Preferences` and `## Learnings`, that `/remember`
appends to. The whole file is injected into the system prompt on every turn.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

MEMORY_PATH = Path(__file__).parent / "memory" / "AGENTS.md"

DEFAULT_MEMORY = """# Agent Memory

This file is the agent's persistent memory. It is injected into the system prompt
on every turn. Use `/remember` in the chat to make the agent reflect on the
conversation and append new learnings here.

## Preferences
<!-- User preferences the agent must always follow. -->

## Learnings
<!-- Patterns that worked well, anti-patterns to avoid, quality standards. -->
"""

PREFERENCES_HEADING = "## Preferences"
LEARNINGS_HEADING = "## Learnings"


def ensure_memory_file() -> None:
    """Create the memory file with default sections if it does not exist."""
    if not MEMORY_PATH.exists():
        MEMORY_PATH.parent.mkdir(parents=True, exist_ok=True)
        MEMORY_PATH.write_text(DEFAULT_MEMORY, encoding="utf-8")


def load_memory() -> str:
    """Return the full memory file contents (creating it first if needed)."""
    ensure_memory_file()
    return MEMORY_PATH.read_text(encoding="utf-8")


def save_memory(content: str) -> None:
    """Overwrite the memory file (used by the sidebar editor)."""
    MEMORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    MEMORY_PATH.write_text(content, encoding="utf-8")


def append_learnings(preferences: str, learnings: str) -> None:
    """Append reflected `preferences` and `learnings` under their headings.

    Each block is timestamped so the history of what was learned is preserved.
    Empty blocks are skipped. If a heading is missing it is added.
    """
    ensure_memory_file()
    content = MEMORY_PATH.read_text(encoding="utf-8")
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    if preferences.strip():
        block = f"\n<!-- added {stamp} -->\n{preferences.strip()}\n"
        content = _append_under_heading(content, PREFERENCES_HEADING, block)
    if learnings.strip():
        block = f"\n<!-- added {stamp} -->\n{learnings.strip()}\n"
        content = _append_under_heading(content, LEARNINGS_HEADING, block)

    MEMORY_PATH.write_text(content, encoding="utf-8")


def _append_under_heading(content: str, heading: str, block: str) -> str:
    """Insert `block` at the end of the section that starts with `heading`.

    The section ends at the next `## ` heading or end of file. If the heading is
    absent, it is appended to the end of the document.
    """
    lines = content.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == heading)
    except StopIteration:
        return content.rstrip() + f"\n\n{heading}\n{block}"

    end = len(lines)
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("## "):
            end = i
            break

    insertion = block.splitlines()
    new_lines = lines[:end] + insertion + lines[end:]
    return "\n".join(new_lines) + ("\n" if content.endswith("\n") else "")
