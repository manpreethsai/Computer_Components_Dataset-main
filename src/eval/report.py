"""Generate AGENT_RUN_REPORT.md from evaluation results or a live CLI run."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _read_trace(trace_path: Path | str | None) -> str:
    if not trace_path:
        return ""
    path = Path(trace_path)
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def _architecture_sections() -> list[str]:
    return [
        "# Agent Run Report",
        "",
        "## Architecture Overview",
        "",
        "The PC configuration agent uses a LangGraph loop:",
        "gather requirements -> plan -> select components (tool-backed dataset search)",
        "-> validate (deterministic rules) -> self-critique -> present JSON response.",
        "",
        "LLM handles language understanding, planning, critique, and rationales.",
        "Python handles CSV search, compatibility validation, and budget math.",
        "",
        "```mermaid",
        "flowchart TD",
        "  message[--message] --> gather[GatherRequirements]",
        "  gather --> plan[PlanBuild]",
        "  plan --> select[SelectComponents]",
        "  select --> validate[ValidateBuild]",
        "  validate --> critique[SelfCritique]",
        "  critique --> json[JSON_Output]",
        "  feedback[--feedback] --> gather",
        "```",
        "",
        "## Design Trade-offs",
        "",
        "- Hybrid selection: LLM plans, Python picks from filtered CSV rows (prevents hallucinated parts).",
        "- Socket inference heuristics compensate for missing CPU socket column in dataset.",
        "- Mock LLM mode enables CI evaluation without API keys.",
        "",
    ]


def _trace_section(
    *,
    heading: str,
    source_label: str,
    message: str,
    feedback: str | None,
    trace_text: str,
    response: dict[str, Any] | None = None,
) -> list[str]:
    lines = [
        f"## {heading}",
        "",
        source_label,
        "",
        f"**Input (`--message`):** `{message}`",
        "",
    ]
    if feedback:
        lines.extend(
            [
                f"**Feedback (`--feedback`):** `{feedback}`",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "**Feedback (`--feedback`):** none",
                "",
            ]
        )

    if response is not None:
        feasible = response.get("feasible")
        total = response.get("total_price")
        summary = response.get("summary") or ""
        lines.extend(
            [
                f"**Result:** feasible={feasible}, total_price={total}",
                "",
                f"**Summary:** {summary}",
                "",
            ]
        )

    lines.extend(
        [
            "```json",
            trace_text[:12000] if trace_text else json.dumps({"note": "No trace available"}, indent=2),
            "```",
            "",
        ]
    )
    return lines


def write_report(
    output_path: Path,
    *,
    results: list[dict[str, Any]] | None = None,
    message: str | None = None,
    feedback: str | None = None,
    trace_path: Path | str | None = None,
    response: dict[str, Any] | None = None,
) -> None:
    """Write AGENT_RUN_REPORT.md from eval results and/or the latest CLI run."""
    lines = _architecture_sections()

    if results is not None:
        passed = sum(1 for r in results if r["passed"])
        lines.extend(
            [
                "## Evaluation Results",
                "",
                f"Passed {passed}/{len(results)} scenarios.",
                "",
                "| Scenario | Passed | Checks |",
                "|---|---|---|",
            ]
        )
        for result in results:
            checks = ", ".join(f"{k}={v}" for k, v in result["checks"].items())
            lines.append(f"| {result['name']} | {result['passed']} | {checks} |")
        lines.append("")

    if message is not None:
        lines.extend(
            _trace_section(
                heading="Latest Agent Trace",
                source_label="This trace belongs to the most recent `--message` run.",
                message=message,
                feedback=feedback,
                trace_text=_read_trace(trace_path),
                response=response,
            )
        )
    elif results:
        sample = results[0]
        lines.extend(
            _trace_section(
                heading="Sample Agent Trace",
                source_label=f"This trace belongs to scenario **`{sample.get('name', '')}`**.",
                message=sample.get("message", ""),
                feedback=sample.get("feedback"),
                trace_text=_read_trace(sample.get("trace_path")),
            )
        )
    else:
        lines.extend(
            [
                "## Latest Agent Trace",
                "",
                "```json",
                json.dumps({"note": "No trace available"}, indent=2),
                "```",
                "",
            ]
        )

    output_path.write_text("\n".join(lines), encoding="utf-8")
