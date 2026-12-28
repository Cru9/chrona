"""Weekly study consistency grid rendered with QPainter."""

from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter
from PySide6.QtWidgets import QToolTip, QWidget

from chrona_timer.themes import ColorPalette, blend_hex

MONTHS_ES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class ConsistencyGridWidget(QWidget):
    """19-week daily study consistency heatmap with recessed tiles."""

    WEEKS = 19
    CELL = 13
    GAP = 3
    TOP_OFFSET = 18

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._data: dict[date, tuple[int, int]] = {}
        self._palette: ColorPalette | None = None
        self._lang: str = "es"
        self._cells: list[tuple[QRectF, date, int, int]] = []
        self.setMouseTracking(True)

        width = self.WEEKS * (self.CELL + self.GAP) + 6
        height = self.TOP_OFFSET + 7 * (self.CELL + self.GAP) + 6
        self.setFixedSize(QSize(width, height))

    def set_data(self, data: dict[date, tuple[int, int]], palette: ColorPalette, lang: str) -> None:
        self._data = data
        self._palette = palette
        self._lang = lang
        self._rebuild_cells()
        self.update()

    def _rebuild_cells(self) -> None:
        self._cells.clear()
        today = date.today()
        monday_this_week = today - timedelta(days=today.weekday())
        start_monday = monday_this_week - timedelta(weeks=self.WEEKS - 1)

        for col in range(self.WEEKS):
            for row in range(7):
                day = start_monday + timedelta(days=col * 7 + row)
                if day > today:
                    continue
                x = 4.0 + col * (self.CELL + self.GAP)
                y = self.TOP_OFFSET + row * (self.CELL + self.GAP)
                count, mins = self._data.get(day, (0, 0))
                self._cells.append((QRectF(x, y, self.CELL, self.CELL), day, count, mins))

    def _tile_color(self, count: int) -> QColor:
        assert self._palette is not None
        base = self._palette.canvas
        accent = self._palette.phase_focus
        if count <= 0:
            return QColor(blend_hex(base, self._palette.surface, 0.22))
        if count == 1:
            return QColor(blend_hex(base, accent, 0.45))
        if count <= 3:
            return QColor(blend_hex(base, accent, 0.68))
        if count <= 5:
            return QColor(blend_hex(base, accent, 0.86))
        return QColor(accent)

    def paintEvent(self, event) -> None:  # noqa: N802
        if self._palette is None:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        months = MONTHS_ES if self._lang == "es" else MONTHS_EN
        p.setFont(QFont("Segoe UI Variable", 8))
        p.setPen(QColor(self._palette.text_muted))

        last_month = -1
        last_label_x = -100.0
        seen_cols: set[int] = set()
        for rect, day, _, _ in self._cells:
            col = int((rect.x() - 4.0) / (self.CELL + self.GAP))
            if col not in seen_cols and day.weekday() == 0:
                seen_cols.add(col)
                if day.month != last_month and (rect.x() - last_label_x) >= 30.0:
                    p.drawText(int(rect.x()), 11, months[day.month - 1])
                    last_month = day.month
                    last_label_x = rect.x()

        p.setPen(Qt.PenStyle.NoPen)
        for rect, _, count, _ in self._cells:
            p.setBrush(QBrush(self._tile_color(count)))
            p.drawRoundedRect(rect, 3.0, 3.0)
        p.end()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        pos = event.position()
        for rect, day, count, mins in self._cells:
            if rect.contains(pos):
                if self._lang == "es":
                    unit = "bloque" if count == 1 else "bloques"
                    tip = f"{day.strftime('%d/%m/%Y')} · {count} {unit} ({mins} min)"
                else:
                    unit = "block" if count == 1 else "blocks"
                    tip = f"{day.strftime('%Y-%m-%d')} · {count} {unit} ({mins} min)"
                QToolTip.showText(event.globalPosition().toPoint(), tip, self)
                return
        QToolTip.hideText()
        super().mouseMoveEvent(event)
