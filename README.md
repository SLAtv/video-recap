# Newsletter Recap Semanal

Genera automáticamente un borrador de newsletter que resume el programa de streaming
de la semana, y lo manda como mail de revisión al autor. Corre en GitHub Actions los
jueves a la 1 AM (hora Argentina).

## Pipeline

`find_vod` → `download_audio` → `transcribe` (Groq whisper) → `write_email` (Claude) → `send_draft` (Resend).

Una vez recibido el mail, se revisa, se copia el Markdown a Substack y se envía desde ahí.

## Secrets necesarios (GitHub → Settings → Secrets → Actions)

| Secret | Qué es |
|--------|--------|
| `GROQ_API_KEY` | Cuenta de Groq (whisper-large-v3) |
| `ANTHROPIC_API_KEY` | Cuenta de Anthropic (claude-opus-4-8) |
| `RESEND_API_KEY` | Cuenta de Resend (remitente onboarding@resend.dev) |
| `YOUTUBE_CHANNEL` | Handle (`@canal`) o ID (`UC...`) del canal |
| `REVIEW_EMAIL` | Casilla destino del borrador |

## Correr a mano

Dos formas:

1. **En la nube:** Actions → `weekly-recap` → *Run workflow* (`workflow_dispatch`).
2. **Local:**

   ```bash
   python -m venv .venv && .venv/bin/pip install -e ".[dev]"
   cp .env.example .env   # completá los valores
   set -a && source .env && set +a

   # Modo programado: busca el VOD del miércoles por canal + fecha
   .venv/bin/python -m recap

   # Modo episodio puntual: corre el pipeline completo sobre una URL específica
   # (saltea find_vod). Ideal para testear con un episodio cualquiera.
   .venv/bin/python -m recap "https://www.youtube.com/watch?v=XXXXXXXXXXX"
   ```

   Ambos modos descargan, transcriben, redactan y te mandan el mail de borrador a
   `REVIEW_EMAIL`. Requiere `ffmpeg` instalado en el sistema.

## Tests

```bash
.venv/bin/pytest
```

Cada pieza se prueba por separado con datos de ejemplo, sin esperar al jueves ni
llamar a servicios externos (los clientes se mockean).
