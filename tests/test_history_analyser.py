"""Unit and integration tests for Feature 07 (Conversation History Analyser)."""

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
from src.history_analyser import (
    analyse_sessions,
    collect_sessions_for_analysis,
    format_history_report,
)


class HistoryAnalyserTests(unittest.TestCase):
    """Tests for session aggregation, empty cases, and report formatting."""

    def test_empty_history_produces_safe_zero_report(self) -> None:
        report = analyse_sessions([])
        self.assertEqual(report.session_count, 0)
        self.assertEqual(report.turn_count, 0)
        self.assertEqual(report.avg_turns_per_session, 0.0)
        self.assertIn("No conversation turns", format_history_report(report))

    def test_aggregates_sessions_including_legacy_null_moods(self) -> None:
        sessions = [
            {
                "session_id": "s1",
                "turns": [
                    {
                        "timestamp": "2026-12-02T10:00:00",
                        "raw_input": "helo python",
                        "corrected_input": "hello python",
                        "detected_mood": None,
                        "intent_or_mode": "rule",
                        "koko_reply": "Hi!",
                    },
                    {
                        "timestamp": "2026-12-02T10:01:00",
                        "raw_input": "python is fun",
                        "corrected_input": "python is fun",
                        "detected_mood": "happy",
                        "intent_or_mode": "mood:happy",
                        "koko_reply": "Awesome!",
                    },
                ],
            },
            {
                "session_id": "s2",
                "turns": [
                    {
                        "timestamp": "2026-12-02T11:00:00",
                        "raw_input": "why python?",
                        "corrected_input": "why python?",
                        "detected_mood": "curious",
                        "intent_or_mode": "mood:curious",
                        "koko_reply": "Great question!",
                    }
                ],
            },
        ]
        report = analyse_sessions(sessions)
        self.assertEqual(report.session_count, 2)
        self.assertEqual(report.turn_count, 3)
        self.assertEqual(report.avg_turns_per_session, 1.5)
        self.assertEqual(report.spell_corrections, 1)
        self.assertEqual(report.mood_counts["untagged"], 1)
        self.assertEqual(report.mood_counts["happy"], 1)
        self.assertEqual(report.mood_counts["curious"], 1)
        self.assertEqual(report.top_topics[0], ("python", 3))

        formatted = format_history_report(report)
        self.assertIn("2 session(s), 3 turn(s)", formatted)
        self.assertIn("python (3)", formatted)

    def test_deduplicates_active_session_already_saved_on_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            history_dir = Path(tmpdir)
            past_file = history_dir / "session_old.json"
            past_file.write_text(
                json.dumps(
                    {
                        "session_id": "old_1",
                        "turns": [
                            {
                                "timestamp": "2026-12-01T09:00:00",
                                "raw_input": "hello",
                                "corrected_input": "hello",
                                "detected_mood": "neutral",
                                "intent_or_mode": "rule",
                                "koko_reply": "Hi!",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            bot = KokoChatbot(history_dir=history_dir, rng=random.Random(1))
            bot.handle_message("helo")
            bot.handle_message("I am so excited about python!")

            all_sessions, warnings = collect_sessions_for_analysis(bot.memory, scope="all")
            self.assertEqual(warnings, [])
            self.assertEqual(len(all_sessions), 2)
            report = analyse_sessions(all_sessions)
            self.assertEqual(report.turn_count, 3)

            session_only, _ = collect_sessions_for_analysis(bot.memory, scope="session")
            self.assertEqual(analyse_sessions(session_only).turn_count, 2)


class ChatbotAnalyseCommandTests(unittest.TestCase):
    """Tests for /analyse and /analyze commands in KokoChatbot."""

    def test_analyse_and_analyze_commands(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(2))
        empty_msg, _ = bot.handle_message("/analyse")
        self.assertIn("No conversation turns", empty_msg)

        bot.handle_message("helo")
        bot.handle_message("I feel excited about cs212!")

        full_report, _ = bot.handle_message("/analyse")
        self.assertIn("1 session(s), 2 turn(s)", full_report)
        self.assertIn("Spell corrections applied: 1", full_report)

        us_alias, _ = bot.handle_message("/analyze session")
        self.assertIn("Current session", us_alias)

        bad_arg, _ = bot.handle_message("/analyse invalid")
        self.assertIn("Usage:", bad_arg)


if __name__ == "__main__":
    unittest.main()
