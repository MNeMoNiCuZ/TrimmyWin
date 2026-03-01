"""Configuration management for TrimmyWin."""

import json
import os
from dataclasses import dataclass, field, asdict
from enum import Enum


class Aggressiveness(Enum):
    """Aggressiveness level for command detection."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"

    @property
    def score_threshold(self) -> int:
        """Minimum command score required to trigger flattening."""
        thresholds = {
            Aggressiveness.LOW: 3,
            Aggressiveness.NORMAL: 2,
            Aggressiveness.HIGH: 1,
        }
        return thresholds[self]

    @property
    def max_lines(self) -> int:
        """Maximum number of lines to process (beyond this, skip)."""
        if self == Aggressiveness.HIGH:
            return 10
        return 4


@dataclass
class TrimConfig:
    """Application configuration."""
    enabled: bool = True
    aggressiveness: str = "normal"
    preserve_blank_lines: bool = False
    remove_box_drawing: bool = True
    launch_at_startup: bool = False
    log_to_file: bool = False

    @property
    def aggressiveness_enum(self) -> Aggressiveness:
        """Get aggressiveness as enum value."""
        try:
            return Aggressiveness(self.aggressiveness)
        except ValueError:
            return Aggressiveness.NORMAL

    @aggressiveness_enum.setter
    def aggressiveness_enum(self, value: Aggressiveness) -> None:
        """Set aggressiveness from enum value."""
        self.aggressiveness = value.value


def _get_config_path() -> str:
    """Get the path to the configuration file."""
    appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
    config_dir = os.path.join(appdata, "TrimmyWin")
    os.makedirs(config_dir, exist_ok=True)
    return os.path.join(config_dir, "config.json")


def load_config() -> TrimConfig:
    """Load configuration from disk, returning defaults if not found."""
    config_path = _get_config_path()
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return TrimConfig(**{k: v for k, v in data.items() if k in TrimConfig.__dataclass_fields__})
    except (FileNotFoundError, json.JSONDecodeError, TypeError):
        return TrimConfig()


def save_config(config: TrimConfig) -> None:
    """Save configuration to disk."""
    config_path = _get_config_path()
    try:
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(asdict(config), f, indent=2)
    except OSError:
        pass
