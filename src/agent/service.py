"""PC configuration agent orchestration."""

from __future__ import annotations

import re
import uuid
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph

from src.agent.builder import BuildSelector
from src.agent.state import AgentState
from src.compatibility.validator import IssueCode
from src.config import Settings, get_settings
from src.data.loader import load_all_components
from src.data.repository import ComponentRepository
from src.guardrails.input import validate_message
from src.llm.factory import create_llm
from src.llm.retry import parse_json_content, with_retries
from src.models.build import AgentResponse, BuildPlan, CritiqueResult, UserRequirements
from src.observability.logger import TraceLogger
from src.prompts.system import CRITIQUE_PROMPT, FEEDBACK_PROMPT, PLAN_PROMPT, REQUIREMENTS_PROMPT, SYSTEM_PROMPT


class PCConfigAgent:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        frames = load_all_components(self.settings.data_dir)
        self.repo = ComponentRepository(frames)
        self.selector = BuildSelector(self.repo)
        self.llm = create_llm(self.settings)
        self.graph = self._build_graph()

    def run(self, message: str, feedback: str | None = None) -> tuple[AgentResponse, TraceLogger]:
        validate_message(message)
        if feedback:
            validate_message(feedback)
        session_id = uuid.uuid4().hex[:8]
        logger = TraceLogger(self.settings.logs_dir, session_id)
        state: AgentState = {
            "message": message,
            "feedback": feedback,
            "trace_steps": [],
            "iteration": 0,
        }
        final_state = self.graph.invoke(state)
        response = final_state.get("response") or AgentResponse(feasible=False, summary="Agent failed to produce a response.")
        for step in final_state.get("trace_steps", []):
            logger.log_step(step)
        logger.save()
        return response, logger

    def _build_graph(self):
        graph = StateGraph(AgentState)
        graph.add_node("gather", self._gather_requirements)
        graph.add_node("plan", self._plan_build)
        graph.add_node("select", self._select_components)
        graph.add_node("validate", self._validate_build)
        graph.add_node("critique", self._critique_build)
        graph.add_node("present", self._present_build)

        graph.set_entry_point("gather")
        graph.add_conditional_edges("gather", self._after_gather, {"plan": "plan", "end": "present"})
        graph.add_edge("plan", "select")
        graph.add_edge("select", "validate")
        graph.add_conditional_edges("validate", self._after_validate, {"critique": "critique", "select": "select"})
        graph.add_conditional_edges("critique", self._after_critique, {"select": "select", "present": "present"})
        graph.add_edge("present", END)
        return graph.compile()

    def _log(self, state: AgentState, step: str, detail: dict[str, Any]) -> list[dict[str, Any]]:
        steps = list(state.get("trace_steps", []))
        steps.append({"step": step, **detail})
        return steps

    def _llm_json(self, prompt: str) -> dict[str, Any]:
        def call():
            result = self.llm.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
            return parse_json_content(str(result.content))

        return with_retries(call, max_attempts=self.settings.llm_max_retries)

    def _gather_requirements(self, state: AgentState) -> AgentState:
        message = state["message"]
        if state.get("feedback"):
            message = f"{message}\nFeedback: {state['feedback']}"
        data = self._llm_json(REQUIREMENTS_PROMPT.format(message=message))
        if state.get("feedback"):
            fb = self._llm_json(
                FEEDBACK_PROMPT.format(requirements=data, feedback=state["feedback"])
            )
            data.update({k: v for k, v in fb.items() if v is not None})
        requirements = UserRequirements.model_validate(data)
        if requirements.budget_usd is None:
            requirements.budget_usd = self._extract_budget(state["message"])
        lower_msg = state["message"].lower()
        if "4k" in lower_msg and requirements.budget_usd and requirements.budget_usd < 900:
            requirements.constraints.append("infeasible_4k_budget")
        if "gaming" in lower_msg or "1080p" in lower_msg or "1440p" in lower_msg:
            requirements.use_case = "gaming"
            requirements.needs_discrete_gpu = True
        if "office" in lower_msg or "school" in lower_msg or "browsing" in lower_msg:
            requirements.use_case = "office"
            requirements.needs_discrete_gpu = False
        if "development" in lower_msg or "dev " in lower_msg or "32gb" in lower_msg:
            requirements.use_case = "development"
        if requirements.budget_usd is None or requirements.use_case == "general":
            requirements.confidence = min(requirements.confidence, 0.5)
            if not requirements.clarifications_needed:
                requirements.clarifications_needed = [
                    q
                    for q in [
                        "What is your total budget in USD?" if requirements.budget_usd is None else None,
                        "What is the primary use case (gaming, office, development)?" if requirements.use_case == "general" else None,
                    ]
                    if q
                ]
        state["requirements"] = requirements
        state["trace_steps"] = self._log(state, "gather", {"requirements": requirements.model_dump()})
        if requirements.clarifications_needed and (requirements.budget_usd is None or requirements.use_case == "general"):
            state["response"] = AgentResponse(
                feasible=False,
                summary="Need more information before building.",
                clarifications=requirements.clarifications_needed,
            )
            state["trace_steps"] = self._log(state, "clarify", {"questions": requirements.clarifications_needed})
        return state

    def _after_gather(self, state: AgentState) -> str:
        if state.get("response"):
            return "end"
        return "plan"

    def _plan_build(self, state: AgentState) -> AgentState:
        req = state["requirements"]
        data = self._llm_json(PLAN_PROMPT.format(requirements=req.model_dump_json()))
        plan = BuildPlan.model_validate(data)
        if req.use_case == "office":
            plan.needs_gpu = False
        if req.needs_discrete_gpu is True or req.use_case == "gaming":
            plan.needs_gpu = True
        state["plan"] = plan
        state["trace_steps"] = self._log(state, "plan", {"plan": plan.model_dump()})
        return state

    def _select_components(self, state: AgentState) -> AgentState:
        req = state["requirements"]
        plan = state["plan"]
        build = self.selector.select_build(req, plan)
        state["build"] = build
        state["trace_steps"] = self._log(
            state,
            "select",
            {"tool": "search_components", "categories": list(build.keys())},
        )
        return state

    def _validate_build(self, state: AgentState) -> AgentState:
        req = state["requirements"]
        build = state.get("build", {})
        issues = self.selector.validate(build, req)
        if issues:
            build = self.selector.try_fix_build(build, issues, req.budget_usd)
            issues = self.selector.validate(build, req)
        state["build"] = build
        state["issues"] = issues
        state["iteration"] = state.get("iteration", 0) + 1
        state["trace_steps"] = self._log(state, "validate", {"issues": issues, "iteration": state["iteration"]})
        return state

    def _after_validate(self, state: AgentState) -> str:
        issues = state.get("issues", [])
        critical = [i for i in issues if i["code"] in {IssueCode.SOCKET_MISMATCH, IssueCode.PSU_UNDERSIZED, IssueCode.BUDGET_EXCEEDED}]
        if critical and state.get("iteration", 0) < 3:
            return "select"
        return "critique"

    def _critique_build(self, state: AgentState) -> AgentState:
        build = state.get("build", {})
        issues = state.get("issues", [])
        data = self._llm_json(
            CRITIQUE_PROMPT.format(build=build, issues=issues)
        )
        critique = CritiqueResult.model_validate(data)
        state["critique"] = critique
        state["trace_steps"] = self._log(state, "critique", {"critique": critique.model_dump()})
        return state

    def _after_critique(self, state: AgentState) -> str:
        critique = state.get("critique")
        if critique and not critique.approved and state.get("iteration", 0) < 3:
            return "select"
        return "present"

    def _present_build(self, state: AgentState) -> AgentState:
        if state.get("response"):
            return state
        req = state.get("requirements")
        if req and "infeasible_4k_budget" in req.constraints:
            state["response"] = AgentResponse(
                feasible=False,
                summary="4K gaming at this budget is infeasible with the dataset. Consider raising budget to at least $900 or targeting 1080p.",
                clarifications=["Would you like to increase budget or lower the performance target?"],
            )
            state["trace_steps"] = self._log(state, "present", {"response": state["response"].model_dump()})
            return state
        build = state.get("build", {})
        issues = state.get("issues", [])
        components = self.selector.to_component_choices(build)
        total = sum(c.price for c in components)
        feasible = len(components) >= 6 and not any(
            i["code"]
            in {
                IssueCode.SOCKET_MISMATCH,
                IssueCode.FORM_FACTOR_MISMATCH,
                IssueCode.RAM_EXCEEDS_SLOTS,
                IssueCode.RAM_EXCEEDS_MAX,
                IssueCode.PSU_UNDERSIZED,
                IssueCode.MISSING_COMPONENT,
            }
            for i in issues
        )
        if req and req.budget_usd and total > req.budget_usd:
            feasible = False
        critique = state.get("critique")
        summary = (critique.summary if critique else "") or (
            f"Configured a {req.use_case if req else 'general'} PC with {len(components)} core components totaling ${total:.2f}."
        )
        state["response"] = AgentResponse(
            components=components,
            total_price=round(total, 2),
            summary=summary,
            feasible=feasible,
            validation_issues=[i["message"] for i in issues],
        )
        state["trace_steps"] = self._log(state, "present", {"response": state["response"].model_dump()})
        return state

    @staticmethod
    def _extract_budget(message: str) -> float | None:
        match = re.search(r"\$?\s*(\d{3,5})", message.replace(",", ""))
        if match:
            return float(match.group(1))
        return None
