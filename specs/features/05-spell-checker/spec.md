# Feature 05 Specification — Spell Checker

## 1. Overview

This specification defines **Feature 05** for **Koko**: a pure-Python **spell checker** (`src/spell_checker.py`) backed by `data/dictionary.txt` and domain vocabulary from Koko's rules and corpus. It cleans typos in user messages before rule matching and text generation so minor misspellings (like `"helo"` or `"studing pythn"`) are still understood properly.

## 2. Goals

- Implement a standard-library-only spell checker using edit distance (Levenshtein / Damerau-style distance) and dictionary/corpus word frequencies.
- Load `data/dictionary.txt` (with a built-in fallback wordlist if missing) and automatically include domain words from `data/rules.json`, `data/corpus.txt`, and protected terms (`koko`, `cs212`, `markov`, `trigram`).
- Preserve punctuation and capitalization style when correcting words (e.g., `"Helo, Koko!"` → `"Hello, Koko!"`).
- Protect slash commands (`/help`, `/markov`, etc.), numbers, single letters, and far/unrecognized words from unwanted replacement.
- Integrate cleanly into `KokoChatbot` before rule matching and fallback generation, plus `/spell <text>` and `/spellcheck [on|off]` commands.

## 3. Correction Algorithm

### 3.1 Vocabulary & Frequency Map
- Each line in `data/dictionary.txt` provides known words (optionally with frequency weight or default weight `1`).
- Words from `data/corpus.txt` and `data/rules.json` patterns are merged into the vocabulary so Koko never "corrects" valid domain terms.

### 3.2 Word Correction (`correct_word(word: str) -> str`)
1. Skip correction if the word:
   - Is empty, numeric, starts with `/`, or is a single character (`len <= 1`).
   - Already exists (case-insensitive) in the known vocabulary or protected terms.
   - Contains uppercase letters mid-word or appears to be an acronym (e.g., `CS212`, `CLI`).
2. Search dictionary candidates within edit distance `<= 2` (or `1` for short words of length `<= 4` to avoid aggressive over-correction):
   - Rank candidates by: **(1) smallest edit distance**, **(2) higher corpus/dictionary frequency**, **(3) higher `difflib.SequenceMatcher` ratio**.
3. If no candidate meets the threshold (e.g., `"xyzqwert"`), return the original word unchanged.
4. Re-apply original capitalization (`Title` or `lower`) and surrounding punctuation.

### 3.3 Sentence Correction (`correct_text(text: str) -> tuple[str, list[tuple[str, str]]]`)
- Processes tokens while preserving punctuation and spacing.
- Returns `(corrected_text, corrections)` where `corrections` lists `(original_word, fixed_word)` pairs so Koko can log both `raw_input` and `corrected_input` in memory and inform the user when a correction was applied.

## 4. Chatbot Integration (`src/chatbot.py`)

- When `spellcheck_enabled` is `True` *(default)*:
  - Normal (non-command) input is corrected via `SpellChecker.correct_text()` before `RuleResponder` and `MarkovGenerator` / `TrigramGenerator` see it.
  - If any words were corrected, Koko includes a concise hint (e.g., `[Interpreted as: "..."]`) alongside its reply and records both `raw_input` and `corrected_input` in `ConversationMemory`.
- Commands:
  - `/spell <text>` — shows Koko's spelling correction breakdown for `<text>` without chatting.
  - `/spellcheck` or `/spellcheck <on|off>` — toggles automatic spell checking during chat.
  - `/help` — updated to list `/spell` and `/spellcheck`.

## 5. Proposed Files

- `data/dictionary.txt` — curated common English & CS/study vocabulary list.
- `src/spell_checker.py` — `edit_distance()`, `load_dictionary()`, `SpellChecker` class.
- `tests/test_spell_checker.py` — unit & integration tests.

## 6. Edge Cases & Error Handling

- **Missing or empty `data/dictionary.txt`:** Falls back cleanly to built-in core vocabulary plus corpus/rule words with a startup warning.
- **Commands (`/...`):** Never spell-checked as regular chat text.
- **Short typos vs unrelated words:** Words of length `<= 4` only accept edit distance `1` (unless exact transposition) so short valid names or slang aren't wildly rewritten.
- **Punctuation preserved:** `"thx?"` / `"helo!"` keep their punctuation marks.

## 7. Test Plan (`tests/test_spell_checker.py`)

1. Known dictionary words and protected terms (`koko`, `cs212`) remain untouched.
2. Common typos (`"helo"`, `"pythn"`, `"studing"`, `"teh"`) are corrected while preserving capitalization and punctuation.
3. Unrecognizable/far words (`"zqxwvut"`) remain unchanged.
4. Missing/empty dictionary file falls back cleanly with a warning.
5. `KokoChatbot` integration: `"helo"` triggers Koko's greeting rule, `/spell` shows corrections, `/spellcheck off` disables automatic correction, and memory stores both `raw_input` and `corrected_input`.
