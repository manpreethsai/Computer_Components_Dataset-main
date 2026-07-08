"""Deterministic component selection from repository."""

from __future__ import annotations

from typing import Any

from src.compatibility.rules import case_supports_motherboard, estimate_required_psu_watts
from src.compatibility.socket_map import infer_socket
from src.compatibility.validator import validate_build
from src.data.repository import ComponentRepository
from src.models.build import BuildPlan, ComponentChoice, UserRequirements


class BuildSelector:
    def __init__(self, repo: ComponentRepository):
        self.repo = repo

    def select_build(self, requirements: UserRequirements, plan: BuildPlan) -> dict[str, dict[str, Any]]:
        budget = requirements.budget_usd or 1200.0
        allocations = plan.budget_allocations or self._default_allocations(plan.needs_gpu)
        build: dict[str, dict[str, Any]] = {}

        cpu_budget = budget * allocations.get("cpu", 0.2)
        cpu_candidates = self.repo.search(
            "cpu",
            max_price=cpu_budget,
            name_contains="Intel" if requirements.platform == "intel" else "AMD" if requirements.platform == "amd" else None,
            sort_by="core_count",
            ascending=False,
            limit=20,
        )
        if not cpu_candidates:
            cpu_candidates = self.repo.search("cpu", max_price=cpu_budget, limit=20)
        cpu = cpu_candidates[0] if cpu_candidates else {}
        build["cpu"] = cpu
        spent = cpu.get("price", 0)

        socket = infer_socket(cpu) if cpu else None
        mb_budget = budget * allocations.get("motherboard", 0.12)
        mb_candidates = self.repo.search("motherboard", max_price=mb_budget, socket=socket, limit=20)
        if not mb_candidates:
            mb_candidates = self.repo.search("motherboard", max_price=mb_budget, limit=20)
        motherboard = mb_candidates[0] if mb_candidates else {}
        build["motherboard"] = motherboard
        spent += motherboard.get("price", 0)

        mem_budget = budget * allocations.get("memory", 0.08)
        memory_candidates = self.repo.search(
            "memory",
            max_price=mem_budget,
            min_total_ram_gb=requirements.min_ram_gb,
            limit=20,
        )
        memory = memory_candidates[0] if memory_candidates else {}
        build["memory"] = memory
        spent += memory.get("price", 0)

        storage_budget = budget * allocations.get("storage", 0.08)
        storage_candidates = self.repo.search(
            "storage",
            max_price=storage_budget,
            min_capacity_gb=requirements.min_storage_gb,
            limit=20,
        )
        storage = storage_candidates[0] if storage_candidates else {}
        build["storage"] = storage
        spent += storage.get("price", 0)

        gpu = {}
        if plan.needs_gpu and requirements.needs_discrete_gpu is not False:
            gpu_budget = budget * allocations.get("video_card", 0.35)
            gpu_candidates = self.repo.search(
                "video_card",
                max_price=gpu_budget,
                name_contains="GeForce" if requirements.gpu_brand == "nvidia" else "Radeon" if requirements.gpu_brand == "amd" else None,
                sort_by="price",
                ascending=False,
                limit=20,
            )
            if not gpu_candidates:
                gpu_candidates = self.repo.search("video_card", max_price=gpu_budget, limit=20)
            gpu = gpu_candidates[0] if gpu_candidates else {}
            if gpu:
                build["video_card"] = gpu
                spent += gpu.get("price", 0)

        psu_budget = budget * allocations.get("power_supply", 0.1)
        required_watts = estimate_required_psu_watts(cpu, gpu or None) if cpu else 550
        psu_candidates = self.repo.search("power_supply", max_price=psu_budget, limit=50)
        psu_candidates = [p for p in psu_candidates if int(float(p.get("wattage") or 0)) >= required_watts]
        if not psu_candidates:
            psu_candidates = self.repo.search("power_supply", max_price=psu_budget * 1.2, limit=20)
        psu = psu_candidates[0] if psu_candidates else {}
        build["power_supply"] = psu
        spent += psu.get("price", 0)

        case_budget = budget * allocations.get("case", 0.07)
        mb_ff = str(motherboard.get("form_factor", ""))
        case_candidates = self.repo.search("case", max_price=case_budget, limit=30)
        case_candidates = [c for c in case_candidates if case_supports_motherboard(str(c.get("type", "")), mb_ff)]
        if not case_candidates:
            case_candidates = self.repo.search("case", max_price=case_budget * 1.5, limit=30)
            case_candidates = [c for c in case_candidates if case_supports_motherboard(str(c.get("type", "")), mb_ff)]
        case = case_candidates[0] if case_candidates else {}
        build["case"] = case
        spent += case.get("price", 0)

        cooler_budget = budget * allocations.get("cpu_cooler", 0.05)
        cooler_candidates = self.repo.search("cpu_cooler", max_price=cooler_budget, limit=20)
        cooler = cooler_candidates[0] if cooler_candidates else {}
        build["cpu_cooler"] = cooler
        spent += cooler.get("price", 0)

        remaining = max(budget - spent, 50)
        os_candidates = self.repo.search("os", max_price=remaining, limit=10)
        os_item = os_candidates[0] if os_candidates else {}
        build["os"] = os_item

        return build

    def _default_allocations(self, needs_gpu: bool) -> dict[str, float]:
        if needs_gpu:
            return {
                "cpu": 0.18,
                "motherboard": 0.12,
                "memory": 0.08,
                "storage": 0.08,
                "video_card": 0.35,
                "power_supply": 0.1,
                "case": 0.05,
                "cpu_cooler": 0.04,
            }
        return {
            "cpu": 0.25,
            "motherboard": 0.15,
            "memory": 0.12,
            "storage": 0.15,
            "power_supply": 0.12,
            "case": 0.1,
            "cpu_cooler": 0.06,
        }

    def to_component_choices(self, build: dict[str, dict[str, Any]]) -> list[ComponentChoice]:
        choices: list[ComponentChoice] = []
        for category, item in build.items():
            if not item:
                continue
            choices.append(
                ComponentChoice(
                    category=category,
                    name=str(item.get("name", "unknown")),
                    price=float(item.get("price") or 0),
                    rationale=f"Selected {category} from dataset based on requirements and budget.",
                    raw=item,
                )
            )
        return choices

    def try_fix_build(self, build: dict[str, dict[str, Any]], issues: list[dict[str, str]], budget: float | None) -> dict[str, dict[str, Any]]:
        codes = {i["code"] for i in issues}
        fixed = dict(build)
        if "BUDGET_EXCEEDED" in codes and budget:
            for cat in ["video_card", "cpu", "motherboard"]:
                if cat in fixed and fixed[cat]:
                    current_price = float(fixed[cat].get("price") or 0)
                    cheaper = self.repo.search(cat, max_price=current_price * 0.75, limit=1)
                    if cheaper:
                        fixed[cat] = cheaper[0]
        if "PSU_UNDERSIZED" in codes:
            psu = fixed.get("power_supply", {})
            required = estimate_required_psu_watts(fixed.get("cpu", {}), fixed.get("video_card"))
            better = self.repo.search("power_supply", max_price=float(psu.get("price") or 0) + 100, limit=30)
            better = [p for p in better if int(float(p.get("wattage") or 0)) >= required]
            if better:
                fixed["power_supply"] = better[0]
        return fixed

    def validate(self, build: dict[str, dict[str, Any]], requirements: UserRequirements) -> list[dict[str, str]]:
        return validate_build(
            build,
            budget_usd=requirements.budget_usd,
            require_gpu=bool(requirements.needs_discrete_gpu),
        )
