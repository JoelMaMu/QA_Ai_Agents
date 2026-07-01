"""Requirements Agent: turns WebGoat module definitions into Gherkin feature files."""

from __future__ import annotations

from pathlib import Path

from agents.base_agent import BaseAgent
from agents.modules_config import load_modules, select_modules

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROMPT_PATH = PROJECT_ROOT / "prompts" / "requirements_agent_system.txt"
OUTPUT_DIR = PROJECT_ROOT / "artifacts" / "requirements"


class RequirementsAgent(BaseAgent):
    """Generates Gherkin (.feature) requirement files for selected WebGoat modules."""

    @property
    def agent_name(self) -> str:
        return "RequirementsAgent"

    def build_user_message(self, module: dict) -> str:
        return (
            f"Module id: {module['id']}\n"
            f"Module name: {module['name']}\n"
            f"OWASP category: {module['owasp_category']}\n"
            f"Risk level: {module['risk_level']}\n"
            f"Description: {module['description'].strip()}\n"
        )

    def generate_feature_file(
        self, module: dict, output_dir: Path = OUTPUT_DIR
    ) -> Path:
        self.logger.info("Processing module '%s' (%s)", module["id"], module["name"])
        system_prompt = self.load_prompt(PROMPT_PATH)
        user_message = self.build_user_message(module)
        feature_content = self.call_model(system_prompt, user_message)

        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{module['id']}.feature"
        output_path.write_text(feature_content.strip() + "\n", encoding="utf-8")

        self.logger.info("Module '%s': wrote %s", module["id"], output_path)
        return output_path

    def run(
        self, module_ids: list[str], output_dir: Path = OUTPUT_DIR
    ) -> list[Path]:
        modules = select_modules(load_modules(), module_ids)
        generated: list[Path] = []
        for module in modules:
            try:
                generated.append(self.generate_feature_file(module, output_dir))
            except Exception:
                self.logger.exception(
                    "Module '%s': failed to generate requirements", module["id"]
                )
                raise
        return generated
