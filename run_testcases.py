#!/usr/bin/env python3
"""CLI entrypoint to run the Test Cases Agent in isolation.

Requires a .feature file already produced by the Requirements Agent for
each module (artifacts/requirements/<module>.feature).

Usage:
    python run_testcases.py sqli xss jwt
"""

from __future__ import annotations

import argparse
import sys

from agents.testcase_agent import TestCaseAgent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate Playwright/pytest stub files from existing .feature requirements."
    )
    parser.add_argument(
        "modules",
        nargs="+",
        help="Module id(s) with an existing artifacts/requirements/<id>.feature file",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    agent = TestCaseAgent()

    try:
        generated = agent.run(args.modules)
    except Exception as exc:
        agent.logger.error("Run failed: %s", exc)
        return 1

    print("\nGenerated test stub files:")
    for path in generated:
        print(f"  - {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
