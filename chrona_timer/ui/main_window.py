"""Main Chrona frameless window with top phase switcher, bottom dock, and system tray."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, QSize, QStandardPaths, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from chrona_timer.audio import AudioEngine
from chrona_timer.config import (
    PALETTES_DIR,
    SETTINGS_FILE,
    STATS_DB_FILE,
    Settings,
    load_settings,
    save_settings,
)
from chrona_timer.i18n import tr
from chrona_timer.single_instance import extract_win32_message_id, get_activate_message_id
from chrona_timer.stats import StudyHistoryStore
from chrona_timer.themes import (
    ColorPalette,
    build_app_stylesheet,
    contrasting_text_for,
    get_palette_by_name,
    load_all_palettes,
)
from chrona_timer.timer_engine import CompletionEvent, Phase, SessionEngine
from chrona_timer.ui.dial_widget import ChronometerArcWidget
from chrona_timer.ui.icons import render_chrona_emblem, render_icon
from chrona_timer.ui.mini_bar import FloatingMiniBar
from chrona_timer.ui.panels import PalettesPanel, ProgressPanel, SettingsPanel, TimersPanel


class ChronaWindow(QWidget):
    """Original Chrona desktop study timer window."""

    def __init__(
        self,
        *,
        settings_path: Path | None = None,
        db_path: Path | None = None,
        palettes_dir: Path | None = None,
    ) -> None:
        super().__init__(None)
        self._settings_path = settings_path or SETTINGS_FILE
        self._palettes_dir = palettes_dir or PALETTES_DIR

        self._settings: Settings = load_settings(self._settings_path)
        self._palettes: list[ColorPalette] = load_all_palettes(self._palettes_dir)
        self._palette: ColorPalette = get_palette_by_name(self._settings.theme_name, self._palettes)
        self._settings.theme_name = self._palette.name

        self._engine = SessionEngine(self._settings)
        self._store = StudyHistoryStore(db_path or STATS_DB_FILE)
        self._audio = AudioEngine()

        self._active_tab: int = 0
        self._mini_active: bool = False
        self._force_quit: bool = False
        self._drag_offset: QPoint | None = None
        self._activate_msg_id: int = get_activate_message_id()

        # Render & query caches to keep the 100ms tick loop ultra-lightweight
        self._cached_stats_date: date | None = None
        self._cached_today_mins: int = 0
        self._cached_streak: int = 0
        self._last_tray_key: tuple[str, int, bool, str] | None = None
        self._last_cta_key: tuple[str, str, str, str] | None = None
        self._last_momentum_text: str | None = None
        self._last_cycle_btn_text: str | None = None
        self._last_title_key: tuple[str, str] | None = None

        self._setup_chrome()
        self._build_ui()
        self._setup_mini_bar()
        self._setup_tray()
        self._setup_shortcuts()

        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

        self._refresh_cached_stats(force=True)
        self._apply_always_on_top(self._settings.always_on_top, restore_visible=False)
        self._restore_position()
        self._apply_palette_and_refresh(sync_panels=True)

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------
    def _setup_chrome(self) -> None:
        self.setWindowTitle("Chrona")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(QSize(420, 588))

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)

        self._shell = QFrame()
        self._shell.setObjectName("ChronaShell")
        shadow = QGraphicsDropShadowEffect(self._shell)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 130))
        self._shell.setGraphicsEffect(shadow)
        outer.addWidget(self._shell)

        shell_layout = QVBoxLayout(self._shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)

        # ---- Top Header Bar ----
        header = QFrame()
        header.setFixedHeight(48)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 10, 12, 4)
        hl.setSpacing(4)

        self._brand_badge = QLabel("◈")
        self._brand_badge.setObjectName("BrandBadge")
        hl.addWidget(self._brand_badge)

        hl.addSpacing(4)
        self._brand_title = QLabel("CHRONA")
        self._brand_title.setObjectName("BrandTitle")
        hl.addWidget(self._brand_title)

        hl.addStretch(1)

        self._btn_mute = self._make_tool_btn(self._toggle_mute)
        self._btn_pin = self._make_tool_btn(self._toggle_pin)
        self._btn_mini = self._make_tool_btn(self._enter_mini_mode)
        self._btn_minimize = self._make_tool_btn(self.showMinimized)

        self._btn_close = QPushButton()
        self._btn_close.setObjectName("CloseWinBtn")
        self._btn_close.setFixedSize(28, 28)
        self._btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_close.clicked.connect(self.close)

        for b in (self._btn_mute, self._btn_pin, self._btn_mini, self._btn_minimize, self._btn_close):
            hl.addWidget(b)

        shell_layout.addWidget(header)

        # ---- Central View Stack ----
        self._stack = QStackedWidget()
        shell_layout.addWidget(self._stack, 1)

        self._stack.addWidget(self._build_clock_view())

        self._timers_panel = TimersPanel(self._settings)
        self._timers_panel.timers_changed.connect(self._on_timers_changed)
        self._stack.addWidget(self._timers_panel)

        self._palettes_panel = PalettesPanel(self._settings, palettes_dir=self._palettes_dir)
        self._palettes_panel.palette_selected.connect(self._on_palette_selected)
        self._palettes_panel.reload_requested.connect(self._on_reload_palettes)
        self._stack.addWidget(self._palettes_panel)

        self._progress_panel = ProgressPanel(self._settings, self._store)
        self._progress_panel.export_requested.connect(self._on_export_csv)
        self._progress_panel.clear_history_requested.connect(self._on_clear_history)
        self._stack.addWidget(self._progress_panel)

        self._settings_panel = SettingsPanel(self._settings)
        self._settings_panel.settings_changed.connect(self._on_settings_changed)
        self._settings_panel.test_sound_requested.connect(self._on_test_sound)
        self._stack.addWidget(self._settings_panel)

        # ---- Bottom Navigation Dock ----
        dock = QFrame()
        dock.setObjectName("BottomDock")
        dock.setFixedHeight(52)
        dl = QHBoxLayout(dock)
        dl.setContentsMargins(10, 8, 10, 8)
        dl.setSpacing(4)

        self._dock_buttons: list[QPushButton] = []
        for idx in range(5):
            btn = QPushButton()
            btn.setProperty("class", "DockBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, i=idx: self.set_tab(i))
            dl.addWidget(btn, 1)
            self._dock_buttons.append(btn)

        shell_layout.addWidget(dock)
        self.set_tab(0)

    def _make_tool_btn(self, slot) -> QPushButton:
        btn = QPushButton()
        btn.setProperty("class", "ToolIconBtn")
        btn.setFixedSize(28, 28)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(slot)
        return btn

    def _build_clock_view(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 6, 24, 14)
        layout.setSpacing(10)

        # Top Segmented Phase Selector
        switcher = QFrame()
        switcher.setObjectName("PhaseSwitcher")
        sl = QHBoxLayout(switcher)
        sl.setContentsMargins(4, 4, 4, 4)
        sl.setSpacing(4)

        self._phase_btns: dict[Phase, QPushButton] = {}
        for phase in (Phase.FOCUS, Phase.SHORT_BREAK, Phase.LONG_BREAK):
            btn = QPushButton()
            btn.setProperty("class", "PhasePillBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, p=phase: self._select_phase(p))
            sl.addWidget(btn, 1)
            self._phase_btns[phase] = btn
        layout.addWidget(switcher)

        # Center 270° Open Chronometer Arc
        self._dial = ChronometerArcWidget()
        layout.addWidget(self._dial, 0, Qt.AlignmentFlag.AlignCenter)

        # Study Subject Input
        self._subject_input = QLineEdit(self._settings.current_task)
        self._subject_input.setObjectName("SubjectInput")
        self._subject_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._subject_input.setMaxLength(80)
        self._subject_input.editingFinished.connect(self._on_subject_edited)
        self._subject_input.returnPressed.connect(self._subject_input.clearFocus)
        layout.addWidget(self._subject_input)

        # Horizontal Control Deck: Reset — Primary Solid Pill CTA — Skip
        deck = QHBoxLayout()
        deck.setSpacing(14)
        deck.addStretch(1)

        self._btn_reset = QPushButton()
        self._btn_reset.setProperty("class", "DeckCircleBtn")
        self._btn_reset.setFixedSize(40, 40)
        self._btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_reset.clicked.connect(self._reset_current)
        deck.addWidget(self._btn_reset)

        self._btn_cta = QPushButton()
        self._btn_cta.setObjectName("PrimaryCtaBtn")
        self._btn_cta.setFixedSize(142, 42)
        self._btn_cta.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_cta.clicked.connect(self._toggle_timer)
        deck.addWidget(self._btn_cta)

        self._btn_skip = QPushButton()
        self._btn_skip.setProperty("class", "DeckCircleBtn")
        self._btn_skip.setFixedSize(40, 40)
        self._btn_skip.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_skip.clicked.connect(self._skip_phase)
        deck.addWidget(self._btn_skip)

        deck.addStretch(1)
        layout.addLayout(deck)

        layout.addStretch(1)

        # Inline Daily Momentum Footer Strip
        momentum = QHBoxLayout()
        momentum.setContentsMargins(2, 0, 2, 0)
        self._momentum_lbl = QLabel()
        self._momentum_lbl.setProperty("class", "SubtleText")
        momentum.addWidget(self._momentum_lbl)
        momentum.addStretch(1)

        self._btn_cycle_reset = QPushButton()
        self._btn_cycle_reset.setObjectName("CycleBadgeBtn")
        self._btn_cycle_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_cycle_reset.clicked.connect(self._reset_cycle)
        momentum.addWidget(self._btn_cycle_reset)
        layout.addLayout(momentum)

        return page

    def _setup_mini_bar(self) -> None:
        self._mini = FloatingMiniBar()
        self._mini.toggle_requested.connect(self._toggle_timer)
        self._mini.skip_requested.connect(self._skip_phase)
        self._mini.expand_requested.connect(self._exit_mini_mode)
        self._mini.position_changed.connect(self._on_mini_moved)

    def _setup_tray(self) -> None:
        self._tray = QSystemTrayIcon(self)
        self._tray_menu = QMenu()

        self._act_show = QAction(self)
        self._act_show.triggered.connect(self._show_from_tray)
        self._act_mini = QAction(self)
        self._act_mini.triggered.connect(self._toggle_mini_mode)
        self._act_toggle = QAction(self)
        self._act_toggle.triggered.connect(self._toggle_timer)
        self._act_skip = QAction(self)
        self._act_skip.triggered.connect(self._skip_phase)
        self._act_reset = QAction(self)
        self._act_reset.triggered.connect(self._reset_current)
        self._act_quit = QAction(self)
        self._act_quit.triggered.connect(self._quit_app)

        self._tray_menu.addAction(self._act_show)
        self._tray_menu.addAction(self._act_mini)
        self._tray_menu.addSeparator()
        self._tray_menu.addAction(self._act_toggle)
        self._tray_menu.addAction(self._act_skip)
        self._tray_menu.addAction(self._act_reset)
        self._tray_menu.addSeparator()
        self._tray_menu.addAction(self._act_quit)

        self._tray.setContextMenu(self._tray_menu)
        self._tray.activated.connect(self._on_tray_activated)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self._tray.show()

    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+M"), self, self._toggle_mini_mode)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, self._handle_escape)

    # ------------------------------------------------------------------
    # Navigation, Screen Clamping & Styling
    # ------------------------------------------------------------------
    def set_tab(self, index: int) -> None:
        self._active_tab = index
        self._stack.setCurrentIndex(index)
        for i, btn in enumerate(self._dock_buttons):
            btn.setProperty("active", "true" if i == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if index == 3:
            self._progress_panel.refresh(self._palette)

    def _phase_color(self) -> str:
        return self._palette.phase_color(self._engine.phase.value)

    def _phase_label(self) -> str:
        return tr(self._settings.language, self._engine.phase.value)

    def _save_settings(self) -> None:
        save_settings(self._settings, self._settings_path)

    def _sync_subject_from_input(self, *, save: bool = False) -> None:
        val = self._subject_input.text().strip()
        if val != self._settings.current_task:
            self._settings.current_task = val
            if save:
                self._save_settings()

    def _refresh_cached_stats(self, *, force: bool = False) -> None:
        today = date.today()
        if not force and self._cached_stats_date == today:
            return
        _, self._cached_today_mins = self._store.get_today_summary(today)
        self._cached_streak = self._store.get_current_streak(today)
        self._cached_stats_date = today

    @staticmethod
    def _clamp_to_screens(x: int, y: int, width: int, height: int) -> tuple[int, int] | None:
        """Clamp a saved window position to whichever active monitor contains or overlaps it."""
        screens = QApplication.screens()
        if not screens:
            return None

        target_rect = QRect(x, y, width, height)
        center = target_rect.center()

        chosen_avail = None
        for scr in screens:
            avail = scr.availableGeometry()
            if avail.contains(center):
                chosen_avail = avail
                break

        if chosen_avail is None:
            for scr in screens:
                avail = scr.availableGeometry()
                if avail.intersects(target_rect):
                    chosen_avail = avail
                    break

        if chosen_avail is None:
            return None

        clamped_x = max(chosen_avail.left(), min(chosen_avail.right() - width + 1, x))
        clamped_y = max(chosen_avail.top(), min(chosen_avail.bottom() - height + 1, y))
        return clamped_x, clamped_y

    def _restore_position(self) -> None:
        if self._settings.window_x is not None and self._settings.window_y is not None:
            clamped = self._clamp_to_screens(
                self._settings.window_x,
                self._settings.window_y,
                self.width(),
                self.height(),
            )
            if clamped is not None:
                self.move(*clamped)
                return

        screen = QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            self.move(
                avail.center().x() - self.width() // 2,
                avail.center().y() - self.height() // 2,
            )

    def _apply_always_on_top(self, enabled: bool, restore_visible: bool = True) -> None:
        was_visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, enabled)
        if restore_visible and was_visible:
            self.show()

    def _apply_palette_and_refresh(self, sync_panels: bool = False) -> None:
        lang = self._settings.language
        phase_col = self._phase_color()
        qss = build_app_stylesheet(self._palette, phase_col)
        self.setStyleSheet(qss)
        self._tray_menu.setStyleSheet(qss)

        # Header & tools
        self._brand_title.setText(tr(lang, "brand"))

        mute_ic = "volume_on" if self._settings.sound_enabled else "volume_off"
        mute_col = (
            self._palette.text_secondary
            if self._settings.sound_enabled
            else self._palette.text_muted
        )
        self._btn_mute.setIcon(render_icon(mute_ic, mute_col, size=16))
        self._btn_mute.setIconSize(QSize(16, 16))
        self._btn_mute.setToolTip(tr(lang, "tooltip_mute"))

        pin_ic = "pin_active" if self._settings.always_on_top else "pin"
        pin_col = phase_col if self._settings.always_on_top else self._palette.text_secondary
        self._btn_pin.setIcon(render_icon(pin_ic, pin_col, size=16))
        self._btn_pin.setIconSize(QSize(16, 16))
        self._btn_pin.setToolTip(tr(lang, "tooltip_pin"))

        self._btn_mini.setIcon(render_icon("mini", self._palette.text_secondary, size=16))
        self._btn_mini.setIconSize(QSize(16, 16))
        self._btn_mini.setToolTip(tr(lang, "tooltip_mini"))

        self._btn_minimize.setIcon(render_icon("minimize", self._palette.text_secondary, size=15))
        self._btn_minimize.setIconSize(QSize(15, 15))
        self._btn_minimize.setToolTip(tr(lang, "tooltip_minimize"))

        self._btn_close.setIcon(render_icon("close", self._palette.text_secondary, size=15))
        self._btn_close.setIconSize(QSize(15, 15))
        self._btn_close.setToolTip(tr(lang, "tooltip_close"))

        # Phase switcher labels & active highlight
        phase_keys = {
            Phase.FOCUS: "pill_focus",
            Phase.SHORT_BREAK: "pill_short",
            Phase.LONG_BREAK: "pill_long",
        }
        for phase, btn in self._phase_btns.items():
            btn.setText(tr(lang, phase_keys[phase]))
            btn.setProperty("active", "true" if phase == self._engine.phase else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        # Subject & deck buttons
        self._subject_input.setPlaceholderText(tr(lang, "task_placeholder"))
        self._btn_reset.setIcon(render_icon("reset", self._palette.text_secondary, size=17))
        self._btn_reset.setIconSize(QSize(17, 17))
        self._btn_reset.setToolTip(tr(lang, "tooltip_reset"))

        self._btn_skip.setIcon(render_icon("skip", self._palette.text_secondary, size=17))
        self._btn_skip.setIconSize(QSize(17, 17))
        self._btn_skip.setToolTip(tr(lang, "tooltip_skip"))

        self._btn_cycle_reset.setToolTip(tr(lang, "tooltip_cycle_reset"))

        # Bottom dock labels
        dock_keys = ["nav_clock", "nav_timers", "nav_themes", "nav_stats", "nav_settings"]
        for btn, key in zip(self._dock_buttons, dock_keys):
            btn.setText(tr(lang, key))

        # Tray menu labels
        self._act_show.setText(tr(lang, "tray_show"))
        self._act_mini.setText(tr(lang, "tray_mini"))
        self._act_toggle.setText(tr(lang, "tray_toggle"))
        self._act_skip.setText(tr(lang, "tray_skip"))
        self._act_reset.setText(tr(lang, "tray_reset"))
        self._act_quit.setText(tr(lang, "tray_quit"))

        if sync_panels:
            self._timers_panel.sync()
            self._palettes_panel.sync(self._palette, self._palettes)
            self._progress_panel.refresh(self._palette)
            self._settings_panel.sync(self._palette)

        self._last_cta_key = None
        self._refresh_clock_visuals(force_tray=True)

    def _refresh_clock_visuals(self, force_tray: bool = False) -> None:
        lang = self._settings.language
        phase_col = self._phase_color()
        progress = self._engine.progress()
        time_text = self._engine.formatted_time()
        phase_label = self._phase_label()
        is_running = self._engine.is_running
        cycle_short = f"{self._engine.current_round} / {self._engine.rounds_total}"

        self._dial.set_state(
            progress=progress,
            time_text=time_text,
            phase_label=phase_label,
            cycle_text=f"{tr(lang, 'round_prefix').upper()} {cycle_short}",
            current_round=self._engine.current_round,
            rounds_total=self._engine.rounds_total,
            is_running=is_running,
            phase_color=phase_col,
            palette=self._palette,
        )

        # Primary Solid Pill CTA (dirty-checked so icon/text only redraw on state changes)
        if is_running:
            cta_text = tr(lang, "cta_pause")
            cta_icon = "pause"
        elif self._engine.has_started:
            cta_text = tr(lang, "cta_resume")
            cta_icon = "play"
        else:
            cta_text = tr(lang, "cta_start")
            cta_icon = "play"
        play_tip = tr(lang, "tooltip_play")
        cta_key = (cta_text, cta_icon, phase_col, play_tip)
        if cta_key != self._last_cta_key:
            self._last_cta_key = cta_key
            cta_fg = contrasting_text_for(phase_col)
            self._btn_cta.setText(f"  {cta_text}")
            self._btn_cta.setIcon(render_icon(cta_icon, cta_fg, size=15))
            self._btn_cta.setIconSize(QSize(15, 15))
            self._btn_cta.setToolTip(play_tip)

        # Inline momentum strip (cached stats; queries SQLite only on startup/completion/midnight)
        self._refresh_cached_stats()
        momentum_text = (
            f"{tr(lang, 'today_inline')}: {self._cached_today_mins}m  ·  "
            f"{tr(lang, 'streak_inline')}: {self._cached_streak}d"
        )
        if momentum_text != self._last_momentum_text:
            self._last_momentum_text = momentum_text
            self._momentum_lbl.setText(momentum_text)

        cycle_btn_text = f"{tr(lang, 'round_prefix')} {cycle_short}"
        if cycle_btn_text != self._last_cycle_btn_text:
            self._last_cycle_btn_text = cycle_btn_text
            self._btn_cycle_reset.setText(cycle_btn_text)

        if self._mini_active:
            self._mini.update_state(
                palette=self._palette,
                phase_color=phase_col,
                progress=progress,
                time_text=time_text,
                phase_label=phase_label,
                is_running=is_running,
                opacity_percent=self._settings.mini_opacity,
                play_tip=play_tip,
                skip_tip=tr(lang, "tooltip_skip"),
                expand_tip=tr(lang, "tooltip_expand"),
            )

        bucket = int(round(progress * 60))
        tray_key = (phase_col, bucket, is_running, self._palette.canvas)
        if force_tray or tray_key != self._last_tray_key:
            self._last_tray_key = tray_key
            emblem = render_chrona_emblem(
                self._palette.canvas,
                self._palette.border,
                phase_col,
                progress,
                is_running,
            )
            self.setWindowIcon(emblem)
            self._mini.setWindowIcon(emblem)
            self._tray.setIcon(emblem)

        title_key = (time_text, phase_label)
        if force_tray or title_key != self._last_title_key:
            self._last_title_key = title_key
            self._tray.setToolTip(f"Chrona · {time_text} ({phase_label})")
            self.setWindowTitle(f"{time_text} · {phase_label} — Chrona")

    # ------------------------------------------------------------------
    # Timer Loop & Events
    # ------------------------------------------------------------------
    def _on_tick(self) -> None:
        if not self._engine.is_running:
            return
        completion, sec_changed = self._engine.tick()
        if completion is not None:
            self._handle_completion(completion)
            return

        if (
            sec_changed
            and self._settings.sound_enabled
            and self._settings.tick_sound
            and self._engine.phase == Phase.FOCUS
        ):
            self._audio.play(self._settings.sound_profile, "tick", self._settings.sound_volume)

        self._refresh_clock_visuals()

    def _handle_completion(self, event: CompletionEvent) -> None:
        lang = self._settings.language
        self._sync_subject_from_input(save=True)
        self._store.record_block(
            phase=event.completed_phase.value,
            duration_minutes=event.duration_minutes,
            subject=self._settings.current_task,
        )
        self._refresh_cached_stats(force=True)

        is_focus = event.completed_phase == Phase.FOCUS
        if self._settings.sound_enabled:
            self._audio.play(
                self._settings.sound_profile,
                "focus_done" if is_focus else "break_done",
                self._settings.sound_volume,
            )

        if self._settings.notifications_enabled and QSystemTrayIcon.isSystemTrayAvailable():
            title = tr(lang, "notif_focus_done_title" if is_focus else "notif_break_done_title")
            body = tr(lang, "notif_focus_done_body" if is_focus else "notif_break_done_body")
            self._tray.showMessage(title, body, self._tray.icon(), 5000)

        self._progress_panel.refresh(self._palette)
        self._apply_palette_and_refresh(sync_panels=False)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _select_phase(self, phase: Phase) -> None:
        if phase == self._engine.phase:
            return
        self._engine.select_phase(phase)
        self._apply_palette_and_refresh(sync_panels=False)

    def _toggle_timer(self) -> None:
        self._engine.toggle()
        self._refresh_clock_visuals(force_tray=True)

    def _reset_current(self) -> None:
        self._engine.reset_current()
        self._refresh_clock_visuals(force_tray=True)

    def _reset_cycle(self) -> None:
        self._engine.reset_cycle()
        self._apply_palette_and_refresh(sync_panels=False)

    def _skip_phase(self) -> None:
        self._engine.skip()
        self._apply_palette_and_refresh(sync_panels=False)

    def _toggle_mute(self) -> None:
        self._settings.sound_enabled = not self._settings.sound_enabled
        self._save_settings()
        self._apply_palette_and_refresh(sync_panels=False)

    def _toggle_pin(self) -> None:
        self._settings.always_on_top = not self._settings.always_on_top
        self._save_settings()
        self._apply_always_on_top(self._settings.always_on_top)
        self._apply_palette_and_refresh(sync_panels=True)

    def _handle_escape(self) -> None:
        if self._subject_input.hasFocus():
            self._subject_input.clearFocus()
        elif self._active_tab != 0:
            self.set_tab(0)

    def _on_subject_edited(self) -> None:
        self._sync_subject_from_input(save=True)

    def _on_timers_changed(self) -> None:
        self._settings.normalize()
        self._save_settings()
        self._engine.apply_settings(self._settings)
        self._refresh_clock_visuals(force_tray=True)

    def _on_settings_changed(self) -> None:
        self._settings.normalize()
        self._save_settings()
        self._apply_always_on_top(self._settings.always_on_top)
        self._apply_palette_and_refresh(sync_panels=True)

    def _on_palette_selected(self, name: str) -> None:
        self._palette = get_palette_by_name(name, self._palettes)
        self._settings.theme_name = self._palette.name
        self._save_settings()
        self._apply_palette_and_refresh(sync_panels=True)

    def _on_reload_palettes(self) -> None:
        self._palettes = load_all_palettes(self._palettes_dir)
        self._palette = get_palette_by_name(self._settings.theme_name, self._palettes)
        self._apply_palette_and_refresh(sync_panels=True)

    def _on_test_sound(self) -> None:
        self._audio.play(self._settings.sound_profile, "focus_done", self._settings.sound_volume)

    def _on_export_csv(self) -> None:
        lang = self._settings.language
        desktop = (
            QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
            or QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
            or str(Path.home())
        )
        default_name = "chrona_history.csv" if lang == "en" else "chrona_historial.csv"
        default_path = str(Path(desktop) / default_name)
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            tr(lang, "export_csv"),
            default_path,
            "CSV (*.csv)",
        )
        if not file_path:
            return
        rows = self._store.export_csv(Path(file_path), lang=lang)
        self._progress_panel.show_export_note(f"{tr(lang, 'export_done')} ({rows})")

    def _on_clear_history(self) -> None:
        lang = self._settings.language
        box = QMessageBox(self)
        box.setWindowTitle(tr(lang, "clear_history_title"))
        box.setText(tr(lang, "clear_history_confirm"))
        box.setIcon(QMessageBox.Icon.Warning)
        box.setStyleSheet(self.styleSheet())

        btn_cancel = box.addButton(tr(lang, "cancel"), QMessageBox.ButtonRole.RejectRole)
        btn_delete = box.addButton(tr(lang, "confirm_delete"), QMessageBox.ButtonRole.DestructiveRole)
        box.setDefaultButton(btn_cancel)
        box.setEscapeButton(btn_cancel)
        box.exec()

        if box.clickedButton() is not btn_delete:
            return
        self._clear_history_confirmed()

    def _clear_history_confirmed(self) -> int:
        lang = self._settings.language
        removed = self._store.clear_all()
        self._refresh_cached_stats(force=True)
        self._progress_panel.refresh(self._palette)
        self._progress_panel.show_export_note(f"{tr(lang, 'clear_history_done')} ({removed})")
        self._refresh_clock_visuals()
        return removed

    # ------------------------------------------------------------------
    # Mini Bar & Tray
    # ------------------------------------------------------------------
    def _toggle_mini_mode(self) -> None:
        if self._mini_active:
            self._exit_mini_mode()
        else:
            self._enter_mini_mode()

    def _enter_mini_mode(self) -> None:
        self._mini_active = True
        positioned = False
        if self._settings.mini_x is not None and self._settings.mini_y is not None:
            clamped = self._clamp_to_screens(
                self._settings.mini_x,
                self._settings.mini_y,
                self._mini.width(),
                self._mini.height(),
            )
            if clamped is not None:
                self._mini.move(*clamped)
                positioned = True

        if not positioned:
            screen = QApplication.primaryScreen()
            if screen:
                avail = screen.availableGeometry()
                self._mini.move(avail.right() - self._mini.width() - 24, avail.top() + 24)

        self.hide()
        self._refresh_clock_visuals(force_tray=True)
        self._mini.show()
        self._mini.raise_()

    def _exit_mini_mode(self) -> None:
        self._mini_active = False
        self._mini.hide()
        self.show()
        self.raise_()
        self.activateWindow()
        self._refresh_clock_visuals(force_tray=True)

    def _on_mini_moved(self, x: int, y: int) -> None:
        self._settings.mini_x = x
        self._settings.mini_y = y
        self._save_settings()

    def _bring_to_front(self) -> None:
        self._show_from_tray()

    def _show_from_tray(self) -> None:
        if self._mini_active:
            self._mini.show()
            self._mini.raise_()
        else:
            self.showNormal()
            self.raise_()
            self.activateWindow()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            if self._mini_active:
                self._exit_mini_mode()
            elif self.isVisible() and not self.isMinimized():
                self.hide()
            else:
                self._show_from_tray()

    def _quit_app(self) -> None:
        self._force_quit = True
        self._sync_subject_from_input(save=False)
        pos = self.pos()
        self._settings.window_x = pos.x()
        self._settings.window_y = pos.y()
        self._save_settings()
        self._mini.close()
        self._tray.hide()
        QApplication.quit()

    # ------------------------------------------------------------------
    # Window Events
    # ------------------------------------------------------------------
    def nativeEvent(self, event_type, message):  # noqa: N802
        if self._activate_msg_id and event_type in (b"windows_generic_MSG", "windows_generic_MSG"):
            msg_id = extract_win32_message_id(message)
            if msg_id == self._activate_msg_id:
                QTimer.singleShot(0, self._bring_to_front)
                return True, 0
        return super().nativeEvent(event_type, message)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if self._subject_input.hasFocus() or self._active_tab != 0:
            super().keyPressEvent(event)
            return

        key = event.key()
        if key == Qt.Key.Key_Space:
            self._toggle_timer()
            event.accept()
            return
        if key == Qt.Key.Key_R:
            self._reset_current()
            event.accept()
            return
        if key == Qt.Key.Key_S:
            self._skip_phase()
            event.accept()
            return
        if key == Qt.Key.Key_M:
            self._toggle_mute()
            event.accept()
            return
        if key == Qt.Key.Key_T:
            self._toggle_pin()
            event.accept()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            if not self._subject_input.underMouse():
                self._subject_input.clearFocus()
                self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._drag_offset is not None:
            self._drag_offset = None
            pos = self.pos()
            self._settings.window_x = pos.x()
            self._settings.window_y = pos.y()
            self._save_settings()
        super().mouseReleaseEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        if (
            not self._force_quit
            and self._settings.minimize_to_tray
            and QSystemTrayIcon.isSystemTrayAvailable()
        ):
            event.ignore()
            self.hide()
            return
        self._quit_app()
        event.accept()
