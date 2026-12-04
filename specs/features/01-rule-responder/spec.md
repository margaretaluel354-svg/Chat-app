# Feature 01 Specification — Core Chat Loop & Rule-Based Responder

## 1. Overview

This specification defines **Feature 01** for **Koko**: the unified CLI chat loop and Koko's rule-based responder. Because Koko is one integrated application rather than separate scripts, Feature 01 also establishes the core `KokoChatbot` message pipeline into which Features `02`–`07` and the `/recall` extension will plug in later phases.

## 2. Goals

- Provide a clean interactive terminal chat loop for Koko.
- Match user messages against structured rules stored in `data/rules.json` (greetings, identity/help questions, study encouragement, farewells, etc.).
- Route built-in slash commands (`/help`, `/quit`, `/exit`) cleanly before rule matching.
- Return a friendly fallback response when no rule matches (creating the hook where Markov and Trigram generators will connect in Phase 2).
- Keep all rule-matching logic pure and decoupled from `input()` / `print()` so it is easy to test with `unittest`.

## 3. Non-Goals (Deferred to Later Phases)

- Spell checking before matching (Phase 3 — `05-spell-checker`)
- Saving or loading conversation history in `history/` (Phase 3 — `03-conversation-memory`)
- Markov / Trigram fallback text generation (Phase 2 — `02-markov-generator`, `04-trigram-model`)
- Mood detection and mood-weighted reply selection (Phase 4 — `06-mood-replies`)

## 4. User Experience & CLI Behavior

1. **Startup:** Koko prints a short welcome banner introducing itself and reminding the user about `/help` and `/quit`.
2. **Prompt Loop:**
   - Displays `You: ` and reads a line from stdin.
   - Empty or whitespace-only input is ignored gently (e.g., `Koko: Please type a message, or type /help to see commands.`).
   - Input starting with `/` is treated as a command:
     - `/help` — lists available commands and example things to ask Koko.
     - `/quit` or `/exit` — prints a friendly goodbye and exits the loop cleanly.
     - Unknown `/command` — replies politely that the command is not recognized and suggests `/help`.
   - Regular text is passed to `RuleResponder`; Koko prints `Koko: <reply>`.
3. **Graceful Interrupts:** Pressing `Ctrl+C` (`KeyboardInterrupt`) or reaching `EOF` (`EOFError`) exits the session cleanly without a stack trace.

## 5. Rule Schema (`data/rules.json`)

Rules are stored as a JSON object with a `"rules"` list, ordered or scored by `"priority"` (higher runs first):

```json
{
  "rules": [
    {
      "id": "greeting",
      "priority": 100,
      "match_type": "keyword",
      "patterns": ["hello", "hi", "hey", "good morning", "good afternoon"],
      "responses": [
        "Hey there! I'm Koko. How is your day going?",
        "Hi! Koko here — ready to chat whenever you are."
      ]
    }
  ]
}
```

### Matching Rules

- **Case-insensitive:** Input is lowercased and stripped of leading/trailing whitespace before matching.
- **Supported `match_type` values:**
  - `"exact"` — matches when normalized input equals one of `patterns` (ignoring trailing punctuation like `!` or `?`).
  - `"keyword"` — matches when any pattern appears as a whole word/phrase (`\b...\b`) in the normalized input.
  - `"regex"` — matches when `re.search(pattern, normalized_input)` succeeds.
- **Tie-breaking:** Sort rules by `priority` descending (preserving file order on ties). The first matching rule wins.
- **Response selection:** Picks a response from `responses` using an injected `random.Random` instance (allowing seeded deterministic tests).
- **Fallback:** If no rule matches, `RuleResponder` returns `None`, and `KokoChatbot` returns a friendly default fallback message.

## 6. Proposed Architecture (`src/`)

- `src/__init__.py` — marks `src` as a Python package.
- `src/rule_responder.py`
  - `Rule` dataclass (`id`, `priority`, `match_type`, `patterns`, `responses`)
  - `load_rules(path: Path) -> list[Rule]` (with built-in minimal default rules if `data/rules.json` is missing or invalid JSON, logging a clear warning instead of crashing)
  - `RuleResponder(rules: list[Rule], rng: random.Random | None = None)` with `match(text: str) -> str | None`
- `src/chatbot.py`
  - `KokoChatbot` class owning the responder (and future components) with `handle_message(raw_input: str) -> tuple[str, bool]` returning `(reply, should_continue)`
- `src/main.py`
  - `run_cli()` entry point using `KokoChatbot`

## 7. Edge Cases & Error Handling

- **Empty / whitespace input:** Does not crash or trigger random rules; prompts user gently.
- **Missing or malformed `data/rules.json`:** Falls back safely to built-in core rules (e.g., greeting, identity, goodbye) and avoids crashing.
- **Invalid regex in a rule:** Skips or raises a clear configuration error without silently corrupting matches; validated in unit tests.
- **Commands with extra whitespace:** e.g. `"  /help  "` still executes `/help`.

## 8. Test Plan (`tests/test_rule_responder.py`)

Automated tests using `unittest` must verify:
1. Exact, keyword (whole-word boundary so `"hi"` does not falsely match `"this"`), and regex matching.
2. Priority ordering when two rules match the same input.
3. Seeded deterministic response selection when a rule has multiple responses.
4. Built-in commands (`/help`, `/quit`, `/exit`, unknown `/foo`) and whitespace handling.
5. Fallback response when no rule matches.
6. Graceful handling of missing or invalid `data/rules.json`.
