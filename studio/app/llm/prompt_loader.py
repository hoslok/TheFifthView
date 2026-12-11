"""Loads version-controlled system prompts with YAML frontmatter."""

from dataclasses import dataclass
from pathlib import Path
import yaml


@dataclass
class PromptSpec:
    prompt_id: str
    version: str
    max_tokens: int
    temperature: float
    system_prompt: str


def load_prompt(prompts_dir: Path, name: str) -> PromptSpec:
    path = prompts_dir / f"{name}.md"
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")

    raw = path.read_text(encoding="utf-8")
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) == 3:
            meta = yaml.safe_load(parts[1]) or {}
            body = parts[2].strip()
            return PromptSpec(
                prompt_id=str(meta.get("prompt_id", name)),
                version=str(meta.get("version", "1.0")),
                max_tokens=int(meta.get("max_tokens", 4096)),
                temperature=float(meta.get("temperature", 0.2)),
                system_prompt=body,
            )

    return PromptSpec(
        prompt_id=name,
        version="1.0",
        max_tokens=4096,
        temperature=0.2,
        system_prompt=raw.strip(),
    )
