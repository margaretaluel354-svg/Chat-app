# Feature 06 Specification — Mood-Based Reply Selection

## 1. Overview

This specification defines **Feature 06** for **Koko**: **mood detection and mood-based reply selection** (`src/mood_replies.py`), backed by `data/mood_lexicon.json`. Koko detects the user's emotional tone from their spell-corrected input, adapts its reply selection and tone accordingly, and records `detected_mood` into every saved turn in `history/` (connecting directly with Feature 03 and Feature 07).

## 2. Goals

- Classify user messages into clear mood categories (`happy`, `stressed`, `sad`, `tired`, `curious`, `neutral`) using weighted lexicon keywords, punctuation cues, and basic negation handling.
- Load mood keywords, tone framings, and mood-specific replies from `data/mood_lexicon.json` (with a built-in fallback lexicon if missing or malformed).
- Adapt Koko's reply selection to the detected mood (picking mood-matched responses or framing fallback replies with an appropriate tone).
- Populate `detected_mood` on every `TurnRecord` saved by `ConversationMemory`.
- Provide `/mood` (current session mood summary) and `/mood <text>` (test mood detection on sample text).

## 3. Mood Detection Design

### 3.1 Supported Moods
- `happy` — upbeat, excited, proud, grateful
- `stressed` — overwhelmed, anxious, panicked, frustrated
- `sad` — down, lonely, upset, disappointed
- `tired` — sleepy, exhausted, drained
- `curious` — inquisitive, exploring, asking `why`/`how` questions
- `neutral` — default when no mood signal reaches threshold

### 3.2 Scoring & Negation
1. Normalize and tokenize `corrected_input`.
2. Score each mood from matching keywords/phrases in `data/mood_lexicon.json` (plus small bonus for `?` toward `curious` and `!` amplifying positive/stressed cues).
3. **Negation awareness:** If a negation word (`not`, `never`, `no`, `don't`, `dont`, `isn't`, `isnt`, `can't`, `cant`) immediately precedes a `happy` keyword (e.g., `"not happy"`, `"don't feel great"`), suppress the `happy` score and shift weight toward `sad`/`stressed` instead of giving an inappropriately cheerful reply.
4. Select the highest-scoring mood (breaking ties consistently), or `"neutral"` if the top score is `<= 0`.

## 4. Reply Selection & Adaptation

- **Mood-matched direct replies:** When no memory rule or specific `RuleResponder` rule matched (`source` would otherwise be fallback) and `detected_mood != "neutral"`, `MoodResponder` can select a mood-appropriate empathetic/encouraging reply (or blend a short mood-aware tone opener with a seeded Trigram/Markov continuation so Koko stays conversational and varied).
- **Rule reply framing:** When a rule *does* match, Koko preserves the rule's answer and optionally adjusts tone only when helpful, keeping deterministic rule tests clean.
- **Seeded randomness:** Uses the shared `random.Random` instance for reproducible tests.

## 5. Chatbot Integration (`src/chatbot.py`)

- Every non-command user message runs:
  `SpellChecker -> MoodDetector -> Memory/Rule/Mood/Generator -> Record Turn (with detected_mood)`.
- Commands:
  - `/mood` — shows the most recent detected mood and mood counts for the current session.
  - `/mood <sample text>` — analyses `<sample text>` and prints the detected mood and matched cues without logging a chat turn.
  - `/help` — updated to list `/mood`.

## 6. Proposed Files

- `data/mood_lexicon.json` — mood keywords, weights, tone openers, and mood-tailored replies.
- `src/mood_replies.py` — `MoodAnalysis`, `MoodResponder`, `load_mood_lexicon()`.
- `tests/test_mood_replies.py` — unit & integration tests.

## 7. Edge Cases & Error Handling

- Missing or invalid `data/mood_lexicon.json` falls back cleanly to built-in lexicon defaults with a startup warning.
- Negated positive phrases (`"I am not happy"`) do not classify as `happy`.
- Empty/punctuation-only text returns `neutral`.

## 8. Test Plan (`tests/test_mood_replies.py`)

1. Accurate mood classification across `happy`, `stressed`, `sad`, `tired`, `curious`, and `neutral`.
2. Negation handling (`"not happy"` / `"don't feel great"`).
3. Mood-tailored reply selection and seeded determinism.
4. Missing or corrupt `data/mood_lexicon.json` fallback handling.
5. `KokoChatbot` integration: `detected_mood` saved to `ConversationMemory`, `/mood`, and `/mood <text>`.
