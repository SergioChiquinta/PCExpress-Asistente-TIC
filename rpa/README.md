# Módulo 3: RPA de reportes diarios (Power Automate)

**Responsable:** Integrante 3

## Qué debe hacer el bot
1. Obtener los datos de `log_consultas`, `tickets` y `catalogo` (ver `docs/contrato_datos.md`).
2. Calcular el resumen del día (igual que `referencia_reporte.py`):
   - total de consultas y consultas por categoría
   - % derivadas a asesor
   - latencia promedio (ms)
   - tickets pendientes (estado distinto de `cerrado`)
   - productos con stock bajo (`stock <= stock_minimo`)
   - *(diferenciador)* Top 5 preguntas frecuentes (se puede resumir con Gemini)
3. Generar un Excel diario y enviarlo por correo.
4. Manejar errores (sin datos, archivo ausente) y limpiar la salida previa.

## Opciones de implementación (elegir la que les resulte accesible y **probarla en la Semana 1**)
- **Power Automate Desktop** (flujo de escritorio): descarga el CSV de cada hoja, usa acciones de Excel, y envía el correo. Evita depender de conectores premium. *Verificar licencia y disponibilidad en su cuenta.*
- **Power Automate en la nube**: más fácil de programar a diario, pero **verificar** qué conectores de Google Sheets/Gmail están disponibles en su licencia.

Para leer una hoja de Google Sheets como CSV sin autenticación OAuth (solo para datos de demostración), se puede compartir la hoja como "cualquiera con el enlace: lector" y descargar con la URL:
`https://docs.google.com/spreadsheets/d/<ID_DEL_SHEET>/export?format=csv&gid=<ID_DE_LA_HOJA>`
> Solo es aceptable porque los datos son ficticios. No hacerlo con datos reales.

Alternativa de contingencia para el video: exportar los CSV manualmente a una carpeta y que el bot los lea desde ahí.

## Qué entregar en esta carpeta
- `capturas/`: una captura por acción principal del flujo.
- Exportación del flujo si la herramienta lo permite (por ejemplo, el paquete `.zip`) o su descripción paso a paso.
- `ejemplo_reporte.xlsx`: un reporte generado de muestra.
- Tabla de tiempos manual vs. automático (10 corridas) para la sección 5.3.

## Validar el resultado contra la referencia
```bash
python rpa/referencia_reporte.py --datos data/ejemplos --fecha 2026-12-07
```
Los números del Excel de Power Automate deben coincidir con esta salida cuando usen los mismos datos.
