# Pruebas funcionales y evidencias

Validaciones realizadas en el entorno original entre noviembre y diciembre de 2026. Las capturas son de ejecuciones reales de la práctica, no simulaciones generadas para el README. Los JSON públicos se sanearon después de esas pruebas; no se volvieron a ejecutar contra las cuentas originales desde el repositorio.

| Prueba | Escenario | Resultado observado | Evidencia |
|---|---|---|---|
| RAG / Scope Guardian | Fidelización, app móvil nativa y filtros básicos | Diferenció exclusiones del MVP y filtros incluidos; no se validó la totalidad de la documentación | Confirmado durante el desarrollo |
| Jira / Risk Intelligence | Tickets y riesgos de Mandaditos | Recuperación de Jira y filtros operativos; máximo 5 tickets por categoría de riesgo | Confirmado durante el desarrollo |
| Capacity Planner | Horas restantes registradas | Ejemplo de 32 h sobre 40 h simuladas (80%); no se comprobó sobrecarga real de todo el equipo | Confirmado durante el desarrollo |
| TC-035 | Webhook con mensaje y remitente vacíos | Rama de error y mensaje alternativo recibido por WhatsApp tras renovación de credencial | [Canvas](../capturas/01-canvas-qa-error-handling.png), [recepción](../capturas/02-whatsapp-fallback.png) |
| TC-036 | POST de título y descripción de prueba en Jira | Jira devolvió MAND-54 | Confirmado en ejecución original |
| TC-037 | Comando explícito de creación | Jira devolvió MAND-55, con confirmación y enlace por WhatsApp | [Confirmación](../capturas/03-whatsapp-ticket-creado.png), enlace privado recortado |
| TC-038 | Daily Report manual, 16/12 | JSON generado y mensaje recibido con 9 tickets, 11% de avance | [Ejecución](../capturas/04-ejecucion-daily-report.png), [mensaje](../capturas/05-whatsapp-daily-report.png) |
| Regresión de ruteo v1.1.2 | Consulta normal y comando válido por separado | Se corrigió un IF vacío que podía enrutar una consulta al intento de escritura. El autor confirmó las dos pruebas exitosas el 16/12 | Confirmación del autor; no hay captura de esa última ejecución |
| Recuperación de conexión | Túnel temporal perdido, URL nueva, propagación DNS | Se restableció recepción automática de WhatsApp | Diagnóstico y pruebas del 16/12 |

## Pendiente para producción

- Confirmar entrega automática sostenida del scheduler fuera de la ventana de WhatsApp con una plantilla aprobada.
- Establecer observabilidad, alerts, manejo de rate limits y timeout de recursos externos.
- Pruebas de carga, idempotencia de mensajes, roles de usuarios, control de acceso.
- Gestión operativa de tokens y dominio estable.
- Estimaciones reales de capacidad por persona y periodo, con calendario laboral.
- Regresión sistemática de prompts ambiguos y documentación desactualizada.

## Validación estructural

Ejecutar desde la raíz con Python 3:

```bash
python tests/validar-exportaciones.py
```

El script comprueba la sintaxis JSON, conexiones, referencias entre subworkflows, configuración de enrutamiento y ausencia de referencias privadas conocidas. Es una verificación estática: no ejecuta los workflows ni consulta APIs.
