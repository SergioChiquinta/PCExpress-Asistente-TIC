# Módulo 3: RPA de reportes diarios (Power Automate)

**Responsable:** Integrante 3 · **Especificación exacta del Excel:** [`especificacion_reporte.md`](especificacion_reporte.md)

## Qué recibe y qué entrega
- **Entrada:** `log_consultas`, `tickets` y `catalogo` del Google Sheet `PCExpress_BD` (columnas en `docs/contrato_datos.md`). Los escribe n8n; el bot **solo lee**.
- **Salida:** Excel diario con 3 hojas (`Resumen`, `Por categoria`, `Stock bajo`) + correo con el archivo.

## Pasos de integración con el proyecto
1. `git checkout main && git pull`, luego `git checkout -b modulo-3-rpa`.
2. Construir el flujo en Power Automate (ver opciones abajo). Trabajar primero con los CSV de `data/ejemplos/` y luego con el Sheet real.
3. Generar el reporte de muestra y guardarlo como **`rpa/ejemplo_reporte.xlsx`**.
4. Validarlo contra el cálculo de referencia (misma entrada → mismos números):
   ```powershell
   python rpa/validar_reporte.py rpa/ejemplo_reporte.xlsx                                   # estructura
   python rpa/validar_reporte.py rpa/ejemplo_reporte.xlsx --datos data/ejemplos --fecha 2026-12-07   # + valores
   ```
   Con datos reales: exportar los 3 CSV que leyó el bot a `local\csv\` y usar `--datos local/csv --fecha AAAA-MM-DD`.
5. Guardar en `rpa/capturas/` al menos 3 capturas del flujo (lectura de datos, cálculo/Excel, envío de correo) y una del correo recibido.
6. Documentar en este README: opción elegida, pasos del flujo, tiempos **manual vs automático** (10 corridas cada uno).
7. `pytest` y `python scripts/validate_repo.py` en verde → push → Pull Request a `main`.

El pipeline NO ejecuta Power Automate. En modo estricto (`STRICT_MODE=true`, Semana 3) exige `rpa/ejemplo_reporte.xlsx` con la estructura correcta y ≥ 3 imágenes en `rpa/capturas/`.

## Opciones de implementación (probar la lectura de datos en la Semana 1)
- **Power Automate Desktop**: descargar el CSV de cada hoja, procesar con acciones de Excel y enviar el correo. Verificar licencia y disponibilidad en su cuenta.
- **Power Automate en la nube**: más simple de programar a diario; **verificar** qué conectores de Google Sheets/Gmail incluye su licencia.
- Leer una hoja como CSV sin OAuth (**solo datos de demostración**): compartir el Sheet como "cualquiera con el enlace: lector" y descargar
  `https://docs.google.com/spreadsheets/d/<GOOGLE_SHEETS_ID>/export?format=csv&gid=<gid de la pestaña>` (el gid está en la URL al abrir cada pestaña: `#gid=...`).
- Contingencia para el video: exportar los CSV a una carpeta y que el bot los lea de ahí.

`rpa/referencia_reporte.py` calcula en Python el mismo resumen (no reemplaza al bot; sirve para validar y para las pruebas).
