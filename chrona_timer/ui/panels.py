"""Modular panels for Chrona's bottom navigation views: Timers, Palettes, Progress, Settings."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from chrona_timer import __app_name__, __author__, __version__
from chrona_timer.config import PALETTES_DIR, Settings
from chrona_timer.i18n import tr
from chrona_timer.stats import StudyHistoryStore
from chrona_timer.themes import ColorPalette
from chrona_timer.ui.controls import PaletteGalleryCard, ToggleSwitch
from chrona_timer.ui.heatmap import ConsistencyGridWidget


def _wrap_scroll(inner: QWidget) -> QScrollArea:
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setWidget(inner)
    return scroll


def _add_slider_row(
    parent_layout: QVBoxLayout, min_v: int, max_v: int, handler
) -> tuple[QLabel, QLabel, QSlider]:
    block = QVBoxLayout()
    block.setSpacing(6)
    top = QHBoxLayout()
    lbl = QLabel()
    lbl.setProperty("class", "FieldLabel")
    badge = QLabel()
    badge.setProperty("class", "ValueBadge")
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    top.addWidget(lbl)
    top.addStretch(1)
    top.addWidget(badge)
    block.addLayout(top)

    slider = QSlider(Qt.Orientation.Horizontal)
    slider.setRange(min_v, max_v)
    slider.setCursor(Qt.CursorShape.PointingHandCursor)
    slider.valueChanged.connect(handler)
    block.addWidget(slider)

    parent_layout.addLayout(block)
    return lbl, badge, slider


class TimersPanel(QWidget):
    """Session duration presets and sliders."""

    timers_changed = Signal()

    def __init__(
        self,
        settings: Settings,
        palettes_dir: Path = PALETTES_DIR,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._palettes_dir = palettes_dir
        self._blocking = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 8, 20, 12)
        outer.setSpacing(12)

        self._header = QLabel()
        self._header.setProperty("class", "SectionTitle")
        outer.addWidget(self._header)

        self._presets_lbl = QLabel()
        self._presets_lbl.setProperty("class", "SubtleText")
        outer.addWidget(self._presets_lbl)

        preset_grid = QGridLayout()
        preset_grid.setSpacing(8)
        self._preset_defs = [
            ("preset_classic", 25, 5, 15, 4),
            ("preset_study", 50, 10, 20, 4),
            ("preset_deep", 45, 10, 15, 4),
            ("preset_ultra", 90, 20, 30, 2),
        ]
        self._preset_btns: list[QPushButton] = []
        for idx, (_, fm, sm, lm, rc) in enumerate(self._preset_defs):
            btn = QPushButton()
            btn.setProperty("class", "ChipBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(
                lambda checked=False, focus=fm, short=sm, long_b=lm, rounds=rc: self._apply_preset(
                    focus, short, long_b, rounds
                )
            )
            preset_grid.addWidget(btn, idx // 2, idx % 2)
            self._preset_btns.append(btn)
        outer.addLayout(preset_grid)

        card = QFrame()
        card.setProperty("class", "SurfaceCard")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 14, 14, 14)
        cl.setSpacing(14)

        self._focus_lbl, self._focus_badge, self._focus_slider = _add_slider_row(
            cl, 1, 120, lambda value: self._on_slider_changed("focus_minutes", value)
        )
        self._short_lbl, self._short_badge, self._short_slider = _add_slider_row(
            cl, 1, 30, lambda value: self._on_slider_changed("short_break_minutes", value)
        )
        self._long_lbl, self._long_badge, self._long_slider = _add_slider_row(
            cl, 5, 60, lambda value: self._on_slider_changed("long_break_minutes", value)
        )
        self._rounds_lbl, self._rounds_badge, self._rounds_slider = _add_slider_row(
            cl, 1, 12, lambda value: self._on_slider_changed("rounds_before_long_break", value)
        )
        outer.addWidget(card)

        outer.addStretch(1)

        self._btn_reset = QPushButton()
        self._btn_reset.setProperty("class", "ActionBtn")
        self._btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_reset.clicked.connect(lambda: self._apply_preset(25, 5, 15, 4))
        outer.addWidget(self._btn_reset)

    def sync(self) -> None:
        lang = self._settings.language
        self._blocking = True
        try:
            self._header.setText(tr(lang, "timers_header"))
            self._presets_lbl.setText(tr(lang, "presets_label"))
            for btn, (key, *_) in zip(self._preset_btns, self._preset_defs):
                btn.setText(tr(lang, key))
            self._focus_lbl.setText(tr(lang, "focus_duration"))
            self._short_lbl.setText(tr(lang, "short_break_duration"))
            self._long_lbl.setText(tr(lang, "long_break_duration"))
            self._rounds_lbl.setText(tr(lang, "rounds_count"))
            self._btn_reset.setText(tr(lang, "reset_defaults"))

            self._focus_slider.setValue(self._settings.focus_minutes)
            self._short_slider.setValue(self._settings.short_break_minutes)
            self._long_slider.setValue(self._settings.long_break_minutes)
            self._rounds_slider.setValue(self._settings.rounds_before_long_break)
            self._update_badges()
        finally:
            self._blocking = False

    def _update_badges(self) -> None:
        unit = tr(self._settings.language, "minutes_unit")
        self._focus_badge.setText(f"{self._focus_slider.value()} {unit}")
        self._short_badge.setText(f"{self._short_slider.value()} {unit}")
        self._long_badge.setText(f"{self._long_slider.value()} {unit}")
        self._rounds_badge.setText(str(self._rounds_slider.value()))

    def _on_slider_changed(self, field_name: str, value: int) -> None:
        if self._blocking:
            return
        setattr(self._settings, field_name, int(value))
        self._update_badges()
        self.timers_changed.emit()

    def _apply_preset(self, fm: int, sm: int, lm: int, rc: int) -> None:
        self._blocking = True
        self._focus_slider.setValue(fm)
        self._short_slider.setValue(sm)
        self._long_slider.setValue(lm)
        self._rounds_slider.setValue(rc)
        self._update_badges()
        self._blocking = False

        self._settings.focus_minutes = fm
        self._settings.short_break_minutes = sm
        self._settings.long_break_minutes = lm
        self._settings.rounds_before_long_break = rc
        self.timers_changed.emit()


class PalettesPanel(QWidget):
    """2-column visual gallery of original Chrona palettes."""

    palette_selected = Signal(str)
    reload_requested = Signal()

    def __init__(
        self,
        settings: Settings,
        palettes_dir: Path = PALETTES_DIR,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._palettes_dir = palettes_dir

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 8, 20, 12)
        outer.setSpacing(8)

        self._header = QLabel()
        self._header.setProperty("class", "SectionTitle")
        outer.addWidget(self._header)

        self._subtitle = QLabel()
        self._subtitle.setProperty("class", "SubtleText")
        outer.addWidget(self._subtitle)

        self._grid_host = QWidget()
        self._grid = QGridLayout(self._grid_host)
        self._grid.setContentsMargins(0, 4, 8, 4)
        self._grid.setSpacing(8)
        outer.addWidget(_wrap_scroll(self._grid_host), 1)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        self._btn_open = QPushButton()
        self._btn_open.setProperty("class", "ActionBtn")
        self._btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_open.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._palettes_dir)))
        )

        self._btn_reload = QPushButton()
        self._btn_reload.setProperty("class", "ChipBtn")
        self._btn_reload.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_reload.clicked.connect(self.reload_requested.emit)

        footer.addWidget(self._btn_open, 1)
        footer.addWidget(self._btn_reload)
        outer.addLayout(footer)

    def sync(self, active: ColorPalette, all_palettes: list[ColorPalette]) -> None:
        lang = self._settings.language
        self._header.setText(tr(lang, "themes_header"))
        self._subtitle.setText(tr(lang, "themes_subtitle"))
        self._btn_open.setText(tr(lang, "open_palettes_folder"))
        self._btn_reload.setText(tr(lang, "reload_themes"))

        while self._grid.count() > 0:
            item = self._grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

        active_key = active.name.lower()
        for idx, pal in enumerate(all_palettes):
            card = PaletteGalleryCard(pal, active=(pal.name.lower() == active_key), ui_palette=active)
            card.selected.connect(self.palette_selected.emit)
            self._grid.addWidget(card, idx // 2, idx % 2)
        self._grid.setRowStretch((len(all_palettes) + 1) // 2, 1)


class ProgressPanel(QWidget):
    """Study progress KPIs, 19-week consistency grid, recent entries, and CSV export."""

    export_requested = Signal()
    clear_history_requested = Signal()

    def __init__(self, settings: Settings, store: StudyHistoryStore, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._store = store

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 8, 22, 12)
        layout.setSpacing(12)

        self._header = QLabel()
        self._header.setProperty("class", "SectionTitle")
        layout.addWidget(self._header)

        self._focus_note = QLabel()
        self._focus_note.setProperty("class", "SubtleText")
        self._focus_note.setWordWrap(True)
        layout.addWidget(self._focus_note)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(8)
        self._today_t, self._today_v, self._today_s = self._make_kpi(kpi_row)
        self._streak_t, self._streak_v, self._streak_s = self._make_kpi(kpi_row)
        self._total_t, self._total_v, self._total_s = self._make_kpi(kpi_row)
        layout.addLayout(kpi_row)

        grid_card = QFrame()
        grid_card.setProperty("class", "SurfaceCard")
        gl = QVBoxLayout(grid_card)
        gl.setContentsMargins(12, 10, 12, 12)
        gl.setSpacing(6)
        self._activity_lbl = QLabel()
        self._activity_lbl.setProperty("class", "FieldLabel")
        gl.addWidget(self._activity_lbl)
        self._grid = ConsistencyGridWidget()
        gl.addWidget(self._grid, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(grid_card)

        self._recent_lbl = QLabel()
        self._recent_lbl.setProperty("class", "FieldLabel")
        layout.addWidget(self._recent_lbl)

        self._recent_box = QVBoxLayout()
        self._recent_box.setSpacing(6)
        layout.addLayout(self._recent_box)

        layout.addStretch(1)

        self._export_status = QLabel("")
        self._export_status.setProperty("class", "SubtleText")
        self._export_status.setVisible(False)
        layout.addWidget(self._export_status)

        self._btn_export = QPushButton()
        self._btn_export.setProperty("class", "ActionBtn")
        self._btn_export.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_export.clicked.connect(self.export_requested.emit)
        layout.addWidget(self._btn_export)

        self._btn_clear = QPushButton()
        self._btn_clear.setProperty("class", "DangerBtn")
        self._btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_clear.clicked.connect(self.clear_history_requested.emit)
        layout.addWidget(self._btn_clear)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(_wrap_scroll(container))

    def _make_kpi(self, row: QHBoxLayout) -> tuple[QLabel, QLabel, QLabel]:
        card = QFrame()
        card.setProperty("class", "SurfaceCard")
        v = QVBoxLayout(card)
        v.setContentsMargins(8, 10, 8, 10)
        v.setSpacing(2)
        t = QLabel()
        t.setProperty("class", "SubtleText")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        val = QLabel("0")
        val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub = QLabel("")
        sub.setProperty("class", "SubtleText")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(t)
        v.addWidget(val)
        v.addWidget(sub)
        row.addWidget(card, 1)
        return t, val, sub

    def refresh(self, pal: ColorPalette) -> None:
        lang = self._settings.language
        self._header.setText(tr(lang, "stats_header"))
        self._focus_note.setText(tr(lang, "stats_focus_note"))
        self._today_t.setText(tr(lang, "stat_today"))
        self._streak_t.setText(tr(lang, "stat_streak"))
        self._total_t.setText(tr(lang, "stat_total"))
        self._activity_lbl.setText(tr(lang, "activity_label"))
        self._recent_lbl.setText(tr(lang, "recent_sessions"))
        self._btn_export.setText(tr(lang, "export_csv"))
        self._btn_clear.setText(tr(lang, "clear_history"))

        today_c, today_m = self._store.get_today_summary()
        total_c, total_m = self._store.get_total_summary()
        streak = self._store.get_current_streak()

        self._today_v.setText(f"{today_m}m")
        self._today_v.setStyleSheet(f"font-size: 17px; font-weight: 700; color: {pal.phase_focus}; background: transparent;")
        self._today_s.setText(f"{today_c} {tr(lang, 'session_unit' if today_c == 1 else 'sessions_unit')}")

        self._streak_v.setText(str(streak))
        self._streak_v.setStyleSheet(f"font-size: 17px; font-weight: 700; color: {pal.phase_short}; background: transparent;")
        self._streak_s.setText(tr(lang, "day_unit" if streak == 1 else "days_unit"))

        self._total_v.setText(f"{total_m / 60.0:.1f}h" if total_m >= 60 else f"{total_m}m")
        self._total_v.setStyleSheet(f"font-size: 17px; font-weight: 700; color: {pal.phase_long}; background: transparent;")
        self._total_s.setText(f"{total_c} {tr(lang, 'session_unit' if total_c == 1 else 'sessions_unit')}")

        self._grid.set_data(self._store.get_heatmap_data(weeks=ConsistencyGridWidget.WEEKS), pal, lang)

        while self._recent_box.count() > 0:
            item = self._recent_box.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

        entries = self._store.get_recent_entries(limit=8, include_breaks=True)
        self._btn_clear.setEnabled(bool(entries))
        if not entries:
            empty = QLabel(tr(lang, "no_sessions"))
            empty.setProperty("class", "SubtleText")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setWordWrap(True)
            empty.setContentsMargins(8, 12, 8, 12)
            self._recent_box.addWidget(empty)
        else:
            phase_labels = {
                "focus": tr(lang, "pill_focus"),
                "short_break": tr(lang, "pill_short"),
                "long_break": tr(lang, "pill_long"),
            }
            for rec in entries:
                card = QFrame()
                card.setProperty("class", "SurfaceCard")
                rl = QHBoxLayout(card)
                rl.setContentsMargins(12, 7, 12, 7)
                rl.setSpacing(8)

                dot = QLabel("●")
                dot.setStyleSheet(
                    f"color: {pal.phase_color(rec.phase)}; font-size: 9px; background: transparent;"
                )
                rl.addWidget(dot)

                phase_tag = phase_labels.get(rec.phase, tr(lang, "pill_focus"))
                title_text = (
                    f"{rec.subject} · {phase_tag}"
                    if rec.subject and rec.phase != "focus"
                    else (rec.subject if rec.subject else phase_tag)
                )
                left = QLabel(title_text)
                left.setStyleSheet(
                    f"color: {pal.text_primary}; font-size: 12px; font-weight: 500; background: transparent;"
                )
                right = QLabel(f"{rec.duration_minutes}m · {rec.completed_at.strftime('%d/%m %H:%M')}")
                right.setProperty("class", "SubtleText")
                rl.addWidget(left, 1)
                rl.addWidget(right)
                self._recent_box.addWidget(card)

    def show_export_note(self, msg: str) -> None:
        self._export_status.setText(msg)
        self._export_status.setVisible(True)


class SettingsPanel(QWidget):
    """Behavior, audio, mini-bar opacity, and language preferences."""

    settings_changed = Signal()
    test_sound_requested = Signal()

    def __init__(
        self,
        settings: Settings,
        palettes_dir: Path = PALETTES_DIR,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._palettes_dir = palettes_dir
        self._blocking = False

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 8, 22, 12)
        layout.setSpacing(12)

        self._header = QLabel()
        self._header.setProperty("class", "SectionTitle")
        layout.addWidget(self._header)

        self._focus_note = QLabel()
        self._focus_note.setProperty("class", "SubtleText")
        self._focus_note.setWordWrap(True)
        layout.addWidget(self._focus_note)

        toggle_card = QFrame()
        toggle_card.setProperty("class", "SurfaceCard")
        tl = QVBoxLayout(toggle_card)
        tl.setContentsMargins(14, 12, 14, 12)
        tl.setSpacing(11)

        self._toggles: dict[str, tuple[QLabel, ToggleSwitch]] = {}
        for key in (
            "always_on_top",
            "auto_start_breaks",
            "auto_start_focus",
            "tick_sound",
            "notifications",
            "minimize_to_tray",
        ):
            row = QHBoxLayout()
            lbl = QLabel()
            lbl.setProperty("class", "FieldLabel")
            sw = ToggleSwitch()
            sw.toggled.connect(self._on_changed)
            row.addWidget(lbl, 1)
            row.addWidget(sw)
            tl.addLayout(row)
            self._toggles[key] = (lbl, sw)
        layout.addWidget(toggle_card)

        audio_card = QFrame()
        audio_card.setProperty("class", "SurfaceCard")
        al = QVBoxLayout(audio_card)
        al.setContentsMargins(14, 12, 14, 12)
        al.setSpacing(10)

        self._sound_lbl = QLabel()
        self._sound_lbl.setProperty("class", "FieldLabel")
        al.addWidget(self._sound_lbl)

        sound_row = QHBoxLayout()
        sound_row.setSpacing(8)
        self._combo_sound = QComboBox()
        self._combo_sound.currentIndexChanged.connect(self._on_changed)
        self._btn_test = QPushButton()
        self._btn_test.setProperty("class", "ChipBtn")
        self._btn_test.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_test.clicked.connect(self.test_sound_requested.emit)
        sound_row.addWidget(self._combo_sound, 1)
        sound_row.addWidget(self._btn_test)
        al.addLayout(sound_row)

        self._vol_lbl, self._vol_badge, self._vol_slider = _add_slider_row(al, 0, 100, self._on_changed)
        self._op_lbl, self._op_badge, self._op_slider = _add_slider_row(al, 50, 100, self._on_changed)

        lang_row = QHBoxLayout()
        self._lang_lbl = QLabel()
        self._lang_lbl.setProperty("class", "FieldLabel")
        self._combo_lang = QComboBox()
        self._combo_lang.addItem("Español", "es")
        self._combo_lang.addItem("English", "en")
        self._combo_lang.currentIndexChanged.connect(self._on_changed)
        lang_row.addWidget(self._lang_lbl, 1)
        lang_row.addWidget(self._combo_lang)
        al.addLayout(lang_row)

        layout.addWidget(audio_card)

        self._credit_lbl = QLabel()
        self._credit_lbl.setProperty("class", "SubtleText")
        self._credit_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._credit_lbl.setContentsMargins(0, 6, 0, 2)
        layout.addWidget(self._credit_lbl)

        layout.addStretch(1)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(_wrap_scroll(content))

    def sync(self, pal: ColorPalette) -> None:
        lang = self._settings.language
        self._blocking = True
        try:
            self._header.setText(tr(lang, "settings_header"))
            vals = {
                "always_on_top": self._settings.always_on_top,
                "auto_start_breaks": self._settings.auto_start_breaks,
                "auto_start_focus": self._settings.auto_start_focus,
                "tick_sound": self._settings.tick_sound,
                "notifications": self._settings.notifications_enabled,
                "minimize_to_tray": self._settings.minimize_to_tray,
            }
            for key, (lbl, sw) in self._toggles.items():
                lbl.setText(tr(lang, key))
                sw.setChecked(vals[key], animate=False)
                sw.set_colors(pal.elevated, pal.accent, "#FFFFFF" if not pal.is_light() else pal.canvas)

            self._sound_lbl.setText(tr(lang, "sound_profile"))
            self._btn_test.setText(tr(lang, "test_sound"))
            self._combo_sound.clear()
            for code, k in [
                ("bell", "sound_bell"),
                ("bowl", "sound_bowl"),
                ("chord", "sound_chord"),
                ("pulse", "sound_pulse"),
            ]:
                self._combo_sound.addItem(tr(lang, k), code)
            self._combo_sound.setCurrentIndex(max(0, self._combo_sound.findData(self._settings.sound_profile)))

            self._vol_lbl.setText(tr(lang, "sound_volume"))
            self._vol_slider.setValue(self._settings.sound_volume)
            self._vol_badge.setText(f"{self._settings.sound_volume}%")

            self._op_lbl.setText(tr(lang, "mini_opacity"))
            self._op_slider.setValue(self._settings.mini_opacity)
            self._op_badge.setText(f"{self._settings.mini_opacity}%")

            self._lang_lbl.setText(tr(lang, "language_label"))
            self._combo_lang.setCurrentIndex(max(0, self._combo_lang.findData(self._settings.language)))

            prep = "por" if lang == "es" else "by"
            self._credit_lbl.setText(f"{__app_name__} v{__version__} · {prep} {__author__}")
        finally:
            self._blocking = False

    def _on_changed(self, *args) -> None:
        if self._blocking:
            return
        self._settings.always_on_top = self._toggles["always_on_top"][1].isChecked()
        self._settings.auto_start_breaks = self._toggles["auto_start_breaks"][1].isChecked()
        self._settings.auto_start_focus = self._toggles["auto_start_focus"][1].isChecked()
        self._settings.tick_sound = self._toggles["tick_sound"][1].isChecked()
        self._settings.notifications_enabled = self._toggles["notifications"][1].isChecked()
        self._settings.minimize_to_tray = self._toggles["minimize_to_tray"][1].isChecked()

        sound_data = self._combo_sound.currentData()
        if sound_data:
            self._settings.sound_profile = str(sound_data)
        self._settings.sound_volume = self._vol_slider.value()
        self._vol_badge.setText(f"{self._settings.sound_volume}%")
        self._settings.mini_opacity = self._op_slider.value()
        self._op_badge.setText(f"{self._settings.mini_opacity}%")

        lang_data = self._combo_lang.currentData()
        if lang_data:
            self._settings.language = str(lang_data)

        self.settings_changed.emit()
