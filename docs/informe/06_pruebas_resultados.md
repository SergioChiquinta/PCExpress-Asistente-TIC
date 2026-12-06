# 5. Pruebas y resultados

## 5.1 Metodología de pruebas (end-to-end)
> TODO[I4]: ciclo del dato como en TA3: mensaje en Telegram -> n8n -> Gemini -> fila en `log_consultas` -> reporte de Power Automate. Puntos de control y evidencias.

## 5.2 Resultados esperados vs. reales
> TODO[I4]: tabla con cada objetivo específico, el resultado esperado y el real.

## 5.3 Métricas medidas
| Métrica | Valor | Cómo se midió | Responsable |
|---|---|---|---|
| Precisión de clasificación (%) | TODO | `scripts/evaluate_ai.py --mode clasificacion` | I2 |
| Aciertos de function calling (%) | TODO | `scripts/evaluate_ai.py --mode funciones` | I2 |
| Tiempo de respuesta del bot (s) | TODO | columna `latencia_ms` de `log_consultas` | I1 |
| Tiempo del reporte: manual vs. automático | TODO | cronómetro (10 corridas) | I3 |
| Duración del pipeline CI/CD (s) | TODO | pestaña Actions | I4 |

> TODO[I2]: completar métricas de IA. TODO[I1]: latencia del bot. TODO[I3]: ahorro de tiempo del RPA. TODO[I4]: duración del pipeline y consolidación.

## 5.4 Problemas encontrados y decisiones técnicas
> TODO[I1]: problemas del chatbot. TODO[I2]: problemas de IA. TODO[I3]: problemas del RPA. TODO[I4]: problemas del pipeline (API de n8n, credenciales, etc.).
