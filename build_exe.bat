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

echo [2/4] Compilando paquete portatil Chrona (--onedir) con PyInstaller...
"%PY_EXE%" -m PyInstaller --clean --noconfirm "chrona.spec"
if errorlevel 1 exit /b 1

echo [3/4] Empaquetando dist\Chrona-Windows-x64.zip...
powershell -NoProfile -Command "Compress-Archive -Path 'dist\Chrona' -DestinationPath 'dist\Chrona-Windows-x64.zip' -Force"
if errorlevel 1 exit /b 1

echo [4/4] Calculando hash SHA-256...
certutil -hashfile "dist\Chrona-Windows-x64.zip" SHA256

echo Listo! Carpeta portatil: dist\Chrona\Chrona.exe
echo Paquete ZIP listo para distribuir: dist\Chrona-Windows-x64.zip
endlocal
