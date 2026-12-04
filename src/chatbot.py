"""Core chatbot pipeline coordinator for Koko."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import random

from src.conversation_memory import ConversationMemory
from src.history_analyser import (
    analyse_sessions,
    collect_sessions_for_analysis,
    format_history_report,
)
from src.markov_generator import MarkovGenerator
from src.mood_replies import MoodResponder, load_mood_lexicon
from src.recall import (
    clean_topic_query,
    extract_natural_recall_topic,
    format_recall_result,
    recall_topic,
)
from src.rule_responder import RuleResponder, load_rules
from src.spell_checker import SpellChecker, build_vocabulary, load_dictionary
from src.text_corpus import extract_seed_words, load_corpus_text
from src.trigram_model import TrigramGenerator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES_PATH = PROJECT_ROOT / "data" / "rules.json"
DEFAULT_CORPUS_PATH = PROJECT_ROOT / "data" / "corpus.txt"
DEFAULT_DICTIONARY_PATH = PROJECT_ROOT / "data" / "dictionary.txt"
DEFAULT_MOOD_LEXICON_PATH = PROJECT_ROOT / "data" / "mood_lexicon.json"
DEFAULT_HISTORY_DIR = PROJECT_ROOT / "history"

VALID_MODES = ("auto", "rule", "markov", "trigram")
EMOTIONAL_MOODS = frozenset({"happy", "stressed", "sad", "tired"})

FALLBACK_RESPONSES: tuple[str, ...] = (
    "Interesting! I don't have a specific rule for that yet — try asking something else or type /help.",
    "Hmm, I'm still learning that topic! Type /help for ideas or try /markov and /trigram.",
    "I didn't quite catch a matching rule for that, but I'm listening! Feel free to try another question.",
)

HELP_TEXT = (
    "Here is what you can do with Koko right now:\n"
    "  /help                  Show this help message\n"
    "  /markov [seed]         Generate a reply with Koko's Markov model\n"
    "  /trigram [seed]        Generate a reply with Koko's Trigram model\n"
    "  /mode [name]           View or switch mode (auto, rule, markov, trigram)\n"
    "  /history [n]           Show the last n conversation turns (default 5)\n"
    "  /memory                Show what Koko remembers about you\n"
    "  /clear                 Clear current session memory\n"
    "  /spell <text>          Check spelling on sample text\n"
    "  /spellcheck [on|off]   View or toggle automatic spell checking\n"
    "  /mood [text]           Show session mood summary or test mood on text\n"
    "  /analyse [all|session] Analyse conversation history & mood stats\n"
    "  /recall <topic>        Search past & current chats for a topic\n"
    "  /quit                  Exit the chat session (also /exit)\n"
    "Try chatting normally — Koko fixes typos, senses your mood, remembers facts, and logs sessions!"
)


class KokoChatbot:
    """Unified chatbot class connecting Koko's commands and response modules."""

    def __init__(
        self,
        rules_path: Path | None = None,
        corpus_path: Path | None = None,
        dictionary_path: Path | None = None,
        mood_lexicon_path: Path | None = None,
        history_dir: Path | None = None,
        persist_history: bool = True,
        rng: random.Random | None = None,
        mode: str = "auto",
        spellcheck_enabled: bool = True,
    ) -> None:
        if mode not in VALID_MODES:
            raise ValueError(f"Unsupported mode '{mode}'. Choose from {VALID_MODES}.")

        self._rng = rng if rng is not None else random.Random()
        self.mode = mode
        self.spellcheck_enabled = spellcheck_enabled

        target_rules = rules_path if rules_path is not None else DEFAULT_RULES_PATH
        target_corpus = corpus_path if corpus_path is not None else DEFAULT_CORPUS_PATH
        target_dict = (
            dictionary_path if dictionary_path is not None else DEFAULT_DICTIONARY_PATH
        )
        target_mood = (
            mood_lexicon_path
            if mood_lexicon_path is not None
            else DEFAULT_MOOD_LEXICON_PATH
        )
        target_history = (
            history_dir
            if history_dir is not None
            else (DEFAULT_HISTORY_DIR if persist_history else None)
        )

        rules, rule_warning = load_rules(target_rules)
        corpus_text, corpus_warning = load_corpus_text(target_corpus)
        base_vocab, dict_warning = load_dictionary(target_dict)
        mood_lexicon, mood_warning = load_mood_lexicon(target_mood)

        self.responder = RuleResponder(rules, rng=self._rng)
        self.markov = MarkovGenerator(corpus_text, rng=self._rng)
        self.trigram = TrigramGenerator(corpus_text, rng=self._rng)
        self.mood_responder = MoodResponder(mood_lexicon, rng=self._rng)

        full_vocab = build_vocabulary(base_vocab, rules=rules, corpus_text=corpus_text)
        self.spell_checker = SpellChecker(full_vocab)
        self.memory = ConversationMemory(
            history_dir=target_history,
            persist=persist_history,
        )

        warnings = [
            w
            for w in (
                rule_warning,
                corpus_warning,
                dict_warning,
                mood_warning,
                *self.memory.load_warnings,
            )
            if w
        ]
        self.startup_warning = "\n".join(warnings) if warnings else None

    def welcome_message(self) -> str:
        """Return Koko's startup greeting."""
        greeting = (
            f"Welcome back, {self.memory.user_name}! I'm Koko"
            if self.memory.user_name
            else "Hi! I'm Koko"
        )
        return (
            "=== Koko — CS 212 Python Chat App ===\n"
            f"{greeting} (mode: {self.mode}). Type a message to chat, /help for commands, or /quit to exit."
        )

    def handle_message(self, raw_input: str) -> tuple[str, bool]:
        """Process one user input and return (reply_text, should_continue)."""
        cleaned = raw_input.strip()
        if not cleaned:
            return "Please type a message, or type /help to see commands.", True

        if cleaned.startswith("/"):
            return self._handle_command(cleaned)

        if self.spellcheck_enabled:
            corrected, corrections = self.spell_checker.correct_text(cleaned)
        else:
            corrected, corrections = cleaned, []

        mood_analysis = self.mood_responder.detect(corrected)
        reply, source = self._route_message(corrected, mood_analysis.mood)
        self.memory.record_turn(
            raw_input=cleaned,
            corrected_input=corrected,
            intent_or_mode=source,
            koko_reply=reply,
            detected_mood=mood_analysis.mood,
        )

        if corrections:
            return f'[Interpreted as: "{corrected}"]\n{reply}', True
        return reply, True

    def _route_message(self, text: str, mood: str) -> tuple[str, str]:
        """Route normalized message through memory, recall, rules, mood, and generators."""
        memory_match = self.memory.process_memory_message(text)
        if memory_match is not None:
            return memory_match

        natural_topic = extract_natural_recall_topic(text)
        if natural_topic is not None:
            return self._run_recall(natural_topic), "extension:recall"

        rule_reply = self.responder.match(text)
        if rule_reply is not None:
            return rule_reply, "rule"

        return self._generate_fallback(text, mood)

    def _generate_fallback(self, cleaned_input: str, mood: str) -> tuple[str, str]:
        """Generate a mood-aware fallback reply and label its source mode."""
        if self.mode == "rule":
            return self._rng.choice(FALLBACK_RESPONSES), "fallback"

        seeds = extract_seed_words(cleaned_input)
        markov_seed = seeds[0] if seeds else None

        if self.mode == "markov":
            reply = self.markov.generate(seed_word=markov_seed)
            if mood in EMOTIONAL_MOODS:
                reply = self.mood_responder.frame_reply(mood, reply)
            return reply, "markov"

        if self.mode == "trigram":
            reply = self.trigram.generate(seed=cleaned_input)
            if mood in EMOTIONAL_MOODS:
                reply = self.mood_responder.frame_reply(mood, reply)
            return reply, "trigram"

        # mode == "auto"
        if mood in EMOTIONAL_MOODS:
            mood_reply = self.mood_responder.select_reply(mood)
            if mood_reply is not None:
                return mood_reply, f"mood:{mood}"

        if self.trigram.can_generate:
            trigram_reply = self.trigram.generate(seed=cleaned_input)
            if mood == "curious":
                return self.mood_responder.frame_reply("curious", trigram_reply), "mood:curious"
            return trigram_reply, "trigram"

        if self.markov.can_generate:
            return self.markov.generate(seed_word=markov_seed), "markov"

        return self._rng.choice(FALLBACK_RESPONSES), "fallback"

    def _handle_command(self, command_text: str) -> tuple[str, bool]:
        """Route slash commands before normal message matching."""
        parts = command_text.split(maxsplit=1)
        command = parts[0].lower()
        argument = parts[1].strip() if len(parts) > 1 else ""

        if command == "/help":
            return HELP_TEXT, True
        if command in {"/quit", "/exit"}:
            return "Goodbye! Thanks for chatting with Koko. See you next time!", False
        if command == "/markov":
            seeds = extract_seed_words(argument) if argument else []
            seed_word = seeds[0] if seeds else None
            return self.markov.generate(seed_word=seed_word), True
        if command == "/trigram":
            return self.trigram.generate(seed=argument or None), True
        if command == "/mode":
            return self._handle_mode_command(argument), True
        if command == "/history":
            return self._handle_history_command(argument), True
        if command == "/memory":
            return self.memory.format_memory_summary(), True
        if command == "/clear":
            self.memory.clear_current_session()
            return "Cleared current session memory.", True
        if command == "/spell":
            return self._handle_spell_command(argument), True
        if command == "/spellcheck":
            return self._handle_spellcheck_toggle(argument), True
        if command == "/mood":
            return self._handle_mood_command(argument), True
        if command in {"/analyse", "/analyze"}:
            return self._handle_analyse_command(argument), True
        if command == "/recall":
            return self._handle_recall_command(argument), True

        return f"Unknown command '{command}'. Type /help to see available commands.", True

    def _handle_mode_command(self, argument: str) -> str:
        if not argument:
            modes_list = ", ".join(VALID_MODES)
            return f"Current mode is '{self.mode}'. Available modes: {modes_list}."

        requested = argument.lower()
        if requested not in VALID_MODES:
            modes_list = ", ".join(VALID_MODES)
            return f"Unknown mode '{requested}'. Choose from: {modes_list}."

        self.mode = requested
        return f"Switched Koko's fallback mode to '{self.mode}'."

    def _handle_history_command(self, argument: str) -> str:
        if not argument:
            return self.memory.format_recent_turns(limit=5)
        try:
            limit = int(argument)
        except ValueError:
            return "Usage: /history [number], e.g. /history 5"
        return self.memory.format_recent_turns(limit=limit)

    def _handle_spell_command(self, argument: str) -> str:
        if not argument:
            return "Usage: /spell <text>, e.g. /spell helo pythn"
        corrected, corrections = self.spell_checker.correct_text(argument)
        if not corrections:
            return f'No spelling changes needed: "{corrected}"'
        pairs = ", ".join(f"{orig} -> {fixed}" for orig, fixed in corrections)
        return f'Corrected: "{corrected}" ({pairs})'

    def _handle_spellcheck_toggle(self, argument: str) -> str:
        if not argument:
            state = "on" if self.spellcheck_enabled else "off"
            return f"Automatic spell checking is currently {state}."
        choice = argument.lower()
        if choice in {"on", "true", "enable"}:
            self.spellcheck_enabled = True
            return "Automatic spell checking is now ON."
        if choice in {"off", "false", "disable"}:
            self.spellcheck_enabled = False
            return "Automatic spell checking is now OFF."
        return "Usage: /spellcheck [on|off]"

    def _handle_mood_command(self, argument: str) -> str:
        if argument:
            analysis = self.mood_responder.detect(argument)
            cues_text = ", ".join(analysis.cues) if analysis.cues else "none"
            return (
                f"Detected mood: {analysis.mood} (score: {analysis.score}) | Cues: {cues_text}"
            )

        if not self.memory.turns:
            return "No mood history in this session yet — chat first or test with /mood <text>."

        counts = Counter(t.detected_mood or "neutral" for t in self.memory.turns)
        last_mood = self.memory.turns[-1].detected_mood or "neutral"
        breakdown = ", ".join(f"{m} ({c})" for m, c in counts.most_common())
        return f"Last detected mood: {last_mood} | Session moods: {breakdown}"

    def _handle_analyse_command(self, argument: str) -> str:
        scope = argument.lower() if argument else "all"
        if scope not in {"all", "session"}:
            return "Usage: /analyse [all|session]"

        sessions, warnings = collect_sessions_for_analysis(self.memory, scope=scope)
        label = "Current session" if scope == "session" else "All saved sessions"
        report = analyse_sessions(sessions, scope_label=label)
        formatted = format_history_report(report)
        if warnings:
            return "\n".join([*warnings, formatted])
        return formatted

    def _run_recall(self, topic: str) -> str:
        checker = self.spell_checker if self.spellcheck_enabled else None
        result = recall_topic(
            memory=self.memory,
            raw_topic=topic,
            spell_checker=checker,
        )
        return format_recall_result(result)

    def _handle_recall_command(self, argument: str) -> str:
        if not clean_topic_query(argument):
            return "Usage: /recall <topic>, e.g. /recall python"
        return self._run_recall(argument)
