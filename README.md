# Self-Improving Chatbot

A Python chatbot built with **LangChain + OpenRouter** and a **Streamlit** UI that
learns from your feedback. Type `/remember` and the agent reflects on the whole
conversation, extracts your preferences/learnings, and writes them to
`memory/AGENTS.md`. That memory is injected into the system prompt on every future
turn, so the agent keeps improving.

## How `/remember` works

1. You type `/remember` in the chat.
2. The app injects a reflection prompt plus the full conversation into the model.
3. The model identifies preferences, patterns that worked, and anti-patterns.
4. Those learnings are appended to `memory/AGENTS.md` and injected into every later turn.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then paste your OpenRouter key into .env
```

Get an OpenRouter API key at https://openrouter.ai/keys and set it in `.env`:

```
OPENROUTER_API_KEY=sk-or-...
```

## Run

```bash
streamlit run app.py
```

Then:

- Pick any model from the dropdown (you can switch mid-conversation).
- Chat normally.
- Type `/remember` to persist feedback. View/edit memory in the sidebar.

## Project structure

| File | Responsibility |
| --- | --- |
| `app.py` | Streamlit UI: model dropdown, chat loop, `/remember`, memory sidebar |
| `agent.py` | Core logic: model builder, system prompt, chat streaming, reflection |
| `memory_store.py` | Read/append helpers for `memory/AGENTS.md` |
| `memory/AGENTS.md` | Persistent memory injected into every turn |
| `docs/` | Source-of-truth design doc, progress log, git log |
