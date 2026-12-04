# Feature 04 Specification — Trigram Text Generator

## 1. Overview

This specification defines **Feature 04** for **Koko**: a second-order **trigram language model** (`(w1, w2) -> w3`) trained on `data/corpus.txt`. Because each step conditions on the previous **two** words instead of one, Koko's trigram replies sound more coherent and natural than bigram Markov chains, and allow the user to compare both models side by side.

## 2. Goals

- Implement a pure-Python trigram generator (`TrigramGenerator`) mapping normalized word pairs `(w1, w2)` to observed next tokens `w3`.
- Reuse shared corpus loading and tokenization from `src/text_corpus.py` (`02-markov-generator`) so text preparation is not duplicated.
- Support optional 1-word or 2-word seed phrases and smart starter selection from user messages.
- Handle dead-end `(w1, w2)` states gracefully (clean stop or backoff) and respect `max_words`.
- Integrate `/trigram` and `auto` fallback mode into `KokoChatbot`.

## 3. Model Design

### 3.1 Training Table
- Given a sequence of tokens `[t_0, t_1, ..., t_{n-1}]` (`n >= 3`):
  - For every consecutive triple `(t_i, t_{i+1}, t_{i+2})`, record transition `(t_i.lower(), t_{i+1}.lower()) -> t_{i+2}`.
  - Record sentence-starting pairs `(t_i, t_{i+1})` (either at index `0` or immediately after a token ending with `.`, `!`, or `?`) in `start_pairs`.

### 3.2 Seed Resolution
`generate(seed: str | None = None, max_words: int = 24) -> str`:
1. If `seed` is provided:
   - Tokenize `seed` into words `[s_0, s_1, ...]`.
   - If the last two words `(s_{-2}.lower(), s_{-1}.lower())` exist as a trigram key, start from that pair.
   - Else if any single seed word matches the first word `w1` of one or more trigram keys `(w1, w2)`, pick one of those pairs randomly.
2. Otherwise, choose a pair from `start_pairs` (or any trigram key if `start_pairs` is empty).

### 3.3 Generation Loop
- Start output token list with the chosen initial pair `[w1, w2]`.
- While `len(output) < max_words`:
  - If the latest token ends with `.`, `!`, or `?` and `len(output) >= 3`, stop cleanly.
  - Look up `candidates = transitions.get((output[-2].lower(), output[-1].lower()))`.
  - If `candidates` is empty (dead end), stop cleanly.
  - Append `self._rng.choice(candidates)`.
- Capitalize the first character and ensure trailing punctuation (`.` if none present).

## 4. Chatbot Integration (`src/chatbot.py`)

- `/trigram` or `/trigram <seed words>` — generates a reply using `TrigramGenerator`.
- Mode behavior via `/mode`:
  - `auto` *(default)*: tries `RuleResponder` first; if no rule matches, tries `TrigramGenerator` seeded from the user's message, falling back to `MarkovGenerator` if the corpus/state is too short.
  - `trigram`: uses `TrigramGenerator` whenever no rule matches.
  - `markov`: uses `MarkovGenerator` whenever no rule matches.
  - `rule`: uses Feature 01's static fallback message when no rule matches.

## 5. Proposed Files

- `src/trigram_model.py` — `TrigramGenerator` class.
- `tests/test_trigram_model.py` — unit & integration tests.
- Updates to `src/chatbot.py` and `data/corpus.txt`.

## 6. Edge Cases & Error Handling

- **Corpus with `< 3` tokens:** `TrigramGenerator` initializes cleanly with empty transitions and returns a safe fallback message on `generate()` without raising `IndexError`.
- **Cyclic corpus:** Strictly capped at `max_words` so loops always terminate.
- **`max_words < 2`:** Raises `ValueError` so invalid bounds fail fast.
- **Unseen seed words:** Falls back gracefully to `start_pairs`.

## 7. Test Plan (`tests/test_trigram_model.py`)

1. Accurate `(w1, w2) -> w3` transitions on a controlled corpus.
2. Exact 2-word seed matching, 1-word partial seed matching, and unknown seed fallback.
3. Reproducible generation with seeded `random.Random`.
4. Short corpus (`0`, `1`, `2` tokens) and dead-end / cyclic termination within `max_words`.
5. `/trigram`, `/mode trigram`, and `/mode auto` integration in `KokoChatbot`.
