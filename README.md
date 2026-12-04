# CS 212 Final Project — Python Chat App

Project workspace for the CS 212 Python Chat App.

## Structure

- `specs/constitution/` — Project constitution and guiding principles
- `specs/features/` — Feature specifications (`01` through `07`)
- `specs/extensions/` — Extension specifications
- `src/` — Python source code (`src/main.py` CLI entry point for Koko, including all 7 core features and `/recall` extension)
- `data/` — Application data files (`data/rules.json`, `data/corpus.txt`, `data/dictionary.txt`, `data/mood_lexicon.json`)
- `history/` — Saved conversation history
- `tests/` — Test suite
- `EXTENSIONS.md` — Documentation for implemented extensions

## Running Koko

From this folder (`Chat app`), run Koko with:

```powershell
& "C:\Users\marga\AppData\Local\Programs\Thonny\python.exe" -m src.main
```

Or open `src/main.py` in **Thonny** and click **Run**.

## Running Tests

```powershell
& "C:\Users\marga\AppData\Local\Programs\Thonny\python.exe" -m unittest discover -s tests -v
```
