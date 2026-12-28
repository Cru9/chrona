"""Generate high-resolution multi-size Windows icon (assets/chrona.ico) and logo PNG."""

from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJECT_ROOT / "assets"
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]


def render_logo_pixmap(size: int) -> QPixmap:
    """Render Chrona's architectural obsidian & gold 270-degree chronometer emblem."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    s = float(size)
    pad = s * 0.045
    box = QRectF(pad, pad, s - pad * 2.0, s - pad * 2.0)
    corner = s * 0.24

    # 1. Deep obsidian vertical gradient squircle background
    bg_grad = QLinearGradient(QPointF(0, pad), QPointF(0, s - pad))
    bg_grad.setColorAt(0.0, QColor("#1D222D"))
    bg_grad.setColorAt(1.0, QColor("#0E1015"))
    p.setBrush(QBrush(bg_grad))
    p.setPen(QPen(QColor("#363E52"), max(1.0, s * 0.022)))
    p.drawRoundedRect(box, corner, corner)

    cx, cy = s / 2.0, s * 0.515
    radius = s * 0.305

    # 2. Subtle warm golden glow behind the chronometer arc
    glow = QRadialGradient(QPointF(cx, cy), radius * 1.48)
    glow.setColorAt(0.45, QColor(229, 169, 60, 0))
    glow.setColorAt(0.78, QColor(229, 169, 60, 56))
    glow.setColorAt(1.0, QColor(229, 169, 60, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(glow)
    p.drawEllipse(QPointF(cx, cy), radius * 1.48, radius * 1.48)

    # 3. Inner subtle scale ticks (only on >= 48px for crisp readability)
    if size >= 48:
        tick_outer = radius - s * 0.065
        for i in range(13):
            qt_deg = 225.0 - (i / 12.0) * 270.0
            rad = math.radians(qt_deg)
            major = i % 3 == 0
            t_len = s * (0.032 if major else 0.018)
            p.setPen(
                QPen(
                    QColor(229, 169, 60, 145 if major else 70),
                    max(1.0, s * (0.011 if major else 0.007)),
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                )
            )
            p.drawLine(
                QPointF(cx + math.cos(rad) * tick_outer, cy - math.sin(rad) * tick_outer),
                QPointF(cx + math.cos(rad) * (tick_outer - t_len), cy - math.sin(rad) * (tick_outer - t_len)),
            )

    # 4. Recessed 270-degree track
    arc_rect = QRectF(cx - radius, cy - radius, radius * 2.0, radius * 2.0)
    stroke_w = max(2.2, s * 0.088)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#2A3140"), stroke_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawArc(arc_rect, 225 * 16, -270 * 16)

    # 5. Active golden chronometer arc (78% sweep for dynamic, iconic silhouette)
    progress = 0.78
    span_deg = -progress * 270.0
    arc_grad = QLinearGradient(QPointF(cx - radius, cy + radius), QPointF(cx + radius, cy - radius))
    arc_grad.setColorAt(0.0, QColor("#C98520"))
    arc_grad.setColorAt(0.55, QColor("#E5A93C"))
    arc_grad.setColorAt(1.0, QColor("#F8D07A"))
    p.setPen(QPen(QBrush(arc_grad), stroke_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawArc(arc_rect, 225 * 16, int(round(span_deg * 16)))

    # 6. Precision white tip bead
    tip_rad = math.radians(225.0 + span_deg)
    tx = cx + math.cos(tip_rad) * radius
    ty = cy - math.sin(tip_rad) * radius
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#FFFDF8"))
    p.drawEllipse(QPointF(tx, ty), max(1.2, stroke_w * 0.36), max(1.2, stroke_w * 0.36))

    # 7. Center geometric diamond emblem
    d = s * 0.088
    diamond = QPainterPath()
    diamond.moveTo(cx, cy - d)
    diamond.lineTo(cx + d, cy)
    diamond.lineTo(cx, cy + d)
    diamond.lineTo(cx - d, cy)
    diamond.closeSubpath()
    p.setBrush(QBrush(QColor("#F4F5F7")))
    p.drawPath(diamond)

    # 8. Bottom tucked golden accent bar inside the arch opening
    if size >= 24:
        bar_w = s * 0.22
        bar_h = max(1.6, s * 0.032)
        p.setBrush(QColor("#E5A93C"))
        p.drawRoundedRect(QRectF(cx - bar_w / 2.0, cy + radius * 0.80, bar_w, bar_h), bar_h / 2.0, bar_h / 2.0)

    p.end()
    return pixmap


def pixmap_to_png_bytes(pixmap: QPixmap) -> bytes:
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    pixmap.save(buf, "PNG")
    data = bytes(buf.data())
    buf.close()
    return data


def write_ico(frames: list[tuple[int, bytes]], output_path: Path) -> None:
    """Write a standard Windows multi-resolution PNG-compressed .ico file."""
    count = len(frames)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + 16 * count
    entries = bytearray()
    payload = bytearray()

    for size, png_data in frames:
        dim = 0 if size >= 256 else size
        entries += struct.pack(
            "<BBBBHHII",
            dim,
            dim,
            0,
            0,
            1,
            32,
            len(png_data),
            offset,
        )
        payload += png_data
        offset += len(png_data)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(header + bytes(entries) + bytes(payload))


def main() -> int:
    _app = QGuiApplication(sys.argv)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # Save crisp 512x512 logo PNG (for README & preview)
    hero = render_logo_pixmap(512)
    hero.save(str(ASSETS_DIR / "chrona.png"), "PNG")

    # Build multi-resolution Windows .ico
    frames = [(sz, pixmap_to_png_bytes(render_logo_pixmap(sz))) for sz in ICO_SIZES]
    ico_path = ASSETS_DIR / "chrona.ico"
    write_ico(frames, ico_path)
    print(f"Generated {ico_path} ({ico_path.stat().st_size:,} bytes) and chrona.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
