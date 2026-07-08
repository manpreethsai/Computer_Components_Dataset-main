"""Infer CPU socket from name and microarchitecture heuristics."""

from __future__ import annotations

import re
from typing import Any


ARCH_SOCKET_MAP: dict[str, str] = {
    "zen 5": "AM5",
    "zen 4": "AM5",
    "zen 3": "AM4",
    "zen 2": "AM4",
    "zen+": "AM4",
    "zen +": "AM4",
    "raptor lake refresh": "LGA1700",
    "raptor lake": "LGA1700",
    "alder lake": "LGA1700",
    "arrow lake": "LGA1851",
    "meteor lake": "LGA1851",
    "comet lake": "LGA1200",
    "coffee lake": "LGA1151",
}


def infer_socket(cpu: dict[str, Any]) -> str | None:
    name = str(cpu.get("name", "")).lower()
    arch = str(cpu.get("microarchitecture", "")).lower()

    for key, socket in ARCH_SOCKET_MAP.items():
        if key in arch:
            return socket

    if "ryzen" in name:
        # Ryzen 7000/9000 series -> AM5, 5000/3000 -> AM4
        if re.search(r"ryzen\s+[979]\s*\d{3,4}", name) or re.search(r"ryzen\s+5\s*9", name):
            return "AM5"
        if re.search(r"ryzen\s+[357]\s*[567]\d{3}", name):
            return "AM4"
        if "threadripper" in name:
            return "sTRX4"
        return "AM5"

    if "core ultra" in name or "ultra " in name:
        return "LGA1851"
    if re.search(r"i[3579]-1[24]\d{3}", name):
        return "LGA1700"
    if re.search(r"i[3579]-1[01]\d{2}", name):
        return "LGA1200"

    return None
