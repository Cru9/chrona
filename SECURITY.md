# Política de Seguridad y Privacidad

## Arquitectura 100% offline

**Chrona** es una aplicación de escritorio completamente local:

- **Sin telemetría ni analíticas.**
- **Sin conexiones de red** (`PySide6.QtNetwork` incluso está excluido explícitamente en `chrona.spec`).
- Tus ajustes e historial de estudio se almacenan únicamente de forma local en `%LOCALAPPDATA%\Chrona` (modo ejecutable) o `data/` (modo código fuente).

## Verificación del ejecutable (`Chrona.exe`)

Cada lanzamiento oficial en [GitHub Releases](https://github.com/Cru9/chrona/releases) es compilado automáticamente desde el código fuente público mediante GitHub Actions (`.github/workflows/release.yml`) e incluye un archivo `SHA256SUMS.txt` para verificar la integridad del binario:

```powershell
Get-FileHash .\Chrona.exe -Algorithm SHA256
```

## Reportar una vulnerabilidad

Si encuentras un problema de seguridad, por favor repórtalo de forma privada a través de **GitHub Security Advisories** en el repositorio o abre un issue sin exponer datos sensibles.
