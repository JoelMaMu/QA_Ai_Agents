"""LangGraph orchestrator: chains Requirements -> Risk -> Test Cases.

The graph itself only ever writes to /artifacts. Promoting reviewed test
stubs into the executable suite under /tests/webgoat is a separate,
explicit step gated by human approval (the --approve CLI flag in
run_pipeline.py): without it, the graph stops after generating artifacts
for review and never touches /tests/webgoat.

Rerunning a single agent without the whole chain does not go through this
graph at all — use the agent's own standalone script instead
(run_requirements.py, run_risk.py, run_testcases.py). See DECISIONS.md
(Etape 4, Decision 17) for why that's deliberate rather than missing.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from agents.logging_utils import get_logger
from agents.requirements_agent import RequirementsAgent
from agents.risk_agent import RiskAgent
from agents.testcase_agent import TestCaseAgent

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APPROVED_TESTS_DIR = PROJECT_ROOT / "tests" / "webgoat"

logger = get_logger("Orchestrator")


class PipelineState(TypedDict):
    module_ids: list[str]
    approved: bool
    requirements_files: list[str]
    risk_reports: list[str]
    test_stub_files: list[str]
    promoted_files: list[str]
    errors: list[str]


def requirements_node(state: PipelineState) -> dict:
    logger.info("Step 1/3 - RequirementsAgent for modules: %s", state["module_ids"])
    try:
        paths = RequirementsAgent().run(state["module_ids"])
        return {"requirements_files": [str(p) for p in paths]}
    except Exception as exc:
        logger.error("RequirementsAgent failed: %s", exc)
        return {"errors": state["errors"] + [f"requirements: {exc}"]}


def risk_node(state: PipelineState) -> dict:
    if state["errors"]:
        logger.warning("Skipping RiskAgent: a previous step already failed")
        return {}
    logger.info("Step 2/3 - RiskAgent for modules: %s", state["module_ids"])
    try:
        paths = RiskAgent().run(state["module_ids"])
        return {"risk_reports": [str(p) for p in paths]}
    except Exception as exc:
        logger.error("RiskAgent failed: %s", exc)
        return {"errors": state["errors"] + [f"risk: {exc}"]}


def testcase_node(state: PipelineState) -> dict:
    if state["errors"]:
        logger.warning("Skipping TestCaseAgent: a previous step already failed")
        return {}
    logger.info("Step 3/3 - TestCaseAgent for modules: %s", state["module_ids"])
    try:
        paths = TestCaseAgent().run(state["module_ids"])
        return {"test_stub_files": [str(p) for p in paths]}
    except Exception as exc:
        logger.error("TestCaseAgent failed: %s", exc)
        return {"errors": state["errors"] + [f"testcase: {exc}"]}


def approval_gate(state: PipelineState) -> str:
    if state["errors"]:
        return "halt"
    if state["approved"]:
        return "promote"
    return "halt"


def promote_node(state: PipelineState) -> dict:
    """Copy reviewed test stubs into /tests/webgoat. Only reached when --approve was set."""
    APPROVED_TESTS_DIR.mkdir(parents=True, exist_ok=True)
    promoted: list[str] = []
    for src_str in state["test_stub_files"]:
        src = Path(src_str)
        dest = APPROVED_TESTS_DIR / src.name
        shutil.copyfile(src, dest)
        promoted.append(str(dest))
        logger.info("Promoted %s -> %s", src, dest)
    return {"promoted_files": promoted}


def build_graph():
    graph = StateGraph(PipelineState)
    graph.add_node("requirements", requirements_node)
    graph.add_node("risk", risk_node)
    graph.add_node("testcase", testcase_node)
    graph.add_node("promote", promote_node)

    graph.add_edge(START, "requirements")
    graph.add_edge("requirements", "risk")
    graph.add_edge("risk", "testcase")
    graph.add_conditional_edges(
        "testcase", approval_gate, {"promote": "promote", "halt": END}
    )
    graph.add_edge("promote", END)

    return graph.compile()
