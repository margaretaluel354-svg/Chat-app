"""Unit and integration tests for Feature 04 (Trigram Text Generator)."""

from __future__ import annotations

from pathlib import Path
import random
import sys
import unittest

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chatbot import KokoChatbot
from src.trigram_model import TrigramGenerator


class TrigramGeneratorTests(unittest.TestCase):
    """Tests for TrigramGenerator transitions, seeding, bounds, and edge cases."""

    def test_exact_trigram_chain_on_controlled_corpus(self) -> None:
        corpus = "Small daily progress adds up nicely."
        gen = TrigramGenerator(corpus, rng=random.Random(1))
        self.assertTrue(gen.can_generate)
        self.assertEqual(
            gen.generate(seed="small daily", max_words=10),
            "Small daily progress adds up nicely.",
        )

    def test_two_word_seed_preferred_over_one_word_seed(self) -> None:
        corpus = (
            "Warm tea tastes soothing today. "
            "Warm coffee wakes programmers quickly."
        )
        gen = TrigramGenerator(corpus, rng=random.Random(2))
        self.assertEqual(
            gen.generate(seed="warm coffee", max_words=10),
            "Warm coffee wakes programmers quickly.",
        )

    def test_single_content_word_seed_matches_trigram_pair(self) -> None:
        corpus = (
            "CS 212 rewards steady effort. "
            "Rainy afternoons bring calm focus."
        )
        gen = TrigramGenerator(corpus, rng=random.Random(2))
        result = gen.generate(seed="what about rainy", max_words=10)
        self.assertTrue(result.startswith("Rainy afternoons"))

    def test_seeded_rng_gives_deterministic_output(self) -> None:
        corpus = (
            "Python builds clean apps fast. "
            "Python builds smart tools daily. "
            "Smart tools help students learn."
        )
        g1 = TrigramGenerator(corpus, rng=random.Random(99))
        g2 = TrigramGenerator(corpus, rng=random.Random(99))
        self.assertEqual(
            [g1.generate(seed="python builds", max_words=12) for _ in range(4)],
            [g2.generate(seed="python builds", max_words=12) for _ in range(4)],
        )

    def test_short_corpora_and_max_words_validation(self) -> None:
        for short_text in ("", "One", "Two words"):
            gen = TrigramGenerator(short_text, rng=random.Random(1))
            self.assertFalse(gen.can_generate)
            self.assertIn("corpus", gen.generate())

        cyclic = TrigramGenerator("one two three one two three one two", rng=random.Random(1))
        bounded = cyclic.generate(seed="one two", max_words=6)
        self.assertEqual(len(bounded.rstrip(".").split()), 6)

        with self.assertRaises(ValueError):
            cyclic.generate(max_words=1)


class ChatbotTrigramIntegrationTests(unittest.TestCase):
    """Tests for /trigram, /mode, and auto fallback in KokoChatbot."""

    def test_trigram_command_and_mode_switching(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(11))

        reply, cont = bot.handle_message("/trigram rainy afternoons")
        self.assertTrue(cont)
        self.assertTrue(reply.lower().startswith("rainy afternoons"))

        show_mode, _ = bot.handle_message("/mode")
        self.assertIn("auto", show_mode)

        invalid_mode, _ = bot.handle_message("/mode invalid")
        self.assertIn("Unknown mode", invalid_mode)

        set_trigram, _ = bot.handle_message("/mode trigram")
        self.assertIn("'trigram'", set_trigram)

        auto_reply, _ = bot.handle_message("tell me about morning walks")
        self.assertTrue(len(auto_reply) > 0)


if __name__ == "__main__":
    unittest.main()
