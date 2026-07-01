#!/usr/bin/env python3
"""CLI entrypoint to run the Requirements Agent in isolation.

Usage:
    python run_requirements.py sqli xss jwt
"""

from __future__ import annotations

import argparse
import sys

from agents.requirements_agent import RequirementsAgent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate Gherkin requirement files for one or more WebGoat modules."
    )
    parser.add_argument(
        "modules",
        nargs="+",
        help="Module id(s) from config/webgoat_modules.yaml (e.g. sqli xss jwt)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        agent = RequirementsAgent()
        generated = agent.run(args.modules)
    except Exception as exc:
        print(f"Run failed: {exc}", file=sys.stderr)
        return 1

    print("\nGenerated files:")
    for path in generated:
        print(f"  - {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
