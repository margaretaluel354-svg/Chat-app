"""Conversation history analyser for Koko's saved JSON logs."""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass

from src.conversation_memory import ConversationMemory, load_all_sessions
from src.text_corpus import extract_seed_words


@dataclass(frozen=True)
class HistoryReport:
    """Aggregated statistics across one or more conversation sessions."""

    scope_label: str
    session_count: int
    turn_count: int
    avg_turns_per_session: float
    avg_user_words: float
    spell_corrections: int
    top_topics: list[tuple[str, int]]
    mood_counts: dict[str, int]
    source_counts: dict[str, int]
    first_timestamp: str | None
    last_timestamp: str | None


def collect_sessions_for_analysis(
    memory: ConversationMemory, scope: str = "all"
) -> tuple[list[dict], list[str]]:
    """Gather session dicts for 'all' or 'session' scope without double-counting."""
    current_session = {
        "session_id": memory.session_id,
        "started_at": memory.started_at,
        "user_name": memory.user_name,
        "facts": dict(memory.facts),
        "turns": [asdict(turn) for turn in memory.turns],
    }

    if scope == "session":
        return ([current_session] if memory.turns else []), []

    sessions: list[dict] = []
    warnings: list[str] = []
    if memory.history_dir is not None:
        sessions, warnings = load_all_sessions(memory.history_dir)

    by_id: dict[str, dict] = {}
    for sess in sessions:
        sid = str(sess.get("session_id", ""))
        if sid:
            by_id[sid] = sess
        else:
            by_id[f"anon_{len(by_id)}"] = sess

    if memory.turns:
        by_id[memory.session_id] = current_session

    return list(by_id.values()), warnings


def analyse_sessions(
    sessions: list[dict], scope_label: str = "All saved sessions"
) -> HistoryReport:
    """Compute conversation statistics across a list of session dictionaries."""
    non_empty_sessions = [s for s in sessions if s.get("turns")]
    all_turns: list[dict] = []
    for sess in non_empty_sessions:
        all_turns.extend(sess.get("turns", []))

    session_count = len(non_empty_sessions)
    turn_count = len(all_turns)

    if turn_count == 0:
        return HistoryReport(
            scope_label=scope_label,
            session_count=0,
            turn_count=0,
            avg_turns_per_session=0.0,
            avg_user_words=0.0,
            spell_corrections=0,
            top_topics=[],
            mood_counts={},
            source_counts={},
            first_timestamp=None,
            last_timestamp=None,
        )

    topic_counter: Counter[str] = Counter()
    mood_counter: Counter[str] = Counter()
    source_counter: Counter[str] = Counter()
    total_user_words = 0
    spell_corrections = 0
    timestamps: list[str] = []

    for turn in all_turns:
        raw_input = str(turn.get("raw_input", ""))
        corrected_input = str(turn.get("corrected_input", raw_input))
        total_user_words += len(raw_input.split())

        if raw_input.strip() and corrected_input.strip() and raw_input != corrected_input:
            spell_corrections += 1

        for word in extract_seed_words(corrected_input):
            topic_counter[word] += 1

        mood = turn.get("detected_mood")
        mood_label = str(mood).strip() if mood else "untagged"
        mood_counter[mood_label] += 1

        source = str(turn.get("intent_or_mode") or "unknown").strip()
        source_counter[source] += 1

        ts = turn.get("timestamp")
        if isinstance(ts, str) and ts.strip():
            timestamps.append(ts.strip())

    timestamps.sort()
    return HistoryReport(
        scope_label=scope_label,
        session_count=session_count,
        turn_count=turn_count,
        avg_turns_per_session=round(turn_count / session_count, 2),
        avg_user_words=round(total_user_words / turn_count, 2),
        spell_corrections=spell_corrections,
        top_topics=topic_counter.most_common(5),
        mood_counts=dict(mood_counter.most_common()),
        source_counts=dict(source_counter.most_common()),
        first_timestamp=timestamps[0] if timestamps else None,
        last_timestamp=timestamps[-1] if timestamps else None,
    )


def format_history_report(report: HistoryReport) -> str:
    """Format a HistoryReport into a human-readable CLI summary."""
    if report.turn_count == 0:
        return "No conversation turns found to analyse yet — chat with Koko first!"

    topics_str = (
        ", ".join(f"{word} ({count})" for word, count in report.top_topics)
        if report.top_topics
        else "none yet"
    )
    moods_str = ", ".join(f"{mood} ({cnt})" for mood, cnt in report.mood_counts.items())
    sources_str = ", ".join(
        f"{src} ({cnt})" for src, cnt in report.source_counts.items()
    )
    span_str = (
        f"{report.first_timestamp} -> {report.last_timestamp}"
        if report.first_timestamp and report.last_timestamp
        else "unknown"
    )

    return "\n".join(
        [
            "=== Koko Conversation History Analysis ===",
            f"Scope: {report.scope_label} ({report.session_count} session(s), {report.turn_count} turn(s))",
            f"Time span: {span_str}",
            f"Average turns/session: {report.avg_turns_per_session} | Avg user words/turn: {report.avg_user_words}",
            f"Spell corrections applied: {report.spell_corrections}",
            f"Top topics: {topics_str}",
            f"Mood breakdown: {moods_str}",
            f"Reply sources: {sources_str}",
        ]
    )
