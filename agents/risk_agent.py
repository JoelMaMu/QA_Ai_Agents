"""Risk Agent: scores each WebGoat module with an LLM-estimated CVSS v3.1 vector.

The LLM only chooses the eight qualitative CVSS base metrics (attack
vector, complexity, privileges, etc.) — it never outputs the numeric
score itself. The score is always computed deterministically in Python
from the official CVSS v3.1 formula, so a model arithmetic slip can never
silently produce a wrong number.
"""

from __future__ import annotations

import json
from pathlib import Path

from agents.base_agent import BaseAgent
from agents.modules_config import load_modules, select_modules

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROMPT_PATH = PROJECT_ROOT / "prompts" / "risk_agent_system.txt"
OUTPUT_DIR = PROJECT_ROOT / "artifacts" / "risk_reports"

# CVSS v3.1 base metric weights, per the official specification.
_AV = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}
_AC = {"L": 0.77, "H": 0.44}
_PR_SCOPE_UNCHANGED = {"N": 0.85, "L": 0.62, "H": 0.27}
_PR_SCOPE_CHANGED = {"N": 0.85, "L": 0.68, "H": 0.5}
_UI = {"N": 0.85, "R": 0.62}
_CIA = {"N": 0.0, "L": 0.22, "H": 0.56}


def _round_up_to_1_decimal(value: float) -> float:
    """Official CVSS "Roundup" function: smallest 1-decimal number >= value."""
    int_value = int(round(value * 100000))
    if int_value % 10000 == 0:
        return int_value / 100000.0
    return (int_value // 10000 + 1) / 10.0


def compute_cvss_base_score(vector: str) -> float:
    parts = dict(pair.split(":") for pair in vector.split("/"))
    scope_changed = parts["S"] == "C"
    pr_table = _PR_SCOPE_CHANGED if scope_changed else _PR_SCOPE_UNCHANGED

    iss = 1 - (1 - _CIA[parts["C"]]) * (1 - _CIA[parts["I"]]) * (1 - _CIA[parts["A"]])
    if iss <= 0:
        return 0.0

    if scope_changed:
        impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
    else:
        impact = 6.42 * iss

    if impact <= 0:
        return 0.0

    exploitability = (
        8.22
        * _AV[parts["AV"]]
        * _AC[parts["AC"]]
        * pr_table[parts["PR"]]
        * _UI[parts["UI"]]
    )

    if scope_changed:
        base = min(1.08 * (impact + exploitability), 10.0)
    else:
        base = min(impact + exploitability, 10.0)
    return _round_up_to_1_decimal(base)


def severity_label(score: float) -> str:
    if score == 0.0:
        return "none"
    if score < 4.0:
        return "low"
    if score < 7.0:
        return "medium"
    if score < 9.0:
        return "high"
    return "critical"


class RiskAgent(BaseAgent):
    """Generates a CVSS v3.1-based risk report (JSON) for selected WebGoat modules."""

    @property
    def agent_name(self) -> str:
        return "RiskAgent"

    def build_user_message(self, module: dict) -> str:
        return (
            f"Module id: {module['id']}\n"
            f"Module name: {module['name']}\n"
            f"OWASP category: {module['owasp_category']}\n"
            f"Declared risk level: {module['risk_level']}\n"
            f"Description: {module['description'].strip()}\n"
        )

    def score_module(self, module: dict, output_dir: Path = OUTPUT_DIR) -> Path:
        self.logger.info("Scoring module '%s' (%s)", module["id"], module["name"])
        system_prompt = self.load_prompt(PROMPT_PATH)
        user_message = self.build_user_message(module)
        raw_response = self.call_model(system_prompt, user_message)

        try:
            estimate = json.loads(raw_response)
            cvss_score = compute_cvss_base_score(estimate["cvss_vector"])
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            self.logger.error(
                "Module '%s': could not parse risk estimate: %s", module["id"], exc
            )
            raise

        report = {
            "module_id": module["id"],
            "module_name": module["name"],
            "owasp_category": module["owasp_category"],
            "declared_risk_level": module["risk_level"],
            "cvss_vector": estimate["cvss_vector"],
            "cvss_base_score": cvss_score,
            "severity": severity_label(cvss_score),
            "justification": estimate.get("justification", ""),
        }

        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{module['id']}.json"
        output_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

        self.logger.info(
            "Module '%s': CVSS %.1f (%s) -> %s",
            module["id"],
            cvss_score,
            report["severity"],
            output_path,
        )
        return output_path

    def run(self, module_ids: list[str], output_dir: Path = OUTPUT_DIR) -> list[Path]:
        modules = select_modules(load_modules(), module_ids)
        generated: list[Path] = []
        for module in modules:
            try:
                generated.append(self.score_module(module, output_dir))
            except Exception:
                self.logger.exception("Module '%s': failed to score risk", module["id"])
                raise
        return generated
