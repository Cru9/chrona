<div align="center">

<img src="assets/chrona.png" alt="Chrona Logo" width="96" />

# Chrona

**Temporizador de estudio y concentración de escritorio para Windows, con estética minimalista de instrumento de precisión.**

Escrito en **Python + PySide6 (Qt6)** · **100% offline** · **Español / Inglés**

[![CI](https://github.com/Cru9/chrona/actions/workflows/ci.yml/badge.svg)](https://github.com/Cru9/chrona/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Cru9/chrona?color=E5A93C&label=Release)](https://github.com/Cru9/chrona/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4?logo=windows&logoColor=white)](https://github.com/Cru9/chrona/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-34D399.svg)](LICENSE)

🌐 **Idioma:** Español · [English](README.en.md)

<br />

<a href="https://github.com/Cru9/chrona/releases/latest/download/Chrona-Windows-x64.zip">
  <img src="https://img.shields.io/badge/Descargar%20Chrona-Windows%20x64%20ZIP-E5A93C?style=for-the-badge&labelColor=181C24" alt="Descargar Chrona-Windows-x64.zip" height="36" />
</a>

<sub>Descarga directa sin instalar Python · <a href="https://github.com/Cru9/chrona/releases/latest">Ver notas del Release y SHA-256</a></sub>

<br />

<img src="assets/screenshots/hero.png" alt="Chrona — Modo oscuro, modo claro y barra flotante mini" width="100%" />

</div>

---

## Características principales

- **Dial cronómetro abierto de 270°**: arco de progreso en alta definición sin deriva temporal (`time.monotonic`), marcas de escala, insignia de fase activa e indicadores de ciclo integrados en la base.
- **Selector directo de fase y ritmos rápidos**: cambia al instante entre *Enfoque*, *Descanso corto* y *Pausa larga*, o elige ritmos de estudio (`25/5`, `50/10`, `45/10`, `90/20`) y bloques personalizados hasta 120 minutos.
- **12 paletas visuales originales** (9 oscuras y 3 claras) en galería interactiva de 2 columnas, con soporte extensible para paletas propias en JSON (`palettes/`, esquema `chrona_palette_v1`).
- **Barra flotante mini (`Ctrl+M`)**: barra compacta siempre visible con progreso lineal y opacidad ajustable para estudiar sobre PDFs, apuntes o editores de código.
- **Audio armónico sintetizado en Python puro**: 4 avisos propios (*Campana cristalina*, *Cuenco armónico*, *Acorde cálido* y *Pulso suave*) más tic-tac mecánico opcional, sin dependencias multimedia externas.
- **Progreso y constancia 100% local (SQLite)**: resumen diario, racha de días consecutivos, cuadrícula de constancia de 19 semanas, historial por materia y exportación segura a CSV.
- **Integración nativa con Windows**: bandeja del sistema con icono dinámico de progreso, notificaciones de escritorio, soporte multi-monitor y protección de instancia única.
- **Bilingüe y privado**: interfaz completa en Español e Inglés, cero telemetría y cero conexiones de red.

---

## Capturas de la aplicación

<p align="center">
  <img src="assets/screenshots/palettes_progress.png" alt="Galería de paletas visuales y panel de progreso con mapa de calor" width="100%" />
</p>

<p align="center">
  <img src="assets/screenshots/timers_settings.png" alt="Panel de tiempos de estudio y preferencias" width="100%" />
</p>

---

## Descarga rápida (Windows, sin instalar Python)

1. Descarga el paquete portátil directo desde el último lanzamiento:
   👉 [**Descargar `Chrona-Windows-x64.zip`**](https://github.com/Cru9/chrona/releases/latest/download/Chrona-Windows-x64.zip) *(o abre la página de [Releases](https://github.com/Cru9/chrona/releases/latest))*.
2. Opcionalmente, verifica su integridad comparando con `SHA256SUMS.txt`:
   ```powershell
   Get-FileHash .\Chrona-Windows-x64.zip -Algorithm SHA256
   ```
3. Descomprime el `.zip` donde prefieras y ejecuta **`Chrona\Chrona.exe`** (sin instalador y con arranque instantáneo). Tus ajustes, historial SQLite y paletas personalizadas se guardan automáticamente en `%LOCALAPPDATA%\Chrona`.

> **Nota sobre Windows Defender SmartScreen:** `Chrona-Windows-x64.zip` se compila directamente desde este repositorio público mediante GitHub Actions en formato portátil (`--onedir`, evitando binarios autodescomprimibles), pero al ser un proyecto open-source sin firma comercial de código, Windows puede mostrar *"Windows protegió su PC"* la primera vez: pulsa **Más información → Ejecutar de todas formas**, o compílalo tú mismo en 1 minuto siguiendo la sección de abajo.

---

## Instalación desde código fuente

Requiere **Python 3.11 o superior** en Windows.

### 1. Clonar el repositorio y crear el entorno virtual
```powershell
git clone https://github.com/Cru9/chrona.git
cd chrona
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

### 2. Iniciar la aplicación
- **Sin ventana de consola:** doble clic en `launch.bat`.
- **Desde terminal:**
  ```powershell
  .\.venv\Scripts\python.exe main.py
  ```

---

## Atajos de teclado

| Atajo | Acción |
| :--- | :--- |
| `Espacio` | Iniciar / Pausar |
| `R` | Reiniciar bloque actual |
| `S` | Pasar a la siguiente fase |
| `M` | Silenciar / Activar sonido |
| `T` | Fijar ventana siempre visible |
| `Ctrl + M` | Alternar barra flotante mini |
| `Esc` | Volver al reloj o salir del campo de materia |

---

## Paletas personalizadas (`chrona_palette_v1`)

Puedes crear tus propios estilos añadiendo cualquier archivo `.json` dentro de `palettes/` (o en `%LOCALAPPDATA%\Chrona\palettes` si usas el `.exe`) y pulsando **Recargar**:

```json
{
  "schema": "chrona_palette_v1",
  "name": "Mi Paleta",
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

## Compilar paquete portátil para Windows

Instala las dependencias de desarrollo y ejecuta el script de compilación:

```powershell
.\.venv\Scripts\pip install -r requirements-dev.txt
.\build_exe.bat
```

Esto regenera el icono multi-resolución (`assets/chrona.ico`), compila la carpeta portátil **`dist\Chrona\Chrona.exe`** en modo `--onedir` usando `chrona.spec`, empaqueta **`dist\Chrona-Windows-x64.zip`** e imprime su hash **SHA-256**.

---

## Pruebas y estructura del proyecto

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

```text
chrona/
├── main.py                    # Punto de entrada y guardia de instancia única
├── chrona.spec                # Especificación PyInstaller (paquete portátil --onedir)
├── chrona_timer/
│   ├── timer_engine.py        # Motor de sesiones sin deriva (time.monotonic)
│   ├── themes.py              # 12 paletas originales y constructor QSS
│   ├── audio.py               # Sintetizador armónico WAV en Python puro
│   ├── stats.py               # Historial SQLite, rachas, heatmap y CSV
│   ├── config.py              # Persistencia atómica de ajustes
│   ├── i18n.py                # Tablas de traducción ES / EN
│   ├── single_instance.py     # Mutex nativo de Windows y reactivación de ventana
│   └── ui/                    # Dial 270°, barra mini, paneles, controles e iconos
├── palettes/                  # 12 paletas JSON listas para personalizar
├── scripts/                   # Generador de icono (.ico) y capturas HiDPI
└── tests/                     # Pruebas unitarias y smoke test de rendimiento UI
```

---

## Contribuir

Las contribuciones y nuevas paletas JSON son bienvenidas. Consulta [CONTRIBUTING.md](CONTRIBUTING.md) y el historial de versiones en [CHANGELOG.md](CHANGELOG.md).

## Autor y Licencia

Creado por **Ezequiel Diaz** ([@Cru9](https://github.com/Cru9)).
Distribuido bajo licencia [MIT](LICENSE) — © 2026 Ezequiel Diaz.
