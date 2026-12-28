"""Original custom widgets for Chrona: toggle switches, palette gallery cards, and progress strip."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from chrona_timer.themes import ColorPalette, hex_to_rgba_str
from chrona_timer.ui.icons import render_icon


class ToggleSwitch(QWidget):
    """Smooth animated toggle switch."""

    toggled = Signal(bool)

    def __init__(self, checked: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._checked = checked
        self._offset = 1.0 if checked else 0.0
        self._off_color = "#222733"
        self._on_color = "#E5A93C"
        self._thumb_color = "#F4F5F7"

        self.setFixedSize(QSize(40, 22))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)

    def _on_anim(self, value: float) -> None:
        self._offset = float(value)
        self.update()

    def set_colors(self, off_color: str, on_color: str, thumb_color: str) -> None:
        self._off_color = off_color
        self._on_color = on_color
        self._thumb_color = thumb_color
        self.update()

    def isChecked(self) -> bool:  # noqa: N802
        return self._checked

    def setChecked(self, checked: bool, animate: bool = False) -> None:  # noqa: N802
        if self._checked == checked:
            return
        self._checked = checked
        if animate:
            self._anim.stop()
            self._anim.setStartValue(self._offset)
            self._anim.setEndValue(1.0 if checked else 0.0)
            self._anim.start()
        else:
            self._offset = 1.0 if checked else 0.0
            self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked, animate=True)
            self.toggled.emit(self._checked)
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.setChecked(not self._checked, animate=True)
            self.toggled.emit(self._checked)
            event.accept()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        w, h = float(self.width()), float(self.height())
        c_off = QColor(self._off_color)
        c_on = QColor(self._on_color)
        t = self._offset
        track = QColor(
            int(c_off.red() + (c_on.red() - c_off.red()) * t),
            int(c_off.green() + (c_on.green() - c_off.green()) * t),
            int(c_off.blue() + (c_on.blue() - c_off.blue()) * t),
        )

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(track))
        p.drawRoundedRect(QRectF(0, 0, w, h), h / 2.0, h / 2.0)

        pad = 3.0
        thumb_d = h - pad * 2.0
        thumb_x = pad + (w - thumb_d - pad * 2.0) * t
        p.setBrush(QBrush(QColor(self._thumb_color)))
        p.drawEllipse(QRectF(thumb_x, pad, thumb_d, thumb_d))
        p.end()


class _PalettePreviewBar(QWidget):
    """Architectural horizontal color bar preview inside a PaletteCard."""

    def __init__(self, pal: ColorPalette, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pal = pal
        self.setFixedHeight(24)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        w, h = float(self.width()), float(self.height())
        # Canvas miniature card
        p.setPen(QPen(QColor(self._pal.border), 1.0))
        p.setBrush(QBrush(QColor(self._pal.canvas)))
        p.drawRoundedRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0), 6.0, 6.0)

        # Mini 3-phase bars inside preview
        p.setPen(Qt.PenStyle.NoPen)
        inner_w = (w - 20.0) / 3.0
        colors = [self._pal.phase_focus, self._pal.phase_short, self._pal.phase_long]
        for i, c in enumerate(colors):
            x = 6.0 + i * (inner_w + 4.0)
            p.setBrush(QBrush(QColor(c)))
            p.drawRoundedRect(QRectF(x, 7.0, inner_w, h - 14.0), 3.0, 3.0)
        p.end()


class PaletteGalleryCard(QFrame):
    """Compact 2-column gallery tile representing a Chrona visual palette."""

    selected = Signal(str)

    def __init__(
        self,
        palette: ColorPalette,
        active: bool,
        ui_palette: ColorPalette,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.palette_name = palette.name
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(68)

        border_col = ui_palette.accent if active else hex_to_rgba_str(ui_palette.border, 0.45)
        bg_col = hex_to_rgba_str(ui_palette.accent, 0.12) if active else ui_palette.surface
        hover_col = (
            hex_to_rgba_str(ui_palette.accent, 0.18)
            if active
            else ui_palette.elevated
        )

        self.setStyleSheet(
            f"""
            PaletteGalleryCard {{
                background-color: {bg_col};
                border: 1px solid {border_col};
                border-radius: 11px;
            }}
            PaletteGalleryCard:hover {{
                background-color: {hover_col};
                border-color: {ui_palette.accent};
            }}
            """
        )

        v = QVBoxLayout(self)
        v.setContentsMargins(10, 8, 10, 8)
        v.setSpacing(6)

        v.addWidget(_PalettePreviewBar(palette))

        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 0, 0, 0)
        bottom.setSpacing(4)

        name_lbl = QLabel(palette.name)
        name_lbl.setStyleSheet(
            f"color: {ui_palette.text_primary}; font-size: 11px; font-weight: {'700' if active else '500'}; background: transparent;"
        )
        bottom.addWidget(name_lbl, 1)

        if active:
            chk = QLabel()
            chk.setFixedSize(14, 14)
            chk.setPixmap(render_icon("check", ui_palette.accent, size=14, stroke=2.2).pixmap(14, 14))
            bottom.addWidget(chk)

        v.addLayout(bottom)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.selected.emit(self.palette_name)
        super().mouseReleaseEvent(event)


class LinearProgressStrip(QWidget):
    """Sleek edge-to-edge linear progress bar for Chrona's floating mini bar."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._progress: float = 1.0
        self._track_color: str = "#222733"
        self._fill_color: str = "#E5A93C"
        self.setFixedHeight(4)

    def set_state(self, progress: float, track_color: str, fill_color: str) -> None:
        self._progress = max(0.0, min(1.0, progress))
        self._track_color = track_color
        self._fill_color = fill_color
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(self._track_color)))
        p.drawRoundedRect(QRectF(0, 0, w, h), h / 2.0, h / 2.0)

        fill_w = w * self._progress
        if fill_w > 1.5:
            p.setBrush(QBrush(QColor(self._fill_color)))
            p.drawRoundedRect(QRectF(0, 0, fill_w, h), h / 2.0, h / 2.0)
        p.end()
