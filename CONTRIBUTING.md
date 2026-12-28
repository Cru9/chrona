# Contribuir a Chrona

¡Gracias por tu interés en mejorar **Chrona**! Se aceptan reportes de errores, traducciones, mejoras de rendimiento y especialmente **nuevas paletas visuales personalizadas**.

## Configuración local

Requiere **Python 3.11+** en Windows:

```powershell
git clone https://github.com/Cru9/chrona.git
cd chrona
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt
```

Para ejecutar la aplicación en modo desarrollo:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Pruebas y calidad de código

Antes de abrir un Pull Request, asegúrate de que pasen el linter y la suite completa de pruebas:

```powershell
.\.venv\Scripts\ruff check .
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

> **Nota sobre internacionalización:** Si agregas textos nuevos en la interfaz, añade las mismas claves en `"es"` y `"en"` dentro de `chrona_timer/i18n.py`. Las pruebas verifican automáticamente la paridad de claves.

## Cómo aportar una nueva paleta visual

1. Crea un archivo JSON en `palettes/<nombre_en_snake_case>.json` usando el esquema `chrona_palette_v1`:
   ```json
   {
     "schema": "chrona_palette_v1",
     "name": "Nordic Pine",
     "palette": {
       "canvas": "#101715",
       "surface": "#17221F",
       "elevated": "#20302C",
       "border": "#2F4741",
       "text_primary": "#EEF7F4",
       "text_secondary": "#A3BFB6",
       "text_muted": "#67857B",
       "accent": "#34D399",
       "phase_focus": "#34D399",
       "phase_short": "#FBBF24",
       "phase_long": "#38BDF8"
     }
   }
   ```
2. Verifica buen contraste entre `canvas`/`surface` y `text_primary`/`text_secondary`.
3. Ejecuta las pruebas (`test_repo_palette_json_files_are_valid` validará automáticamente el esquema y los colores).
4. Abre un Pull Request adjuntando una captura de pantalla de tu paleta.
