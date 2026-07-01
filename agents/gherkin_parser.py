"""Minimal Gherkin parser for the .feature files produced by the Requirements Agent.

This intentionally only supports the subset of Gherkin syntax this
project's own prompts produce: a single ``Feature:`` block, an optional
``Background:`` block of shared setup steps, followed by tagged
``Scenario:`` blocks made of Given/When/Then/And/But steps. Comment lines
(starting with ``#``) are ignored anywhere. It is not a general-purpose
Gherkin parser, and does not need to be one — the only producer of
.feature files in this pipeline is RequirementsAgent, whose system prompt
fixes the grammar (see prompts/requirements_agent_system.txt).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

STEP_KEYWORDS = ("Given", "When", "Then", "And", "But")


@dataclass
class Scenario:
    name: str
    tags: list[str]
    steps: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Feature:
    name: str
    description: str
    background_steps: list[tuple[str, str]]
    scenarios: list[Scenario]


def parse_feature_file(path: Path) -> Feature:
    lines = Path(path).read_text(encoding="utf-8").splitlines()

    feature_name = ""
    description_lines: list[str] = []
    background_steps: list[tuple[str, str]] = []
    scenarios: list[Scenario] = []

    pending_tags: list[str] = []
    current: Scenario | None = None
    section = "header"  # "header" -> "background" -> "scenario"

    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        if line.startswith("Feature:"):
            feature_name = line[len("Feature:"):].strip()
            section = "header"
            continue

        if line.startswith("Background:"):
            section = "background"
            continue

        if line.startswith("@"):
            pending_tags = line.split()
            continue

        if line.startswith("Scenario:") or line.startswith("Scenario Outline:"):
            if current is not None:
                scenarios.append(current)
            name = line.split(":", 1)[1].strip()
            current = Scenario(name=name, tags=pending_tags)
            pending_tags = []
            section = "scenario"
            continue

        if line.startswith(STEP_KEYWORDS):
            keyword, _, text = line.partition(" ")
            step = (keyword, text.strip())
            if section == "background":
                background_steps.append(step)
            elif section == "scenario" and current is not None:
                current.steps.append(step)
            continue

        if section == "header":
            description_lines.append(line)

    if current is not None:
        scenarios.append(current)

    if not feature_name or not scenarios:
        raise ValueError(f"Could not parse a valid Feature with scenarios from {path}")

    return Feature(
        name=feature_name,
        description=" ".join(description_lines),
        background_steps=background_steps,
        scenarios=scenarios,
    )
