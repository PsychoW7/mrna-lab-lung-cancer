"""System prompts pour les agents mRNA Lab."""

from __future__ import annotations

from pathlib import Path

_PROMPTS_DIR = Path(__file__).parent


def load_prompt(name: str) -> str:
    """Charge un prompt .md par nom (sans extension)."""
    path = _PROMPTS_DIR / f"{name}.md"
    return path.read_text(encoding="utf-8")


__all__ = ["load_prompt"]
