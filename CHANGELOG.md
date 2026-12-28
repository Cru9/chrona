# Changelog

Todos los cambios relevantes de **Chrona** se documentan en este archivo.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-28

### Añadido
- Dial cronómetro abierto de 270° en alta definición con marcas de escala, insignia de fase activa e indicadores de ciclo integrados.
- Selector directo de fase (*Enfoque*, *Descanso corto*, *Pausa larga*), ritmos rápidos (`25/5`, `50/10`, `45/10`, `90/20`) y duraciones personalizadas.
- 12 paletas visuales originales (9 oscuras y 3 claras) en galería interactiva de 2 columnas + soporte para paletas personalizadas en formato `chrona_palette_v1` JSON.
- Barra flotante mini siempre visible (`Ctrl+M`) con progreso lineal y opacidad ajustable.
- Motor de audio armónico en Python puro (4 timbres sintetizados + tic-tac mecánico opcional) sin dependencias multimedia externas.
- Historial local offline en SQLite con KPIs diarios, racha de días consecutivos, mapa de constancia de 19 semanas y exportación a CSV localizada (con protección contra inyección de fórmulas en Excel).
- Bandeja del sistema de Windows con icono dinámico de progreso y notificaciones de escritorio.
- Soporte bilingüe completo: Español e Inglés (`es` / `en`).
- Protección nativa de instancia única en Windows (trae la ventana existente al frente en lugar de abrir duplicados).
- Soporte multi-monitor para recordar correctamente la última posición de la ventana principal y la barra mini.
- Empaquetado en ejecutable único portátil (`Chrona.exe`) con PyInstaller y flujos automáticos de CI/Release en GitHub Actions.
