# Extensions

Notes and documentation for extensions added to the CS 212 Python Chat App (**Koko**).

## 1. Smart Topic Recall (`/recall`)

- **Specification:** `specs/extensions/01-smart-topic-recall/spec.md`
- **Implementation:** `src/recall.py` (wired into `src/chatbot.py`)
- **Tests:** `tests/test_recall.py`

### What It Does
Smart Topic Recall lets users search across both the current chat session and all saved `history/session_*.json` logs for a specific keyword or phrase.

### How It Integrates With the 7 Core Features
- **Spell Checker (`src/spell_checker.py`):** Misspelled topic queries (e.g. `/recall pythn`) are corrected to `python` before searching.
- **Conversation Memory & History (`src/conversation_memory.py` & `src/history_analyser.py`):** Reuses `collect_sessions_for_analysis()` so active turns and saved JSON files are scanned together without duplicates.
- **Mood-Based Replies (`src/mood_replies.py`):** Displays each matching turn's `detected_mood` tag (or `untagged` for legacy entries) plus a topic mood summary.
- **Rule & Natural-Language Routing (`src/chatbot.py`):** Works via `/recall <topic>` and natural phrasing such as `"what did we talk about <topic>?"`.

### Example Usage
```text
You: /recall pythn
Koko: [Recalling topic: "python"]
Found 2 turn(s) mentioning "python" (showing latest 2):
Topic mood summary: happy (1), curious (1)
  1. [2026-12-02T11:15:04] [mood: happy]
     You: I am so excited about python!
     Koko: That's wonderful to hear! Keep riding that positive momentum!
```
