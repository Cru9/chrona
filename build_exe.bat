@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    set "PY_EXE=.venv\Scripts\python.exe"
) else (
    set "PY_EXE=python"
)

echo [1/4] Generando icono de alta resolucion (assets\chrona.ico)...
"%PY_EXE%" "scripts\generate_icon.py"
if errorlevel 1 exit /b 1

echo [2/4] Compilando Chrona.exe con PyInstaller...
"%PY_EXE%" -m PyInstaller --clean --noconfirm "chrona.spec"
if errorlevel 1 exit /b 1

echo [3/4] Calculando hash SHA-256...
certutil -hashfile "dist\Chrona.exe" SHA256

echo [4/4] Listo! Tu ejecutable esta en: dist\Chrona.exe
endlocal
