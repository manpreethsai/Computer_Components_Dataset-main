"""Validate PC build compatibility."""

from __future__ import annotations

from enum import Enum
from typing import Any

from src.compatibility.rules import case_supports_motherboard, estimate_required_psu_watts
from src.compatibility.socket_map import infer_socket
from src.data.parsers import parse_memory_modules, parse_price


class IssueCode(str, Enum):
    SOCKET_MISMATCH = "SOCKET_MISMATCH"
    FORM_FACTOR_MISMATCH = "FORM_FACTOR_MISMATCH"
    RAM_EXCEEDS_SLOTS = "RAM_EXCEEDS_SLOTS"
    RAM_EXCEEDS_MAX = "RAM_EXCEEDS_MAX"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    PSU_UNDERSIZED = "PSU_UNDERSIZED"
    OS_RAM_LIMIT = "OS_RAM_LIMIT"
    MISSING_COMPONENT = "MISSING_COMPONENT"
    INFEASIBLE_BUDGET = "INFEASIBLE_BUDGET"


def _get(build: dict[str, Any], category: str) -> dict[str, Any] | None:
    return build.get(category)


def validate_build(
    build: dict[str, dict[str, Any]],
    *,
    budget_usd: float | None = None,
    require_gpu: bool = False,
) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []

    required = ["cpu", "motherboard", "memory", "storage", "power_supply", "case"]
    if require_gpu:
        required.append("video_card")

    for cat in required:
        if cat not in build or not build[cat]:
            issues.append({"code": IssueCode.MISSING_COMPONENT, "message": f"Missing {cat}"})

    cpu = _get(build, "cpu")
    mb = _get(build, "motherboard")
    mem = _get(build, "memory")
    psu = _get(build, "power_supply")
    case = _get(build, "case")
    gpu = _get(build, "video_card")
    os_item = _get(build, "os")

    if cpu and mb:
        cpu_socket = infer_socket(cpu)
        mb_socket = str(mb.get("socket", ""))
        if cpu_socket and mb_socket and cpu_socket.upper() != mb_socket.upper():
            issues.append(
                {
                    "code": IssueCode.SOCKET_MISMATCH,
                    "message": f"CPU socket {cpu_socket} does not match motherboard {mb_socket}",
                }
            )

    if mb and case:
        if not case_supports_motherboard(str(case.get("type", "")), str(mb.get("form_factor", ""))):
            issues.append(
                {
                    "code": IssueCode.FORM_FACTOR_MISMATCH,
                    "message": f"Case '{case.get('type')}' may not fit motherboard '{mb.get('form_factor')}'",
                }
            )

    if mem and mb:
        sticks, _, total_gb = parse_memory_modules(mem.get("modules"))
        slots = int(mb.get("memory_slots") or 0)
        max_mem = int(mb.get("max_memory") or 0)
        if slots and sticks > slots:
            issues.append(
                {
                    "code": IssueCode.RAM_EXCEEDS_SLOTS,
                    "message": f"RAM uses {sticks} sticks but board has {slots} slots",
                }
            )
        if max_mem and total_gb > max_mem:
            issues.append(
                {
                    "code": IssueCode.RAM_EXCEEDS_MAX,
                    "message": f"RAM {total_gb}GB exceeds motherboard max {max_mem}GB",
                }
            )

    if cpu and psu:
        required_watts = estimate_required_psu_watts(cpu, gpu)
        psu_watts = int(float(psu.get("wattage") or 0))
        if psu_watts and psu_watts < required_watts:
            issues.append(
                {
                    "code": IssueCode.PSU_UNDERSIZED,
                    "message": f"PSU {psu_watts}W below estimated need {required_watts}W",
                }
            )

    if os_item and mem:
        _, _, total_gb = parse_memory_modules(mem.get("modules"))
        os_max = int(float(os_item.get("max_memory") or 0))
        if os_max and total_gb > os_max:
            issues.append(
                {
                    "code": IssueCode.OS_RAM_LIMIT,
                    "message": f"OS supports up to {os_max}GB but build has {total_gb}GB RAM",
                }
            )

    total = sum(parse_price(item.get("price")) for item in build.values() if item)
    if budget_usd is not None and total > budget_usd:
        issues.append(
            {
                "code": IssueCode.BUDGET_EXCEEDED,
                "message": f"Total ${total:.2f} exceeds budget ${budget_usd:.2f}",
            }
        )

    return issues
