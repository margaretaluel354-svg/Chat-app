"""Unit and integration tests for Feature 05 (Spell Checker)."""

from __future__ import annotations

from pathlib import Path
import random
import sys
import unittest

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chatbot import DEFAULT_DICTIONARY_PATH, KokoChatbot
from src.spell_checker import (
    BUILTIN_DICTIONARY,
    SpellChecker,
    edit_distance,
    load_dictionary,
)


class SpellCheckerTests(unittest.TestCase):
    """Tests for edit distance, word correction, and text protection rules."""

    def setUp(self) -> None:
        vocab, warning = load_dictionary(DEFAULT_DICTIONARY_PATH)
        self.assertIsNone(warning)
        self.checker = SpellChecker(vocab)

    def test_edit_distance_handles_transposition_as_one_edit(self) -> None:
        self.assertEqual(edit_distance("hte", "the"), 1)
        self.assertEqual(edit_distance("kitten", "sitting"), 3)

    def test_corrects_typos_while_preserving_casing_and_punctuation(self) -> None:
        corrected, fixes = self.checker.correct_text("Helo, Koko! I am studing pythn.")
        self.assertEqual(corrected, "Hello, Koko! I am studying python.")
        self.assertEqual(
            [(orig.lower(), fixed.lower()) for orig, fixed in fixes],
            [("helo", "hello"), ("studing", "studying"), ("pythn", "python")],
        )

    def test_preserves_protected_words_commands_acronyms_and_nonsense(self) -> None:
        text, fixes = self.checker.correct_text("/markov cs212 CLI zqxwvut")
        self.assertEqual(text, "/markov cs212 CLI zqxwvut")
        self.assertEqual(fixes, [])

    def test_preserves_mid_sentence_capitalized_names(self) -> None:
        corrected, fixes = self.checker.correct_text("my nmae is Marga")
        self.assertEqual(corrected, "my name is Marga")
        self.assertEqual(fixes, [("nmae", "name")])

    def test_missing_dictionary_falls_back_cleanly(self) -> None:
        vocab, warning = load_dictionary(Path("missing_dictionary_xyz.txt"))
        self.assertEqual(vocab, BUILTIN_DICTIONARY)
        self.assertIsNotNone(warning)


class ChatbotSpellIntegrationTests(unittest.TestCase):
    """Tests for automatic spell-check routing and /spell commands in KokoChatbot."""

    def test_typo_still_triggers_rule_and_records_both_inputs(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(4))
        reply, cont = bot.handle_message("helo")
        self.assertTrue(cont)
        self.assertIn('[Interpreted as: "hello"]', reply)
        self.assertEqual(bot.memory.turns[-1].raw_input, "helo")
        self.assertEqual(bot.memory.turns[-1].corrected_input, "hello")
        self.assertEqual(bot.memory.turns[-1].intent_or_mode, "rule")

    def test_spell_and_spellcheck_toggle_commands(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(4))

        spell_out, _ = bot.handle_message("/spell helo pythn")
        self.assertIn("hello python", spell_out)

        off_out, _ = bot.handle_message("/spellcheck off")
        self.assertIn("OFF", off_out)

        raw_reply, _ = bot.handle_message("helo")
        self.assertNotIn("Interpreted as", raw_reply)

        on_out, _ = bot.handle_message("/spellcheck on")
        self.assertIn("ON", on_out)


if __name__ == "__main__":
    unittest.main()
