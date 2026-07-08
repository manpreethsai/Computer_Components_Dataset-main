"""Parse dataset-specific field formats."""

from __future__ import annotations

import re
from typing import Any


def parse_price(value: Any) -> float:
    if value is None or (isinstance(value, float) and value != value):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace("$", "").replace(",", "")
    try:
        return float(text)
    except ValueError:
        return 0.0


def parse_european_number(value: Any) -> float:
    """Parse numbers like '5,6000' (5600) or stick counts from '2,16'."""
    if value is None or (isinstance(value, float) and value != value):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().strip('"')
    if "," in text:
        parts = text.split(",")
        if len(parts) == 2 and len(parts[1]) <= 2:
            return float(parts[0])
        return float(text.replace(",", ""))
    return float(text)


def parse_memory_modules(value: Any) -> tuple[int, int, int]:
    """Return (stick_count, gb_per_stick, total_gb)."""
    if value is None or (isinstance(value, float) and value != value):
        return 0, 0, 0
    text = str(value).strip().strip('"')
    if "," in text:
        stick_s, cap_s = text.split(",", 1)
        sticks = int(stick_s.strip())
        gb_per = int(cap_s.strip())
        return sticks, gb_per, sticks * gb_per
    return 1, int(float(text)), int(float(text))


def parse_capacity_gb(value: Any) -> int:
    if value is None or (isinstance(value, float) and value != value):
        return 0
    if isinstance(value, (int, float)):
        num = float(value)
        return int(num // 1000) if num > 10000 else int(num)
    text = str(value).strip().upper()
    match = re.search(r"([\d.]+)\s*(TB|GB|MB)?", text)
    if not match:
        return 0
    amount = float(match.group(1))
    unit = match.group(2) or "GB"
    if unit == "TB":
        return int(amount * 1000)
    if unit == "MB":
        return int(amount // 1000)
    return int(amount)
