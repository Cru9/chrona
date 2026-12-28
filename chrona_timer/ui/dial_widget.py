"""Signature 270-degree architectural chronometer gauge widget for Chrona."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from chrona_timer.themes import ColorPalette


class ChronometerArcWidget(QWidget):
    """Open 270-degree horological gauge with tucked cycle indicator bars."""

    START_DEG = 225.0  # 7:30 o'clock in Qt angle coords (CCW from 3 o'clock)
    SWEEP_DEG = 270.0  # Sweeps clockwise through 12 o'clock to 4:30 o'clock

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._progress: float = 1.0
        self._time_text: str = "25:00"
        self._phase_label: str = "ENFOQUE"
        self._cycle_text: str = "1 / 4"
        self._current_round: int = 1
        self._rounds_total: int = 4
        self._is_running: bool = False
        self._phase_color: str = "#E5A93C"
        self._palette: ColorPalette | None = None
        self.setFixedSize(QSize(268, 240))

    def set_state(
        self,
        *,
        progress: float,
        time_text: str,
        phase_label: str,
        cycle_text: str,
        current_round: int,
        rounds_total: int,
        is_running: bool,
        phase_color: str,
        palette: ColorPalette,
    ) -> None:
        self._progress = max(0.0, min(1.0, progress))
        self._time_text = time_text
        self._phase_label = phase_label
        self._cycle_text = cycle_text
        self._current_round = max(1, current_round)
        self._rounds_total = max(1, rounds_total)
        self._is_running = is_running
        self._phase_color = phase_color
        self._palette = palette
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        if self._palette is None:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        w = float(self.width())
        cx = w / 2.0
        cy = 128.0
        radius = 104.0

        accent_q = QColor(self._phase_color)
        track_q = QColor(self._palette.elevated)
        border_q = QColor(self._palette.border)
        fg_q = QColor(self._palette.text_primary)
        muted_q = QColor(self._palette.text_muted)

        # 1. Soft atmospheric radial aura behind the chronometer
        aura = QRadialGradient(QPointF(cx, cy), radius + 22.0)
        aura_alpha = 32 if self._is_running else 12
        aura.setColorAt(0.55, QColor(accent_q.red(), accent_q.green(), accent_q.blue(), 0))
        aura.setColorAt(0.84, QColor(accent_q.red(), accent_q.green(), accent_q.blue(), aura_alpha))
        aura.setColorAt(1.0, QColor(accent_q.red(), accent_q.green(), accent_q.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(aura)
        p.drawEllipse(QPointF(cx, cy), radius + 22.0, radius + 22.0)

        # 2. Architectural inner scale ticks along the 270-degree sweep (every 10 degrees)
        tick_outer = radius - 14.0
        steps = 27
        for i in range(steps + 1):
            qt_deg = self.START_DEG - (i / steps) * self.SWEEP_DEG
            rad = math.radians(qt_deg)
            is_cardinal = (i % 9 == 0)
            is_major = (i % 3 == 0)
            t_len = 7.0 if is_cardinal else (4.5 if is_major else 2.5)
            alpha = 115 if is_cardinal else (60 if is_major else 30)
            tick_c = QColor(accent_q.red(), accent_q.green(), accent_q.blue(), alpha) if (
                is_cardinal and (i / steps) <= self._progress
            ) else QColor(muted_q.red(), muted_q.green(), muted_q.blue(), alpha)
            p.setPen(QPen(tick_c, 1.5 if is_cardinal else 1.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            x1 = cx + math.cos(rad) * tick_outer
            y1 = cy - math.sin(rad) * tick_outer
            x2 = cx + math.cos(rad) * (tick_outer - t_len)
            y2 = cy - math.sin(rad) * (tick_outer - t_len)
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        # 3. Recessed 270-degree track arc
        arc_rect = QRectF(cx - radius, cy - radius, radius * 2.0, radius * 2.0)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(border_q, 9.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(arc_rect, int(self.START_DEG * 16), int(-self.SWEEP_DEG * 16))
        p.setPen(QPen(track_q, 7.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(arc_rect, int(self.START_DEG * 16), int(-self.SWEEP_DEG * 16))

        # 4. Active illuminated 270-degree progress arc
        if self._progress > 0.002:
            span_deg = -self._progress * self.SWEEP_DEG
            halo_c = QColor(accent_q.red(), accent_q.green(), accent_q.blue(), 52 if self._is_running else 22)
            p.setPen(QPen(halo_c, 13.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(arc_rect, int(self.START_DEG * 16), int(round(span_deg * 16)))

            p.setPen(QPen(accent_q, 7.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(arc_rect, int(self.START_DEG * 16), int(round(span_deg * 16)))

            # Precision tip bead at the leading edge
            tip_qt_rad = math.radians(self.START_DEG + span_deg)
            tx = cx + math.cos(tip_qt_rad) * radius
            ty = cy - math.sin(tip_qt_rad) * radius
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 235 if self._is_running else 155))
            p.drawEllipse(QPointF(tx, ty), 3.2, 3.2)

        # 5. Top Phase Pill Badge inside the upper dial
        badge_font = QFont("Segoe UI Variable", 8)
        badge_font.setWeight(QFont.Weight.Bold)
        badge_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2.0)
        p.setFont(badge_font)
        fm = p.fontMetrics()
        text_w = fm.horizontalAdvance(self._phase_label)
        pill_w = text_w + 26.0
        pill_h = 21.0
        pill_rect = QRectF(cx - pill_w / 2.0, cy - 58.0, pill_w, pill_h)

        p.setPen(QPen(QColor(accent_q.red(), accent_q.green(), accent_q.blue(), 85), 1.0))
        p.setBrush(QBrush(QColor(accent_q.red(), accent_q.green(), accent_q.blue(), 26)))
        p.drawRoundedRect(pill_rect, pill_h / 2.0, pill_h / 2.0)

        # Status dot inside badge
        dot_c = accent_q if self._is_running else QColor(accent_q.red(), accent_q.green(), accent_q.blue(), 130)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(dot_c)
        p.drawEllipse(QPointF(pill_rect.left() + 10.5, pill_rect.center().y()), 2.8, 2.8)

        p.setPen(accent_q)
        text_pill_rect = QRectF(pill_rect.left() + 14.0, pill_rect.top(), pill_w - 18.0, pill_h)
        p.drawText(text_pill_rect, Qt.AlignmentFlag.AlignCenter, self._phase_label)

        # 6. Bold Editorial Countdown Numerals
        time_font = QFont("Segoe UI Variable Display", 42 if len(self._time_text) <= 5 else 32)
        time_font.setWeight(QFont.Weight.DemiBold)
        time_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2)
        p.setFont(time_font)
        p.setPen(fg_q)
        time_rect = QRectF(cx - 88.0, cy - 28.0, 176.0, 60.0)
        p.drawText(time_rect, Qt.AlignmentFlag.AlignCenter, self._time_text)

        # 7. Tucked Cycle Progress Capsules inside the open bottom arch
        n = min(12, self._rounds_total)
        seg_w = 14.0 if n <= 6 else 9.0
        seg_h = 4.0
        seg_gap = 5.0 if n <= 6 else 3.5
        total_w = n * seg_w + (n - 1) * seg_gap
        start_x = cx - total_w / 2.0
        seg_y = cy + 68.0

        p.setPen(Qt.PenStyle.NoPen)
        for idx in range(1, n + 1):
            sx = start_x + (idx - 1) * (seg_w + seg_gap)
            if idx < self._current_round:
                p.setBrush(QColor(accent_q.red(), accent_q.green(), accent_q.blue(), 220))
            elif idx == self._current_round:
                p.setBrush(accent_q)
            else:
                p.setBrush(QColor(border_q.red(), border_q.green(), border_q.blue(), 140))
            p.drawRoundedRect(QRectF(sx, seg_y, seg_w, seg_h), 2.0, 2.0)

        # Cycle numeric caption beneath segments
        cap_font = QFont("Segoe UI Variable", 8)
        cap_font.setWeight(QFont.Weight.Medium)
        cap_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.0)
        p.setFont(cap_font)
        p.setPen(muted_q)
        p.drawText(QRectF(cx - 60.0, seg_y + 9.0, 120.0, 16.0), Qt.AlignmentFlag.AlignCenter, self._cycle_text)

        p.end()
