# Project Roadmap — CS 212 Python Chat App

## 1. Spec-Driven Development Workflow

Every feature and extension follows the same five-step cycle before moving on:

1. **Specify:** Author or refine the feature spec inside `specs/features/<feature>/` (or `specs/extensions/`).
2. **Design:** Confirm module interfaces, data files (`data/`), and how the feature plugs into the main chat pipeline.
3. **Implement:** Write clean, modular Python code in `src/`.
4. **Verify:** Add and run unit/integration tests in `tests/` and test interactively in the CLI.
5. **Document:** Update `README.md` or `EXTENSIONS.md` as needed before starting the next feature.

## 2. Development Phases

### Phase 0 — Project Constitution & Workspace Baseline
- **Deliverables:**
  - `specs/constitution/mission.md`
  - `specs/constitution/roadmap.md`
  - `specs/constitution/tech-stack.md`
  - Completed `STUDENT WRITES` sections across all constitution files
- **Status:** Done (ready for review)

### Phase 1 — Core Chat Loop & Rule-Based Responder
- **Spec:** `specs/features/01-rule-responder/`
- **Focus:** Establish the main CLI entry point, input/output loop, command handling (e.g., `/help`, `/quit`), and rule-based pattern matching.

### Phase 2 — Probabilistic Text Generation (Markov & Trigram)
- **Specs:**
  - `specs/features/02-markov-generator/`
  - `specs/features/04-trigram-model/`
- **Focus:** Load training corpora from `data/`, build Markov and trigram models, and wire generation modes/fallback replies into the chatbot.

### Phase 3 — Conversation Memory, History & Spell Checking
- **Specs:**
  - `specs/features/03-conversation-memory/`
  - `specs/features/05-spell-checker/`
- **Focus:** Persist conversations to `history/`, maintain in-session context/memory, and normalize/spell-check user messages before routing.

### Phase 4 — Mood-Based Replies & History Analyser
- **Specs:**
  - `specs/features/06-mood-replies/`
  - `specs/features/07-history-analyser/`
- **Focus:** Detect user mood to adapt response selection, and provide commands/summaries that analyse saved conversation logs in `history/`.

### Phase 5 — Original Extension(s)
- **Spec:** `specs/extensions/` and `EXTENSIONS.md`
- **Focus:** Specify, implement, test, and document at least one original extension that integrates with the unified chatbot.

### Phase 6 — End-to-End Integration, Testing & Polish
- **Focus:** Full regression test pass in `tests/`, edge-case hardening (empty inputs, missing corpora, corrupted history), and final documentation review.

## 3. Definition of Done (Per Feature)

A feature is complete only when:
- [ ] Its specification in `specs/` is finalized.
- [ ] Implementation exists in `src/` and is integrated into the single chatbot application.
- [ ] Automated tests exist in `tests/` and pass.
- [ ] Edge cases and error handling are verified.

## 4. Target Schedule & Milestones

<!-- STUDENT WRITES -->
*(Target dates below are a sample schedule starting 2026-12-02; adjust to match your CS 212 syllabus deadlines.)*

| Phase | Target Date | Owner / Notes | Status |
| :--- | :--- | :--- | :--- |
| Phase 0: Constitution | 2026-12-02 | Student — Koko mission, roadmap & stack drafted | Done |
| Phase 1: Rule Responder | 2026-12-04 | Student — CLI loop & core rules | Done |
| Phase 2: Markov & Trigram | 2026-12-07 | Student — Corpora in `data/` & n-gram models | Done |
| Phase 3: Memory & Spell Check | 2026-12-10 | Student — JSON history & typo correction | Done |
| Phase 4: Mood & Analyser | 2026-12-13 | Student — Mood scoring & `/analyse` insights | Done |
| Phase 5: Original Extension | 2026-12-16 | Student — Smart Topic Recall (`/recall`) | Done |
| Phase 6: Final Polish | 2026-12-18 | Student — Regression tests & docs review | Pending |

## 5. Original Extension Plan

<!-- STUDENT WRITES -->
- **Chosen Extension(s):** Smart Topic Recall (`/recall <keyword>`) — searches Koko's current session memory and saved JSON logs in `history/` for matching exchanges, normalized with the spell checker and annotated with mood tags.
- **Acceptance Criteria:**
  1. Typing `/recall <topic>` returns matching past turns with timestamps and mood labels, or a friendly message when no matches exist.
  2. Misspelled topic queries (e.g., `/recall pythn`) are corrected or matched via the spell checker before searching.
  3. Automated tests in `tests/` verify empty history, single-session recall, multi-file recall, and missing-argument handling.

## 6. Risks, Assumptions & Notes

<!-- STUDENT WRITES -->
- Small training corpora in `data/` could make Markov or trigram replies repetitive; keep a curated corpus large enough for varied output.
- Spell correction must run carefully so intentional commands (like `/recall` or `/help`) and proper names (like `Koko`) are never mangled.
- Confirm local Python installation/PATH setup on Windows before running the test suite in Phase 1.
