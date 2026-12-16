# Instalación y configuración

Guía de reproducción en una instancia de pruebas, no un instalador de producción. Los JSON son copias saneadas de los exports de n8n: requieren credenciales propias y completar parámetros. No incluyas secretos ni backups de la instancia en el repositorio.

## 1. Requisitos

- Docker Desktop y n8n 2.x compatible; versión usada en la práctica: 2.48.5.
- Ollama funcionando y modelo de embeddings descargado: `ollama pull nomic-embed-text`.
- Cuentas propias de Groq, Supabase, Jira Cloud y Meta WhatsApp Business Cloud.
- Proyecto Jira de prueba con sprint activo, tickets y estimaciones.
- URL HTTPS pública para la entrada WhatsApp; en el caso de prueba se usó Nginx con Cloudflare Quick Tunnel.

## 2. Importación

Importá los ocho archivos de workflows/ mediante Import from File en una instancia de prueba nueva. No los importes sobre los workflows funcionales existentes: se conservaron sus IDs para mantener las referencias entre módulos. Todos vienen desactivados para evitar actuaciones involuntarias. Si tu versión de n8n cambia los IDs al importar, volvé a elegir los destinos en los nodos de llamada:

| Desde | Nodo | Destino |
|---|---|---|
| 01 | Generar_Daily_Report | 02 |
| 01 | Analizar_Capacidad_Equipo | 04 |
| 03 | Call LUMINA AI - 02 - Daily Report | 02 |
| 06 | Ejecutar_Creacion_Jira | 05 |

Se regeneraron los identificadores de nodos y webhook para no compartir los de la instalación original. Utilizá las nuevas URL del nodo importado.

## 3. Credenciales y parámetros

Creá cada credencial en n8n y seleccionála en sus nodos. No escribas API keys en Code, HTTP Request ni en JSON del repositorio.

| Credencial | Configuración propia | Workflows |
|---|---|---|
| Ollama API | URL alcanzable desde Docker (por ejemplo http://host.docker.internal:11434 si Ollama está en Windows y escucha en esa interfaz) | 00 y 01 embeddings |
| Supabase API | URL del proyecto y clave de servidor adecuada | 00, 01 vector store |
| Groq API | API key y acceso al modelo openai/gpt-oss-120b | 01 Groq Chat Model |
| Jira HTTP Basic Auth lectura | Email y API token de lectura con permisos necesarios | 01, 02, 04 |
| Jira HTTP Basic Auth escritura | Email y token separado con permiso de crear incidencias | 05 |
| WhatsApp Trigger/OAuth | App ID y App Secret de Meta | 06 WhatsApp Trigger |
| WhatsApp Business Cloud | Access Token y WhatsApp Business Account ID | 03, 06, QA envío |

**Jira:** reemplazá YOUR_JIRA_CLOUD_ID en las URL del API. Sustituí your-domain.atlassian.net en la confirmación de 06. Se utilizó Jira REST v3 con el endpoint api.atlassian.com/ex/jira para tokens con scopes. El proyecto de prueba tiene clave MAND; si usás otro, cambiá las JQL, expresiones de claves, etiquetas de proyecto, cuerpo del POST y prompt. Los IDs del tipo de incidencia 10008 y del campo Flagged customfield_10021 son específicos del entorno de prueba: verificá los de tu Jira. 05 crea el tipo fijo configurado a partir de los campos titulo y descripcion; no elige el tipo mediante el LLM.

**WhatsApp:** sustituí CONFIGURE_META_PHONE_NUMBER_ID por el ID del emisor de Meta; CONFIGURE_RECIPIENT_E164 por tu número permitido según el formato de Meta; CONFIGURE_AUTHORIZED_SENDER_WA_ID por el ID exacto que llega en messages[].from. Estos valores aparecen en 03, 06 y QA. La condición del remitente debe mantenerse. El proyecto actual solo admite un usuario y destinatario configurados; no implementar acceso multiusuario eliminando ese IF. El nodo Send template / hello_world es únicamente una prueba manual.

## 4. Supabase y RAG

1. En una base nueva, revisá y ejecutá [el esquema SQL de referencia](../sql/supabase-vector-store.sql). Supone pgvector en el esquema extensions; no ejecutar a ciegas sobre una tabla documents existente.
2. La tabla documents almacena content, metadata y embedding de 768 dimensiones. La RPC match_documents usa similitud coseno y filtro de metadatos. El ejemplo activa RLS y limita el acceso al rol de servidor.
3. Configurá el mismo modelo Ollama nomic-embed-text en ingesta y consulta. Si se cambia de modelo/dimensión, hay que reindexar los documentos en una tabla compatible.
4. Ejecutá 00 con el formulario de prueba y cargá [el documento TXT](Lumina_Shop_Base_Conocimiento_RAG.txt), que se extrajo del [PDF reconstruido](Lumina_Shop_Base_Conocimiento_RAG_reconstruida.pdf) utilizado como referencia académica. El export del formulario acepta TXT. Verificá que existan fragmentos y embeddings no nulos; el número de fragmentos puede cambiar según el formato y loader. No dupliques ingestas.
5. En 01 verificá Supabase Vector Store en modo Retrieve Documents as Tool, tabla documents, query match_documents y conexión de embeddings. El modelo Ollama Chat antiguo y la base vectorial en memoria no están conectados.

## 5. Núcleo local y publicación

Guardá los subworkflows 02, 04 y 05 (publicalos si tu versión de n8n lo requiere para la invocación). 05 necesita inputs titulo y descripcion de tipo texto. Publicá 01. Probá el webhook interno con una consulta de lectura (ejemplo PowerShell):

```powershell
$body = @{ mensaje = "¿Cuál es el estado del sprint de Mandaditos?"; remitente = "tester-local"; source = "webhook" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://localhost:5678/webhook/lumina-ai-v1" -ContentType "application/json" -Body $body
```

Probá también una consulta documental: "¿El programa de fidelización está incluido en Lúmina Shop?". Debe distinguir el alcance explícitamente excluido del que carece de evidencia. No expongas públicamente el webhook general sin autenticar. El campo source queda fijo como webhook en 01 incluso para la llamada desde WhatsApp; se registra como una limitación de trazabilidad.

## 6. Despliegue de WhatsApp

En la práctica, n8n, Nginx y Cloudflare compartieron una red Docker llamada lumina_net. n8n tiene un volumen privado para conservar workflows y credenciales; el editor queda publicado únicamente en 127.0.0.1:5678. El túnel apunta al proxy, **no** al editor completo.

Configuración Nginx orientativa (reemplazá WHATSAPP_WEBHOOK_ID con el valor de tu nodo importado; ambas rutas se limitan al callback WhatsApp):

```nginx
server {
    listen 80;
    location = /webhook/WHATSAPP_WEBHOOK_ID/webhook {
        proxy_pass http://n8n:5678;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Proto https;
        proxy_set_header X-Forwarded-For $http_cf_connecting_ip;
    }
    location = /webhook-test/WHATSAPP_WEBHOOK_ID/webhook {
        proxy_pass http://n8n:5678;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Proto https;
        proxy_set_header X-Forwarded-For $http_cf_connecting_ip;
    }
    location / { return 404; }
}
```

Ejemplo para levantar el Quick Tunnel en Docker (requiere que hayan sido creados previamente la red y el proxy llamados lumina_net y lumina-proxy):

```powershell
docker run -d --name lumina-tunnel --network lumina_net cloudflare/cloudflared:latest tunnel --no-autoupdate --url http://lumina-proxy:80
docker logs --tail 30 lumina-tunnel
```

Configurar en el contenedor n8n:

```text
N8N_WEBHOOK_URL=https://TU-DOMINIO-HTTPS/
N8N_PROXY_HOPS=1
GENERIC_TIMEZONE=America/Argentina/Buenos_Aires
```

Si cambia la URL pública, la variable de entorno debe actualizarse: hacer backup privado, detener y recrear n8n conservando el volumen, la imagen y las demás variables; reiniciar el proxy si corresponde. No eliminar contenedores o volúmenes sin verificar el backup. Se trata de una configuración de referencia, no de un script automático de instalación.

En Meta, la aplicación debe estar asociada al WABA, con permisos y número habilitados y destinatario autorizado. Publicar 06 para que el trigger nativo registre su callback. No inventar un verify token ni ejecutar manualmente el WhatsApp Trigger publicado: Meta admite un solo webhook por app, y cambiar entre test/producción puede sustituir la URL. Probá desde WhatsApp.

## 7. Reporte y QA

- En 03 verificá frecuencia diaria, 09:00 y zona horaria Buenos Aires en Settings o en la instancia. El export incluye la hora 9, no una zona específica.
- El envío manual se validó dentro de las 24 horas del último mensaje del usuario. Para proactividad fuera de esa ventana se requiere una plantilla Meta aprobada y evaluación de costos; no se validó esa variante.
- Ejecutá QA una sola vez: envía datos inválidos a 01 y debe devolver la respuesta de contingencia por WhatsApp. Configuralo con tu propio número de prueba.
- En 05/06, probá únicamente en un Jira de desarrollo. Un comando válido crea un registro real; enviarlo una sola vez y confirmar en Jira. Probá una consulta normal y un comando válido separados tras modificar la condición.

## 8. Resolución de problemas

| Síntoma | Qué revisar |
|---|---|
| No aparece una ejecución en 06 | Contenedores Docker, DNS público, túnel y callback HTTPS vigente |
| Cambió el dominio del túnel | Despublicar 06, hacer backup, configurar N8N_WEBHOOK_URL actual, reiniciar proxy y publicar 06 |
| Invalid access token | Renovar el token de envío en la credencial compartida; la autenticación del trigger es distinta |
| Bad request al activar el trigger | Suscripción de Meta, accesibilidad de URL, credencial OAuth del trigger y propagación DNS |
| Error en Jira | Cloud ID, permisos, campos, límites API y estado de la paginación; error no equivale a cero tickets |
| Supabase no recupera | Credencial, tabla, RPC y compatibilidad de embeddings. No asumir exclusión por falta de evidencia |

El Quick Tunnel es temporal. Mantener Docker y el túnel activos para la demostración. Para producción, usar una URL estable y credenciales adecuadas de larga duración, autenticación, control de roles, idempotencia, observabilidad y alertas. No compartir información de clientes reales con este prototipo sin controles adicionales.
