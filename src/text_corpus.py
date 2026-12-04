"""Shared corpus loading, tokenization, and formatting helpers for n-gram models."""

from __future__ import annotations

from pathlib import Path
import string

SENTENCE_ENDINGS = (".", "!", "?")

FALLBACK_CORPUS_TEXT = (
    "Python helps students build creative projects step by step. "
    "Clear thinking and small tests make coding much easier. "
    "Koko enjoys chatting about learning, curiosity, and good ideas."
)

STOP_WORDS = frozenset(
    {
        "a",
        "about",
        "am",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "but",
        "by",
        "can",
        "do",
        "does",
        "for",
        "from",
        "had",
        "has",
        "have",
        "how",
        "i",
        "in",
        "is",
        "it",
        "just",
        "me",
        "my",
        "not",
        "of",
        "on",
        "or",
        "so",
        "that",
        "the",
        "this",
        "to",
        "was",
        "we",
        "were",
        "what",
        "when",
        "where",
        "who",
        "why",
        "will",
        "with",
        "would",
        "you",
        "your",
    }
)


def load_corpus_text(path: Path) -> tuple[str, str | None]:
    """Load UTF-8 corpus text from path, falling back cleanly if missing or empty."""
    if not path.exists():
        return FALLBACK_CORPUS_TEXT, (
            f"Warning: corpus file '{path}' was not found; using built-in sample corpus."
        )

    try:
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError("corpus file is empty")
        return text, None
    except (OSError, ValueError) as exc:
        return FALLBACK_CORPUS_TEXT, (
            f"Warning: could not load '{path}' ({exc}); using built-in sample corpus."
        )


def tokenize_corpus(text: str) -> list[str]:
    """Split text into non-empty whitespace-delimited tokens."""
    return [token for token in text.split() if token]


def strip_token_punctuation(token: str) -> str:
    """Return lowercased token stripped of leading and trailing punctuation."""
    return token.strip(string.punctuation).lower()


def is_sentence_end(token: str) -> bool:
    """Return True if token ends with terminal sentence punctuation."""
    return token.endswith(SENTENCE_ENDINGS)


def extract_seed_words(text: str) -> list[str]:
    """Return clean content words from user text, prioritizing non-stop-words."""
    cleaned_words = [
        strip_token_punctuation(tok) for tok in tokenize_corpus(text)
    ]
    non_empty = [word for word in cleaned_words if word]
    content = [word for word in non_empty if word not in STOP_WORDS]
    return content if content else non_empty


def format_generated_sentence(tokens: list[str]) -> str:
    """Join generated tokens into a capitalized sentence ending with punctuation."""
    if not tokens:
        return ""
    sentence = " ".join(tokens).strip()
    if sentence:
        sentence = sentence[0].upper() + sentence[1:]
    if not sentence.endswith(SENTENCE_ENDINGS):
        sentence += "."
    return sentence
