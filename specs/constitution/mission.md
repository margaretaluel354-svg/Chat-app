# Project Mission — CS 212 Python Chat App

## 1. Purpose

The goal of this project is to design and build **one integrated Python chatbot** for CS 212 using a **spec-driven development workflow**. Rather than building seven isolated scripts, all required capabilities and original extensions work together inside a unified conversational pipeline.

## 2. Core Capabilities

The integrated chatbot must combine seven core features plus at least one original extension:

1. **Rule-based responder** (`specs/features/01-rule-responder/`) — Pattern/intent matching for structured, predictable replies and commands.
2. **Markov text generator** (`specs/features/02-markov-generator/`) — Bigram/Markov-chain text generation trained on text corpora in `data/`.
3. **Conversation memory and saved history** (`specs/features/03-conversation-memory/`) — In-session memory and persistent conversation logs stored in `history/`.
4. **Trigram text generator** (`specs/features/04-trigram-model/`) — Higher-order trigram language model for more coherent generated text.
5. **Spell checker** (`specs/features/05-spell-checker/`) — Input normalization and spelling correction prior to intent/reply processing.
6. **Mood-based reply selection** (`specs/features/06-mood-replies/`) — Mood/sentiment detection on user input to adapt tone and response selection.
7. **Conversation history analyser** (`specs/features/07-history-analyser/`) — Statistics and insights extracted from saved conversation logs in `history/`.
8. **Original extension(s)** (`specs/extensions/` and `EXTENSIONS.md`) — At least one student-designed feature integrated cleanly into the chatbot.

## 3. Guiding Principles

- **Spec-Driven First:** Every feature and extension must have a written specification before implementation begins.
- **One Integrated Application:** All features connect through a shared chat loop and message-processing pipeline in `src/`, not separate standalone demos.
- **Modular & Testable:** Each capability lives in its own cohesive module with clear interfaces and automated tests in `tests/`.
- **Transparent & Graceful Behavior:** Invalid inputs, missing data files, or empty history logs should be handled cleanly without crashing the chat session.
- **Readable Python:** Favor clear naming, type hints, concise functions, and docstrings over clever shortcuts.

## 4. Chatbot Persona & Target Audience

<!-- STUDENT WRITES -->
**Chatbot Name:** Koko

**Persona & Tone:** Koko is a friendly, supportive, and lightly witty conversational companion designed for students and everyday CLI users. Koko keeps replies clear and approachable, adapting its tone to match the user's mood.

**Intended Use Cases:**
1. Answering common questions, greetings, and utility commands reliably via rule-based matching.
2. Holding casual, creative conversations powered by Markov and trigram text generation when no fixed rule applies.
3. Saving conversations across sessions so Koko remembers context, spots user mood trends, and analyses chat history on request.

## 5. Personal Learning Goals

<!-- STUDENT WRITES -->
- Practice a spec-driven workflow by writing clear feature specs before coding each module.
- Understand foundational NLP and language modeling concepts (rule matching, Markov chains, trigrams, spell correction, and sentiment/mood scoring) in pure Python.
- Strengthen modular Python design, file persistence (`json`), and automated testing (`unittest`).

## 6. Original Extension Vision

<!-- STUDENT WRITES -->
- **Extension Title:** Smart Topic Recall (`/recall`)
- **Problem / Opportunity:** While conversation history analysis summarizes overall stats, users also want a quick way to ask Koko what they previously discussed about a specific keyword or topic across saved sessions.
- **How It Integrates:** Normalizes the query with the spell checker, searches saved logs in `history/` managed by the conversation memory module, includes detected mood labels from the mood-reply system, and reports topic counts alongside history analyser metrics.
