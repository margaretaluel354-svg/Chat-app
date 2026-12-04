"""Command-line entry point for Koko."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chatbot import KokoChatbot


def run_cli(
    chatbot: KokoChatbot | None = None,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> int:
    """Run Koko's interactive terminal chat loop."""
    bot = chatbot if chatbot is not None else KokoChatbot()
    output_fn(bot.welcome_message())
    if bot.startup_warning:
        output_fn(bot.startup_warning)

    while True:
        try:
            user_input = input_fn("You: ")
        except (KeyboardInterrupt, EOFError):
            output_fn("\nKoko: Goodbye! Session ended.")
            break

        reply, should_continue = bot.handle_message(user_input)
        output_fn(f"Koko: {reply}")
        if not should_continue:
            break

    return 0


if __name__ == "__main__":
    raise SystemExit(run_cli())
