"""Compact Always-on-Top floating horizontal bar with bottom progress edge."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QSize, Qt, Signal
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from chrona_timer.themes import ColorPalette, build_app_stylesheet, contrasting_text_for
from chrona_timer.ui.controls import LinearProgressStrip
from chrona_timer.ui.icons import render_icon


class FloatingMiniBar(QWidget):
    """Floating horizontal timer bar with an architectural linear progress edge."""

    toggle_requested = Signal()
    skip_requested = Signal()
    expand_requested = Signal()
    position_changed = Signal(int, int)

    def __init__(self) -> None:
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(QSize(316, 78))

        self._drag_offset: QPoint | None = None
        self._last_style_key: tuple[ColorPalette, str] | None = None
        self._last_opacity: int | None = None
        self._last_play_key: tuple[bool, str, str] | None = None
        self._last_dot_key: tuple[bool, str, str] | None = None
        self._last_tool_key: tuple[str, str, str] | None = None
        self._last_time_text: str | None = None
        self._last_phase_label: str | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)

        self._shell = QFrame()
        self._shell.setObjectName("MiniShell")
        shadow = QGraphicsDropShadowEffect(self._shell)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 130))
        self._shell.setGraphicsEffect(shadow)
        outer.addWidget(self._shell)

        shell_v = QVBoxLayout(self._shell)
        shell_v.setContentsMargins(14, 8, 10, 8)
        shell_v.setSpacing(6)

        row = QHBoxLayout()
        row.setSpacing(10)

        self._status_dot = QLabel("●")
        self._status_dot.setStyleSheet("font-size: 11px; background: transparent;")
        row.addWidget(self._status_dot)

        self._time_lbl = QLabel("25:00")
        row.addWidget(self._time_lbl)

        self._phase_lbl = QLabel("ENFOQUE")
        row.addWidget(self._phase_lbl, 1)

        self._btn_play = QPushButton()
        self._btn_play.setFixedSize(32, 32)
        self._btn_play.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_play.clicked.connect(self.toggle_requested.emit)
        row.addWidget(self._btn_play)

        self._btn_skip = QPushButton()
        self._btn_skip.setProperty("class", "ToolIconBtn")
        self._btn_skip.setFixedSize(28, 28)
        self._btn_skip.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_skip.clicked.connect(self.skip_requested.emit)
        row.addWidget(self._btn_skip)

        self._btn_expand = QPushButton()
        self._btn_expand.setProperty("class", "ToolIconBtn")
        self._btn_expand.setFixedSize(28, 28)
        self._btn_expand.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_expand.clicked.connect(self.expand_requested.emit)
        row.addWidget(self._btn_expand)

        shell_v.addLayout(row)

        self._progress_bar = LinearProgressStrip()
        shell_v.addWidget(self._progress_bar)

        QShortcut(QKeySequence(Qt.Key.Key_Space), self, self.toggle_requested.emit)
        QShortcut(QKeySequence("Ctrl+M"), self, self.expand_requested.emit)
        QShortcut(QKeySequence(Qt.Key.Key_S), self, self.skip_requested.emit)

    def update_state(
        self,
        *,
        palette: ColorPalette,
        phase_color: str,
        progress: float,
        time_text: str,
        phase_label: str,
        is_running: bool,
        opacity_percent: int,
        play_tip: str,
        skip_tip: str,
        expand_tip: str,
    ) -> None:
        style_key = (palette, phase_color)
        if style_key != self._last_style_key:
            self._last_style_key = style_key
            self.setStyleSheet(build_app_stylesheet(palette, phase_color))
            self._time_lbl.setStyleSheet(
                "font-family: 'Segoe UI Variable Display', 'Segoe UI'; "
                f"font-size: 20px; font-weight: 700; color: {palette.text_primary}; "
                "background: transparent;"
            )
            self._phase_lbl.setStyleSheet(
                "font-size: 9px; font-weight: 700; letter-spacing: 1.5px; "
                f"color: {palette.text_secondary}; background: transparent;"
            )

        if opacity_percent != self._last_opacity:
            self._last_opacity = opacity_percent
            self.setWindowOpacity(max(0.5, min(1.0, opacity_percent / 100.0)))

        dot_key = (is_running, phase_color, palette.text_muted)
        if dot_key != self._last_dot_key:
            self._last_dot_key = dot_key
            dot_col = phase_color if is_running else palette.text_muted
            self._status_dot.setStyleSheet(
                f"font-size: 10px; color: {dot_col}; background: transparent;"
            )

        if time_text != self._last_time_text:
            self._last_time_text = time_text
            self._time_lbl.setText(time_text)

        if phase_label != self._last_phase_label:
            self._last_phase_label = phase_label
            self._phase_lbl.setText(phase_label)

        play_key = (is_running, phase_color, play_tip)
        if play_key != self._last_play_key:
            self._last_play_key = play_key
            btn_fg = contrasting_text_for(phase_color)
            self._btn_play.setStyleSheet(
                f"background-color: {phase_color}; border: none; border-radius: 16px;"
            )
            self._btn_play.setIcon(render_icon("pause" if is_running else "play", btn_fg, size=15))
            self._btn_play.setIconSize(QSize(15, 15))
            self._btn_play.setToolTip(play_tip)

        tool_key = (palette.text_secondary, skip_tip, expand_tip)
        if tool_key != self._last_tool_key:
            self._last_tool_key = tool_key
            self._btn_skip.setIcon(render_icon("skip", palette.text_secondary, size=15))
            self._btn_skip.setIconSize(QSize(15, 15))
            self._btn_skip.setToolTip(skip_tip)

            self._btn_expand.setIcon(render_icon("expand", palette.text_secondary, size=15))
            self._btn_expand.setIconSize(QSize(15, 15))
            self._btn_expand.setToolTip(expand_tip)

        self._progress_bar.set_state(progress, palette.elevated, phase_color)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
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
            self.position_changed.emit(pos.x(), pos.y())
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.expand_requested.emit()
        super().mouseDoubleClickEvent(event)
