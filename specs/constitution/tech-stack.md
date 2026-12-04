# Technology Stack & Architecture — CS 212 Python Chat App

## 1. Language & Runtime Philosophy

- **Primary Language:** Python 3 (standard library first).
- **Dependency Policy:** Prefer Python's built-in standard library so the project runs cleanly across machines without complex setup. Any third-party dependency must be justified and recorded below.

## 2. Standard Library Building Blocks

The core seven features map naturally to Python standard library modules:

- **CLI & I/O:** `sys`, `argparse` (optional flags), `pathlib` for cross-platform paths
- **Rule Matching & Text Normalization:** `re`, `string`
- **Markov & Trigram Models:** `collections` (`defaultdict`, `Counter`), `random`
- **Spell Checker:** `difflib` / edit-distance utilities, word frequency lookups from `data/`
- **Memory, History & Config Persistence:** `json`, `datetime`
- **Mood Detection & History Analysis:** `collections.Counter`, `statistics`, `datetime`
- **Testing:** `unittest` (built-in) or `pytest`

## 3. Workspace Layout

```text
Chat app/
├── specs/
│   ├── constitution/       # mission.md, roadmap.md, tech-stack.md
│   ├── features/           # 01-rule-responder .. 07-history-analyser
│   └── extensions/         # Specifications for original extension(s)
├── src/                    # Unified chatbot source package/modules
├── data/                   # Corpora, wordlists, rules, mood lexicons
├── history/                # Saved conversation logs & session memory
├── tests/                  # Automated unit and integration tests
├── EXTENSIONS.md           # Documentation of implemented extensions
└── README.md               # Project overview
```

## 4. Architectural Guidelines

- **Single Entry Point:** One main CLI entry point in `src/` orchestrates the chat session and connects all modules.
- **Separation of Concerns:** Keep text-processing logic (spell checking, Markov/trigram generation, mood scoring, history analysis) in pure, testable functions separate from terminal `input()`/`print()` I/O and file writes.
- **Relative, Cross-Platform Paths:** Use `pathlib.Path` anchored to the project root rather than hardcoded OS-specific paths.
- **Deterministic Testing:** Support seeded randomness (`random.Random(seed)`) in Markov and trigram generators so tests remain reproducible.

## 5. Local Environment Details

<!-- STUDENT WRITES -->
- **Python Version:** Python 3.10.11 (`C:\Users\marga\AppData\Local\Programs\Thonny\python.exe`)
- **Operating System:** Windows
- **Editor / IDE:** Thonny / Antigravity IDE
- **Test Runner:** `python -m unittest` (built-in standard library test runner)

## 6. Approved Dependencies (Optional)

<!-- STUDENT WRITES -->
- Standard library only (no third-party packages required so Koko runs out of the box on any Python 3 installation).

## 7. Data Formats & Architectural Decisions

<!-- STUDENT WRITES -->
- **History File Format:** Per-session JSON files saved in `history/` (e.g., `session_<timestamp>.json`) storing session metadata and a list of turn records (`timestamp`, `raw_input`, `corrected_input`, `detected_mood`, `intent_or_mode`, and `koko_reply`).
- **Corpus & Lexicon Sources:** Local curated text and JSON files stored in `data/` (e.g., `data/rules.json` for Koko's rules, `data/corpus.txt` for Markov/trigram training, `data/dictionary.txt` for spell checking, and `data/mood_lexicon.json` for mood detection).
- **Extension Architecture Notes:** Smart Topic Recall adds `src/recall.py` (or a recall helper integrated with memory/history), registered under the `/recall` command in Koko's main router (`src/`), reusing the spell checker and JSON history loader without extra data files.
