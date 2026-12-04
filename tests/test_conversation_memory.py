"""Unit and integration tests for Feature 03 (Conversation Memory & Saved History)."""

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
from src.conversation_memory import ConversationMemory, load_all_sessions


class ConversationMemoryTests(unittest.TestCase):
    """Tests for session persistence, fact extraction, and reload behavior."""

    def test_persists_turns_and_reloads_across_sessions(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            history_dir = Path(tmpdir) / "history"
            bot1 = KokoChatbot(history_dir=history_dir, rng=random.Random(1))

            reply, _ = bot1.handle_message("my name is Alex")
            self.assertIn("Alex", reply)
            bot1.handle_message("my favorite language is Python")
            bot1.handle_message("hello")

            saved_files = list(history_dir.glob("session_*.json"))
            self.assertEqual(len(saved_files), 1)
            payload = json.loads(saved_files[0].read_text(encoding="utf-8"))
            self.assertEqual(payload["user_name"], "Alex")
            self.assertEqual(len(payload["turns"]), 3)
            self.assertIn("detected_mood", payload["turns"][0])

            # Simulate restarting Koko with the same history_dir.
            bot2 = KokoChatbot(history_dir=history_dir, rng=random.Random(1))
            self.assertIn("Welcome back, Alex", bot2.welcome_message())
            name_reply, _ = bot2.handle_message("what is my name?")
            self.assertIn("Alex", name_reply)

    def test_skips_corrupt_history_files_safely(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            history_dir = Path(tmpdir)
            (history_dir / "session_bad.json").write_text("{corrupt", encoding="utf-8")
            (history_dir / "session_wrong_shape.json").write_text(
                '{"turns": "not-a-list"}', encoding="utf-8"
            )

            sessions, warnings = load_all_sessions(history_dir)
            self.assertEqual(sessions, [])
            self.assertEqual(len(warnings), 2)

            mem = ConversationMemory(history_dir=history_dir, persist=False)
            self.assertEqual(len(mem.load_warnings), 2)

    def test_history_memory_and_clear_commands(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bot = KokoChatbot(history_dir=Path(tmpdir), rng=random.Random(2))

            empty_hist, _ = bot.handle_message("/history")
            self.assertIn("No conversation history", empty_hist)

            bot.handle_message("my name is Sam")
            bot.handle_message("tell me a joke")

            hist_reply, _ = bot.handle_message("/history 1")
            self.assertIn("tell me a joke", hist_reply)
            self.assertNotIn("my name is Sam", hist_reply)

            bad_hist, _ = bot.handle_message("/history abc")
            self.assertIn("Usage:", bad_hist)

            mem_reply, _ = bot.handle_message("/memory")
            self.assertIn("name: Sam", mem_reply)

            clear_reply, _ = bot.handle_message("/clear")
            self.assertIn("Cleared", clear_reply)
            self.assertEqual(bot.memory.turns, [])
            self.assertEqual(bot.memory.facts, {})


if __name__ == "__main__":
    unittest.main()
