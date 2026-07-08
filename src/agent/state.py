"""Agent state for LangGraph."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict

from src.models.build import AgentResponse, BuildPlan, CritiqueResult, UserRequirements


class AgentState(TypedDict, total=False):
    message: str
    feedback: Optional[str]
    requirements: UserRequirements
    plan: BuildPlan
    build: Dict[str, Dict[str, Any]]
    issues: List[Dict[str, str]]
    critique: CritiqueResult
    response: AgentResponse
    trace_steps: List[Dict[str, Any]]
    iteration: int
