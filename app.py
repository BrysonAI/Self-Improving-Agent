"""Streamlit UI for the self-improving chatbot.

Run with: streamlit run app.py
"""

from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from agent import AVAILABLE_MODELS, build_model, remember, stream_chat
from memory_store import load_memory, save_memory

load_dotenv()

st.set_page_config(page_title="Self-Improving Chatbot", page_icon="🧠", layout="wide")

REMEMBER_COMMAND = "/remember"
# Accept the canonical command plus a common misspelling.
REMEMBER_ALIASES = {"/remember", "/remeber"}


def parse_remember(text: str) -> str | None:
    """If `text` is a /remember command, return the trailing instruction.

    Returns the instruction string (possibly empty) when the first word is a
    remember command, otherwise None. Matches as a prefix so extra text after
    the command (e.g. "/remember always start with Hi Bryson") is supported.
    """
    stripped = text.strip()
    if not stripped.startswith("/"):
        return None
    first, _, rest = stripped.partition(" ")
    if first.lower() in REMEMBER_ALIASES:
        return rest.strip()
    return None


def init_state() -> None:
    if "history" not in st.session_state:
        st.session_state.history = []  # list[BaseMessage]
    if "model_name" not in st.session_state:
        st.session_state.model_name = AVAILABLE_MODELS[0]


def render_history() -> None:
    for message in st.session_state.history:
        role = "user" if isinstance(message, HumanMessage) else "assistant"
        with st.chat_message(role):
            st.markdown(message.content)


def render_sidebar() -> None:
    with st.sidebar:
        st.header("Settings")

        custom = st.text_input(
            "Model (any OpenRouter id)",
            value=st.session_state.model_name,
            help="e.g. openai/gpt-4o-mini, anthropic/claude-3.5-sonnet",
        )
        picked = st.selectbox(
            "Quick pick",
            AVAILABLE_MODELS,
            index=AVAILABLE_MODELS.index(st.session_state.model_name)
            if st.session_state.model_name in AVAILABLE_MODELS
            else 0,
        )
        # Dropdown takes priority when changed; otherwise honor the text field.
        st.session_state.model_name = picked if picked != st.session_state.model_name else custom

        if not os.getenv("OPENROUTER_API_KEY"):
            st.warning("OPENROUTER_API_KEY is not set. Add it to your .env file.")

        if st.button("Clear conversation", use_container_width=True):
            st.session_state.history = []
            st.rerun()

        st.divider()
        st.header("Memory (AGENTS.md)")
        st.caption("Injected into the system prompt every turn. Editable here.")
        memory_text = st.text_area("memory/AGENTS.md", value=load_memory(), height=320)
        if st.button("Save memory", use_container_width=True):
            save_memory(memory_text)
            st.success("Memory saved.")


def handle_remember(instruction: str = "") -> None:
    # Show the user's command in the transcript for context.
    user_text = REMEMBER_COMMAND + (f" {instruction}" if instruction else "")
    st.session_state.history.append(HumanMessage(content=user_text))
    with st.chat_message("user"):
        st.markdown(user_text)

    model = build_model(st.session_state.model_name)
    with st.chat_message("assistant"):
        with st.spinner("Reflecting on our conversation and updating memory..."):
            result = remember(model, st.session_state.history, instruction)
        if result.is_empty:
            text = "I reviewed our conversation but found nothing new worth remembering."
        else:
            parts = ["I've updated my memory (`memory/AGENTS.md`) with:"]
            if result.preferences.strip():
                parts.append(f"\n**Preferences**\n{result.preferences}")
            if result.learnings.strip():
                parts.append(f"\n**Learnings**\n{result.learnings}")
            text = "\n".join(parts)
        st.markdown(text)
    st.session_state.history.append(AIMessage(content=text))


def handle_chat(user_text: str) -> None:
    st.session_state.history.append(HumanMessage(content=user_text))
    with st.chat_message("user"):
        st.markdown(user_text)

    model = build_model(st.session_state.model_name)
    with st.chat_message("assistant"):
        try:
            reply = st.write_stream(stream_chat(model, st.session_state.history))
        except Exception as exc:  # surface API/config errors in the UI
            reply = f"Error: {exc}"
            st.error(reply)
    st.session_state.history.append(AIMessage(content=reply))


def main() -> None:
    init_state()
    st.title("Self-Improving Chatbot")
    st.caption(
        f"Model: `{st.session_state.model_name}`  -  type `{REMEMBER_COMMAND}` to save feedback to memory."
    )

    render_sidebar()
    render_history()

    user_text = st.chat_input("Message the agent (or type /remember)...")
    if not user_text:
        return

    instruction = parse_remember(user_text)
    if instruction is not None:
        handle_remember(instruction)
    else:
        handle_chat(user_text)


if __name__ == "__main__":
    main()
