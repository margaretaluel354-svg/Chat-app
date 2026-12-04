# Feature 03 Specification — Conversation Memory & Saved History

## 1. Overview

This specification defines **Feature 03** for **Koko**: **in-session conversation memory** and **persistent saved history** in `history/`. Koko remembers context shared during a chat (such as the user's name and recent turns) and automatically saves session transcripts as structured JSON files so later features (`07-history-analyser` and `/recall`) can read and analyse past chats.

## 2. Goals

- Maintain an active in-memory session record of all user/bot turns and extracted user facts (e.g., user's name).
- Save each chat session to a JSON file in `history/` (e.g., `history/session_<YYYYMMDD_HHMMSS>.json`), matching `specs/constitution/tech-stack.md`.
- Load recent context/user profile facts from saved `history/` files on startup when available.
- Provide `/history`, `/memory`, and `/clear` commands so users can inspect or reset what Koko remembers.
- Keep storage logic isolated in `src/conversation_memory.py` and accept a configurable `history_dir` so tests use temporary directories without touching real `history/` logs.

## 3. Data Schema (`history/session_<timestamp>.json`)

```json
{
  "session_id": "20261202_105500",
  "started_at": "2026-12-02T10:55:00",
  "user_name": "Alex",
  "facts": {
    "name": "Alex"
  },
  "turns": [
    {
      "timestamp": "2026-12-02T10:55:04",
      "raw_input": "helo my name is Alex",
      "corrected_input": "hello my name is Alex",
      "detected_mood": null,
      "intent_or_mode": "memory:name",
      "koko_reply": "Nice to meet you, Alex! I'll remember your name."
    }
  ]
}
```

*(Note: `detected_mood` starts as `null` in Phase 3 and will be populated by Feature 06 in Phase 4.)*

## 4. In-Session Memory Behavior

- **Fact Extraction & Recall:**
  - Introducing name: phrases like `"my name is <Name>"` or `"call me <Name>"` store `name` in session memory and reply warmly using that name.
  - Querying name: `"what is my name"` / `"who am i"` recalls the remembered name (or politely says Koko hasn't been told yet).
  - Favorite / topic note: phrases like `"i like <topic>"` or `"my favorite <thing> is <value>"` can also be stored lightly in `facts` and surfaced in `/memory`.
- **Returning User Greeting:** If previous saved sessions in `history/` recorded a `user_name`, Koko loads it at startup so `/memory` and name queries still remember them across restarts.

## 5. Commands (`src/chatbot.py`)

- `/history [n]` — displays the last `n` turns (default `5`) from the current session, or recent turns from saved `history/` files if none exist yet in the current session.
- `/memory` — prints remembered user facts (name, noted interests), current session turn count, and total saved session files found in `history/`.
- `/clear` — clears the current session's in-memory turn list and facts (while leaving saved past session files intact unless explicitly noted).
- `/help` — updated to list `/history`, `/memory`, and `/clear`.

## 6. Proposed Files

- `src/conversation_memory.py` — `TurnRecord`, `ConversationMemory` class, `load_all_sessions(history_dir: Path)`.
- `tests/test_conversation_memory.py` — unit & integration tests.
- Updates to `src/chatbot.py` to record every turn and handle memory commands.

## 7. Edge Cases & Error Handling

- **Missing `history/` directory:** Created automatically on save; reading from an empty/missing `history/` returns `[]` without error.
- **Corrupted JSON file in `history/`:** Skipped safely with a non-fatal warning when loading past sessions.
- **Blank/empty `/history`:** Replies politely that no conversation turns have been recorded yet.
- **Invalid `/history <n>` argument (e.g., `/history abc` or `/history 0`):** Returns a clear usage hint instead of crashing.

## 8. Test Plan (`tests/test_conversation_memory.py`)

1. Recording turns persists valid JSON matching the schema in a temporary directory.
2. Loading saved sessions ignores corrupt JSON files cleanly without crashing.
3. Name introduction (`"my name is ..."`) and recall (`"what is my name"`) work in-session and across a simulated restart using the same `history_dir`.
4. `/history`, `/history 2`, `/memory`, and `/clear` commands behave as specified.
