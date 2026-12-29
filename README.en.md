<div align="center">

<img src="assets/chrona.png" alt="Chrona Logo" width="96" />

# Chrona

**Minimalist precision desktop focus & study timer for Windows.**

Built with **Python + PySide6 (Qt6)** · **100% offline** · **English / Spanish**

[![CI](https://github.com/Cru9/chrona/actions/workflows/ci.yml/badge.svg)](https://github.com/Cru9/chrona/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Cru9/chrona?color=E5A93C&label=Release)](https://github.com/Cru9/chrona/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4?logo=windows&logoColor=white)](https://github.com/Cru9/chrona/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-34D399.svg)](LICENSE)

🌐 **Language:** [Español](README.md) · English

<br />

<a href="https://github.com/Cru9/chrona/releases/latest/download/Chrona-Windows-x64.zip">
  <img src="https://img.shields.io/badge/Download%20Chrona-Windows%20x64%20ZIP-E5A93C?style=for-the-badge&labelColor=181C24" alt="Download Chrona-Windows-x64.zip" height="36" />
</a>

<sub>Direct portable download, no Python required · <a href="https://github.com/Cru9/chrona/releases/latest">Release notes &amp; SHA-256</a></sub>

<br />

<img src="assets/screenshots/hero.png" alt="Chrona — Dark mode, light mode, and floating mini bar" width="100%" />

</div>

---

## Key Features

- **270° Open Chronometer Dial**: crisp HiDPI progress gauge powered by a drift-free monotonic clock (`time.monotonic`), scale ticks, phase pill badge, and tucked cycle capsules.
- **Direct Phase Switcher & Study Rhythms**: switch instantly between *Focus*, *Short Break*, and *Long Break*, or pick presets (`25/5`, `50/10`, `45/10`, `90/20`) and custom durations up to 120 minutes.
- **12 Original Visual Palettes** (9 dark & 3 light) in a 2-column visual gallery, plus extensible custom JSON palette support (`palettes/`, `chrona_palette_v1` schema).
- **Floating Mini Bar (`Ctrl+M`)**: compact always-on-top bar with linear progress edge and adjustable opacity — ideal while reading PDFs, notes, or coding.
- **Pure-Python Harmonic Audio Synthesizer**: 4 original chimes (*Crystal Bell*, *Harmonic Bowl*, *Warm Chord*, and *Soft Pulse*) plus optional soft mechanical tick, with zero external audio dependencies.
- **Offline-First Study History (SQLite)**: daily totals, consecutive-day streaks, 19-week consistency heatmap, recent blocks by subject, and localized Excel-safe CSV export.
- **Native Windows Integration**: dynamic progress system tray icon, desktop notifications, multi-monitor position memory, and single-instance protection.
- **Bilingual & Private**: full English and Spanish UI, zero telemetry, zero network requests.

---

## Screenshots

<p align="center">
  <img src="assets/screenshots/palettes_progress.png" alt="Visual Palettes Gallery and Study Progress Heatmap" width="100%" />
</p>

<p align="center">
  <img src="assets/screenshots/timers_settings.png" alt="Study Rhythms Timers and Preferences" width="100%" />
</p>

---

## Quick Download (Windows, No Python Required)

1. Download the portable package directly from the latest release:
   👉 [**Download `Chrona-Windows-x64.zip`**](https://github.com/Cru9/chrona/releases/latest/download/Chrona-Windows-x64.zip) *(or browse the [Releases](https://github.com/Cru9/chrona/releases/latest) page)*.
2. Optionally verify its checksum against `SHA256SUMS.txt`:
   ```powershell
   Get-FileHash .\Chrona-Windows-x64.zip -Algorithm SHA256
   ```
3. Extract the `.zip` anywhere and launch **`Chrona\Chrona.exe`** (no installer, fast startup). Settings, SQLite study history, and custom palettes are stored automatically under `%LOCALAPPDATA%\Chrona`.

> **Windows Defender SmartScreen note:** `Chrona-Windows-x64.zip` is built transparently from this public repository via GitHub Actions as a portable `--onedir` bundle (avoiding self-extracting binaries), without a commercial code-signing certificate. Windows may display *"Windows protected your PC"* on first launch — click **More info → Run anyway**, or build it locally from source below.

---

## Run from Source

Requires **Python 3.11+** on Windows.

```powershell
git clone https://github.com/Cru9/chrona.git
cd chrona
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

You can also double-click `launch.bat` to start Chrona without a console window.

---

## Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Space` | Start / Pause |
| `R` | Reset current block |
| `S` | Skip to next phase |
| `M` | Mute / Unmute audio |
| `T` | Toggle always-on-top |
| `Ctrl + M` | Toggle floating mini bar |
| `Esc` | Return to clock view or blur subject input |

---

## Custom Palettes (`chrona_palette_v1`)

Drop any `.json` file into `palettes/` (or `%LOCALAPPDATA%\Chrona\palettes` when running the `.exe`) and click **Reload**:

```json
{
  "schema": "chrona_palette_v1",
  "name": "My Custom Theme",
  "palette": {
    "canvas": "#111318",
    "surface": "#181C24",
    "elevated": "#222733",
    "border": "#303747",
    "text_primary": "#F4F5F7",
    "text_secondary": "#B2B9C8",
    "text_muted": "#6E778B",
    "accent": "#E5A93C",
    "phase_focus": "#E5A93C",
    "phase_short": "#34D399",
    "phase_long": "#60A5FA"
  }
}
```

---

## Build Portable Windows Package

```powershell
.\.venv\Scripts\pip install -r requirements-dev.txt
.\build_exe.bat
```

Generates `assets/chrona.ico`, builds the portable **`dist\Chrona\Chrona.exe`** (`--onedir`) bundle via PyInstaller (`chrona.spec`), packages **`dist\Chrona-Windows-x64.zip`**, and prints its **SHA-256** checksum.

---

## Tests

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## Author & License

Created by **Ezequiel Diaz** ([@Cru9](https://github.com/Cru9)).
Released under the [MIT License](LICENSE) — © 2026 Ezequiel Diaz.
