# Checklist de entrega (Integrante 4)

## Repo y pipeline
- [ ] Ramas de módulos 1, 2 y 4 fusionadas en `main` (PR) y pipeline en verde
- [ ] `python scripts/check_env.py --online --for deploy` sin faltantes
- [ ] Secrets y Variables cargados en GitHub; **despliegue real a n8n verificado** (captura del job *Despliegue* y de los flujos en n8n)
- [ ] Chatbot activado en n8n y ejecución real de punta a punta (Telegram → fila en `log_consultas`)
- [ ] Métricas de IA medidas con los prompts finales y guardadas en `docs/evidencias/ia/` (+ antes/después vs `base_m2/`)
- [ ] `STRICT_MODE: "true"` y pipeline en verde
- [ ] Sin secretos ni ids de instancia en el historial de git (revisar que `.github/modernize/` no se haya subido)
- [ ] Capturas para el informe: run en rojo, run corregido en verde, despliegue, flujos en n8n

## Módulos
- [ ] M1 Chatbot: lee Sheets, responde, escribe `log_consultas`
- [ ] M2 IA: 3 funciones operativas; precisión medida (clasificación y funciones)
- [ ] M3 RPA: reporte + correo; tiempos manual vs. automático
- [ ] Prueba end-to-end completa (Telegram → log → reporte)

## Entregable (ZIP `PROFINAL_U5_GRUPO_#GRUPO`)
- [ ] 1. Propuesta de proyecto inicial
- [ ] 2. Informe técnico final (PDF/Word) con las 6 partes pedidas
- [ ] 3. Video de presentación (máx. 5 min)
- [ ] 4. Código fuente / documentación técnica (repo sin `.venv`, sin `.env`)
- [ ] 5. Presentación y sustentación (todos hablan)

## Rúbrica (20 pts): autoevaluación
| Criterio | Pts | Cómo lo cubrimos |
|---|---|---|
| 1. Problema y objetivos | 2 | Objetivos medibles (sec. 1.3) |
| 2. Tecnologías | 3 | n8n + Gemini + Power Automate + GitHub Actions, articuladas por el contrato de datos |
| 3. Prototipo | 3 | Modular, resuelve el problema |
| 4. CI/CD | 3 | Validación + pruebas + despliegue real por API |
| 5. IA y prompts | 3 | Prompts con reglas, function calling, métricas antes/después |
| 6. Interfaz | 1.5 | Telegram, Excel/correo |
| 7. Informe | 1.5 | Esquemas, capturas, resultados, impacto |
| 8. Presentación | 1.5 | Los 4 exponen su módulo |
| 9. Creatividad | 1.5 | Clasificación por IA + tendencias en el reporte |

Puntos extra: certificación de Google Cloud Skills Boost (individual, +5 sobre la nota del proyecto).
