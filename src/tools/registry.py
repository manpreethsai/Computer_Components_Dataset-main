"""Agent-callable tools over the component repository."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from src.compatibility.rules import estimate_required_psu_watts
from src.compatibility.validator import validate_build
from src.data.repository import ComponentRepository


def build_tools(repo: ComponentRepository) -> list:
    @tool
    def search_components(
        category: str,
        max_price: float | None = None,
        socket: str | None = None,
        form_factor: str | None = None,
        name_contains: str | None = None,
        min_total_ram_gb: int | None = None,
        min_capacity_gb: int | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Search the PC components dataset by category and filters."""
        return repo.search(
            category,
            max_price=max_price,
            socket=socket,
            form_factor=form_factor,
            name_contains=name_contains,
            min_total_ram_gb=min_total_ram_gb,
            min_capacity_gb=min_capacity_gb,
            limit=limit,
        )

    @tool
    def validate_pc_build(build_json: str, budget_usd: float | None = None, require_gpu: bool = False) -> list[dict[str, str]]:
        """Validate a PC build for compatibility issues."""
        import json

        build = json.loads(build_json)
        return validate_build(build, budget_usd=budget_usd, require_gpu=require_gpu)

    @tool
    def estimate_wattage(cpu_name: str, gpu_name: str | None = None) -> dict[str, int]:
        """Estimate required PSU wattage for selected CPU and optional GPU."""
        cpu = repo.get_by_name("cpu", cpu_name) or {}
        gpu = repo.get_by_name("video_card", gpu_name) if gpu_name else None
        required = estimate_required_psu_watts(cpu, gpu)
        return {"required_watts": required}

    return [search_components, validate_pc_build, estimate_wattage]
