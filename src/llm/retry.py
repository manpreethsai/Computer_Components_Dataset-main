"""Retry wrapper for LLM calls."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, TypeVar

from tenacity import retry, stop_after_attempt, wait_exponential

T = TypeVar("T")


def with_retries(fn: Callable[..., T], *, max_attempts: int = 3) -> T:
    @retry(stop=stop_after_attempt(max_attempts), wait=wait_exponential(multiplier=1, min=1, max=8))
    def _wrapped() -> T:
        return fn()

    return _wrapped()


def parse_json_content(content: str) -> dict[str, Any]:
    text = content.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise
