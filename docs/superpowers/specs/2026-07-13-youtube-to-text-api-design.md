# Diseño: API Webhook para YouTube to Text

**Fecha:** 2026-07-13
**Autor:** Kimi Code CLI
**Estado:** Aprobado

## 1. Resumen

Agregar una API HTTP sobre la lógica existente del proyecto (`validate → download → normalize → transcribe`). La API recibe una URL de YouTube, encola el trabajo como tarea en segundo plano y llama al `webhook_url` del cliente cuando termina, sea con éxito o con error.

## 2. Stack

- **FastAPI**: framework HTTP.
- **SQLite**: persistencia de jobs.
- **FastAPI `BackgroundTasks`**: ejecución asíncrona sin workers externos.
- **Reutilización**: la API usa `validator`, `downloader`, `transcriber` y `writer` ya existentes.

## 3. Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/transcribe` | Crea un job de transcripción |
| `GET` | `/jobs/{job_id}` | Consulta estado de un job |

## 4. Request `POST /transcribe`

```json
{
  "url": "https://www.youtube.com/watch?v=3bRR_af9KBw",
  "model": "large",
  "webhook_url": "https://tuservidor.com/webhook",
  "metadata": { "race_id": "2026071102", "source": "cron" }
}
```

- `url` (string, required): URL de YouTube validada.
- `model` (string, optional, default `"tiny"`): `tiny`, `base`, `small`, `medium`, `large`.
- `webhook_url` (string, required): URL a la que se notifica al finalizar.
- `metadata` (any, optional): se devuelve idéntico en el webhook.

**Response inmediata (202 Accepted):**

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "url": "https://www.youtube.com/watch?v=3bRR_af9KBw",
  "model": "large",
  "webhook_url": "https://tuservidor.com/webhook",
  "metadata": { "race_id": "2026071102", "source": "cron" },
  "created_at": "2026-07-13T21:30:00Z",
  "message": "Transcription job accepted"
}
```

## 5. Response `GET /jobs/{job_id}`

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "url": "https://www.youtube.com/watch?v=3bRR_af9KBw",
  "model": "large",
  "webhook_url": "https://tuservidor.com/webhook",
  "metadata": { "race_id": "2026071102", "source": "cron" },
  "transcription": "LARGARON EL PREMIO...",
  "error": null,
  "created_at": "2026-07-13T21:30:00Z",
  "updated_at": "2026-07-13T21:35:00Z"
}
```

Estados posibles: `pending`, `processing`, `completed`, `failed`.

## 6. Webhook payload

Se hace `POST` al `webhook_url` al finalizar, tanto si fue exitoso como si falló.

### Éxito

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "url": "https://www.youtube.com/watch?v=3bRR_af9KBw",
  "model": "large",
  "metadata": { "race_id": "2026071102", "source": "cron" },
  "transcription": "LARGARON EL PREMIO...",
  "error": null,
  "completed_at": "2026-07-13T21:35:00Z"
}
```

### Error

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "failed",
  "url": "https://www.youtube.com/watch?v=3bRR_af9KBw",
  "model": "large",
  "metadata": { "race_id": "2026071102", "source": "cron" },
  "transcription": null,
  "error": "Transcription failed: ...",
  "completed_at": "2026-07-13T21:35:00Z"
}
```

## 7. Modelo de datos (SQLite)

Tabla `jobs`:

| Campo | Tipo | Notas |
|---|---|---|
| `job_id` | TEXT PK | UUID v4 |
| `status` | TEXT | `pending` \| `processing` \| `completed` \| `failed` |
| `url` | TEXT | URL original |
| `model` | TEXT | modelo whisper |
| `webhook_url` | TEXT | URL de callback |
| `metadata` | TEXT | JSON string |
| `transcription` | TEXT | resultado o null |
| `error` | TEXT | mensaje de error o null |
| `created_at` | TEXT | ISO 8601 |
| `updated_at` | TEXT | ISO 8601 |

## 8. Flujo

1. Cliente hace `POST /transcribe`.
2. API valida la URL de YouTube.
3. API crea registro en SQLite con `status = pending`.
4. API responde `202 Accepted` con el `job_id`.
5. `BackgroundTasks` inicia el procesamiento:
   - Actualiza `status = processing`.
   - Descarga y normaliza audio.
   - Transcribe con Whisper.
   - Actualiza `status = completed` + `transcription`.
   - Llama al `webhook_url`.
6. Si algo falla, `status = failed` + `error` y se llama igual al webhook.

## 9. Manejo de errores

- URL de YouTube inválida → `400 Bad Request` (validación custom, antes de crear el job).
- `model` inválido → `422 Unprocessable Entity` (validación Pydantic).
- `webhook_url` no es URL válida → `422 Unprocessable Entity` (validación Pydantic).
- Job no encontrado → `404 Not Found`.
- Error durante descarga/transcripción → se guarda en el job y se notifica por webhook.

## 10. Reintentos del webhook

Para la primera versión, hacer **3 intentos** con backoff simple (1s, 5s, 15s). Si fallan todos, el job queda marcado como `completed`/`failed`. El estado del webhook se puede agregar en una versión futura.

## 11. Dependencias nuevas

- `fastapi`
- `uvicorn`
- `httpx` (para llamar al webhook)
- `pydantic` (ya viene con FastAPI)

## 12. Fuera de alcance (por ahora)

- Autenticación/API keys.
- Límite de rate.
- Cancelar jobs.
- Webhooks registrados por cliente (global).
- Subtítulos con timestamps (solo texto plano).

## 13. Testing

- Test unitario para schemas Pydantic.
- Test del endpoint `POST /transcribe` con mocks a la base de datos y a `BackgroundTasks`.
- Test del endpoint `GET /jobs/{job_id}`.
- Test de la función de callback del webhook con `httpx` mockeado.
- Test de integración end-to-end con un video corto de dominio público.
