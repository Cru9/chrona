"""Original Chrona palette engine (chrona_palette_v1 JSON format) and Qt stylesheet builder."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from chrona_timer.config import PALETTES_DIR

HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})$")
SCHEMA_ID = "chrona_palette_v1"


@dataclass(frozen=True)
class ColorPalette:
    """Original visual palette specification for Chrona."""

    name: str
    canvas: str
    surface: str
    elevated: str
    border: str
    text_primary: str
    text_secondary: str
    text_muted: str
    accent: str
    phase_focus: str
    phase_short: str
    phase_long: str
    source_file: str = ""

    def phase_color(self, phase: str) -> str:
        if phase == "short_break":
            return self.phase_short
        if phase == "long_break":
            return self.phase_long
        return self.phase_focus

    def is_light(self) -> bool:
        r, g, b = hex_to_rgb(self.canvas)
        return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0 > 0.55

    def to_json_dict(self) -> dict:
        return {
            "schema": SCHEMA_ID,
            "name": self.name,
            "palette": {
                "canvas": self.canvas,
                "surface": self.surface,
                "elevated": self.elevated,
                "border": self.border,
                "text_primary": self.text_primary,
                "text_secondary": self.text_secondary,
                "text_muted": self.text_muted,
                "accent": self.accent,
                "phase_focus": self.phase_focus,
                "phase_short": self.phase_short,
                "phase_long": self.phase_long,
            },
        }


BUILTIN_PALETTES: list[ColorPalette] = [
    ColorPalette(
        name="Obsidian Gold",
        canvas="#111318",
        surface="#181C24",
        elevated="#222733",
        border="#303747",
        text_primary="#F4F5F7",
        text_secondary="#B2B9C8",
        text_muted="#6E778B",
        accent="#E5A93C",
        phase_focus="#E5A93C",
        phase_short="#34D399",
        phase_long="#60A5FA",
    ),
    ColorPalette(
        name="Slate Indigo",
        canvas="#131722",
        surface="#1B2130",
        elevated="#252D40",
        border="#36415C",
        text_primary="#F1F5F9",
        text_secondary="#A8B5CC",
        text_muted="#6B7A96",
        accent="#818CF8",
        phase_focus="#818CF8",
        phase_short="#2DD4BF",
        phase_long="#38BDF8",
    ),
    ColorPalette(
        name="Espresso Noir",
        canvas="#171311",
        surface="#211B18",
        elevated="#2C2420",
        border="#41352F",
        text_primary="#F5EFEA",
        text_secondary="#C4B5AB",
        text_muted="#87776D",
        accent="#E07A5F",
        phase_focus="#E07A5F",
        phase_short="#81B29A",
        phase_long="#F2CC8F",
    ),
    ColorPalette(
        name="Emerald Study",
        canvas="#0E1715",
        surface="#15221F",
        elevated="#1D2F2B",
        border="#2B443E",
        text_primary="#ECFDF5",
        text_secondary="#9FC2B6",
        text_muted="#63877C",
        accent="#34D399",
        phase_focus="#34D399",
        phase_short="#FBBF24",
        phase_long="#38BDF8",
    ),
    ColorPalette(
        name="Arctic Graphite",
        canvas="#171A1F",
        surface="#20242B",
        elevated="#2A303A",
        border="#3C4452",
        text_primary="#F3F6FA",
        text_secondary="#AEB7C4",
        text_muted="#717B8A",
        accent="#38BDF8",
        phase_focus="#38BDF8",
        phase_short="#4ADE80",
        phase_long="#A78BFA",
    ),
    ColorPalette(
        name="Crimson Dusk",
        canvas="#181216",
        surface="#221A20",
        elevated="#2E232B",
        border="#453540",
        text_primary="#FAF0F4",
        text_secondary="#C7B2BD",
        text_muted="#8A7280",
        accent="#F43F5E",
        phase_focus="#F43F5E",
        phase_short="#10B981",
        phase_long="#6366F1",
    ),
    ColorPalette(
        name="Deep Ocean",
        canvas="#0B1522",
        surface="#112033",
        elevated="#182C45",
        border="#274163",
        text_primary="#EEF6FF",
        text_secondary="#9DB8D6",
        text_muted="#627E9E",
        accent="#22D3EE",
        phase_focus="#22D3EE",
        phase_short="#34D399",
        phase_long="#F59E0B",
    ),
    ColorPalette(
        name="Amethyst Studio",
        canvas="#16121F",
        surface="#1F192B",
        elevated="#2A223B",
        border="#403459",
        text_primary="#F5F0FF",
        text_secondary="#BDB0D6",
        text_muted="#7E7099",
        accent="#C084FC",
        phase_focus="#C084FC",
        phase_short="#4ADE80",
        phase_long="#60A5FA",
    ),
    ColorPalette(
        name="Warm Amber",
        canvas="#161411",
        surface="#201D18",
        elevated="#2B2720",
        border="#403A2F",
        text_primary="#FAF6EE",
        text_secondary="#C9BEAD",
        text_muted="#8A7F6E",
        accent="#F59E0B",
        phase_focus="#F59E0B",
        phase_short="#84CC16",
        phase_long="#60A5FA",
    ),
    ColorPalette(
        name="Porcelain Light",
        canvas="#F7F8FA",
        surface="#ECEEF3",
        elevated="#FFFFFF",
        border="#D3D8E3",
        text_primary="#181C24",
        text_secondary="#525B6E",
        text_muted="#8590A6",
        accent="#4F46E5",
        phase_focus="#4F46E5",
        phase_short="#059669",
        phase_long="#2563EB",
    ),
    ColorPalette(
        name="Sandstone Paper",
        canvas="#F6F2EB",
        surface="#EAE3D7",
        elevated="#FDFBF7",
        border="#D6CCBC",
        text_primary="#221E1A",
        text_secondary="#5E564C",
        text_muted="#91877A",
        accent="#C85A3A",
        phase_focus="#C85A3A",
        phase_short="#2F855A",
        phase_long="#2B6CB0",
    ),
    ColorPalette(
        name="Sage Mist Light",
        canvas="#F1F5F3",
        surface="#E3ECE8",
        elevated="#FAFCFB",
        border="#C8D7D1",
        text_primary="#172420",
        text_secondary="#4B635B",
        text_muted="#7B948B",
        accent="#0F766E",
        phase_focus="#0F766E",
        phase_short="#B45309",
        phase_long="#1D4ED8",
    ),
]


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(c * 2 for c in cleaned)
    return int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16)


def hex_to_rgba_str(hex_color: str, alpha: float) -> str:
    r, g, b = hex_to_rgb(hex_color)
    a = max(0.0, min(1.0, alpha))
    return f"rgba({r}, {g}, {b}, {a:.3f})"


def blend_hex(hex_a: str, hex_b: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    ra, ga, ba = hex_to_rgb(hex_a)
    rb, gb, bb = hex_to_rgb(hex_b)
    return f"#{round(ra + (rb - ra) * t):02X}{round(ga + (gb - ga) * t):02X}{round(ba + (bb - ba) * t):02X}"


def contrasting_text_for(bg_hex: str) -> str:
    """Return dark or light text hex with strong contrast over bg_hex."""
    r, g, b = hex_to_rgb(bg_hex)
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return "#111318" if lum > 0.56 else "#FFFFFF"


def _valid_hex(value: object, fallback: str) -> str:
    if isinstance(value, str) and HEX_RE.match(value.strip()):
        return value.strip()
    return fallback


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return slug or "palette"


def ensure_builtin_palettes(palettes_dir: Path = PALETTES_DIR) -> None:
    palettes_dir.mkdir(parents=True, exist_ok=True)
    for pal in BUILTIN_PALETTES:
        target = palettes_dir / f"{_slugify(pal.name)}.json"
        if not target.exists():
            target.write_text(
                json.dumps(pal.to_json_dict(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )


def load_palette_file(path: Path) -> ColorPalette | None:
    default = BUILTIN_PALETTES[0]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        name = str(data.get("name") or path.stem).strip()
        p = data.get("palette", {})
        if not isinstance(p, dict):
            return None

        canvas = _valid_hex(p.get("canvas"), default.canvas)
        surface = _valid_hex(p.get("surface"), blend_hex(canvas, "#FFFFFF", 0.06))
        elevated = _valid_hex(p.get("elevated"), blend_hex(surface, "#FFFFFF", 0.06))
        border = _valid_hex(p.get("border"), blend_hex(elevated, "#FFFFFF", 0.14))
        text_primary = _valid_hex(p.get("text_primary"), default.text_primary)
        text_secondary = _valid_hex(p.get("text_secondary"), blend_hex(text_primary, canvas, 0.28))
        text_muted = _valid_hex(p.get("text_muted"), blend_hex(text_primary, canvas, 0.55))
        accent = _valid_hex(p.get("accent"), default.accent)
        phase_focus = _valid_hex(p.get("phase_focus"), accent)
        phase_short = _valid_hex(p.get("phase_short"), default.phase_short)
        phase_long = _valid_hex(p.get("phase_long"), default.phase_long)

        return ColorPalette(
            name=name,
            canvas=canvas,
            surface=surface,
            elevated=elevated,
            border=border,
            text_primary=text_primary,
            text_secondary=text_secondary,
            text_muted=text_muted,
            accent=accent,
            phase_focus=phase_focus,
            phase_short=phase_short,
            phase_long=phase_long,
            source_file=str(path),
        )
    except (OSError, json.JSONDecodeError, ValueError):
        return None


def load_all_palettes(palettes_dir: Path = PALETTES_DIR) -> list[ColorPalette]:
    ensure_builtin_palettes(palettes_dir)
    builtin_order = {p.name.lower(): idx for idx, p in enumerate(BUILTIN_PALETTES)}
    loaded: dict[str, ColorPalette] = {}

    for json_file in sorted(palettes_dir.glob("*.json")):
        pal = load_palette_file(json_file)
        if pal:
            loaded[pal.name.lower()] = pal

    if not loaded:
        return list(BUILTIN_PALETTES)

    return sorted(
        loaded.values(),
        key=lambda pal: (builtin_order.get(pal.name.lower(), 999), pal.name.lower()),
    )


def get_palette_by_name(name: str, palettes: list[ColorPalette] | None = None) -> ColorPalette:
    pool = palettes if palettes is not None else load_all_palettes()
    target = (name or "").strip().lower()
    for pal in pool:
        if pal.name.lower() == target:
            return pal
    return pool[0] if pool else BUILTIN_PALETTES[0]


def build_app_stylesheet(pal: ColorPalette, phase_color: str) -> str:
    """Build cohesive QSS stylesheet for Chrona's architectural aesthetic."""
    border_soft = hex_to_rgba_str(pal.border, 0.55)
    hover_fill = hex_to_rgba_str(pal.text_primary, 0.07)
    pressed_fill = hex_to_rgba_str(pal.text_primary, 0.13)
    cta_fg = contrasting_text_for(phase_color)
    cta_hover = blend_hex(phase_color, "#FFFFFF" if not pal.is_light() else "#000000", 0.12)
    cta_press = blend_hex(phase_color, "#000000", 0.12)
    tooltip_bg = blend_hex(pal.canvas, "#000000", 0.2) if not pal.is_light() else pal.elevated
    danger_fg = "#DC2626" if pal.is_light() else "#F87171"

    return f"""
    QWidget {{
        color: {pal.text_primary};
        font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
        font-size: 13px;
    }}

    QFrame#ChronaShell {{
        background-color: {pal.canvas};
        border: 1px solid {border_soft};
        border-radius: 18px;
    }}

    QFrame#MiniShell {{
        background-color: {pal.canvas};
        border: 1px solid {border_soft};
        border-radius: 14px;
    }}

    QLabel#BrandTitle {{
        color: {pal.text_primary};
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 3.2px;
    }}

    QLabel#BrandBadge {{
        color: {phase_color};
        font-size: 14px;
        font-weight: 700;
    }}

    QPushButton.ToolIconBtn {{
        background-color: transparent;
        border: none;
        border-radius: 8px;
        padding: 4px;
    }}
    QPushButton.ToolIconBtn:hover {{
        background-color: {hover_fill};
    }}
    QPushButton.ToolIconBtn:pressed {{
        background-color: {pressed_fill};
    }}

    QPushButton#CloseWinBtn {{
        background-color: transparent;
        border: none;
        border-radius: 8px;
        padding: 4px;
    }}
    QPushButton#CloseWinBtn:hover {{
        background-color: rgba(239, 68, 68, 0.22);
    }}

    /* Top Mode Segmented Switcher */
    QFrame#PhaseSwitcher {{
        background-color: {pal.surface};
        border: 1px solid {hex_to_rgba_str(pal.border, 0.40)};
        border-radius: 11px;
    }}
    QPushButton.PhasePillBtn {{
        background-color: transparent;
        border: none;
        border-radius: 8px;
        color: {pal.text_secondary};
        font-size: 11px;
        font-weight: 600;
        padding: 6px 10px;
    }}
    QPushButton.PhasePillBtn:hover {{
        color: {pal.text_primary};
        background-color: {hover_fill};
    }}
    QPushButton.PhasePillBtn[active="true"] {{
        background-color: {pal.elevated};
        color: {phase_color};
        border: 1px solid {hex_to_rgba_str(phase_color, 0.42)};
    }}

    /* Primary Solid Pill CTA & Flanking Control Buttons */
    QPushButton#PrimaryCtaBtn {{
        background-color: {phase_color};
        color: {cta_fg};
        border: none;
        border-radius: 21px;
        font-size: 13px;
        font-weight: 700;
        letter-spacing: 0.5px;
        padding: 0 22px;
    }}
    QPushButton#PrimaryCtaBtn:hover {{
        background-color: {cta_hover};
    }}
    QPushButton#PrimaryCtaBtn:pressed {{
        background-color: {cta_press};
    }}

    QPushButton.DeckCircleBtn {{
        background-color: {pal.surface};
        border: 1px solid {hex_to_rgba_str(pal.border, 0.55)};
        border-radius: 20px;
    }}
    QPushButton.DeckCircleBtn:hover {{
        background-color: {pal.elevated};
        border-color: {phase_color};
    }}
    QPushButton.DeckCircleBtn:pressed {{
        background-color: {pressed_fill};
    }}

    /* Study Subject Input Card */
    QLineEdit#SubjectInput {{
        background-color: {pal.surface};
        border: 1px solid {hex_to_rgba_str(pal.border, 0.40)};
        border-radius: 10px;
        padding: 7px 12px;
        color: {pal.text_primary};
        font-size: 12px;
        selection-background-color: {phase_color};
    }}
    QLineEdit#SubjectInput:hover {{
        border-color: {hex_to_rgba_str(pal.border, 0.85)};
    }}
    QLineEdit#SubjectInput:focus {{
        background-color: {pal.elevated};
        border: 1px solid {hex_to_rgba_str(phase_color, 0.75)};
    }}

    QPushButton#CycleBadgeBtn {{
        background-color: {pal.surface};
        border: 1px solid {hex_to_rgba_str(pal.border, 0.35)};
        border-radius: 9px;
        color: {pal.text_secondary};
        font-size: 11px;
        font-weight: 600;
        padding: 3px 10px;
    }}
    QPushButton#CycleBadgeBtn:hover {{
        border-color: {phase_color};
        color: {pal.text_primary};
    }}

    /* Bottom Navigation Dock */
    QFrame#BottomDock {{
        background-color: {pal.surface};
        border-top: 1px solid {hex_to_rgba_str(pal.border, 0.40)};
        border-bottom-left-radius: 17px;
        border-bottom-right-radius: 17px;
    }}
    QPushButton.DockBtn {{
        background-color: transparent;
        border: none;
        border-radius: 9px;
        color: {pal.text_muted};
        font-size: 11px;
        font-weight: 600;
        padding: 7px 4px;
    }}
    QPushButton.DockBtn:hover {{
        color: {pal.text_primary};
        background-color: {hover_fill};
    }}
    QPushButton.DockBtn[active="true"] {{
        background-color: {hex_to_rgba_str(phase_color, 0.14)};
        color: {phase_color};
    }}

    /* Views & Controls */
    QLabel.SectionTitle {{
        color: {pal.text_primary};
        font-size: 15px;
        font-weight: 700;
    }}
    QLabel.SubtleText {{
        color: {pal.text_muted};
        font-size: 11px;
    }}
    QLabel.FieldLabel {{
        color: {pal.text_secondary};
        font-size: 12px;
        font-weight: 500;
    }}
    QLabel.ValueBadge {{
        color: {pal.text_primary};
        font-size: 12px;
        font-weight: 700;
        background-color: {pal.elevated};
        border: 1px solid {hex_to_rgba_str(pal.border, 0.40)};
        border-radius: 6px;
        padding: 2px 9px;
    }}

    QPushButton.ChipBtn {{
        background-color: {pal.surface};
        border: 1px solid {hex_to_rgba_str(pal.border, 0.50)};
        border-radius: 8px;
        color: {pal.text_secondary};
        font-size: 11px;
        font-weight: 600;
        padding: 6px 8px;
    }}
    QPushButton.ChipBtn:hover {{
        border-color: {phase_color};
        color: {pal.text_primary};
        background-color: {hex_to_rgba_str(phase_color, 0.14)};
    }}

    QPushButton.ActionBtn {{
        background-color: {pal.surface};
        border: 1px solid {hex_to_rgba_str(pal.border, 0.55)};
        border-radius: 9px;
        color: {pal.text_primary};
        font-size: 12px;
        font-weight: 600;
        padding: 8px 12px;
    }}
    QPushButton.ActionBtn:hover {{
        border-color: {phase_color};
        background-color: {hex_to_rgba_str(phase_color, 0.14)};
    }}

    QPushButton.DangerBtn {{
        background-color: {pal.surface};
        border: 1px solid rgba(239, 68, 68, 0.45);
        border-radius: 9px;
        color: {danger_fg};
        font-size: 12px;
        font-weight: 600;
        padding: 8px 12px;
    }}
    QPushButton.DangerBtn:hover {{
        border-color: #EF4444;
        background-color: rgba(239, 68, 68, 0.14);
    }}
    QPushButton.DangerBtn:disabled {{
        border-color: {hex_to_rgba_str(pal.border, 0.32)};
        color: {pal.text_muted};
        background-color: {pal.surface};
    }}

    QMessageBox {{
        background-color: {pal.canvas};
        color: {pal.text_primary};
    }}
    QMessageBox QLabel {{
        color: {pal.text_primary};
        font-size: 12px;
        background: transparent;
    }}
    QMessageBox QPushButton {{
        background-color: {pal.surface};
        border: 1px solid {hex_to_rgba_str(pal.border, 0.55)};
        border-radius: 8px;
        color: {pal.text_primary};
        font-size: 12px;
        font-weight: 600;
        padding: 6px 14px;
        min-width: 76px;
    }}
    QMessageBox QPushButton:hover {{
        border-color: {phase_color};
        background-color: {hex_to_rgba_str(phase_color, 0.14)};
    }}

    QFrame.SurfaceCard {{
        background-color: {pal.surface};
        border: 1px solid {hex_to_rgba_str(pal.border, 0.35)};
        border-radius: 11px;
    }}

    QComboBox {{
        background-color: {pal.surface};
        border: 1px solid {hex_to_rgba_str(pal.border, 0.55)};
        border-radius: 8px;
        padding: 6px 10px;
        color: {pal.text_primary};
        font-size: 12px;
    }}
    QComboBox:hover {{
        border-color: {phase_color};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 22px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {pal.elevated};
        border: 1px solid {border_soft};
        selection-background-color: {hex_to_rgba_str(phase_color, 0.24)};
        selection-color: {pal.text_primary};
        color: {pal.text_primary};
        outline: none;
    }}

    QSlider::groove:horizontal {{
        border: none;
        height: 4px;
        background: {pal.elevated};
        border-radius: 2px;
    }}
    QSlider::sub-page:horizontal {{
        background: {phase_color};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        background: {pal.text_primary};
        border: 2px solid {phase_color};
        width: 12px;
        height: 12px;
        margin: -6px 0;
        border-radius: 8px;
    }}
    QSlider::handle:horizontal:hover {{
        background: {phase_color};
    }}

    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollArea > QWidget > QWidget {{
        background: transparent;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 6px;
        margin: 2px 0 2px 0;
    }}
    QScrollBar::handle:vertical {{
        background: {hex_to_rgba_str(pal.border, 0.75)};
        min-height: 24px;
        border-radius: 3px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {pal.text_muted};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: none;
        height: 0px;
    }}

    QToolTip {{
        background-color: {tooltip_bg};
        color: {pal.text_primary};
        border: 1px solid {border_soft};
        border-radius: 6px;
        padding: 4px 8px;
        font-size: 11px;
    }}

    QMenu {{
        background-color: {pal.elevated};
        color: {pal.text_primary};
        border: 1px solid {border_soft};
        border-radius: 9px;
        padding: 4px;
    }}
    QMenu::item {{
        padding: 6px 18px;
        border-radius: 5px;
    }}
    QMenu::item:selected {{
        background-color: {hex_to_rgba_str(phase_color, 0.22)};
        color: {pal.text_primary};
    }}
    QMenu::separator {{
        height: 1px;
        background: {border_soft};
        margin: 4px 8px;
    }}
    """
