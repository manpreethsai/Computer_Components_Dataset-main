"""Compatibility and sizing helpers."""

from __future__ import annotations

from typing import Any

from src.compatibility.socket_map import infer_socket
from src.data.parsers import parse_memory_modules, parse_price


FORM_FACTOR_RANK = {
    "mini itx": 1,
    "micro atx": 2,
    "atx": 3,
    "eatx": 4,
}


def normalize_form_factor(value: str) -> str:
    return str(value or "").strip().lower()


def case_supports_motherboard(case_type: str, motherboard_ff: str) -> bool:
    case_t = normalize_form_factor(case_type)
    mb_ff = normalize_form_factor(motherboard_ff)
    if "mini itx" in mb_ff:
        return True
    if "micro atx" in mb_ff:
        return "micro" in case_t or "mid" in case_t or "full" in case_t
    if mb_ff == "atx" or (mb_ff.endswith("atx") and "micro" not in mb_ff and "mini" not in mb_ff):
        return ("mid" in case_t or "full" in case_t) and "micro" not in case_t
    return True


def estimate_gpu_tdp(gpu: dict[str, Any] | None) -> int:
    if not gpu:
        return 0
    price = parse_price(gpu.get("price"))
    memory = gpu.get("memory")
    try:
        mem_gb = int(memory)
    except (TypeError, ValueError):
        mem_gb = 8
    if price > 700 or mem_gb >= 16:
        return 320
    if price > 400 or mem_gb >= 12:
        return 250
    if price > 200:
        return 180
    return 120


def estimate_required_psu_watts(cpu: dict[str, Any], gpu: dict[str, Any] | None, headroom: float = 1.25) -> int:
    cpu_tdp = int(float(cpu.get("tdp") or 65))
    base = cpu_tdp + estimate_gpu_tdp(gpu) + 100
    return int(base * headroom)
