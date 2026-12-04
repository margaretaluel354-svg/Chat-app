"""Unit and integration tests for Feature 01 (Rule-Based Responder & CLI)."""

from __future__ import annotations

from pathlib import Path
import random
import sys
import tempfile
import unittest

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chatbot import DEFAULT_RULES_PATH, KokoChatbot
from src.main import run_cli
from src.rule_responder import DEFAULT_RULES, Rule, RuleResponder, load_rules


class RuleResponderTests(unittest.TestCase):
    """Tests for RuleResponder matching, priority, and validation."""

    def test_exact_match_is_case_and_punctuation_insensitive(self) -> None:
        rules = [
            Rule(
                id="bye",
                priority=50,
                match_type="exact",
                patterns=("bye", "see you"),
                responses=("Goodbye!",),
            )
        ]
        responder = RuleResponder(rules, rng=random.Random(1))
        self.assertEqual(responder.match("BYE!"), "Goodbye!")
        self.assertEqual(responder.match("  see you? "), "Goodbye!")
        self.assertIsNone(responder.match("bye for now"))

    def test_keyword_respects_word_boundaries(self) -> None:
        rules = [
            Rule(
                id="greet",
                priority=100,
                match_type="keyword",
                patterns=("hi",),
                responses=("Hello!",),
            )
        ]
        responder = RuleResponder(rules, rng=random.Random(1))
        self.assertEqual(responder.match("Hi Koko!"), "Hello!")
        self.assertIsNone(responder.match("This is a test."))

    def test_regex_matching(self) -> None:
        rules = [
            Rule(
                id="mood",
                priority=80,
                match_type="regex",
                patterns=(r"\bi feel (tired|stuck)\b",),
                responses=("Take a short break!",),
            )
        ]
        responder = RuleResponder(rules, rng=random.Random(1))
        self.assertEqual(responder.match("Honestly I feel tired today"), "Take a short break!")
        self.assertIsNone(responder.match("I feel great today"))

    def test_priority_ordering_wins_over_file_order(self) -> None:
        rules = [
            Rule(
                id="low",
                priority=10,
                match_type="keyword",
                patterns=("python",),
                responses=("Low priority",),
            ),
            Rule(
                id="high",
                priority=90,
                match_type="keyword",
                patterns=("python",),
                responses=("High priority",),
            ),
        ]
        responder = RuleResponder(rules, rng=random.Random(1))
        self.assertEqual(responder.match("I love python"), "High priority")

    def test_seeded_rng_gives_reproducible_choice(self) -> None:
        rules = [
            Rule(
                id="multi",
                priority=50,
                match_type="keyword",
                patterns=("hello",),
                responses=("One", "Two", "Three"),
            )
        ]
        r1 = RuleResponder(rules, rng=random.Random(42))
        r2 = RuleResponder(rules, rng=random.Random(42))
        self.assertEqual(
            [r1.match("hello") for _ in range(5)],
            [r2.match("hello") for _ in range(5)],
        )

    def test_invalid_regex_raises_value_error(self) -> None:
        bad_rule = Rule(
            id="broken",
            priority=10,
            match_type="regex",
            patterns=("[unclosed",),
            responses=("Nope",),
        )
        with self.assertRaises(ValueError):
            RuleResponder([bad_rule])


class LoadRulesTests(unittest.TestCase):
    """Tests for loading data/rules.json and safe fallback handling."""

    def test_loads_project_rules_without_warning(self) -> None:
        rules, warning = load_rules(DEFAULT_RULES_PATH)
        self.assertIsNone(warning)
        self.assertGreaterEqual(len(rules), 5)

    def test_missing_file_falls_back_to_defaults(self) -> None:
        rules, warning = load_rules(Path("nonexistent_rules_12345.json"))
        self.assertEqual(rules, list(DEFAULT_RULES))
        self.assertIsNotNone(warning)

    def test_malformed_json_falls_back_to_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_file = Path(tmpdir) / "rules.json"
            bad_file.write_text("{not valid json", encoding="utf-8")
            rules, warning = load_rules(bad_file)
            self.assertEqual(rules, list(DEFAULT_RULES))
            self.assertIsNotNone(warning)

    def test_invalid_regex_in_file_falls_back_to_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_file = Path(tmpdir) / "rules.json"
            bad_file.write_text(
                '{"rules": [{"id": "bad", "priority": 1, "match_type": "regex", '
                '"patterns": ["[bad"], "responses": ["hi"]}]}',
                encoding="utf-8",
            )
            rules, warning = load_rules(bad_file)
            self.assertEqual(rules, list(DEFAULT_RULES))
            self.assertIsNotNone(warning)


class KokoChatbotAndCliTests(unittest.TestCase):
    """Tests for KokoChatbot routing, commands, and CLI loop."""

    def test_commands_and_whitespace(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(7))

        reply, cont = bot.handle_message("   /help   ")
        self.assertTrue(cont)
        self.assertIn("/quit", reply)

        reply, cont = bot.handle_message("/unknown")
        self.assertTrue(cont)
        self.assertIn("Unknown command", reply)

        reply, cont = bot.handle_message(" /exit ")
        self.assertFalse(cont)
        self.assertIn("Goodbye", reply)

    def test_empty_and_unmatched_input(self) -> None:
        bot = KokoChatbot(persist_history=False, rng=random.Random(7))

        reply, cont = bot.handle_message("   ")
        self.assertTrue(cont)
        self.assertIn("Please type a message", reply)

        reply, cont = bot.handle_message("purple elephants dancing on mars")
        self.assertTrue(cont)
        self.assertTrue(len(reply) > 0)

    def test_cli_scripted_session(self) -> None:
        inputs = iter(["hello", "tell me a joke", "/help", "/quit"])
        outputs: list[str] = []
        bot = KokoChatbot(persist_history=False, rng=random.Random(3))

        exit_code = run_cli(
            chatbot=bot,
            input_fn=lambda _prompt: next(inputs),
            output_fn=outputs.append,
        )

        self.assertEqual(exit_code, 0)
        joined = "\n".join(outputs)
        self.assertIn("Koko", joined)
        self.assertIn("Goodbye", joined)

    def test_cli_handles_eof_cleanly(self) -> None:
        outputs: list[str] = []

        def raise_eof(_prompt: str) -> str:
            raise EOFError

        exit_code = run_cli(
            chatbot=KokoChatbot(persist_history=False, rng=random.Random(3)),
            input_fn=raise_eof,
            output_fn=outputs.append,
        )
        self.assertEqual(exit_code, 0)
        self.assertTrue(any("Session ended" in line for line in outputs))


if __name__ == "__main__":
    unittest.main()
