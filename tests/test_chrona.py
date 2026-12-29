"""Unit and smoke tests for Chrona core engine, palettes, history, settings, audio, and UI."""

from __future__ import annotations

import csv
import json
import os
import re
import sys
import tempfile
import unittest
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from chrona_timer import __version__
from chrona_timer.audio import AudioEngine, synthesize_chime
from chrona_timer.config import PROJECT_ROOT, Settings, load_settings, save_settings
from chrona_timer.i18n import TRANSLATIONS
from chrona_timer.single_instance import SingleInstanceGuard
from chrona_timer.stats import StudyHistoryStore
from chrona_timer.themes import BUILTIN_PALETTES, SCHEMA_ID, load_all_palettes, load_palette_file
from chrona_timer.timer_engine import Phase, SessionEngine


class FakeClock:
    def __init__(self, start: float = 500.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class TestSessionEngine(unittest.TestCase):
    def test_cycle_transitions_direct_select_and_autostart(self) -> None:
        clock = FakeClock()
        settings = Settings(
            focus_minutes=1,
            short_break_minutes=1,
            long_break_minutes=2,
            rounds_before_long_break=2,
            auto_start_breaks=True,
            auto_start_focus=False,
        )
        engine = SessionEngine(settings, clock=clock)
        self.assertEqual(engine.phase, Phase.FOCUS)
        self.assertEqual(engine.current_round, 1)

        engine.start()
        clock.advance(60.0)
        evt, changed = engine.tick()
        self.assertIsNotNone(evt)
        self.assertTrue(changed)
        assert evt is not None
        self.assertEqual(evt.completed_phase, Phase.FOCUS)
        self.assertEqual(evt.next_phase, Phase.SHORT_BREAK)
        self.assertTrue(engine.is_running)

        clock.advance(60.0)
        evt2, _ = engine.tick()
        assert evt2 is not None
        self.assertEqual(engine.phase, Phase.FOCUS)
        self.assertEqual(engine.current_round, 2)
        self.assertFalse(engine.is_running)

        engine.select_phase(Phase.LONG_BREAK)
        self.assertEqual(engine.phase, Phase.LONG_BREAK)
        self.assertEqual(engine.formatted_time(), "02:00")

        engine.skip()
        self.assertEqual(engine.phase, Phase.FOCUS)
        self.assertEqual(engine.current_round, 1)

    def test_pause_keeps_remaining_without_drift(self) -> None:
        clock = FakeClock()
        engine = SessionEngine(Settings(focus_minutes=25), clock=clock)
        engine.start()
        clock.advance(14.5)
        engine.pause()
        self.assertAlmostEqual(engine.remaining_seconds, 1485.5, places=2)
        clock.advance(300.0)
        self.assertAlmostEqual(engine.remaining_seconds, 1485.5, places=2)


class TestPalettesAndSettings(unittest.TestCase):
    def test_builtin_and_custom_chrona_palettes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pdir = Path(td)
            palettes = load_all_palettes(pdir)
            self.assertGreaterEqual(len(palettes), len(BUILTIN_PALETTES))

            custom = pdir / "custom_studio.json"
            custom.write_text(
                json.dumps(
                    {
                        "schema": SCHEMA_ID,
                        "name": "Custom Studio",
                        "palette": {
                            "canvas": "#0E1015",
                            "phase_focus": "#D97706",
                        },
                    }
                ),
                encoding="utf-8",
            )
            parsed = load_palette_file(custom)
            self.assertIsNotNone(parsed)
            assert parsed is not None
            self.assertEqual(parsed.name, "Custom Studio")
            self.assertEqual(parsed.phase_focus, "#D97706")

    def test_repo_palette_json_files_are_valid(self) -> None:
        palettes_dir = PROJECT_ROOT / "palettes"
        files = sorted(palettes_dir.glob("*.json"))
        self.assertGreaterEqual(len(files), len(BUILTIN_PALETTES))
        for path in files:
            raw = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(raw.get("schema"), SCHEMA_ID, msg=f"Invalid schema in {path.name}")
            pal = load_palette_file(path)
            self.assertIsNotNone(pal, msg=f"Failed to parse {path.name}")

    def test_corrupt_settings_and_malformed_palette_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad_settings = Path(td) / "settings.json"
            bad_settings.write_text("{corrupt json", encoding="utf-8")
            loaded = load_settings(bad_settings)
            self.assertEqual(loaded.focus_minutes, 25)
            self.assertEqual(loaded.language, "es")

            bad_palette = Path(td) / "broken.json"
            bad_palette.write_text("not-json", encoding="utf-8")
            self.assertIsNone(load_palette_file(bad_palette))

            non_dict_palette = Path(td) / "list.json"
            non_dict_palette.write_text("[1, 2, 3]", encoding="utf-8")
            self.assertIsNone(load_palette_file(non_dict_palette))

    def test_settings_clamping_and_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "settings.json"
            s = Settings(focus_minutes=999, sound_volume=-5, theme_name="Slate Indigo")
            save_settings(s, path)
            loaded = load_settings(path)
            self.assertEqual(loaded.focus_minutes, 180)
            self.assertEqual(loaded.sound_volume, 0)
            self.assertEqual(loaded.theme_name, "Slate Indigo")


class TestHistoryAndAudio(unittest.TestCase):
    def test_history_streaks_heatmap_and_export(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = StudyHistoryStore(Path(td) / "study_history.db")
            today = date(2026, 12, 28)

            store.record_block("focus", 25, "Calculo", datetime(2026, 12, 28, 10, 0))
            store.record_block("focus", 50, "Estructuras", datetime(2026, 12, 28, 11, 0))
            store.record_block("short_break", 5, "", datetime(2026, 12, 28, 10, 30))
            store.record_block("focus", 25, "Fisica", datetime(2026, 12, 27, 17, 0))

            self.assertEqual(store.get_today_summary(today), (2, 75))
            self.assertEqual(store.get_total_summary(), (3, 100))
            self.assertEqual(store.get_current_streak(today), 2)

            heat = store.get_heatmap_data(weeks=4, today=today)
            self.assertEqual(heat[today], (2, 75))
            self.assertEqual(heat[today - timedelta(days=1)], (1, 25))

            csv_path = Path(td) / "export.csv"
            self.assertEqual(store.export_csv(csv_path, lang="es"), 4)
            self.assertTrue(csv_path.exists())

            focus_only = store.get_recent_entries(limit=10, include_breaks=False)
            all_entries = store.get_recent_entries(limit=10, include_breaks=True)
            self.assertEqual(len(focus_only), 3)
            self.assertEqual(len(all_entries), 4)
            self.assertTrue(any(e.phase == "short_break" for e in all_entries))

            removed = store.clear_all()
            self.assertEqual(removed, 4)
            self.assertEqual(store.get_today_summary(today), (0, 0))
            self.assertEqual(store.get_total_summary(), (0, 0))
            self.assertEqual(store.get_current_streak(today), 0)
            self.assertEqual(store.get_heatmap_data(weeks=4, today=today), {})
            self.assertEqual(store.get_recent_entries(limit=10, include_breaks=True), [])

    def test_streak_yesterday_alive_and_broken_streak_zero(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = StudyHistoryStore(Path(td) / "streak.db")
            today = date(2026, 12, 28)

            # Yesterday active -> streak should be 1 even before studying today
            store.record_block("focus", 25, "Algebra", datetime(2026, 12, 27, 19, 0))
            self.assertEqual(store.get_current_streak(today), 1)

            # Checking two days later with no blocks -> streak breaks to 0
            self.assertEqual(store.get_current_streak(today + timedelta(days=1)), 0)

    def test_csv_export_localization_and_formula_sanitization(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = StudyHistoryStore(Path(td) / "csv_test.db")
            store.record_block("focus", 25, "=SUM(A1:A5)", datetime(2026, 12, 28, 9, 0))
            store.record_block("focus", 30, "+cmd", datetime(2026, 12, 28, 10, 0))

            csv_en = Path(td) / "history_en.csv"
            self.assertEqual(store.export_csv(csv_en, lang="en"), 2)
            with csv_en.open("r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.reader(f))

            self.assertEqual(rows[0], ["ID", "Date", "Phase", "Minutes", "Subject"])
            subjects = {r[4] for r in rows[1:]}
            self.assertIn("'=SUM(A1:A5)", subjects)
            self.assertIn("'+cmd", subjects)

    def test_audio_wav_generation(self) -> None:
        for profile in ("bell", "bowl", "chord", "pulse"):
            for evt in ("focus_done", "break_done", "tick"):
                wav = synthesize_chime(profile, evt, 75)
                self.assertTrue(wav.startswith(b"RIFF"))
                self.assertIn(b"WAVE", wav[:16])
                self.assertGreater(len(wav), 1000)

    @unittest.skipUnless(sys.platform == "win32", "Windows-only winsound playback check")
    def test_audio_engine_plays_async_without_runtime_error(self) -> None:
        import winsound

        with tempfile.TemporaryDirectory() as td:
            engine = AudioEngine(cache_dir=Path(td))
            with patch.object(winsound, "PlaySound", wraps=winsound.PlaySound) as spy_play:
                started = engine.play("bell", "focus_done", 75)
                self.assertTrue(started)
                self.assertGreaterEqual(spy_play.call_count, 1)
                wav_arg, flags = spy_play.call_args_list[0][0]
                self.assertTrue(Path(wav_arg).exists())
                self.assertTrue(bool(flags & winsound.SND_FILENAME))
                self.assertTrue(bool(flags & winsound.SND_ASYNC))
                self.assertFalse(bool(flags & winsound.SND_MEMORY))
                engine.stop()


class TestLocalizationReleaseAndSingleInstance(unittest.TestCase):
    def test_i18n_key_parity_and_non_empty_values(self) -> None:
        es_keys = set(TRANSLATIONS["es"].keys())
        en_keys = set(TRANSLATIONS["en"].keys())
        self.assertEqual(es_keys, en_keys)
        for lang, table in TRANSLATIONS.items():
            for key, value in table.items():
                self.assertTrue(value.strip(), msg=f"Empty translation for {lang}.{key}")

    def test_version_matches_windows_version_info(self) -> None:
        version_file = PROJECT_ROOT / "assets" / "version_info.txt"
        content = version_file.read_text(encoding="utf-8")
        parts = tuple(int(p) for p in __version__.split("."))
        self.assertEqual(len(parts), 3)
        expected_tuple = f"({parts[0]}, {parts[1]}, {parts[2]}, 0)"
        self.assertIn(f"filevers={expected_tuple}", content)
        self.assertIn(f"prodvers={expected_tuple}", content)
        self.assertIn(f'StringStruct("ProductVersion", "{__version__}")', content)
        self.assertIsNotNone(
            re.search(rf'StringStruct\("FileVersion",\s*"{re.escape(__version__)}\.0"\)', content)
        )

    @unittest.skipUnless(sys.platform == "win32", "Windows-only named mutex check")
    def test_single_instance_mutex_blocks_duplicate(self) -> None:
        name = f"Local\\ChronaTestMutex_{uuid.uuid4().hex}"
        first = SingleInstanceGuard(mutex_name=name)
        second = SingleInstanceGuard(mutex_name=name)
        third = SingleInstanceGuard(mutex_name=name)
        try:
            with patch.dict(os.environ, {"CHRONA_ALLOW_MULTI": "0"}):
                self.assertTrue(first.acquire())
                self.assertFalse(second.acquire())
                first.release()
                self.assertTrue(third.acquire())
        finally:
            first.release()
            second.release()
            third.release()


class TestHeadlessUiPerformance(unittest.TestCase):
    def test_tick_loop_avoids_redundant_db_queries_and_mini_qss_rebuilds(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication

        from chrona_timer.ui.main_window import ChronaWindow

        app = QApplication.instance() or QApplication([])
        assert app is not None

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            win = ChronaWindow(
                settings_path=root / "settings.json",
                db_path=root / "history.db",
                palettes_dir=root / "palettes",
            )
            try:
                win._timer.stop()
                win._enter_mini_mode()

                with (
                    patch.object(
                        win._store, "get_today_summary", wraps=win._store.get_today_summary
                    ) as spy_today,
                    patch.object(
                        win._store, "get_current_streak", wraps=win._store.get_current_streak
                    ) as spy_streak,
                    patch.object(
                        win._mini, "setStyleSheet", wraps=win._mini.setStyleSheet
                    ) as spy_qss,
                ):
                    for _ in range(10):
                        win._refresh_clock_visuals()

                    self.assertEqual(spy_today.call_count, 0)
                    self.assertEqual(spy_streak.call_count, 0)
                    self.assertEqual(spy_qss.call_count, 0)

                # Verify completing a focus block persists to SQLite and refreshes KPIs
                from chrona_timer.timer_engine import CompletionEvent

                win._subject_input.setText("Calculo")
                win._handle_completion(
                    CompletionEvent(
                        completed_phase=Phase.FOCUS,
                        duration_minutes=25,
                        next_phase=Phase.SHORT_BREAK,
                        next_cycle_index=1,
                        auto_started=False,
                    )
                )
                self.assertEqual(win._store.get_today_summary(), (1, 25))
                self.assertEqual(win._cached_today_mins, 25)
                self.assertEqual(win._cached_streak, 1)
                self.assertTrue(win._progress_panel._btn_clear.isEnabled())

                removed = win._clear_history_confirmed()
                self.assertEqual(removed, 1)
                self.assertEqual(win._store.get_today_summary(), (0, 0))
                self.assertEqual(win._cached_today_mins, 0)
                self.assertEqual(win._cached_streak, 0)
                self.assertFalse(win._progress_panel._btn_clear.isEnabled())
            finally:
                win._audio.stop()
                win._force_quit = True
                win._timer.stop()
                win._mini.close()
                win._tray.hide()
                win.close()


if __name__ == "__main__":
    unittest.main()
