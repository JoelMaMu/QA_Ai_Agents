"""Shared logging configuration for every agent in the pipeline.

Split out of base_agent.py so agents that don't need an LLM client (e.g.
TestCaseAgent) can still log consistently without importing the Anthropic
SDK or requiring ANTHROPIC_API_KEY.
"""

from __future__ import annotations

import logging


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
