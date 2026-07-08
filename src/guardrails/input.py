"""Input validation guardrails."""

from __future__ import annotations

MAX_MESSAGE_LENGTH = 4000


def validate_message(message: str) -> str:
    text = (message or "").strip()
    if not text:
        raise ValueError("Message cannot be empty.")
    if len(text) > MAX_MESSAGE_LENGTH:
        raise ValueError(f"Message exceeds {MAX_MESSAGE_LENGTH} characters.")
    return text
