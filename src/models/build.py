"""Pydantic models for user requirements and agent output."""

from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class UserRequirements(BaseModel):
    use_case: Literal["gaming", "office", "development", "general"] = "general"
    budget_usd: Optional[float] = None
    target_resolution: Optional[str] = None
    min_ram_gb: int = 8
    min_storage_gb: int = 256
    platform: Literal["amd", "intel", "any"] = "any"
    gpu_brand: Literal["nvidia", "amd", "any"] = "any"
    needs_discrete_gpu: Optional[bool] = None
    preferences: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    confidence: float = 1.0
    clarifications_needed: List[str] = Field(default_factory=list)


class BuildPlan(BaseModel):
    categories: List[str] = Field(default_factory=lambda: [
        "cpu", "motherboard", "memory", "storage", "power_supply", "case", "cpu_cooler", "os"
    ])
    budget_allocations: Dict[str, float] = Field(default_factory=dict)
    platform: str = "any"
    needs_gpu: bool = True
    notes: str = ""


class ComponentChoice(BaseModel):
    category: str
    name: str
    price: float
    rationale: str = ""
    raw: dict = Field(default_factory=dict)


class AgentResponse(BaseModel):
    components: List[ComponentChoice] = Field(default_factory=list)
    total_price: float = 0.0
    summary: str = ""
    feasible: bool = True
    clarifications: List[str] = Field(default_factory=list)
    validation_issues: List[str] = Field(default_factory=list)


class CritiqueResult(BaseModel):
    approved: bool
    issues: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    summary: str = ""
