# Instruction Document (Source of Truth)

This document defines the system behavior and design of the Self-Improving Chatbot.
It must be kept in sync with the code at all times.

## 1. Purpose

A chat application where the user converses with an LLM (served via OpenRouter, so
any model can be selected/swapped). The agent has a persistent, file-based memory.
When the user types `/remember`, the agent reflects on the whole conversation,
extracts durable knowledge (preferences + learnings), and writes it to
`memory/AGENTS.md`. That memory is injected into the system prompt on every turn,
so the agent continuously improves.

## 2. Architecture

```
+-----------+      user msg / /remember      +-----------+
|  app.py   | -----------------------------> | agent.py  |
| Streamlit |                                |  (core)   |
+-----------+ <----------------------------- +-----------+
      |            streamed reply /                 |
      |            reflection result               | reads + appends
      v                                            v
 st.session_state                          +----------------+
 (conversation history)                    | memory_store.py|
                                           +----------------+
                                                   |
                                                   v
                                          memory/AGENTS.md
```

### Components

| File | Responsibility |
| --- | --- |
| `app.py` | Streamlit UI. Holds conversation history in `st.session_state`. Model dropdown + free-text model id. Intercepts `/remember`. Sidebar shows/edits memory. |
| `agent.py` | UI-agnostic core. `build_model`, `build_system_prompt`, `stream_chat`, `remember`, reflection parsing. |
| `memory_store.py` | Read/append/save helpers for `memory/AGENTS.md`. Creates file with default sections if missing. |
| `memory/AGENTS.md` | Persistent memory injected into every system prompt. Sections: `## Preferences`, `## Learnings`. |

## 3. Conversation flow (normal turn)

1. User submits a message via `st.chat_input`.
2. `app.handle_chat` appends a `HumanMessage` to history.
3. `agent.build_system_prompt` builds `BASE_SYSTEM_PROMPT` + current `memory/AGENTS.md`.
4. `agent.stream_chat` streams `model.stream([SystemMessage, *history])`.
5. The streamed reply is appended to history as an `AIMessage`.

## 4. `/remember` flow

1. User types a message beginning with `/remember` (the typo `/remeber` is also
   accepted). Any text after the command is an optional explicit instruction, e.g.
   `/remember always start your replies with "Hi Bryson"`. Detected by
   `app.parse_remember`, which matches the command as a prefix.
2. `app.handle_remember(instruction)` calls `agent.remember(model, history, instruction)`.
3. `remember` sends `[BASE_SYSTEM_PROMPT, *history, REFLECTION_PROMPT]` to the model.
   When an explicit instruction is present it is prepended to the reflection prompt
   so it is captured even with little/no prior chat history.
4. Model returns text in a fixed `PREFERENCES:` / `LEARNINGS:` format.
5. `_parse_reflection` splits and cleans the bullets.
6. Non-empty results are appended (timestamped) under the matching headings in
   `memory/AGENTS.md` via `memory_store.append_learnings`.
7. The UI confirms what was saved.
8. All later turns include the updated memory (step 3 of the normal flow).

## 5. Model selection (OpenRouter)

- Uses `langchain_openrouter.ChatOpenRouter(model=<id>, temperature=...)`.
- API key read from `OPENROUTER_API_KEY` (loaded from `.env` via `python-dotenv`).
- `AVAILABLE_MODELS` in `agent.py` powers the quick-pick dropdown; a free-text box
  allows any OpenRouter model id. The model object is rebuilt per turn, so switching
  mid-conversation works and preserves history.
- Current quick-pick list: `deepseek/deepseek-v4-flash` (default),
  `anthropic/claude-sonnet-4.6`, `google/gemini-3-flash-preview`.

## 6. Memory file format

```
# Agent Memory
...
## Preferences
<!-- added YYYY-MM-DD HH:MM -->
- ...

## Learnings
<!-- added YYYY-MM-DD HH:MM -->
- ...
```

`append_learnings` inserts new bullets at the end of the relevant section (before the
next `## ` heading). The sidebar editor can overwrite the whole file via `save_memory`.

## 7. Design decisions

- Memory is a single markdown file (`AGENTS.md`) for now; `skills/*.md` is deferred.
- Reflection uses a strict output format parsed by regex to keep writes predictable.
- No database/checkpointer: conversation lives in Streamlit session state; only the
  distilled memory is persisted to disk.

## 8. Change log

- Initial version: scaffold, memory store, agent core, Streamlit UI, docs.
- Set quick-pick models to deepseek/claude/gemini.
- `/remember` now matches as a prefix (not exact), tolerates the `/remeber` typo,
  and treats trailing text as an explicit instruction passed to the reflection.
