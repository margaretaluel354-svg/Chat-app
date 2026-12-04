# Feature 07 Specification — Conversation History Analyser

## 1. Overview

This specification defines **Feature 07** for **Koko**: a **conversation history analyser** (`src/history_analyser.py`) that reads saved JSON sessions from `history/` (and active in-memory turns), computes usage and mood statistics, and prints a clear insight report when the user runs `/analyse` (or `/analyze`).

## 2. Goals

- Aggregate conversation metrics across all saved `session_*.json` files in `history/` (deduplicating the active session if already persisted on disk, or including in-memory turns when `persist_history=False`).
- Compute meaningful, student-friendly analytics using Python's standard library (`collections.Counter`, `statistics`):
  - Total sessions analysed and total conversation turns
  - Average turns per session and average user message word count
  - Top recurring topics/keywords (excluding stop words from `src/text_corpus.py`)
  - Mood distribution (`happy`, `stressed`, `sad`, `tired`, `curious`, `neutral`, plus `"untagged"` for legacy `null` entries) and dominant mood
  - Response mode breakdown (`rule`, `trigram`, `markov`, `memory:*`, `mood:*`)
  - Total spell-checker corrections applied (`raw_input != corrected_input`)
  - Date/time span (earliest to latest recorded turn)
- Provide `/analyse` (and `/analyze`) plus `/analyse session` (current session only).

## 3. Output Format

Running `/analyse` returns a clean, scannable summary block such as:

```text
=== Koko Conversation History Analysis ===
Scope: All saved sessions (3 session(s), 18 turn(s))
Time span: 2026-12-02T10:55:04 -> 2026-12-02T11:20:15
Average turns/session: 6.0 | Avg user words/turn: 4.8
Spell corrections applied: 3
Top topics: python (5), cs212 (3), study (2)
Mood breakdown: curious (7), happy (5), neutral (4), stressed (2)
Reply sources: rule (9), trigram (5), memory:name (2), mood:stressed (2)
```

## 4. Proposed Files

- `src/history_analyser.py` — `HistoryReport` dataclass, `analyse_sessions()`, `format_history_report()`.
- `tests/test_history_analyser.py` — unit & integration tests.
- Updates to `src/chatbot.py` to wire `/analyse` / `/analyze` and `/help`.

## 5. Edge Cases & Error Handling

- **No sessions / zero turns:** Returns `"No conversation turns found to analyse yet — chat with Koko first!"` without division-by-zero errors.
- **Legacy turns with `detected_mood: null`:** Counted safely under `"untagged"` instead of raising `TypeError` or `AttributeError`.
- **Corrupted JSON files in `history/`:** Skipped via `load_all_sessions()` and surfaced cleanly in warnings if present.
- **Invalid argument (e.g., `/analyse foo`):** Returns a clear usage hint (`Usage: /analyse [all|session]`).

## 6. Test Plan (`tests/test_history_analyser.py`)

1. Empty session list and zero-turn sessions produce safe zeroed metrics and friendly formatted output.
2. Multi-session aggregation computes exact turn counts, averages, top non-stop-word keywords, mood counts (including `null` -> `"untagged"`), source counts, and spell-correction counts.
3. Deduplication prevents double-counting when the active session is both in memory and already saved on disk.
4. `/analyse`, `/analyze`, and `/analyse session` commands work cleanly in `KokoChatbot`.
