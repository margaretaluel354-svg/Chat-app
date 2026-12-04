"""Unit and integration tests for Feature 06 (Mood-Based Reply Selection)."""

from __future__ import annotations

from pathlib import Path
import random
import sys
import tempfile
import unittest

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chatbot import DEFAULT_MOOD_LEXICON_PATH, KokoChatbot
from src.mood_replies import (
    BUILTIN_MOOD_LEXICON,
    MoodResponder,
    load_mood_lexicon,
)


class MoodResponderTests(unittest.TestCase):
    """Tests for mood detection, negation, reply selection, and lexicon loading."""

    def setUp(self) -> None:
        lexicon, warning = load_mood_lexicon(DEFAULT_MOOD_LEXICON_PATH)
        self.assertIsNone(warning)
        self.mood_responder = MoodResponder(lexicon, rng=random.Random(10))

    def test_detects_all_mood_categories(self) -> None:
        self.assertEqual(self.mood_responder.detect("I am so excited and happy!").mood, "happy")
        self.assertEqual(self.mood_responder.detect("Deadline panic makes me anxious").mood, "stressed")
        self.assertEqual(self.mood_responder.detect("Feeling lonely and upset today").mood, "sad")
        self.assertEqual(self.mood_responder.detect("I am completely exhausted and sleepy").mood, "tired")
        self.assertEqual(self.mood_responder.detect("I wonder why recursion works?").mood, "curious")
        self.assertEqual(self.mood_responder.detect("Tables and chairs").mood, "neutral")
        self.assertEqual(self.mood_responder.detect("   ").mood, "neutral")

    def test_negation_prevents_false_happy_classification(self) -> None:
        analysis = self.mood_responder.detect("I am not happy today")
        self.assertNotEqual(analysis.mood, "happy")
        self.assertEqual(analysis.mood, "sad")

        suppressed = self.mood_responder.detect("I don't feel stressed anymore")
        self.assertNotEqual(suppressed.mood, "stressed")

    def test_missing_or_corrupt_lexicon_falls_back_cleanly(self) -> None:
        lex1, warn1 = load_mood_lexicon(Path("missing_mood_lexicon.json"))
        self.assertEqual(lex1, BUILTIN_MOOD_LEXICON)
        self.assertIsNotNone(warn1)

        with tempfile.TemporaryDirectory() as tmpdir:
            bad = Path(tmpdir) / "mood.json"
            bad.write_text("{bad json", encoding="utf-8")
            lex2, warn2 = load_mood_lexicon(bad)
            self.assertEqual(lex2, BUILTIN_MOOD_LEXICON)
            self.assertIsNotNone(warn2)

    def test_seeded_mood_reply_selection(self) -> None:
        lex, _ = load_mood_lexicon(DEFAULT_MOOD_LEXICON_PATH)
        m1 = MoodResponder(lex, rng=random.Random(5))
        m2 = MoodResponder(lex, rng=random.Random(5))
        self.assertEqual(
            [m1.select_reply("happy") for _ in range(3)],
            [m2.select_reply("happy") for _ in range(3)],
        )


class ChatbotMoodIntegrationTests(unittest.TestCase):
    """Tests for mood detection, logging, and /mood commands in KokoChatbot."""

    def test_chatbot_logs_detected_mood_and_selects_mood_reply(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(3))

        reply, cont = bot.handle_message("I feel really lonely and disappointed today")
        self.assertTrue(cont)
        self.assertTrue(len(reply) > 0)
        self.assertEqual(bot.memory.turns[-1].detected_mood, "sad")
        self.assertEqual(bot.memory.turns[-1].intent_or_mode, "mood:sad")

        mood_summary, _ = bot.handle_message("/mood")
        self.assertIn("Last detected mood: sad", mood_summary)

        mood_test, _ = bot.handle_message("/mood I am thrilled and excited!")
        self.assertIn("happy", mood_test)


if __name__ == "__main__":
    unittest.main()
