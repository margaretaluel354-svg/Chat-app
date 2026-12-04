"""Pure-Python spell checker for Koko."""

from __future__ import annotations

from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
import re

from src.rule_responder import Rule
from src.text_corpus import strip_token_punctuation, tokenize_corpus

PROTECTED_WORDS = frozenset(
    {
        "koko",
        "cs212",
        "markov",
        "trigram",
        "cli",
        "json",
        "python",
        "unittest",
        "pytest",
        "thx",
        "cya",
    }
)

BUILTIN_DICTIONARY: dict[str, int] = {
    "hello": 120,
    "hi": 110,
    "hey": 90,
    "bye": 70,
    "goodbye": 70,
    "python": 120,
    "study": 80,
    "studying": 70,
    "help": 120,
    "thanks": 80,
    "thank": 80,
    "joke": 80,
    "who": 100,
    "are": 160,
    "you": 190,
    "how": 130,
    "my": 150,
    "name": 100,
    "is": 190,
    "what": 130,
    "koko": 120,
}

_TOKEN_SPLIT_RE = re.compile(r"^([^\w/]*)(.*?)([^\w]*)$")


def edit_distance(source: str, target: str) -> int:
    """Compute Damerau-Levenshtein distance (counts adjacent swaps as 1 edit)."""
    if source == target:
        return 0
    if not source:
        return len(target)
    if not target:
        return len(source)

    len_s, len_t = len(source), len(target)
    dp = [[0] * (len_t + 1) for _ in range(len_s + 1)]
    for i in range(len_s + 1):
        dp[i][0] = i
    for j in range(len_t + 1):
        dp[0][j] = j

    for i in range(1, len_s + 1):
        for j in range(1, len_t + 1):
            cost = 0 if source[i - 1] == target[j - 1] else 1
            best = min(
                dp[i - 1][j] + 1,      # deletion
                dp[i][j - 1] + 1,      # insertion
                dp[i - 1][j - 1] + cost,  # substitution
            )
            if (
                i > 1
                and j > 1
                and source[i - 1] == target[j - 2]
                and source[i - 2] == target[j - 1]
            ):
                best = min(best, dp[i - 2][j - 2] + 1)
            dp[i][j] = best

    return dp[len_s][len_t]


def load_dictionary(path: Path) -> tuple[dict[str, int], str | None]:
    """Load word frequencies from dictionary.txt, falling back cleanly on error."""
    if not path.exists():
        return dict(BUILTIN_DICTIONARY), (
            f"Warning: dictionary file '{path}' was not found; using built-in vocabulary."
        )

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
        vocab: dict[str, int] = {}
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            parts = stripped.split()
            word = parts[0].lower()
            if not word:
                continue
            weight = 1
            if len(parts) >= 2 and parts[1].isdigit():
                weight = int(parts[1])
            vocab[word] = max(vocab.get(word, 0), weight)

        if not vocab:
            raise ValueError("dictionary file is empty")
        return vocab, None
    except (OSError, ValueError) as exc:
        return dict(BUILTIN_DICTIONARY), (
            f"Warning: could not load '{path}' ({exc}); using built-in vocabulary."
        )


def build_vocabulary(
    base_vocab: dict[str, int],
    rules: list[Rule] | tuple[Rule, ...] = (),
    corpus_text: str = "",
) -> dict[str, int]:
    """Merge dictionary words with domain words from rules, corpus, and protected terms."""
    merged: Counter[str] = Counter(base_vocab)

    for word in PROTECTED_WORDS:
        merged[word] = max(merged[word], 100)

    for rule in rules:
        if rule.match_type == "regex":
            continue
        for pattern in rule.patterns:
            for token in tokenize_corpus(pattern):
                cleaned = strip_token_punctuation(token)
                if cleaned.isalpha():
                    merged[cleaned] = max(merged[cleaned], 60)

    if corpus_text:
        for token in tokenize_corpus(corpus_text):
            cleaned = strip_token_punctuation(token)
            if cleaned.isalpha():
                merged[cleaned] += 5

    return dict(merged)


class SpellChecker:
    """Corrects common typos while protecting commands, acronyms, and unknown words."""

    def __init__(self, vocabulary: dict[str, int]) -> None:
        self._vocab = {k.lower(): v for k, v in vocabulary.items() if k}

    def _apply_casing(self, original: str, candidate: str) -> str:
        if original.istitle():
            return candidate.capitalize()
        return candidate

    def correct_word(self, word: str) -> str:
        """Return corrected word if a close dictionary match exists, else original."""
        if (
            not word
            or word.startswith("/")
            or len(word) <= 1
            or any(ch.isdigit() for ch in word)
            or (word.isupper() and len(word) >= 2)
        ):
            return word

        if not word.isalpha():
            return word

        lower = word.lower()
        if lower in self._vocab or lower in PROTECTED_WORDS:
            return word

        max_dist = 1 if len(lower) <= 4 else 2
        candidates: list[tuple[int, int, float, str]] = []

        for cand, freq in self._vocab.items():
            if abs(len(cand) - len(lower)) > max_dist:
                continue
            dist = edit_distance(lower, cand)
            if dist > max_dist:
                continue
            ratio = SequenceMatcher(None, lower, cand).ratio()
            if ratio < 0.6:
                continue
            candidates.append((dist, -round(ratio, 4), -freq, cand))

        if not candidates:
            return word

        candidates.sort()
        best = candidates[0][3]
        return self._apply_casing(word, best)

    def correct_text(self, text: str) -> tuple[str, list[tuple[str, str]]]:
        """Correct misspelled words in text while preserving spacing and punctuation."""
        if not text.strip():
            return text, []

        parts = re.split(r"(\s+)", text)
        corrections: list[tuple[str, str]] = []
        rebuilt: list[str] = []
        word_index = 0

        for part in parts:
            if not part or part.isspace() or part.startswith("/"):
                rebuilt.append(part)
                continue

            match = _TOKEN_SPLIT_RE.match(part)
            if not match:
                rebuilt.append(part)
                continue

            prefix, core, suffix = match.groups()
            # Preserve mid-sentence capitalized proper nouns (e.g. names like "Marga").
            if word_index > 0 and core.istitle():
                fixed = core
            else:
                fixed = self.correct_word(core)
            word_index += 1
            if fixed.lower() != core.lower():
                corrections.append((core, fixed))
            rebuilt.append(f"{prefix}{fixed}{suffix}")

        return "".join(rebuilt), corrections
