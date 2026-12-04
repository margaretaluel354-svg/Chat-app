"""In-session conversation memory and persistent JSON history for Koko."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import json
from pathlib import Path
import re

_NAME_INTRO_RE = re.compile(
    r"\b(?:my name is|call me|i am named)\s+([A-Za-z][A-Za-z'-]{1,29})\b",
    re.IGNORECASE,
)
_NAME_QUERY_RE = re.compile(
    r"\b(?:what is my name|what's my name|who am i|do you remember my name)\b",
    re.IGNORECASE,
)
_FAVORITE_RE = re.compile(
    r"\bmy favorite\s+([A-Za-z][A-Za-z\s]{1,25}?)\s+is\s+([^.!?]{1,50})",
    re.IGNORECASE,
)
_MEMORY_QUERY_RE = re.compile(
    r"\b(?:what do you remember|what do you know about me)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class TurnRecord:
    """Single user/bot exchange stored inside a conversation session."""

    timestamp: str
    raw_input: str
    corrected_input: str
    detected_mood: str | None
    intent_or_mode: str
    koko_reply: str


def load_all_sessions(history_dir: Path) -> tuple[list[dict], list[str]]:
    """Load saved session dictionaries from history_dir, skipping corrupt files."""
    if not history_dir.exists():
        return [], []

    sessions: list[dict] = []
    warnings: list[str] = []

    for file_path in sorted(history_dir.glob("session_*.json")):
        try:
            payload = json.loads(file_path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or not isinstance(payload.get("turns"), list):
                raise ValueError("invalid session JSON structure")
            sessions.append(payload)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            warnings.append(f"Warning: skipped unreadable history file '{file_path.name}' ({exc}).")

    return sessions, warnings


class ConversationMemory:
    """Manages active session turns, remembered user facts, and JSON persistence."""

    def __init__(
        self,
        history_dir: Path | None = None,
        persist: bool = True,
        session_id: str | None = None,
    ) -> None:
        self.history_dir = history_dir
        self.persist = persist and history_dir is not None
        now = datetime.now()
        self.session_id = session_id or now.strftime("%Y%m%d_%H%M%S_%f")
        self.started_at = now.isoformat(timespec="seconds")
        self.turns: list[TurnRecord] = []
        self.facts: dict[str, str] = {}
        self.load_warnings: list[str] = []
        self.past_session_count = 0

        if self.history_dir is not None:
            self._load_prior_facts()

    def _load_prior_facts(self) -> None:
        assert self.history_dir is not None
        sessions, warnings = load_all_sessions(self.history_dir)
        self.load_warnings.extend(warnings)
        self.past_session_count = len(sessions)

        for session in sessions:
            raw_facts = session.get("facts")
            if isinstance(raw_facts, dict):
                for key, value in raw_facts.items():
                    if isinstance(key, str) and isinstance(value, str) and value.strip():
                        self.facts[key] = value.strip()
            user_name = session.get("user_name")
            if isinstance(user_name, str) and user_name.strip():
                self.facts["name"] = user_name.strip()

    @property
    def user_name(self) -> str | None:
        """Return remembered user name, if known."""
        return self.facts.get("name")

    @property
    def session_file(self) -> Path | None:
        """Return path for the active session JSON file."""
        if self.history_dir is None:
            return None
        return self.history_dir / f"session_{self.session_id}.json"

    def process_memory_message(self, text: str) -> tuple[str, str] | None:
        """Handle explicit memory introductions or recall queries, if matched."""
        name_match = _NAME_INTRO_RE.search(text)
        if name_match:
            name = name_match.group(1).strip().capitalize()
            self.facts["name"] = name
            return (
                f"Nice to meet you, {name}! I'll remember your name.",
                "memory:name",
            )

        fav_match = _FAVORITE_RE.search(text)
        if fav_match:
            thing = " ".join(fav_match.group(1).strip().lower().split())
            value = fav_match.group(2).strip()
            self.facts[f"favorite {thing}"] = value
            return (
                f"Got it — I'll remember that your favorite {thing} is {value}!",
                "memory:fact",
            )

        if _NAME_QUERY_RE.search(text):
            if self.user_name:
                return f"Your name is {self.user_name}!", "memory:recall_name"
            return (
                "I don't know your name yet! Tell me with 'my name is ...'.",
                "memory:recall_name",
            )

        if _MEMORY_QUERY_RE.search(text):
            return self.format_memory_summary(), "memory:summary"

        return None

    def record_turn(
        self,
        raw_input: str,
        corrected_input: str,
        intent_or_mode: str,
        koko_reply: str,
        detected_mood: str | None = None,
    ) -> TurnRecord:
        """Record one conversation turn and save to disk if persistence is enabled."""
        turn = TurnRecord(
            timestamp=datetime.now().isoformat(timespec="seconds"),
            raw_input=raw_input,
            corrected_input=corrected_input,
            detected_mood=detected_mood,
            intent_or_mode=intent_or_mode,
            koko_reply=koko_reply,
        )
        self.turns.append(turn)
        if self.persist:
            self.save()
        return turn

    def save(self) -> Path | None:
        """Write current session data to its JSON file in history_dir."""
        target = self.session_file
        if target is None or not self.persist:
            return None

        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "session_id": self.session_id,
            "started_at": self.started_at,
            "user_name": self.user_name,
            "facts": dict(self.facts),
            "turns": [asdict(turn) for turn in self.turns],
        }
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return target

    def clear_current_session(self) -> None:
        """Clear in-memory turns and facts for the current session."""
        self.turns.clear()
        self.facts.clear()
        if self.persist and self.session_file is not None and self.session_file.exists():
            self.save()

    def format_recent_turns(self, limit: int = 5) -> str:
        """Return a readable summary of the most recent turns."""
        if limit <= 0:
            return "Please provide a positive number, e.g. /history 5."

        if self.turns:
            recent = self.turns[-limit:]
            lines = [f"Recent conversation ({len(recent)} of {len(self.turns)} turn(s) this session):"]
            for idx, turn in enumerate(recent, start=max(1, len(self.turns) - len(recent) + 1)):
                lines.append(f"  {idx}. You: {turn.raw_input}")
                lines.append(f"     Koko [{turn.intent_or_mode}]: {turn.koko_reply}")
            return "\n".join(lines)

        if self.history_dir is not None:
            sessions, _ = load_all_sessions(self.history_dir)
            past_turns: list[dict] = []
            for sess in sessions:
                past_turns.extend(sess.get("turns", []))
            if past_turns:
                recent = past_turns[-limit:]
                lines = [f"Recent saved history ({len(recent)} turn(s) from past sessions):"]
                for idx, turn in enumerate(recent, start=1):
                    lines.append(f"  {idx}. You: {turn.get('raw_input', '')}")
                    lines.append(f"     Koko: {turn.get('koko_reply', '')}")
                return "\n".join(lines)

        return "No conversation history recorded yet — chat with Koko first!"

    def format_memory_summary(self) -> str:
        """Return a readable summary of remembered facts and saved history counts."""
        lines = [
            f"Memory summary (this session: {len(self.turns)} turn(s), saved past sessions: {self.past_session_count}):"
        ]
        if not self.facts:
            lines.append("  No personal facts remembered yet (try saying 'my name is ...').")
        else:
            for key, value in sorted(self.facts.items()):
                lines.append(f"  - {key}: {value}")
        return "\n".join(lines)
