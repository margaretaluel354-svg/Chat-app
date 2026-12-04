"""Unit and integration tests for Feature 02 (Markov Text Generator)."""

from __future__ import annotations

from pathlib import Path
import random
import sys
import tempfile
import unittest

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chatbot import KokoChatbot
from src.markov_generator import MarkovGenerator
from src.text_corpus import FALLBACK_CORPUS_TEXT, load_corpus_text


class MarkovGeneratorTests(unittest.TestCase):
    """Tests for MarkovGenerator training, seeding, bounds, and edge cases."""

    def test_exact_bigram_chain_on_deterministic_corpus(self) -> None:
        corpus = "Cats chase mice quickly."
        gen = MarkovGenerator(corpus, rng=random.Random(1))
        self.assertTrue(gen.can_generate)
        self.assertEqual(gen.generate(seed_word="cats", max_words=10), "Cats chase mice quickly.")

    def test_seeded_rng_is_reproducible(self) -> None:
        corpus = (
            "Python builds tools quickly. Python teaches clear design. "
            "Koko loves testing Python code."
        )
        g1 = MarkovGenerator(corpus, rng=random.Random(42))
        g2 = MarkovGenerator(corpus, rng=random.Random(42))
        self.assertEqual(
            [g1.generate(seed_word="python", max_words=12) for _ in range(4)],
            [g2.generate(seed_word="python", max_words=12) for _ in range(4)],
        )

    def test_unknown_seed_falls_back_to_sentence_starter(self) -> None:
        corpus = "Alpha beta gamma. Delta epsilon zeta."
        gen = MarkovGenerator(corpus, rng=random.Random(3))
        result = gen.generate(seed_word="nonexistent", max_words=10)
        self.assertTrue(result.startswith(("Alpha", "Delta")))

    def test_respects_max_words_cap_on_cyclic_corpus(self) -> None:
        corpus = "ping pong ping pong ping pong"
        gen = MarkovGenerator(corpus, rng=random.Random(1))
        result = gen.generate(seed_word="ping", max_words=5)
        self.assertEqual(len(result.rstrip(".").split()), 5)

    def test_short_or_empty_corpus_and_invalid_max_words(self) -> None:
        empty_gen = MarkovGenerator("", rng=random.Random(1))
        one_word_gen = MarkovGenerator("Hello", rng=random.Random(1))

        self.assertFalse(empty_gen.can_generate)
        self.assertFalse(one_word_gen.can_generate)
        self.assertIn("corpus", empty_gen.generate())
        self.assertIn("corpus", one_word_gen.generate())

        with self.assertRaises(ValueError):
            empty_gen.generate(max_words=0)


class LoadCorpusAndChatbotMarkovTests(unittest.TestCase):
    """Tests for corpus loading fallback and Koko /markov integration."""

    def test_missing_corpus_falls_back_with_warning(self) -> None:
        text, warning = load_corpus_text(Path("missing_corpus_999.txt"))
        self.assertEqual(text, FALLBACK_CORPUS_TEXT)
        self.assertIsNotNone(warning)

    def test_empty_corpus_file_falls_back_with_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            empty_file = Path(tmpdir) / "corpus.txt"
            empty_file.write_text("   \n  ", encoding="utf-8")
            text, warning = load_corpus_text(empty_file)
            self.assertEqual(text, FALLBACK_CORPUS_TEXT)
            self.assertIsNotNone(warning)

    def test_chatbot_markov_command_and_mode(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(5))

        reply, cont = bot.handle_message("/markov python")
        self.assertTrue(cont)
        self.assertTrue(reply.lower().startswith("python"))

        mode_reply, _ = bot.handle_message("/mode markov")
        self.assertIn("markov", mode_reply.lower())

        fallback_reply, _ = bot.handle_message("rainy afternoons feel peaceful")
        self.assertTrue(len(fallback_reply) > 0)


if __name__ == "__main__":
    unittest.main()
