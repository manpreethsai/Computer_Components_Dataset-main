"""Evaluation runner for test scenarios."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from src.agent.service import PCConfigAgent
from src.config import get_settings
from src.data.parsers import parse_capacity_gb, parse_memory_modules


def load_scenarios(path: Path) -> list[dict[str, Any]]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def run_evaluations(*, mock: bool = True) -> list[dict[str, Any]]:
    settings = get_settings(mock_llm=mock)
    agent = PCConfigAgent(settings)
    scenarios = load_scenarios(Path(__file__).with_name("scenarios.yaml"))
    results: list[dict[str, Any]] = []

    for scenario in scenarios:
        response, logger = agent.run(scenario["message"], scenario.get("feedback"))
        checks = _evaluate_response(response, scenario.get("expect", {}))
        passed = all(checks.values())
        results.append(
            {
                "name": scenario["name"],
                "message": scenario["message"],
                "feedback": scenario.get("feedback"),
                "passed": passed,
                "checks": checks,
                "response": response.model_dump(),
                "trace_path": str(logger.trace_path),
            }
        )
    return results


def _evaluate_response(response, expect: dict[str, Any]) -> dict[str, bool]:
    checks: dict[str, bool] = {}

    if not expect.get("allow_infeasible"):
        checks["has_components"] = len(response.components) > 0

    if "min_components" in expect:
        checks["min_components"] = len(response.components) >= expect["min_components"]
    if "max_budget" in expect:
        checks["max_budget"] = response.total_price <= expect["max_budget"] or not response.feasible
    if expect.get("needs_gpu"):
        checks["has_gpu"] = any(c.category == "video_card" for c in response.components)
    if expect.get("needs_gpu") is False:
        checks["no_gpu"] = not any(c.category == "video_card" for c in response.components)
    if "min_ram_gb" in expect:
        ram = next((c for c in response.components if c.category == "memory"), None)
        total_ram = 0
        if ram:
            _, _, total_ram = parse_memory_modules(ram.raw.get("modules"))
        checks["min_ram_gb"] = total_ram >= expect["min_ram_gb"]
    if "min_storage_gb" in expect:
        storage = next((c for c in response.components if c.category == "storage"), None)
        cap = parse_capacity_gb(storage.raw.get("capacity")) if storage else 0
        checks["min_storage_gb"] = cap >= expect["min_storage_gb"]
    if expect.get("allow_infeasible"):
        checks["handled_infeasible"] = (not response.feasible) or response.total_price > 600

    return checks
