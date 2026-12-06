# Arquitectura (diagrama base)

Pegar este código en https://mermaid.live o convertirlo a draw.io para exportar la imagen del informe (sección 3.1).

```mermaid
flowchart LR
    C[Cliente en Telegram] --> N[n8n Cloud]
    N --> G[Gemini API<br/>clasificar + responder + function calling]
    N <--> S[(Google Sheets<br/>catalogo / faq / log_consultas / tickets / citas)]
    N --> K[Google Calendar]
    S --> P[Power Automate<br/>reporte diario]
    P --> X[Excel + correo]
    D[Desarrollador] --> GH[GitHub]
    GH --> A[GitHub Actions<br/>validar → probar → desplegar]
    A -- API REST --> N
```

**Límite de confianza (TA2):** el modelo *propone* llamadas a funciones; el flujo de n8n *valida y ejecuta*. El texto del cliente se trata como dato no confiable.
