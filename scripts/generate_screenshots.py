"""Generate real high-DPI showcase screenshots of Chrona for the GitHub README."""

from __future__ import annotations

import os
import random
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

# Allow running cleanly even if another Chrona instance is open
os.environ["CHRONA_ALLOW_MULTI"] = "1"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

from chrona_timer.config import Settings, save_settings  # noqa: E402
from chrona_timer.stats import StudyHistoryStore  # noqa: E402
from chrona_timer.themes import get_palette_by_name, load_all_palettes  # noqa: E402
from chrona_timer.timer_engine import Phase  # noqa: E402
from chrona_timer.ui.main_window import ChronaWindow  # noqa: E402
from chrona_timer.ui.mini_bar import FloatingMiniBar  # noqa: E402

SCREENSHOTS_DIR = PROJECT_ROOT / "assets" / "screenshots"
DPR = 2


def seed_demo_history(db_path: Path) -> None:
    """Populate an isolated temporary SQLite database with realistic study history."""
    store = StudyHistoryStore(db_path)
    today = date.today()
    rng = random.Random(42)

    subjects = [
        "Arquitectura de Software",
        "Estructuras de Datos",
        "Cálculo Vectorial",
        "Sistemas Operativos",
        "Bases de Datos",
        "Redes de Computadoras",
        "Diseño de Algoritmos",
    ]

    # Populate 19 weeks of organic consistency data
    for days_ago in range(132, 0, -1):
        d = today - timedelta(days=days_ago)
        if days_ago <= 9:
            # Solid recent 9-day streak
            blocks = rng.choice([2, 3, 4, 5])
        else:
            # Natural study cadence (mostly active weekdays, occasional weekends)
            chance = 0.78 if d.weekday() < 5 else 0.45
            if rng.random() > chance:
                continue
            blocks = rng.choices([1, 2, 3, 4, 5, 6], weights=[15, 25, 25, 18, 12, 5])[0]

        for idx in range(blocks):
            hour = min(22, 9 + idx * 2)
            dur = rng.choice([25, 25, 45, 50])
            store.record_block(
                "focus",
                dur,
                rng.choice(subjects),
                datetime(d.year, d.month, d.day, hour, rng.choice([0, 15, 30, 45])),
            )

    # Today's clean featured blocks
    today_entries = [
        (10, 15, 25, "Arquitectura de Software"),
        (11, 5, 50, "Estructuras de Datos"),
        (14, 30, 25, "Cálculo Vectorial"),
        (16, 10, 25, "Sistemas Operativos"),
    ]
    for hr, mn, dur, subj in today_entries:
        store.record_block(
            "focus",
            dur,
            subj,
            datetime(today.year, today.month, today.day, hr, mn),
        )


def render_widget_2x(widget: QWidget) -> QPixmap:
    """Render any QWidget cleanly off-screen at 2x DPI without flashing on desktop."""
    widget.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    widget.show()
    QApplication.processEvents()
    QApplication.processEvents()

    pixmap = QPixmap(widget.width() * DPR, widget.height() * DPR)
    pixmap.setDevicePixelRatio(DPR)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    widget.render(painter, QPoint(0, 0))
    painter.end()

    widget.hide()
    return pixmap


def capture_window(
    tmp_root: Path,
    db_path: Path,
    *,
    theme_name: str,
    tab: int = 0,
    phase: Phase = Phase.FOCUS,
    remaining_ratio: float = 0.74,
    is_running: bool = True,
    current_round: int = 2,
    subject: str = "Arquitectura de Software",
    focus_minutes: int = 25,
    always_on_top: bool = False,
) -> QPixmap:
    settings_path = tmp_root / f"settings_{theme_name.replace(' ', '_')}_{tab}.json"
    settings = Settings(
        focus_minutes=focus_minutes,
        short_break_minutes=5,
        long_break_minutes=15,
        rounds_before_long_break=4,
        theme_name=theme_name,
        language="es",
        always_on_top=always_on_top,
        auto_start_breaks=True,
        auto_start_focus=False,
        sound_enabled=True,
        sound_volume=80,
        sound_profile="bell",
        tick_sound=False,
        notifications_enabled=True,
        minimize_to_tray=True,
        mini_opacity=94,
        current_task=subject,
    )
    save_settings(settings, settings_path)

    win = ChronaWindow(
        settings_path=settings_path,
        db_path=db_path,
        palettes_dir=PROJECT_ROOT / "palettes",
    )
    try:
        win._timer.stop()
        win._tray.hide()
        win._engine.select_phase(phase)
        win._engine.current_round = current_round
        win._engine.remaining_seconds = win._engine.total_seconds * remaining_ratio
        win._engine.is_running = is_running
        win._apply_palette_and_refresh(sync_panels=True)
        win.set_tab(tab)
        QApplication.processEvents()
        return render_widget_2x(win)
    finally:
        win._force_quit = True
        win._timer.stop()
        win._mini.close()
        win._tray.hide()
        win.close()


def capture_mini_bar(
    *,
    theme_name: str,
    phase: str,
    phase_label: str,
    time_text: str,
    progress: float,
    is_running: bool = True,
) -> QPixmap:
    palettes = load_all_palettes(PROJECT_ROOT / "palettes")
    pal = get_palette_by_name(theme_name, palettes)
    phase_col = pal.phase_color(phase)

    bar = FloatingMiniBar()
    try:
        bar.update_state(
            palette=pal,
            phase_color=phase_col,
            progress=progress,
            time_text=time_text,
            phase_label=phase_label,
            is_running=is_running,
            opacity_percent=100,
            play_tip="",
            skip_tip="",
            expand_tip="",
        )
        return render_widget_2x(bar)
    finally:
        bar.close()


def create_studio_canvas(
    width: int,
    height: int,
    *,
    glow_left: QColor,
    glow_right: QColor,
) -> QPixmap:
    """Create a sleek dark architectural showcase backdrop at 2x DPI."""
    canvas = QPixmap(width * DPR, height * DPR)
    canvas.setDevicePixelRatio(DPR)
    canvas.fill(Qt.GlobalColor.transparent)

    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    bg = QLinearGradient(QPointF(0, 0), QPointF(width, height))
    bg.setColorAt(0.0, QColor("#0A0D14"))
    bg.setColorAt(0.5, QColor("#0F131D"))
    bg.setColorAt(1.0, QColor("#090C12"))
    p.setPen(QPen(QColor("#232A3B"), 1.5))
    p.setBrush(QBrush(bg))
    p.drawRoundedRect(QRectF(1, 1, width - 2, height - 2), 20.0, 20.0)

    # Subtle ambient radial highlights
    g1 = QRadialGradient(QPointF(width * 0.22, height * 0.35), width * 0.38)
    g1.setColorAt(0.0, QColor(glow_left.red(), glow_left.green(), glow_left.blue(), 42))
    g1.setColorAt(1.0, QColor(glow_left.red(), glow_left.green(), glow_left.blue(), 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g1)
    p.drawRoundedRect(QRectF(2, 2, width - 4, height - 4), 19.0, 19.0)

    g2 = QRadialGradient(QPointF(width * 0.78, height * 0.65), width * 0.38)
    g2.setColorAt(0.0, QColor(glow_right.red(), glow_right.green(), glow_right.blue(), 38))
    g2.setColorAt(1.0, QColor(glow_right.red(), glow_right.green(), glow_right.blue(), 0))
    p.setBrush(g2)
    p.drawRoundedRect(QRectF(2, 2, width - 4, height - 4), 19.0, 19.0)

    # Subtle architectural dot grid
    p.setBrush(QColor(255, 255, 255, 11))
    step = 28
    for gx in range(28, width - 20, step):
        for gy in range(28, height - 20, step):
            p.drawEllipse(QPointF(gx, gy), 0.9, 0.9)

    p.end()
    return canvas


def draw_caption(p: QPainter, x: float, y: float, w: float, title: str, subtitle: str) -> None:
    title_font = QFont("Segoe UI Variable", 11)
    title_font.setWeight(QFont.Weight.DemiBold)
    p.setFont(title_font)
    p.setPen(QColor("#E8ECF4"))
    p.drawText(QRectF(x, y, w, 20), Qt.AlignmentFlag.AlignCenter, title)

    sub_font = QFont("Segoe UI Variable", 9)
    p.setFont(sub_font)
    p.setPen(QColor("#8B95AA"))
    p.drawText(QRectF(x, y + 20, w, 18), Qt.AlignmentFlag.AlignCenter, subtitle)


def build_hero_image(tmp_root: Path, db_path: Path) -> None:
    dark_win = capture_window(
        tmp_root,
        db_path,
        theme_name="Obsidian Gold",
        tab=0,
        phase=Phase.FOCUS,
        remaining_ratio=0.748,
        is_running=True,
        current_round=2,
        subject="Arquitectura de Software",
        always_on_top=True,
    )
    light_win = capture_window(
        tmp_root,
        db_path,
        theme_name="Porcelain Light",
        tab=0,
        phase=Phase.SHORT_BREAK,
        remaining_ratio=0.65,
        is_running=True,
        current_round=3,
        subject="Cálculo Vectorial",
    )
    mini_gold = capture_mini_bar(
        theme_name="Obsidian Gold",
        phase="focus",
        phase_label="ENFOQUE",
        time_text="18:42",
        progress=0.748,
        is_running=True,
    )
    mini_indigo = capture_mini_bar(
        theme_name="Slate Indigo",
        phase="long_break",
        phase_label="PAUSA LARGA",
        time_text="11:20",
        progress=0.755,
        is_running=True,
    )
    mini_light = capture_mini_bar(
        theme_name="Porcelain Light",
        phase="short_break",
        phase_label="DESCANSO",
        time_text="03:15",
        progress=0.65,
        is_running=True,
    )
    mini_emerald = capture_mini_bar(
        theme_name="Emerald Study",
        phase="focus",
        phase_label="ENFOQUE",
        time_text="42:10",
        progress=0.84,
        is_running=False,
    )

    width, height = 1320, 690
    canvas = create_studio_canvas(
        width,
        height,
        glow_left=QColor("#E5A93C"),
        glow_right=QColor("#60A5FA"),
    )

    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    # Left: Dark Window (420x588)
    x_left, y_top = 42, 34
    p.drawPixmap(x_left, y_top, dark_win)
    draw_caption(p, x_left, 632, 420, "Obsidian Gold · Modo Enfoque", "Dial cronómetro 270° con seguimiento de ciclo")

    # Center: Light Window (420x588)
    x_mid = 486
    p.drawPixmap(x_mid, y_top, light_win)
    draw_caption(p, x_mid, 632, 420, "Porcelain Light · Descanso Corto", "12 paletas originales oscuras y claras")

    # Right column: Floating Mini Bar Showcase Card
    card_x, card_y, card_w, card_h = 934, 44, 346, 568
    p.setPen(QPen(QColor(255, 255, 255, 24), 1.0))
    p.setBrush(QColor(255, 255, 255, 8))
    p.drawRoundedRect(QRectF(card_x, card_y, card_w, card_h), 18.0, 18.0)

    badge_font = QFont("Segoe UI Variable", 9)
    badge_font.setWeight(QFont.Weight.Bold)
    badge_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.8)
    p.setFont(badge_font)
    p.setPen(QColor("#E5A93C"))
    p.drawText(QRectF(card_x, card_y + 24, card_w, 22), Qt.AlignmentFlag.AlignCenter, "BARRA FLOTANTE MINI")

    sub_font = QFont("Segoe UI Variable", 9)
    p.setFont(sub_font)
    p.setPen(QColor("#9BA4B8"))
    p.drawText(
        QRectF(card_x + 20, card_y + 46, card_w - 40, 36),
        Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
        "Siempre visible sobre PDFs, apuntes o tu IDE\nAtajo rápido: Ctrl + M",
    )

    bars = [mini_gold, mini_indigo, mini_light, mini_emerald]
    bar_x = card_x + (card_w - 316) // 2
    start_y = card_y + 104
    for idx, bar_pix in enumerate(bars):
        p.drawPixmap(bar_x, start_y + idx * 106, bar_pix)

    draw_caption(
        p,
        card_x,
        632,
        card_w,
        "Compacta y Translúcida",
        "Opacidad ajustable + progreso lineal",
    )

    p.end()
    canvas.save(str(SCREENSHOTS_DIR / "hero.png"), "PNG")


def build_palettes_and_progress_image(tmp_root: Path, db_path: Path) -> None:
    palettes_win = capture_window(
        tmp_root,
        db_path,
        theme_name="Slate Indigo",
        tab=2,
        phase=Phase.FOCUS,
    )
    progress_win = capture_window(
        tmp_root,
        db_path,
        theme_name="Obsidian Gold",
        tab=3,
        phase=Phase.FOCUS,
    )

    width, height = 980, 690
    canvas = create_studio_canvas(
        width,
        height,
        glow_left=QColor("#818CF8"),
        glow_right=QColor("#E5A93C"),
    )

    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    p.drawPixmap(50, 34, palettes_win)
    draw_caption(
        p,
        50,
        632,
        420,
        "Galería de 12 Paletas Visuales",
        "Soporte extensible para archivos JSON personalizados",
    )

    p.drawPixmap(510, 34, progress_win)
    draw_caption(
        p,
        510,
        632,
        420,
        "Progreso y Constancia Local (SQLite)",
        "Rachas diarias, heatmap de 19 semanas y exportación CSV",
    )

    p.end()
    canvas.save(str(SCREENSHOTS_DIR / "palettes_progress.png"), "PNG")


def build_timers_and_settings_image(tmp_root: Path, db_path: Path) -> None:
    timers_win = capture_window(
        tmp_root,
        db_path,
        theme_name="Emerald Study",
        tab=1,
        phase=Phase.FOCUS,
        focus_minutes=50,
    )
    settings_win = capture_window(
        tmp_root,
        db_path,
        theme_name="Deep Ocean",
        tab=4,
        phase=Phase.FOCUS,
    )

    width, height = 980, 690
    canvas = create_studio_canvas(
        width,
        height,
        glow_left=QColor("#34D399"),
        glow_right=QColor("#22D3EE"),
    )

    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    p.drawPixmap(50, 34, timers_win)
    draw_caption(
        p,
        50,
        632,
        420,
        "Ritmos de Estudio y Tiempos",
        "Presets 25/5, 50/10, 45/10, 90/20 y bloques hasta 120 min",
    )

    p.drawPixmap(510, 34, settings_win)
    draw_caption(
        p,
        510,
        632,
        420,
        "Preferencias, Audio Armónico e Idioma",
        "4 avisos sintetizados, bandeja de sistema y soporte ES / EN",
    )

    p.end()
    canvas.save(str(SCREENSHOTS_DIR / "timers_settings.png"), "PNG")


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    _app = QApplication(sys.argv)
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        tmp_root = Path(td)
        db_path = tmp_root / "demo_history.db"
        seed_demo_history(db_path)

        build_hero_image(tmp_root, db_path)
        build_palettes_and_progress_image(tmp_root, db_path)
        build_timers_and_settings_image(tmp_root, db_path)

    for png in sorted(SCREENSHOTS_DIR.glob("*.png")):
        print(f"Generated {png.name} ({png.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
