"""Core agent logic: model construction, prompt assembly, chat, and reflection.

This module is UI-agnostic so it can be reused from Streamlit, a CLI, or tests.
It uses OpenRouter via `langchain-openrouter`, so any OpenRouter model id works
and can be swapped at runtime.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Iterator

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openrouter import ChatOpenRouter

from memory_store import append_learnings, load_memory

# Curated list for the UI dropdown. Any OpenRouter model id also works via the
# free-text box in the sidebar.
AVAILABLE_MODELS = [
    "deepseek/deepseek-v4-flash",
    "anthropic/claude-sonnet-4.6",
    "google/gemini-3-flash-preview",
]

BASE_SYSTEM_PROMPT = """You are a helpful, self-improving assistant.

You have a persistent memory of the user's preferences and past learnings. Always
follow the preferences and apply the learnings below. If a preference conflicts
with a request, follow the most recent explicit instruction and note the conflict.
"""

REFLECTION_PROMPT = """Review our conversation above and capture valuable knowledge
to remember for the future.

Identify:
- User preferences (how they want you to behave, formats, tools, tone).
- Patterns that worked well.
- Anti-patterns / things to avoid.
- Quality standards the user cares about.

Only capture durable, reusable knowledge. Ignore one-off details. If there is
nothing worth remembering for a section, leave it empty.

Respond in EXACTLY this format and nothing else:

PREFERENCES:
- <bullet>
- <bullet>

LEARNINGS:
- <bullet>
- <bullet>
"""


@dataclass
class ReflectionResult:
    preferences: str
    learnings: str

    @property
    def is_empty(self) -> bool:
        return not self.preferences.strip() and not self.learnings.strip()


def build_model(model_name: str, *, temperature: float = 0.7) -> ChatOpenRouter:
    """Create a ChatOpenRouter for the given model id.

    Reads OPENROUTER_API_KEY from the environment (loaded by the caller).
    """
    return ChatOpenRouter(model=model_name, temperature=temperature)


def build_system_prompt() -> str:
    """Combine the base persona with the current persistent memory."""
    memory = load_memory()
    return (
        f"{BASE_SYSTEM_PROMPT}\n"
        "## Persistent memory (always follow):\n"
        f"{memory}\n"
    )


def _with_system_prompt(history: Iterable[BaseMessage]) -> list[BaseMessage]:
    return [SystemMessage(content=build_system_prompt()), *history]


def stream_chat(model: ChatOpenRouter, history: list[BaseMessage]) -> Iterator[str]:
    """Stream the assistant reply token-by-token for the given history."""
    messages = _with_system_prompt(history)
    for chunk in model.stream(messages):
        text = chunk.content
        if text:
            yield text if isinstance(text, str) else str(text)


def remember(
    model: ChatOpenRouter,
    history: list[BaseMessage],
    instruction: str = "",
) -> ReflectionResult:
    """Reflect on the conversation and persist learnings to memory.

    `instruction` is the optional text the user typed after `/remember` (e.g.
    "always start with Hi Bryson"). When present it is treated as an explicit,
    high-priority thing to remember, so it works even with little chat history.

    Returns the parsed reflection so the UI can show what was saved.
    """
    reflection_prompt = REFLECTION_PROMPT
    if instruction.strip():
        reflection_prompt = (
            "The user explicitly asked you to remember the following, so capture it "
            f'as a preference verbatim in intent: "{instruction.strip()}"\n\n'
            + REFLECTION_PROMPT
        )
    reflection_messages = [
        SystemMessage(content=BASE_SYSTEM_PROMPT),
        *history,
        HumanMessage(content=reflection_prompt),
    ]
    response = model.invoke(reflection_messages)
    raw = response.content if isinstance(response, AIMessage) else str(response)
    result = _parse_reflection(raw if isinstance(raw, str) else str(raw))
    if not result.is_empty:
        append_learnings(result.preferences, result.learnings)
    return result


def _parse_reflection(text: str) -> ReflectionResult:
    """Split the model output into the PREFERENCES and LEARNINGS sections."""
    pref_match = re.search(
        r"PREFERENCES:\s*(.*?)(?:LEARNINGS:|$)", text, re.IGNORECASE | re.DOTALL
    )
    learn_match = re.search(r"LEARNINGS:\s*(.*)$", text, re.IGNORECASE | re.DOTALL)

    preferences = _clean_section(pref_match.group(1) if pref_match else "")
    learnings = _clean_section(learn_match.group(1) if learn_match else "")
    return ReflectionResult(preferences=preferences, learnings=learnings)


def _clean_section(section: str) -> str:
    """Keep only meaningful bullet lines from a reflected section."""
    kept: list[str] = []
    for line in section.strip().splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower() in {"- <bullet>", "<bullet>", "- none", "none", "n/a"}:
            continue
        if not stripped.startswith(("-", "*")):
            stripped = f"- {stripped}"
        kept.append(stripped)
    return "\n".join(kept)
