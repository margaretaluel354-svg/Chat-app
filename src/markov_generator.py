"""First-order Markov chain (bigram) text generator for Koko."""

from __future__ import annotations

from collections import defaultdict
import random

from src.text_corpus import (
    format_generated_sentence,
    is_sentence_end,
    strip_token_punctuation,
    tokenize_corpus,
)


class MarkovGenerator:
    """Generates text using a word-level first-order Markov chain."""

    def __init__(
        self, corpus_text: str, rng: random.Random | None = None
    ) -> None:
        self._rng = rng if rng is not None else random.Random()
        self._transitions: dict[str, list[str]] = defaultdict(list)
        self._start_tokens: list[str] = []
        self._canonical_tokens: dict[str, list[str]] = defaultdict(list)
        self._train(corpus_text)

    def _train(self, corpus_text: str) -> None:
        tokens = tokenize_corpus(corpus_text)
        if len(tokens) < 2:
            return

        for idx in range(len(tokens) - 1):
            curr = tokens[idx]
            nxt = tokens[idx + 1]
            key = curr.lower()
            self._transitions[key].append(nxt)
            self._canonical_tokens[key].append(curr)

            if idx == 0 or is_sentence_end(tokens[idx - 1]):
                self._start_tokens.append(curr)

    @property
    def can_generate(self) -> bool:
        """Return True when the model has at least one learned transition."""
        return bool(self._transitions)

    def _resolve_seed(self, seed_word: str | None) -> str | None:
        """Find a matching starter token for seed_word, if present in transitions."""
        if not seed_word:
            return None
        needle = strip_token_punctuation(seed_word)
        if not needle:
            return None

        if needle in self._transitions:
            return self._rng.choice(self._canonical_tokens[needle])

        for key in self._transitions:
            if strip_token_punctuation(key) == needle:
                return self._rng.choice(self._canonical_tokens[key])
        return None

    def generate(self, seed_word: str | None = None, max_words: int = 20) -> str:
        """Generate a Markov sentence up to max_words tokens."""
        if max_words <= 0:
            raise ValueError("max_words must be positive.")

        if not self._transitions:
            return "I need a larger text corpus before I can generate a Markov reply."

        start_token = self._resolve_seed(seed_word)
        if start_token is None:
            pool = self._start_tokens or [
                vals[0] for vals in self._canonical_tokens.values()
            ]
            start_token = self._rng.choice(pool)

        output = [start_token]
        while len(output) < max_words:
            current = output[-1]
            if len(output) >= 2 and is_sentence_end(current):
                break
            candidates = self._transitions.get(current.lower())
            if not candidates:
                break
            output.append(self._rng.choice(candidates))

        return format_generated_sentence(output)
