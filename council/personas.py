"""Load personas and apply genre-specific calibration."""
from pathlib import Path
from typing import Optional
import yaml

from .config import repo_root


class Persona:
    """A loaded persona ready to be used as a system prompt."""

    def __init__(self, key: str, body: str, calibration: Optional[str] = None):
        self.key = key
        self.body = body
        self.calibration = calibration

    @property
    def display_name(self) -> str:
        return self.key.replace("_", " ").title()

    def system_prompt(self) -> str:
        if not self.calibration:
            return self.body
        return f"{self.body}\n\n## Genre calibration for this manuscript\n\n{self.calibration}"


def load_personas(keys: list[str], genre: str) -> dict[str, Persona]:
    """Load named personas with genre calibration baked in."""
    root = repo_root()
    personas_dir = root / "personas"
    registry_path = personas_dir / "_registry.yaml"

    registry = {}
    if registry_path.exists():
        with registry_path.open() as f:
            registry = yaml.safe_load(f) or {}

    loaded: dict[str, Persona] = {}
    for key in keys:
        path = personas_dir / f"{key}.md"
        if not path.exists():
            raise FileNotFoundError(f"Persona file missing: {path}")
        body = path.read_text()
        calibration = (
            registry.get(genre, {}).get(key) if isinstance(registry, dict) else None
        )
        loaded[key] = Persona(key=key, body=body, calibration=calibration)
    return loaded
