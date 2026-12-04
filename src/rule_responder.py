"""Rule-based pattern matching responder for Koko."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import random
import re
import string

VALID_MATCH_TYPES = frozenset({"exact", "keyword", "regex"})


@dataclass(frozen=True)
class Rule:
    """Single pattern-matching rule for Koko's rule-based responder."""

    id: str
    priority: int
    match_type: str
    patterns: tuple[str, ...]
    responses: tuple[str, ...]


DEFAULT_RULES: tuple[Rule, ...] = (
    Rule(
        id="default_greeting",
        priority=100,
        match_type="keyword",
        patterns=("hello", "hi", "hey"),
        responses=("Hi! I'm Koko. How can I help today?",),
    ),
    Rule(
        id="default_identity",
        priority=90,
        match_type="keyword",
        patterns=("who are you", "your name"),
        responses=("I'm Koko, your Python chatbot.",),
    ),
    Rule(
        id="default_goodbye",
        priority=60,
        match_type="exact",
        patterns=("bye", "goodbye"),
        responses=("Bye! Type /quit anytime to exit.",),
    ),
)


def normalize_text(text: str) -> str:
    """Return lowercased, whitespace-trimmed text."""
    return text.strip().lower()


def strip_edge_punctuation(text: str) -> str:
    """Trim whitespace and leading/trailing punctuation for exact matching."""
    return text.strip().strip(string.punctuation).strip()


def _parse_rule(raw: object) -> Rule:
    """Validate and convert a JSON dictionary into a Rule instance."""
    if not isinstance(raw, dict):
        raise ValueError("Each rule entry must be a JSON object.")

    rule_id = str(raw.get("id", "")).strip()
    if not rule_id:
        raise ValueError("Rule is missing a non-empty 'id'.")

    match_type = str(raw.get("match_type", "")).strip().lower()
    if match_type not in VALID_MATCH_TYPES:
        raise ValueError(
            f"Rule '{rule_id}' has unsupported match_type '{match_type}'."
        )

    priority = raw.get("priority", 0)
    if not isinstance(priority, int) or isinstance(priority, bool):
        raise ValueError(f"Rule '{rule_id}' priority must be an integer.")

    raw_patterns = raw.get("patterns")
    raw_responses = raw.get("responses")
    if not isinstance(raw_patterns, list) or not raw_patterns:
        raise ValueError(f"Rule '{rule_id}' must provide a non-empty 'patterns' list.")
    if not isinstance(raw_responses, list) or not raw_responses:
        raise ValueError(f"Rule '{rule_id}' must provide a non-empty 'responses' list.")

    patterns = tuple(str(p).strip() for p in raw_patterns if str(p).strip())
    responses = tuple(str(r).strip() for r in raw_responses if str(r).strip())
    if not patterns or not responses:
        raise ValueError(f"Rule '{rule_id}' patterns and responses cannot be blank.")

    return Rule(
        id=rule_id,
        priority=priority,
        match_type=match_type,
        patterns=patterns,
        responses=responses,
    )


def load_rules(path: Path) -> tuple[list[Rule], str | None]:
    """Load rules from a JSON file, falling back to DEFAULT_RULES on error."""
    if not path.exists():
        return list(DEFAULT_RULES), (
            f"Warning: rules file '{path}' was not found; using built-in default rules."
        )

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        raw_rules = payload.get("rules") if isinstance(payload, dict) else None
        if not isinstance(raw_rules, list) or not raw_rules:
            raise ValueError("Expected a JSON object with a non-empty 'rules' list.")
        rules = [_parse_rule(entry) for entry in raw_rules]
        # Validate regexes eagerly so malformed files fail safely into fallback.
        for rule in rules:
            if rule.match_type == "regex":
                for pattern in rule.patterns:
                    re.compile(pattern, re.IGNORECASE)
        return rules, None
    except (OSError, json.JSONDecodeError, ValueError, re.error) as exc:
        return list(DEFAULT_RULES), (
            f"Warning: could not load '{path}' ({exc}); using built-in default rules."
        )


class RuleResponder:
    """Matches normalized user input against prioritized Rules."""

    def __init__(
        self, rules: list[Rule] | tuple[Rule, ...], rng: random.Random | None = None
    ) -> None:
        self._rng = rng if rng is not None else random.Random()
        self._rules = sorted(rules, key=lambda r: r.priority, reverse=True)
        self._compiled_patterns: dict[str, tuple[re.Pattern[str], ...]] = {}
        self._exact_sets: dict[str, frozenset[str]] = {}

        for rule in self._rules:
            if rule.match_type not in VALID_MATCH_TYPES:
                raise ValueError(
                    f"Unsupported match_type '{rule.match_type}' in rule '{rule.id}'."
                )
            if rule.match_type == "exact":
                self._exact_sets[rule.id] = frozenset(
                    strip_edge_punctuation(normalize_text(p)) for p in rule.patterns
                )
            elif rule.match_type == "keyword":
                self._compiled_patterns[rule.id] = tuple(
                    re.compile(
                        rf"(?<!\w){re.escape(normalize_text(p))}(?!\w)",
                        re.IGNORECASE,
                    )
                    for p in rule.patterns
                )
            elif rule.match_type == "regex":
                try:
                    self._compiled_patterns[rule.id] = tuple(
                        re.compile(p, re.IGNORECASE) for p in rule.patterns
                    )
                except re.error as exc:
                    raise ValueError(
                        f"Invalid regex in rule '{rule.id}': {exc}"
                    ) from exc

    @property
    def rules(self) -> tuple[Rule, ...]:
        """Return rules in active evaluation order (highest priority first)."""
        return tuple(self._rules)

    def match(self, text: str) -> str | None:
        """Return a reply for the highest-priority matching rule, or None."""
        normalized = normalize_text(text)
        if not normalized:
            return None

        exact_candidate = strip_edge_punctuation(normalized)
        for rule in self._rules:
            if rule.match_type == "exact":
                if exact_candidate in self._exact_sets[rule.id]:
                    return self._rng.choice(rule.responses)
            else:
                compiled = self._compiled_patterns[rule.id]
                if any(pattern.search(normalized) for pattern in compiled):
                    return self._rng.choice(rule.responses)

        return None
