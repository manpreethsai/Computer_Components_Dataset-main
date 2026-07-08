SYSTEM_PROMPT = """You are a PC configuration agent. You gather requirements, plan builds, and explain trade-offs.
Always ground component choices in dataset search results. Never invent part names.
Respond with valid JSON when asked for structured output."""

REQUIREMENTS_PROMPT = """Extract PC build requirements from the user message.
Return JSON with keys:
use_case (gaming|office|development|general), budget_usd (number or null),
min_ram_gb, min_storage_gb, platform (amd|intel|any), gpu_brand (nvidia|amd|any),
needs_discrete_gpu (bool), preferences (list), constraints (list), confidence (0-1),
clarifications_needed (list of questions if budget or use_case unclear).

User message:
{message}
"""

PLAN_PROMPT = """Create a PC build plan as JSON with keys:
categories (list), budget_allocations (object category->percent), platform, needs_gpu (bool), notes.

Requirements:
{requirements}
"""

CRITIQUE_PROMPT = """Review this PC build and validation issues. Return JSON:
approved (bool), issues (list), suggestions (list), summary (str).

Build:
{build}

Validation issues:
{issues}
"""

FEEDBACK_PROMPT = """Apply user feedback to requirements/build constraints. Return JSON with updated fields only.
Original requirements: {requirements}
Feedback: {feedback}
"""
