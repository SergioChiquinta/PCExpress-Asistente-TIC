# Especificación del reporte diario (Módulo 3 - Power Automate)

Entregable: un Excel **`rpa/ejemplo_reporte.xlsx`** (reporte de muestra) y el flujo que lo genera cada día.
Los números se calculan igual que `rpa/referencia_reporte.py`. Todas las celdas deben ser **valores** (no fórmulas
sin calcular), porque el validador lee valores.

## Hoja `Resumen` (fila 1 = encabezados `Indicador` | `Valor`)
| Indicador (texto exacto) | Valor |
|---|---|
| Fecha | `YYYY-MM-DD` del día reportado |
| Total de consultas | consultas de `log_consultas` cuya `fecha_hora` empieza con esa fecha |
| Derivadas a asesor | filas con `derivado_asesor = TRUE` |
| % derivadas | derivadas / total × 100 (1 decimal) |
| Latencia promedio (ms) | promedio de `latencia_ms` (1 decimal) |
| Tickets pendientes | filas de `tickets` con `estado` distinto de `cerrado` |

## Hoja `Por categoria` (encabezados `Categoria` | `Consultas`)
Una fila por categoría que tenga al menos una consulta ese día (valores de `schemas/categorias.json`).

## Hoja `Stock bajo` (encabezados `Producto` | `Stock` | `Stock minimo`)
Productos de `catalogo` con `stock <= stock_minimo` (columna `nombre` del catálogo).

## Cómo validarlo
```bash
python rpa/validar_reporte.py rpa/ejemplo_reporte.xlsx                         # estructura
python rpa/validar_reporte.py rpa/ejemplo_reporte.xlsx --datos local/csv --fecha 2026-12-07   # + valores
```
`local/csv/` contiene los 3 CSV que leyó el bot ese día (`log_consultas.csv`, `tickets.csv`, `catalogo.csv`).
Con los datos de ejemplo del repo: `--datos data/ejemplos --fecha 2026-12-07`.

## Extra (diferenciador, no validado)
Hoja `Preguntas frecuentes` con el Top 5 de `texto_usuario` más repetidos o agrupados.
