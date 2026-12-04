# Extension Specification — Smart Topic Recall (`/recall`)

## 1. Overview

This specification defines Koko's original extension: **Smart Topic Recall (`/recall`)**. While Feature 03 shows recent turns and Feature 07 reports aggregate statistics, users often want to search across current and past saved sessions for everything discussed about a specific keyword or topic.

## 2. Goals & Integration

Smart Topic Recall integrates cleanly across Koko's existing modules:
- **Feature 05 (`SpellChecker`):** Normalizes misspelled topic queries (e.g., `/recall pythn` → searches for `python`) before scanning history.
- **Feature 03 (`ConversationMemory`):** Searches both the active in-memory session and saved JSON logs in `history/`.
- **Feature 07 (`history_analyser`):** Reuses `collect_sessions_for_analysis(memory, scope="all")` so active turns and saved disk sessions are combined without double-counting.
- **Feature 06 (`MoodResponder`):** Displays each matching turn's `detected_mood` tag and summarizes the most common mood around that topic.

## 3. Command & Natural-Language Behavior

### 3.1 Slash Command: `/recall <topic>`
- **Missing argument (`/recall`):** Returns a clear usage hint (`Usage: /recall <topic>, e.g. /recall python`).
- **Spell correction:** Runs `SpellChecker.correct_text(topic)` first. If corrected (e.g., `pythn` → `python`), notifies the user (`[Recalling topic: "python"]`) and searches for the corrected term (as well as exact substring/word matches).
- **Matching rules:**
  - Case-insensitive whole-word or phrase search across each turn's `corrected_input`, `raw_input`, and `koko_reply` (searching user inputs primarily, and optionally matching bot replies if helpful — prioritizing turns where the user mentioned the topic).
  - Returns matching count, topic mood summary, and up to the most recent `5` matching exchanges formatted with `[timestamp]` and `[mood: <label>]`.
- **No matches found:** Returns a friendly message (e.g., `I couldn't find any past conversations mentioning "<topic>".`).

### 3.2 Natural-Language Recall (Optional Bonus Trigger)
- Phrases like `"what did we talk about <topic>"` or `"recall <topic>"` (when not already handled by `memory:recall_name` such as `"do you remember my name"`) also invoke `TopicRecaller` so recall feels natural inside conversation too.

## 4. Proposed Files

- `src/recall.py` — `RecallMatch`, `RecallResult`, `recall_topic()`, `format_recall_result()`.
- `tests/test_recall.py` — automated unit and integration tests.
- Updates to `src/chatbot.py` (`/recall` command, natural-language hook, `/help`) and `EXTENSIONS.md`.

## 5. Edge Cases & Error Handling

- **Empty `history/` and no active turns:** Returns a friendly no-matches message without raising.
- **Corrupted JSON files in `history/`:** Skipped cleanly via `collect_sessions_for_analysis()`, surfacing warnings without crashing.
- **Legacy turns with `detected_mood: null`:** Displayed safely as `untagged`.
- **Multi-word topic queries:** e.g. `/recall cs 212` or `/recall rainy afternoons` searches the full normalized phrase cleanly.
- **Missing argument or punctuation-only query (`/recall   ` or `/recall ???`):** Returns usage hint instead of matching every turn.

## 6. Acceptance Criteria & Test Plan (`tests/test_recall.py`)

1. Empty history returns a friendly no-matches message.
2. Single-session recall finds matching turns with timestamps and mood labels.
3. Multi-file recall searches across saved `history/session_*.json` files plus active turns without duplicates.
4. Misspelled topic queries (e.g., `/recall pythn`) are corrected via `SpellChecker` and still find `python` turns.
5. Missing or whitespace-only arguments (`/recall`) return a usage hint.
6. Natural-language recall (`"what did we talk about python?"`) triggers recall cleanly without breaking `"what is my name?"`.
