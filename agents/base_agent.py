"""Common base class for all QA agents: Anthropic API calls, retry, and logging."""

from __future__ import annotations

import os
import time
from abc import ABC, abstractmethod
from pathlib import Path

from anthropic import Anthropic, APIError, APIStatusError
from dotenv import load_dotenv

from agents.logging_utils import get_logger

load_dotenv()

DEFAULT_MODEL = "claude-sonnet-4-6"
DEFAULT_MAX_TOKENS = 4096
DEFAULT_MAX_RETRIES = 3
DEFAULT_RETRY_BACKOFF_SECONDS = 2.0
DEFAULT_REQUEST_TIMEOUT_SECONDS = 90.0


class BaseAgent(ABC):
    """Shared behavior for every agent in the pipeline.

    Subclasses supply a system prompt file and turn their own inputs into a
    single user message; this class owns the Anthropic client, the retry
    policy, and logging so behavior stays consistent across agents.
    """

    model: str = DEFAULT_MODEL
    max_tokens: int = DEFAULT_MAX_TOKENS
    max_retries: int = DEFAULT_MAX_RETRIES

    def __init__(self) -> None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key."
            )
        self.client = Anthropic(api_key=api_key, timeout=DEFAULT_REQUEST_TIMEOUT_SECONDS)
        self.logger = get_logger(self.__class__.__name__)

    @property
    @abstractmethod
    def agent_name(self) -> str:
        """Short, human-readable name used in log lines and artifact headers."""

    def load_prompt(self, prompt_path: str | Path) -> str:
        path = Path(prompt_path)
        if not path.exists():
            raise FileNotFoundError(f"System prompt not found: {path}")
        return path.read_text(encoding="utf-8").strip()

    def call_model(self, system_prompt: str, user_message: str) -> str:
        """Call the Anthropic API, retrying on transient failures."""
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                self.logger.info(
                    "Calling Claude (attempt %d/%d)", attempt, self.max_retries
                )
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    system=system_prompt,
                    messages=[{"role": "user", "content": user_message}],
                )
                return "".join(
                    block.text for block in response.content if block.type == "text"
                )
            except (APIError, APIStatusError) as exc:
                last_error = exc
                wait = DEFAULT_RETRY_BACKOFF_SECONDS * attempt
                self.logger.warning(
                    "Claude API call failed (attempt %d/%d): %s. Retrying in %.1fs",
                    attempt,
                    self.max_retries,
                    exc,
                    wait,
                )
                if attempt < self.max_retries:
                    time.sleep(wait)
        raise RuntimeError(
            f"Claude API call failed after {self.max_retries} attempts"
        ) from last_error
