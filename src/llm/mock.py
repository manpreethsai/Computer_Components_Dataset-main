"""Rule-based mock LLM for offline evaluation."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class MockChatModel(BaseChatModel):
  @property
  def _llm_type(self) -> str:
    return "mock"

  def _generate(self, messages: list[BaseMessage], stop: list[str] | None = None, **kwargs: Any) -> ChatResult:
    text = messages[-1].content if messages else ""
    payload = self._mock_response(str(text))
    return ChatResult(generations=[ChatGeneration(message=AIMessage(content=json.dumps(payload)))])

  def _mock_response(self, prompt: str) -> dict[str, Any]:
    lower = prompt.lower()
    if "create a pc build plan" in lower or '"categories"' in lower and "budget_allocations" in lower:
      needs_gpu = "gaming" in lower or "1440p" in lower or "1080p" in lower
      return {
        "categories": ["cpu", "motherboard", "memory", "storage", "video_card", "power_supply", "case", "cpu_cooler", "os"]
        if needs_gpu
        else ["cpu", "motherboard", "memory", "storage", "power_supply", "case", "cpu_cooler", "os"],
        "budget_allocations": {},
        "platform": "any",
        "needs_gpu": needs_gpu,
        "notes": "mock plan",
      }
    if "extract pc build requirements" in lower or "clarifications_needed" in lower:
      budget = 1000.0
      for token in lower.replace(",", "").split():
        if token.startswith("$"):
          try:
            budget = float(token[1:])
          except ValueError:
            pass
        elif token.replace(".", "", 1).isdigit() and float(token) >= 200:
          budget = float(token)
      use_case = "gaming" if "gaming" in lower or "1440p" in lower or "1080p" in lower else "office"
      if "development" in lower or "dev" in lower or "32gb" in lower:
        use_case = "development"
      return {
        "use_case": use_case,
        "budget_usd": budget,
        "min_ram_gb": 32 if "32gb" in lower else 16 if "16gb" in lower else 8,
        "min_storage_gb": 1000 if "1tb" in lower or "storage" in lower else 256,
        "platform": "intel" if "intel" in lower or "no amd" in lower else "amd" if "amd" in lower else "any",
        "gpu_brand": "nvidia" if "nvidia" in lower else "any",
        "needs_discrete_gpu": use_case == "gaming",
        "preferences": [],
        "constraints": [],
        "confidence": 0.9,
        "clarifications_needed": [],
      }
    if "review this pc build" in lower or "approved" in lower and "validation issues" in lower:
      return {"approved": True, "issues": [], "suggestions": [], "summary": "Build looks acceptable for mock mode."}
    if "apply user feedback" in lower:
      return {"budget_delta": -100 if "cheaper" in lower else 0, "min_storage_gb": 1000 if "storage" in lower or "ssd" in lower else None}
    return {"summary": "mock response"}
