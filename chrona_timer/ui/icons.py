"""Crisp QPainter vector icon renderer and Chrona taskbar/tray emblem."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap


def render_icon(name: str, color: str, size: int = 20, stroke: float = 1.8) -> QIcon:
    """Render an antialiased vector icon at 2x HiDPI resolution."""
    dpr = 2
    px = size * dpr
    pixmap = QPixmap(px, px)
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)

    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    qcolor = QColor(color)
    pen = QPen(qcolor, stroke, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    s = float(size)

    if name == "minimize":
        p.drawLine(QPointF(s * 0.24, s * 0.54), QPointF(s * 0.76, s * 0.54))

    elif name == "close":
        p.drawLine(QPointF(s * 0.28, s * 0.28), QPointF(s * 0.72, s * 0.72))
        p.drawLine(QPointF(s * 0.72, s * 0.28), QPointF(s * 0.28, s * 0.72))

    elif name == "mini":
        p.drawRoundedRect(QRectF(s * 0.14, s * 0.24, s * 0.72, s * 0.52), 3.0, 3.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(qcolor))
        p.drawRoundedRect(QRectF(s * 0.24, s * 0.60, s * 0.52, s * 0.08), 1.0, 1.0)

    elif name == "expand":
        p.drawLine(QPointF(s * 0.56, s * 0.24), QPointF(s * 0.76, s * 0.24))
        p.drawLine(QPointF(s * 0.76, s * 0.24), QPointF(s * 0.76, s * 0.44))
        p.drawLine(QPointF(s * 0.76, s * 0.24), QPointF(s * 0.52, s * 0.48))
        p.drawLine(QPointF(s * 0.44, s * 0.76), QPointF(s * 0.24, s * 0.76))
        p.drawLine(QPointF(s * 0.24, s * 0.76), QPointF(s * 0.24, s * 0.56))
        p.drawLine(QPointF(s * 0.24, s * 0.76), QPointF(s * 0.48, s * 0.52))

    elif name == "play":
        p.setBrush(QBrush(qcolor))
        p.setPen(QPen(qcolor, 1.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        path = QPainterPath()
        path.moveTo(s * 0.32, s * 0.22)
        path.lineTo(s * 0.78, s * 0.50)
        path.lineTo(s * 0.32, s * 0.78)
        path.closeSubpath()
        p.drawPath(path)

    elif name == "pause":
        p.setBrush(QBrush(qcolor))
        p.setPen(Qt.PenStyle.NoPen)
        w = s * 0.17
        h = s * 0.54
        y = s * 0.23
        p.drawRoundedRect(QRectF(s * 0.27, y, w, h), 2.0, 2.0)
        p.drawRoundedRect(QRectF(s * 0.56, y, w, h), 2.0, 2.0)

    elif name == "reset":
        rect = QRectF(s * 0.22, s * 0.22, s * 0.56, s * 0.56)
        p.drawArc(rect, 35 * 16, 285 * 16)
        path = QPainterPath()
        path.moveTo(s * 0.68, s * 0.16)
        path.lineTo(s * 0.76, s * 0.34)
        path.lineTo(s * 0.57, s * 0.34)
        p.drawPath(path)

    elif name == "skip":
        p.setBrush(QBrush(qcolor))
        path = QPainterPath()
        path.moveTo(s * 0.24, s * 0.26)
        path.lineTo(s * 0.58, s * 0.50)
        path.lineTo(s * 0.24, s * 0.74)
        path.closeSubpath()
        p.drawPath(path)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawLine(QPointF(s * 0.72, s * 0.26), QPointF(s * 0.72, s * 0.74))

    elif name == "volume_on":
        path = QPainterPath()
        path.moveTo(s * 0.18, s * 0.40)
        path.lineTo(s * 0.34, s * 0.40)
        path.lineTo(s * 0.52, s * 0.24)
        path.lineTo(s * 0.52, s * 0.76)
        path.lineTo(s * 0.34, s * 0.60)
        path.lineTo(s * 0.18, s * 0.60)
        path.closeSubpath()
        p.drawPath(path)
        p.drawArc(QRectF(s * 0.50, s * 0.34, s * 0.22, s * 0.32), -55 * 16, 110 * 16)
        p.drawArc(QRectF(s * 0.56, s * 0.24, s * 0.28, s * 0.52), -55 * 16, 110 * 16)

    elif name == "volume_off":
        path = QPainterPath()
        path.moveTo(s * 0.18, s * 0.40)
        path.lineTo(s * 0.34, s * 0.40)
        path.lineTo(s * 0.50, s * 0.24)
        path.lineTo(s * 0.50, s * 0.76)
        path.lineTo(s * 0.34, s * 0.60)
        path.lineTo(s * 0.18, s * 0.60)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(s * 0.62, s * 0.38), QPointF(s * 0.84, s * 0.62))
        p.drawLine(QPointF(s * 0.84, s * 0.38), QPointF(s * 0.62, s * 0.62))

    elif name in ("pin", "pin_active"):
        if name == "pin_active":
            p.setBrush(QBrush(QColor(qcolor.red(), qcolor.green(), qcolor.blue(), 65)))
        path = QPainterPath()
        path.moveTo(s * 0.34, s * 0.22)
        path.lineTo(s * 0.66, s * 0.22)
        path.lineTo(s * 0.60, s * 0.48)
        path.lineTo(s * 0.72, s * 0.58)
        path.lineTo(s * 0.28, s * 0.58)
        path.lineTo(s * 0.40, s * 0.48)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(s * 0.50, s * 0.58), QPointF(s * 0.50, s * 0.82))

    elif name == "check":
        path = QPainterPath()
        path.moveTo(s * 0.22, s * 0.52)
        path.lineTo(s * 0.42, s * 0.72)
        path.lineTo(s * 0.78, s * 0.30)
        p.drawPath(path)

    p.end()
    return QIcon(pixmap)


def render_chrona_emblem(
    canvas_hex: str,
    track_hex: str,
    accent_hex: str,
    progress: float,
    is_running: bool,
) -> QIcon:
    """Render Chrona's signature squircle emblem with a live 270-degree chronometer arc."""
    size = 64
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    # Rounded square architectural badge
    p.setPen(QPen(QColor(track_hex), 2.5))
    p.setBrush(QBrush(QColor(canvas_hex)))
    p.drawRoundedRect(QRectF(3, 3, size - 6, size - 6), 16.0, 16.0)

    # 270-degree chronometer track
    arc_rect = QRectF(12, 12, size - 24, size - 24)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(track_hex), 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawArc(arc_rect, 225 * 16, -270 * 16)

    clamped = max(0.0, min(1.0, progress))
    if clamped > 0.005:
        p.setPen(QPen(QColor(accent_hex), 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(arc_rect, 225 * 16, int(round(-clamped * 270.0 * 16)))

    # Center geometric diamond pip
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(QColor(accent_hex) if is_running else QColor(track_hex)))
    cx, cy = size / 2.0, size / 2.0
    d = 5.5 if is_running else 4.2
    diamond = QPainterPath()
    diamond.moveTo(cx, cy - d)
    diamond.lineTo(cx + d, cy)
    diamond.lineTo(cx, cy + d)
    diamond.lineTo(cx - d, cy)
    diamond.closeSubpath()
    p.drawPath(diamond)

    p.end()
    return QIcon(pixmap)
