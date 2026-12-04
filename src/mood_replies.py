"""Mood detection and mood-based reply selection for Koko."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import random
import re

VALID_MOODS = ("happy", "stressed", "sad", "tired", "curious", "neutral")

BUILTIN_MOOD_LEXICON: dict = {
    "negations": ["not", "never", "no", "don't", "dont", "isn't", "isnt", "can't", "cant"],
    "moods": {
        "happy": {
            "keywords": {"happy": 2, "excited": 2, "great": 2, "awesome": 2, "good": 1},
            "openers": ["Love that energy!"],
            "replies": ["That's wonderful to hear! Keep riding that momentum!"],
        },
        "stressed": {
            "keywords": {"stressed": 2, "overwhelmed": 2, "anxious": 2, "worried": 2},
            "openers": ["Take a deep breath — one step at a time."],
            "replies": ["Break it into one tiny step at a time — you've got this."],
        },
        "sad": {
            "keywords": {"sad": 2, "upset": 2, "lonely": 2, "down": 2, "unhappy": 2},
            "openers": ["I'm sorry you're feeling that way."],
            "replies": ["Rough days happen — I'm here to listen whenever you want to chat."],
        },
        "tired": {
            "keywords": {"tired": 2, "exhausted": 2, "sleepy": 2, "drained": 2},
            "openers": ["Sounds like your battery is running low."],
            "replies": ["Take a quick break and get some rest when you can!"],
        },
        "curious": {
            "keywords": {"curious": 2, "wonder": 2, "explain": 2, "why": 1, "how": 1},
            "openers": ["Ooh, great question!"],
            "replies": ["Curious questions lead to the best discoveries!"],
        },
    },
}

_WORD_RE = re.compile(r"[A-Za-z']+")


@dataclass(frozen=True)
class MoodAnalysis:
    """Result of scoring a user message for emotional tone."""

    mood: str
    score: int
    scores: dict[str, int]
    cues: tuple[str, ...]


def load_mood_lexicon(path: Path) -> tuple[dict, str | None]:
    """Load mood lexicon JSON from path, falling back to BUILTIN_MOOD_LEXICON on error."""
    if not path.exists():
        return BUILTIN_MOOD_LEXICON, (
            f"Warning: mood lexicon '{path}' was not found; using built-in mood defaults."
        )

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or not isinstance(payload.get("moods"), dict):
            raise ValueError("expected JSON object with 'moods' mapping")
        return payload, None
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return BUILTIN_MOOD_LEXICON, (
            f"Warning: could not load '{path}' ({exc}); using built-in mood defaults."
        )


class MoodResponder:
    """Detects user mood from text and selects or frames mood-appropriate replies."""

    def __init__(
        self,
        lexicon: dict | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self._rng = rng if rng is not None else random.Random()
        data = lexicon if lexicon is not None else BUILTIN_MOOD_LEXICON

        self._negations: frozenset[str] = frozenset(
            str(w).lower() for w in data.get("negations", [])
        )
        self._mood_data: dict[str, dict] = {}
        self._keyword_to_moods: dict[str, list[tuple[str, int]]] = {}

        raw_moods = data.get("moods", {})
        for mood_name, entry in raw_moods.items():
            if not isinstance(entry, dict):
                continue
            keywords = {
                str(k).lower(): int(v)
                for k, v in entry.get("keywords", {}).items()
                if isinstance(v, int) and not isinstance(v, bool)
            }
            openers = [str(o) for o in entry.get("openers", []) if str(o).strip()]
            replies = [str(r) for r in entry.get("replies", []) if str(r).strip()]
            self._mood_data[mood_name] = {
                "keywords": keywords,
                "openers": openers,
                "replies": replies,
            }
            for kw, weight in keywords.items():
                self._keyword_to_moods.setdefault(kw, []).append((mood_name, weight))

    def detect(self, text: str) -> MoodAnalysis:
        """Analyze text and return MoodAnalysis with winning mood and matched cues."""
        cleaned = text.strip()
        if not cleaned:
            return MoodAnalysis(mood="neutral", score=0, scores={}, cues=())

        tokens = [tok.lower() for tok in _WORD_RE.findall(cleaned)]
        scores: dict[str, int] = {m: 0 for m in self._mood_data}
        cues: list[str] = []
        negated_window = 0

        for token in tokens:
            if token in self._negations:
                negated_window = 3
                continue

            matched = self._keyword_to_moods.get(token, [])
            if matched:
                for mood_name, weight in matched:
                    if negated_window > 0:
                        if mood_name == "happy":
                            scores["sad"] = scores.get("sad", 0) + weight
                            cues.append(f"not {token} (->sad)")
                        else:
                            cues.append(f"not {token} (suppressed {mood_name})")
                    else:
                        scores[mood_name] = scores.get(mood_name, 0) + weight
                        cues.append(f"{token} (+{weight} {mood_name})")

            if negated_window > 0:
                negated_window -= 1

        if "?" in cleaned and max(scores.values(), default=0) == 0:
            scores["curious"] = scores.get("curious", 0) + 1
            cues.append("? (+1 curious)")

        if "!" in cleaned:
            for active_mood in ("happy", "stressed"):
                if scores.get(active_mood, 0) > 0:
                    scores[active_mood] += 1
                    cues.append(f"! (+1 {active_mood})")

        # Prefer emotional moods ahead of curious on equal score ties.
        priority_order = ("stressed", "sad", "tired", "happy", "curious")
        best_mood = "neutral"
        best_score = 0
        for mood_name in priority_order:
            val = scores.get(mood_name, 0)
            if val > best_score:
                best_mood = mood_name
                best_score = val

        return MoodAnalysis(
            mood=best_mood,
            score=best_score,
            scores={k: v for k, v in scores.items() if v > 0},
            cues=tuple(cues),
        )

    def select_reply(self, mood: str) -> str | None:
        """Pick a direct mood-tailored reply for mood, or None if unavailable."""
        entry = self._mood_data.get(mood)
        if not entry or not entry["replies"]:
            return None
        return self._rng.choice(entry["replies"])

    def frame_reply(self, mood: str, base_reply: str) -> str:
        """Prepend a concise mood-appropriate opener to base_reply when available."""
        entry = self._mood_data.get(mood)
        if not entry or not entry["openers"]:
            return base_reply
        opener = self._rng.choice(entry["openers"])
        return f"{opener} {base_reply}"
