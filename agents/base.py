"""Shared opt-in provider adapter. No provider call is made without a configured key."""
from pathlib import Path
import os

ROOT=Path(__file__).resolve().parent
def instructions(slug: str) -> str:
    return (ROOT/slug/"system_prompt.md").read_text(encoding="utf-8")
def provider_ready() -> bool: return bool(os.getenv("OPENAI_API_KEY"))
def require_provider() -> None:
    if not provider_ready(): raise RuntimeError("Agent execution unavailable: configure OPENAI_API_KEY. No result was generated.")
