# Progress & TODO Log

## Completed (current session)

- Researched LangChain + OpenRouter integration (`langchain-openrouter`, `ChatOpenRouter`).
- Chose Streamlit UI and `AGENTS.md`-only memory (per user).
- Scaffolded project: `requirements.txt`, `.env.example`, `.gitignore`,
  `memory/AGENTS.md`, `README.md`.
- Implemented `memory_store.py` (load/save/append, default sections, timestamped inserts).
- Implemented `agent.py` (model builder, system prompt + memory injection, streaming
  chat, `/remember` reflection + parsing).
- Implemented `app.py` (Streamlit chat, model dropdown + free-text id, `/remember`
  interception, memory sidebar viewer/editor).
- Wrote docs: `INSTRUCTIONS.md` (source of truth), `PROGRESS.md`, `GIT_LOG.md`.
- Smoke-tested imports and memory store logic.
- Set the model quick-pick list to: `deepseek/deepseek-v4-flash` (default),
  `anthropic/claude-sonnet-4.6`, `google/gemini-3-flash-preview`.

## TODO / Next

- Run `streamlit run app.py` with a real `OPENROUTER_API_KEY` and validate end-to-end.
- Optional: add `skills/*.md` support so `/remember` can create reusable skill docs
  (matches the original diagram).
- Optional: persist conversation history across restarts.
- Optional: unit tests for `_parse_reflection` and `append_learnings`.
