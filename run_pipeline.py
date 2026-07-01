#!/usr/bin/env python3
"""CLI entrypoint for the full agent pipeline (LangGraph orchestrator).

Without --approve, the pipeline runs Requirements -> Risk -> Test Cases
and writes everything under /artifacts for review. Nothing is written to
/tests/webgoat unless --approve is passed, and even then only after you
have manually reviewed the generated stubs.

Usage:
    python run_pipeline.py sqli xss jwt
    python run_pipeline.py sqli xss jwt --approve
"""

from __future__ import annotations

import argparse
import sys

from agents.orchestrator import PipelineState, build_graph


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the full Requirements -> Risk -> Test Cases pipeline."
    )
    parser.add_argument(
        "modules", nargs="+", help="Module id(s) from config/webgoat_modules.yaml"
    )
    parser.add_argument(
        "--approve",
        action="store_true",
        help=(
            "Promote generated test stubs from artifacts/generated_tests into "
            "tests/webgoat. Only use this after reviewing the stubs and "
            "validating selectors against the live WebGoat DOM."
        ),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    graph = build_graph()

    initial_state: PipelineState = {
        "module_ids": args.modules,
        "approved": args.approve,
        "requirements_files": [],
        "risk_reports": [],
        "test_stub_files": [],
        "promoted_files": [],
        "errors": [],
    }

    final_state = graph.invoke(initial_state)

    if final_state["errors"]:
        print("\nPipeline stopped with errors:")
        for err in final_state["errors"]:
            print(f"  - {err}")
        return 1

    print("\nRequirements files:")
    for p in final_state["requirements_files"]:
        print(f"  - {p}")

    print("\nRisk reports:")
    for p in final_state["risk_reports"]:
        print(f"  - {p}")

    print("\nGenerated test stubs:")
    for p in final_state["test_stub_files"]:
        print(f"  - {p}")

    if final_state["promoted_files"]:
        print("\nPromoted to tests/webgoat:")
        for p in final_state["promoted_files"]:
            print(f"  - {p}")
    else:
        print(
            "\nNot promoted to tests/webgoat. Review artifacts/generated_tests/, "
            "validate selectors against the live WebGoat DOM, then rerun with --approve."
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
