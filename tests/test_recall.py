"""Unit and integration tests for Extension 01 (Smart Topic Recall /recall)."""

from __future__ import annotations

import json
from pathlib import Path
import random
import sys
import tempfile
import unittest

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chatbot import KokoChatbot


class SmartTopicRecallTests(unittest.TestCase):
    """Tests for /recall command, spell correction, multi-session search, and edge cases."""

    def test_missing_or_punctuation_only_argument_returns_usage(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(1))

        missing, _ = bot.handle_message("/recall")
        self.assertIn("Usage:", missing)

        punct_only, _ = bot.handle_message("/recall   ???  ")
        self.assertIn("Usage:", punct_only)

    def test_empty_history_returns_friendly_no_match(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(1))
        reply, cont = bot.handle_message("/recall python")
        self.assertTrue(cont)
        self.assertIn("couldn't find", reply.lower())

    def test_single_session_recall_with_spell_correction_and_mood_tags(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(2))
        bot.handle_message("I am so excited about python!")
        bot.handle_message("hello")

        # Misspelled topic query should still match 'python' via SpellChecker.
        recalled, _ = bot.handle_message("/recall pythn")
        self.assertIn('[Recalling topic: "python"]', recalled)
        self.assertIn("Found 1 turn(s)", recalled)
        self.assertIn("[mood: happy]", recalled)
        self.assertIn("I am so excited about python!", recalled)

    def test_multi_file_recall_across_saved_and_active_sessions(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            history_dir = Path(tmpdir)
            (history_dir / "session_20261201.json").write_text(
                json.dumps(
                    {
                        "session_id": "20261201",
                        "turns": [
                            {
                                "timestamp": "2026-12-01T09:00:00",
                                "raw_input": "cs212 homework feels tough",
                                "corrected_input": "cs212 homework feels tough",
                                "detected_mood": None,
                                "intent_or_mode": "rule",
                                "koko_reply": "You've got this!",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            bot = KokoChatbot(history_dir=history_dir, rng=random.Random(3))
            bot.handle_message("I wonder how cs212 projects work?")

            recalled, _ = bot.handle_message("/recall cs212")
            self.assertIn("Found 2 turn(s)", recalled)
            self.assertIn("untagged (1)", recalled)
            self.assertIn("curious (1)", recalled)
            self.assertIn("2026-12-01T09:00:00", recalled)

    def test_natural_language_recall_without_breaking_name_memory(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(4))
        bot.handle_message("my name is Marga")
        bot.handle_message("rainy afternoons are peaceful")

        name_reply, _ = bot.handle_message("what is my name?")
        self.assertIn("Marga", name_reply)

        natural_recall, _ = bot.handle_message("what did we talk about rainy afternoons?")
        self.assertIn("Found 1 turn(s)", natural_recall)
        self.assertIn("rainy afternoons are peaceful", natural_recall)
        self.assertEqual(bot.memory.turns[-1].intent_or_mode, "extension:recall")


if __name__ == "__main__":
    unittest.main()
