"""Configuration management and application paths for Chrona."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

IS_FROZEN = bool(getattr(sys, "frozen", False))
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))

if IS_FROZEN:
    _user_base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Chrona"
    PALETTES_DIR = _user_base / "palettes"
    DATA_DIR = _user_base / "data"
else:
    PALETTES_DIR = PROJECT_ROOT / "palettes"
    DATA_DIR = PROJECT_ROOT / "data"

ASSETS_DIR = BUNDLE_DIR / "assets"
SETTINGS_FILE = DATA_DIR / "settings.json"
STATS_DB_FILE = DATA_DIR / "study_history.db"

VALID_SOUND_PROFILES = ("bell", "bowl", "chord", "pulse")
VALID_LANGUAGES = ("es", "en")


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, int(value)))


@dataclass
class Settings:
    """Persistent user preferences for Chrona."""

    focus_minutes: int = 25
    short_break_minutes: int = 5
    long_break_minutes: int = 15
    rounds_before_long_break: int = 4

    theme_name: str = "Obsidian Gold"
    language: str = "es"

    always_on_top: bool = False
    auto_start_breaks: bool = False
    auto_start_focus: bool = False

    sound_enabled: bool = True
    sound_volume: int = 75
    sound_profile: str = "bell"
    tick_sound: bool = False

    notifications_enabled: bool = True
    minimize_to_tray: bool = True
    mini_opacity: int = 94

    current_task: str = ""
    window_x: Optional[int] = None
    window_y: Optional[int] = None
    mini_x: Optional[int] = None
    mini_y: Optional[int] = None

    def normalize(self) -> "Settings":
        self.focus_minutes = _clamp(self.focus_minutes, 1, 180)
        self.short_break_minutes = _clamp(self.short_break_minutes, 1, 60)
        self.long_break_minutes = _clamp(self.long_break_minutes, 1, 90)
        self.rounds_before_long_break = _clamp(self.rounds_before_long_break, 1, 12)
        self.sound_volume = _clamp(self.sound_volume, 0, 100)
        self.mini_opacity = _clamp(self.mini_opacity, 50, 100)
        if self.sound_profile not in VALID_SOUND_PROFILES:
            self.sound_profile = "bell"
        if self.language not in VALID_LANGUAGES:
            self.language = "es"
        self.current_task = str(self.current_task or "")[:80]
        return self


def ensure_directories() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PALETTES_DIR.mkdir(parents=True, exist_ok=True)


def load_settings(path: Path = SETTINGS_FILE) -> Settings:
    ensure_directories()
    if not path.exists():
        settings = Settings().normalize()
        save_settings(settings, path)
        return settings

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return Settings().normalize()
        known = set(Settings.__dataclass_fields__.keys())
        filtered = {k: v for k, v in raw.items() if k in known}
        return Settings(**filtered).normalize()
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return Settings().normalize()


def save_settings(settings: Settings, path: Path = SETTINGS_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    settings.normalize()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(settings), indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
