"""Smart Topic Recall extension (/recall) for Koko."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import re

from src.conversation_memory import ConversationMemory
from src.history_analyser import collect_sessions_for_analysis
from src.spell_checker import SpellChecker

_NATURAL_RECALL_RE = re.compile(
    r"^\s*(?:what did we talk about|what did we discuss|did we talk about|"
    r"tell me what we said about|remember when we talked about|recall)\s+(.+?)\s*[?.!]*\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class RecallMatch:
    """Single historical exchange matching a recalled topic."""

    session_id: str
    timestamp: str
    user_text: str
    koko_reply: str
    mood: str


@dataclass(frozen=True)
class RecallResult:
    """Aggregated topic recall results across saved and active sessions."""

    query: str
    corrected_query: str
    total_matches: int
    matches: tuple[RecallMatch, ...]
    mood_counts: dict[str, int]
    warnings: tuple[str, ...]


def clean_topic_query(raw_topic: str) -> str:
    """Normalize whitespace and outer punctuation from a topic query."""
    return raw_topic.strip().strip(".,!?;:\"'()[]")


def extract_natural_recall_topic(text: str) -> str | None:
    """Extract a topic from natural recall phrasing, or return None."""
    match = _NATURAL_RECALL_RE.match(text)
    if not match:
        return None
    topic = clean_topic_query(match.group(1))
    return topic or None


def recall_topic(
    memory: ConversationMemory,
    raw_topic: str,
    spell_checker: SpellChecker | None = None,
    limit: int = 5,
) -> RecallResult:
    """Search active and saved sessions for turns matching raw_topic."""
    cleaned_query = clean_topic_query(raw_topic)
    if not cleaned_query:
        raise ValueError("Topic query cannot be empty.")
    if limit <= 0:
        raise ValueError("limit must be positive.")

    if spell_checker is not None:
        corrected_query, _ = spell_checker.correct_text(cleaned_query)
    else:
        corrected_query = cleaned_query

    search_terms = {corrected_query.lower()}
    if cleaned_query.lower() != corrected_query.lower():
        search_terms.add(cleaned_query.lower())

    patterns = [
        re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)
        for term in search_terms
    ]

    sessions, warnings = collect_sessions_for_analysis(memory, scope="all")
    all_matches: list[RecallMatch] = []
    mood_counter: Counter[str] = Counter()

    for session in sessions:
        session_id = str(session.get("session_id", "unknown"))
        for turn in session.get("turns", []):
            raw_input = str(turn.get("raw_input", ""))
            corrected_input = str(turn.get("corrected_input", raw_input))
            koko_reply = str(turn.get("koko_reply", ""))
            searchable = f"{raw_input}\n{corrected_input}\n{koko_reply}"

            if any(pat.search(searchable) for pat in patterns):
                raw_mood = turn.get("detected_mood")
                mood_label = str(raw_mood).strip() if raw_mood else "untagged"
                mood_counter[mood_label] += 1
                all_matches.append(
                    RecallMatch(
                        session_id=session_id,
                        timestamp=str(turn.get("timestamp", "unknown")),
                        user_text=raw_input,
                        koko_reply=koko_reply,
                        mood=mood_label,
                    )
                )

    all_matches.sort(key=lambda item: item.timestamp)
    recent_matches = tuple(all_matches[-limit:])

    return RecallResult(
        query=cleaned_query,
        corrected_query=corrected_query,
        total_matches=len(all_matches),
        matches=recent_matches,
        mood_counts=dict(mood_counter.most_common()),
        warnings=tuple(warnings),
    )


def format_recall_result(result: RecallResult) -> str:
    """Format RecallResult into a friendly multi-line CLI response."""
    lines: list[str] = list(result.warnings)
    if result.query.lower() != result.corrected_query.lower():
        lines.append(f'[Recalling topic: "{result.corrected_query}"]')

    if result.total_matches == 0:
        lines.append(
            f'I couldn\'t find any past conversations mentioning "{result.corrected_query}".'
        )
        return "\n".join(lines)

    lines.append(
        f'Found {result.total_matches} turn(s) mentioning "{result.corrected_query}" '
        f"(showing latest {len(result.matches)}):"
    )
    mood_summary = ", ".join(
        f"{mood} ({count})" for mood, count in result.mood_counts.items()
    )
    lines.append(f"Topic mood summary: {mood_summary}")

    for idx, item in enumerate(result.matches, start=1):
        lines.append(f"  {idx}. [{item.timestamp}] [mood: {item.mood}]")
        lines.append(f"     You: {item.user_text}")
        lines.append(f"     Koko: {item.koko_reply}")

    return "\n".join(lines)
