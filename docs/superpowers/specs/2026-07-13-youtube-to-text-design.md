# Diseño: YouTube to Text

**Fecha:** 2026-07-13  
**Autor:** Kimi Code CLI  
**Estado:** Aprobado (modo automático)  

## Resumen

Construir una herramienta de línea de comandos en Python que, dada una URL de YouTube, descargue el audio del video, lo transcriba usando un modelo de reconocimiento de voz que corre localmente, y guarde el resultado en un archivo de texto plano.

## Decisiones de diseño asumidas

Dado que la sesión está en modo automático y no fue posible realizar preguntas interactivas, se tomaron las siguientes decisiones razonables:

| Aspecto | Decisión | Justificación |
|---|---|---|
| Interfaz | CLI en Python | Simple, portable y fácil de usar desde terminal |
| Descarga de audio | `yt-dlp` | Estándar de facto, robusto y activamente mantenido |
| Modelo de transcripción | `openai-whisper` | Modelo local, buena precisión, fácil de instalar vía pip |
| Formato de salida | `.txt` plano | Requisito explícito del usuario |
| Soporte de hardware | CPU y GPU (CUDA) | Whisper detecta GPU automáticamente y cae a CPU si no hay |
| Duración del video | Completa | Se procesa todo el audio descargado |

## Propósito y alcance

### Dentro del alcance

- Recibir una URL de YouTube por argumento de línea de comandos.
- Descargar el audio del video en formato WAV mono 16kHz.
- Transcribir el audio a texto usando Whisper localmente.
- Guardar la transcripción en un archivo `.txt`.
- Limpiar archivos temporales al finalizar.
- Manejar errores comunes con mensajes claros.

### Fuera del alcance

- Traducción automática a otros idiomas.
- Subtítulos con timestamps (`.srt`, `.vtt`).
- Interfaz gráfica o API web.
- Procesamiento por lotes de múltiples URLs.
- Elección interactiva de modelo de Whisper.

## Enfoques evaluados

### Enfoque A: Python CLI + yt-dlp + openai-whisper (Recomendado)

- **Tecnologías:** Python, `yt-dlp`, `openai-whisper`.
- **Pros:** Fácil de instalar, bien documentado, buena precisión de transcripción, API simple.
- **Contras:** Más lento y consume más memoria que alternativas optimizadas como `faster-whisper`.

### Enfoque B: Python CLI + yt-dlp + faster-whisper

- **Tecnologías:** Python, `yt-dlp`, `faster-whisper`.
- **Pros:** Mayor velocidad, menor consumo de RAM, usa CTranslate2.
- **Contras:** Dependencia adicional, configuración más compleja, posible incompatibilidad en Windows sin compiladores.

### Enfoque C: Node.js CLI + whisper.cpp

- **Tecnologías:** Node.js, `whisper.cpp`.
- **Pros:** Muy eficiente, bajo consumo de recursos.
- **Contras:** Requiere compilar binarios nativos, ecosistema inferior para descargar audio de YouTube.

### Decisión final

Se elige el **Enfoque A** por su simplicidad, facilidad de instalación y robustez multiplataforma. Si en el futuro el rendimiento se vuelve crítico, se puede migrar a `faster-whisper` sin cambios significativos en la arquitectura.

## Arquitectura

```
URL de YouTube
     │
     ▼
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   yt-dlp    │────▶│  audio .wav  │────▶│   Whisper   │
│ (descarga)  │     │ 16 kHz mono  │     │(transcribe) │
└─────────────┘     └──────────────┘     └─────────────┘
                                                │
                                                ▼
                                         ┌─────────────┐
                                         │  output.txt │
                                         └─────────────┘
```

## Componentes

### 1. `main.py`

Punto de entrada de la aplicación. Responsabilidades:

- Parsear argumentos de línea de comandos (URL, path de salida, modelo de Whisper).
- Validar la URL.
- Orquestar la ejecución: descarga → transcripción → escritura.
- Gestionar la limpieza de archivos temporales.

### 2. `downloader.py`

Responsable de descargar el audio desde YouTube.

- Usa `yt-dlp` como biblioteca Python.
- Extrae el audio en formato WAV mono 16kHz.
- Guarda el audio en un archivo temporal.
- Lanza excepciones específicas en caso de errores.

### 3. `transcriber.py`

Responsable de transcribir el audio a texto.

- Carga el modelo Whisper especificado.
- Ejecuta la transcripción sobre el archivo WAV.
- Devuelve el texto plano resultante.

### 4. `writer.py`

Responsable de escribir la transcripción en disco.

- Recibe el texto y el path de salida.
- Escribe el contenido en formato UTF-8.
- Crea directorios intermedios si es necesario.

### 5. `exceptions.py`

Define excepciones personalizadas para la aplicación:

- `DownloadError`: error al descargar el video.
- `TranscriptionError`: error durante la transcripción.
- `ValidationError`: URL inválida o argumentos incorrectos.

## Flujo de datos

1. El usuario ejecuta:
   ```bash
   python main.py "https://www.youtube.com/watch?v=..." --output transcripcion.txt
   ```
2. `main.py` valida la URL y los argumentos.
3. `downloader.py` descarga el audio a un archivo temporal WAV.
4. `transcriber.py` carga Whisper y transcribe el audio.
5. `writer.py` guarda el texto en el archivo de salida.
6. `main.py` elimina el archivo temporal y reporta éxito.

## Manejo de errores

| Escenario | Comportamiento |
|---|---|
| URL inválida | Mensaje claro, salida con código 1 |
| Video no disponible | `DownloadError`, mensaje explicativo |
| Fallo en descarga | Un reintento automático, luego error |
| Fallo en transcripción | `TranscriptionError`, sin archivos temporales residuales |
| GPU no disponible | Whisper usa CPU automáticamente |
| Archivo de salida no escribible | `OSError` propagado con mensaje claro |

## Dependencias

- Python >= 3.9
- `yt-dlp`
- `openai-whisper`
- `torch` (instalado automáticamente con whisper)
- `ffmpeg` (requerido por whisper y yt-dlp, debe estar en PATH)

## Requisitos del sistema

- Windows, Linux o macOS.
- Python 3.9 o superior.
- `ffmpeg` instalado y disponible en PATH.
- ~1 GB de espacio libre para modelos pequeños de Whisper.
- RAM recomendada: 4 GB mínimo para modelos tiny/base.

## Testing

- Test unitario para validación de URLs.
- Test de integración con un video corto de dominio público.
- Verificación de que el archivo de salida se genera y contiene texto.
- Test de limpieza de archivos temporales.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| `yt-dlp` deja de funcionar por cambios en YouTube | Mantener `yt-dlp` actualizado |
| Instalación de `torch` pesada | Documentar instalación con índice de CPU si no hay GPU |
| Modelos de Whisper ocupan mucho espacio | Usar modelo `tiny` por defecto, permitir override |
| Dependencia de `ffmpeg` | Verificar al inicio y mostrar instrucciones de instalación |

## Notas de implementación futura

- Permitir elegir el modelo de Whisper vía CLI (`tiny`, `base`, `small`, `medium`, `large`).
- Agregar soporte para subtítulos con timestamps en una segunda iteración.
- Considerar migración a `faster-whisper` si el rendimiento es insuficiente.
