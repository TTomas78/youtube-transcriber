# YouTube to Text

CLI tool to transcribe YouTube videos to plain text using local Whisper models.

## Requirements

- Python 3.9+
- ffmpeg installed and available in PATH

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

## Usage

```bash
python main.py "https://www.youtube.com/watch?v=VIDEO_ID" --output transcripcion.txt
```

## Model sizes

Choose a Whisper model with `--model`:

- `tiny` (default): fastest, lowest accuracy, ~75 MB
- `base`: good balance, ~150 MB
- `small`: better accuracy, ~500 MB
- `medium`: high accuracy, ~1.5 GB
- `large`: best accuracy, ~3 GB

Example:

```bash
python main.py "https://www.youtube.com/watch?v=VIDEO_ID" --output transcripcion.txt --model base
```

## Tests

```bash
pytest
```

## API (webhook)

También podés correr la herramienta como una API HTTP que notifica por webhook cuando termina.

### Levantar el servidor

```bash
python api_main.py
```

Por defecto corre en `http://localhost:8000`.

### Crear un job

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

Respuesta:

```json
{
  "job_id": "...",
  "status": "pending",
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "model": "large",
  "webhook_url": "https://tuservidor.com/webhook",
  "metadata": { "race_id": "123" },
  "created_at": "2026-07-13T21:30:00Z",
  "message": "Transcription job accepted"
}
```

### Consultar estado

```bash
curl "http://localhost:8000/jobs/JOB_ID"
```

### Webhook payload

Cuando termina, se hace `POST` a `webhook_url`:

```json
{
  "job_id": "...",
  "status": "completed",
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "model": "large",
  "metadata": { "race_id": "123" },
  "transcription": "texto transcrito...",
  "error": null,
  "completed_at": "2026-07-13T21:35:00Z"
}
```

En caso de error, `status` será `"failed"`, `transcription` será `null` y `error` tendrá el mensaje.

## Docker

También podés correr todo con Docker.

### Construir la imagen

```bash
docker build -t youtube-to-text .
```

### Correr la API con Docker Compose

```bash
docker-compose up
```

La API estará disponible en `http://localhost:8000`. Los modelos de Whisper se cachean en un volumen y la base SQLite se guarda en `./data/jobs.db`.

Si el puerto 8000 ya está ocupado, usá otra variable de entorno:

```bash
YOUTUBE_TO_TEXT_PORT=8001 docker-compose up
```

La API estará en `http://localhost:8001`.

### Correr la API directamente con Docker

```bash
docker run -p 8000:8000 -v whisper-cache:/root/.cache/whisper youtube-to-text
```

### Correr el CLI con Docker

```bash
docker run --rm \
  -v whisper-cache:/root/.cache/whisper \
  -v "$(pwd)/output:/app/output" \
  youtube-to-text \
  python main.py "https://www.youtube.com/watch?v=VIDEO_ID" \
    --output /app/output/transcripcion.txt \
    --model base
```
