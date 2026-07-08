#!/usr/bin/env python3
"""PC Configuration Agent CLI."""

from __future__ import annotations

import argparse
import json
import sys

from src.agent.service import PCConfigAgent
from src.config import get_settings
from src.eval.report import write_report
from src.eval.runner import run_evaluations


def main() -> int:
    parser = argparse.ArgumentParser(description="GenAI PC Configuration Agent")
    parser.add_argument("--message", type=str, help="Natural-language PC requirements")
    parser.add_argument("--feedback", type=str, help="Feedback to revise the build")
    parser.add_argument("--evaluate", action="store_true", help="Run evaluation scenarios")
    parser.add_argument("--mock", action="store_true", help="Use mock LLM (no API key required)")
    args = parser.parse_args()

    report_path = get_settings().logs_dir.parent / "AGENT_RUN_REPORT.md"

    if args.evaluate:
        results = run_evaluations(mock=args.mock)
        for result in results:
            status = "PASS" if result["passed"] else "FAIL"
            print(f"{status} {result['name']}: {result['checks']}")
        write_report(report_path, results=results)
        print("Wrote AGENT_RUN_REPORT.md")
        return 0 if all(r["passed"] for r in results) else 1

    if not args.message:
        parser.error("--message is required unless --evaluate is used")
    if args.feedback and not args.message:
        parser.error("--feedback requires --message")

    settings = get_settings(mock_llm=args.mock)
    agent = PCConfigAgent(settings)
    try:
        response, logger = agent.run(args.message, args.feedback)
    except ValueError as exc:
        print(json.dumps({"feasible": False, "summary": str(exc), "components": []}, indent=2))
        return 1
    except Exception as exc:
        print(
            json.dumps(
                {
                    "feasible": False,
                    "summary": f"Agent error: {exc}",
                    "components": [],
                },
                indent=2,
            )
        )
        return 1

    print(json.dumps(response.model_dump(), indent=2))
    print(f"Trace saved to {logger.trace_path}", file=sys.stderr)
    write_report(
        report_path,
        message=args.message,
        feedback=args.feedback,
        trace_path=logger.trace_path,
        response=response.model_dump(),
    )
    print("Wrote AGENT_RUN_REPORT.md", file=sys.stderr)
    return 0 if response.feasible else 1


if __name__ == "__main__":
    raise SystemExit(main())
