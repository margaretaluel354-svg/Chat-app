"""Second-order trigram text generator for Koko."""

from __future__ import annotations

from collections import defaultdict
import random

from src.text_corpus import (
    extract_seed_words,
    format_generated_sentence,
    is_sentence_end,
    strip_token_punctuation,
    tokenize_corpus,
)


class TrigramGenerator:
    """Generates text using a two-word context trigram model."""

    def __init__(
        self, corpus_text: str, rng: random.Random | None = None
    ) -> None:
        self._rng = rng if rng is not None else random.Random()
        self._transitions: dict[tuple[str, str], list[str]] = defaultdict(list)
        self._start_pairs: list[tuple[str, str]] = []
        self._canonical_pairs: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(
            list
        )
        self._train(corpus_text)

    def _train(self, corpus_text: str) -> None:
        tokens = tokenize_corpus(corpus_text)
        if len(tokens) < 3:
            return

        for idx in range(len(tokens) - 2):
            w1, w2, w3 = tokens[idx], tokens[idx + 1], tokens[idx + 2]
            key = (w1.lower(), w2.lower())
            self._transitions[key].append(w3)
            self._canonical_pairs[key].append((w1, w2))

            if idx == 0 or is_sentence_end(tokens[idx - 1]):
                self._start_pairs.append((w1, w2))

    @property
    def can_generate(self) -> bool:
        """Return True when the model has at least one learned trigram."""
        return bool(self._transitions)

    def _resolve_seed(self, seed: str | None) -> tuple[str, str] | None:
        """Match a 2-word or 1-word seed to a learned trigram starting pair."""
        if not seed:
            return None

        raw_tokens = tokenize_corpus(seed)
        if not raw_tokens:
            return None

        # Prefer an exact two-word pair match anywhere in the seed (latest first).
        for idx in range(len(raw_tokens) - 2, -1, -1):
            pair_key = (raw_tokens[idx].lower(), raw_tokens[idx + 1].lower())
            if pair_key in self._transitions:
                return self._rng.choice(self._canonical_pairs[pair_key])

        # Fall back to matching a single content seed word to the first word of a trigram key.
        for word in extract_seed_words(seed):
            matching_keys = [
                key
                for key in self._transitions
                if strip_token_punctuation(key[0]) == word
            ]
            if matching_keys:
                chosen_key = self._rng.choice(matching_keys)
                return self._rng.choice(self._canonical_pairs[chosen_key])

        return None

    def generate(self, seed: str | None = None, max_words: int = 24) -> str:
        """Generate a trigram sentence up to max_words tokens."""
        if max_words < 2:
            raise ValueError("max_words must be at least 2 for trigram generation.")

        if not self._transitions:
            return "I need a larger text corpus before I can generate a trigram reply."

        pair = self._resolve_seed(seed)
        if pair is None:
            pool = self._start_pairs or [
                vals[0] for vals in self._canonical_pairs.values()
            ]
            pair = self._rng.choice(pool)

        output = [pair[0], pair[1]]
        while len(output) < max_words:
            if len(output) >= 3 and is_sentence_end(output[-1]):
                break
            candidates = self._transitions.get((output[-2].lower(), output[-1].lower()))
            if not candidates:
                break
            output.append(self._rng.choice(candidates))

        return format_generated_sentence(output)
