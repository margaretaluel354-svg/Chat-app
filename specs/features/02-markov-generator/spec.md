# Feature 02 Specification — Markov Text Generator

## 1. Overview

This specification defines **Feature 02** for **Koko**: a first-order **Markov chain (bigram) text generator** trained on text corpora in `data/corpus.txt`. It gives Koko the ability to generate original, playful sentences on demand (`/markov`) and serves as a generative fallback when rule matching finds no exact rule.

## 2. Goals

- Build a pure-Python first-order Markov text generator (`word -> next_word`) using `collections.defaultdict` and `random`.
- Train from `data/corpus.txt` (with a safe built-in fallback corpus if the file is missing or empty).
- Support optional seed words (either passed via `/markov <seed>` or extracted from the user's message).
- Support injected `random.Random` for deterministic, repeatable unit tests.
- Share corpus loading and sentence tokenization utilities cleanly with Feature 04 (`04-trigram-model`) to avoid duplicated parsing code.

## 3. Non-Goals (Deferred to Later Phases)

- Spell checking user input before seed extraction (Phase 3 — `05-spell-checker`)
- Saving generated replies to persistent `history/` files (Phase 3 — `03-conversation-memory`)
- Mood-filtered corpus selection (Phase 4 — `06-mood-replies`)

## 4. Model Design

### 4.1 Tokenization & Corpus Loading
- Shared helper (`src/text_corpus.py`) loads `data/corpus.txt` (UTF-8), ignoring blank lines.
- Text is split into whitespace-delimited tokens; tokens ending in `.`, `!`, or `?` act as sentence boundaries so generated output starts cleanly and terminates naturally when a terminal token is reached.
- Sentence-opening tokens (first token of the corpus and any token immediately following `.`, `!`, or `?`) are recorded in `start_tokens`.

### 4.2 Transition Table
- Maps each lowercased key `token.lower()` to a list of observed successor tokens (preserving multiplicity so higher-frequency transitions are naturally weighted).
- Example: `"i like python. i like cats."` yields transitions `"i" -> ["like", "like"]`, `"like" -> ["python.", "cats."]`.

### 4.3 Generation Algorithm
`generate(seed_word: str | None = None, max_words: int = 20) -> str`:
1. If the model has no transitions (e.g., corpus had fewer than 2 tokens), return a safe fallback string (or the single available token) without raising.
2. Choose the starting token:
   - If `seed_word` is provided and `seed_word.lower()` has transitions, start from the matching vocabulary token.
   - Otherwise, pick randomly from `start_tokens` (or any available key if `start_tokens` is empty).
3. Repeat up to `max_words` total tokens:
   - Stop early if the current token ends with `.`, `!`, or `?` (after at least 2 words if possible) or has no outgoing transitions.
   - Sample the next token from `transitions[current.lower()]` using `self._rng`.
4. Capitalize the first character if needed and ensure the reply ends with sentence punctuation.

## 5. Chatbot Integration (`src/chatbot.py`)

- `/markov` or `/markov <seed>` — generates a reply using `MarkovGenerator.generate(seed_word=...)`.
- `/mode <auto|rule|markov|trigram>` (and `/mode` with no argument to show the active mode) lets the user inspect or switch fallback behavior.
- In `markov` mode (and as a fallback in `auto` mode when Trigram cannot match or is unavailable), Koko extracts a content keyword from the user's message as a seed to produce a relevant Markov reply instead of a static fallback string.
- `/help` is updated to document `/markov`, `/trigram`, and `/mode`.

## 6. Proposed Files

- `data/corpus.txt` — curated Koko-friendly conversational & CS/study training text.
- `src/text_corpus.py` — shared corpus loader, tokenizer, and seed-keyword extraction helpers.
- `src/markov_generator.py` — `MarkovGenerator` class.
- `tests/test_markov_generator.py` — unit & integration tests.

## 7. Edge Cases & Error Handling

- **Missing or empty `data/corpus.txt`:** `load_corpus()` returns a built-in fallback corpus plus a non-fatal startup warning.
- **1-word corpus:** `generate()` returns cleanly without `IndexError` or infinite loops.
- **`max_words <= 0`:** Raises `ValueError` (validated in tests) so invalid limits fail fast.
- **Unknown `seed_word`:** Gracefully falls back to a random sentence starter instead of crashing.

## 8. Test Plan (`tests/test_markov_generator.py`)

1. Deterministic bigram transitions learned from a small test corpus.
2. Seeded `random.Random` produces identical output across runs.
3. Matching `seed_word` starts the generated reply; unknown `seed_word` falls back cleanly.
4. Generated text never exceeds `max_words` and stops cleanly on terminal punctuation or dead ends.
5. Empty/1-word/missing corpus edge cases and `max_words <= 0` validation.
6. `/markov` and `/mode markov` integration in `KokoChatbot`.
