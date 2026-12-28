# Política de Seguridad y Privacidad

## Arquitectura 100% offline

**Chrona** es una aplicación de escritorio completamente local:

- **Sin telemetría ni analíticas.**
- **Sin conexiones de red** (`PySide6.QtNetwork` incluso está excluido explícitamente en `chrona.spec`).
- Tus ajustes e historial de estudio se almacenan únicamente de forma local en `%LOCALAPPDATA%\Chrona` (modo ejecutable) o `data/` (modo código fuente).

## Verificación del paquete descargable (`Chrona-Windows-x64.zip`)

Cada lanzamiento oficial en [GitHub Releases](https://github.com/Cru9/chrona/releases) se compila automáticamente desde el código fuente público mediante GitHub Actions (`.github/workflows/release.yml`) en formato portátil `--onedir` (`Chrona-Windows-x64.zip`) e incluye `SHA256SUMS.txt` para verificar su integridad:

```powershell
Get-FileHash .\Chrona-Windows-x64.zip -Algorithm SHA256
```

## Reportar una vulnerabilidad

Si encuentras un problema de seguridad, por favor repórtalo de forma privada a través de **GitHub Security Advisories** en el repositorio o abre un issue sin exponer datos sensibles.
