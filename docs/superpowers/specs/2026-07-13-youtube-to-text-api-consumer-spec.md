# Especificación para consumidores de la API YouTube to Text

**Versión:** 1.0  
**Fecha:** 2026-07-13  
**Base URL por defecto:** `http://localhost:8000`

---

## 1. Introducción

La API recibe una URL de YouTube, descarga el audio, lo transcribe con Whisper localmente y notifica el resultado mediante un webhook HTTP POST.

El procesamiento es **asíncrono**: al crear un job se recibe inmediatamente un `job_id`, y el resultado llega por webhook cuando finaliza.

---

## 2. Autenticación

Por el momento la API no requiere autenticación.

---

## 3. Endpoints

### 3.1 Crear un job de transcripción

**`POST /transcribe`**

#### Request body

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "model": "large",
  "webhook_url": "https://tuservidor.com/webhook",
  "metadata": { "race_id": "123", "source": "cron" }
}
```

| Campo | Tipo | Requerido | Descripción |
|---|---|---|---|
| `url` | string | Sí | URL válida de YouTube (watch o youtu.be). |
| `model` | string | No (default: `tiny`) | Modelo Whisper: `tiny`, `base`, `small`, `medium`, `large`. |
| `webhook_url` | string (URL) | Sí | URL a la que se enviará el resultado al finalizar. |
| `metadata` | cualquier JSON | No | Datos opacos que se devuelven idénticos en el webhook. |

#### Response `202 Accepted`

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "model": "large",
  "webhook_url": "https://tuservidor.com/webhook",
  "metadata": { "race_id": "123", "source": "cron" },
  "created_at": "2026-07-13T21:30:00Z",
  "message": "Transcription job accepted"
}
```

Guardá el `job_id` para consultar estado o correlacionar con el webhook.

#### Errores comunes

| Código | Cuándo |
|---|---|
| `400 Bad Request` | URL de YouTube inválida. |
| `422 Unprocessable Entity` | `model` inválido o `webhook_url` mal formada. |

---

### 3.2 Consultar estado de un job

**`GET /jobs/{job_id}`**

#### Response `200 OK`

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "model": "large",
  "webhook_url": "https://tuservidor.com/webhook",
  "metadata": { "race_id": "123", "source": "cron" },
  "transcription": "LARGARON EL PREMIO...",
  "error": null,
  "created_at": "2026-07-13T21:30:00Z",
  "updated_at": "2026-07-13T21:35:00Z"
}
```

| Campo | Descripción |
|---|---|
| `status` | `pending`, `processing`, `completed` o `failed`. |
| `transcription` | Texto transcrito. `null` si aún no terminó o falló. |
| `error` | Mensaje de error. `null` si fue exitoso. |

#### Response `404 Not Found`

El `job_id` no existe.

---

## 4. Webhook

Cuando el job termina (éxito o error), la API hace un `POST` a `webhook_url`.

### 4.1 Payload de éxito

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "model": "large",
  "metadata": { "race_id": "123", "source": "cron" },
  "transcription": "LARGARON EL PREMIO...",
  "error": null,
  "completed_at": "2026-07-13T21:35:00Z"
}
```

### 4.2 Payload de error

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "failed",
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "model": "large",
  "metadata": { "race_id": "123", "source": "cron" },
  "transcription": null,
  "error": "Transcription failed: ...",
  "completed_at": "2026-07-13T21:35:00Z"
}
```

### 4.3 Reintentos del webhook

La API intenta entregar el webhook hasta **3 veces** con delays de **1s, 5s y 15s**. Si todos fallan, el error se loguea del lado del servidor.

### 4.4 Requisitos del receptor

- Aceptar `POST` con `Content-Type: application/json`.
- Responder con status `2xx` para confirmar recepción.
- Ser idempotente: el mismo `job_id` puede notificarse más de una vez si hay reintentos parciales.

---

## 5. Flujo típico

```
┌─────────────┐    POST /transcribe      ┌─────────────────┐
│   Cliente   │ ───────────────────────▶ │  YouTube to Text│
│             │ ◀────────────────────────│     API         │
└─────────────┘    202 + job_id          └─────────────────┘
                                                  │
                                                  │ descarga + transcribe
                                                  ▼
┌─────────────┐    POST /tu/webhook        ┌─────────────────┐
│   Cliente   │ ◀───────────────────────── │  YouTube to Text│
│  (webhook)  │                            │     API         │
└─────────────┘                            └─────────────────┘
```

### Ejemplo completo

**1. Crear job**

```bash
curl -X POST "http://localhost:8000/transcribe" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.youtube.com/watch?v=VIDEO_ID",
    "model": "large",
    "webhook_url": "https://tuservidor.com/webhook",
    "metadata": { "race_id": "123" }
  }'
```

**2. Recibir webhook**

El servidor receptor debe manejar:

```python
from flask import Flask, request

app = Flask(__name__)

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    job_id = data['job_id']
    status = data['status']
    metadata = data['metadata']

    if status == 'completed':
        transcription = data['transcription']
        # guardar en DB, etc.
    else:
        error = data['error']
        # manejar error

    return '', 200
```

**3. Consultar estado (opcional)**

```bash
curl "http://localhost:8000/jobs/JOB_ID"
```

---

## 6. Tiempos esperados

| Modelo | Descarga | Transcripción aprox. (1 min de audio) |
|---|---|---|
| `tiny` | segundos | ~5-15s en CPU |
| `base` | segundos | ~10-30s en CPU |
| `small` | segundos | ~30-90s en CPU |
| `medium` | segundos | ~2-5 min en CPU |
| `large` | segundos | ~5-10 min en CPU |

Los tiempos varían según CPU/GPU y duración del video.

---

## 7. Consideraciones

- El primer uso de un modelo descarga los pesos (~75 MB a ~3 GB). Se cachean en `/root/.cache/whisper` dentro del contenedor.
- La API procesa un job por instancia; para múltiples jobs concurrentes se recomienda escalar instancias.
- No hay autenticación ni rate limiting en esta versión.
