# Newsletter Recap Semanal

Genera automáticamente un borrador de newsletter que resume el programa de streaming
de la semana y lo manda como mail de revisión. Corre en GitHub Actions los jueves a
la 1 AM (hora Argentina), o a mano en local.

Una vez recibido el mail, se revisa, se copia el Markdown a Substack y se envía desde ahí.
(Substack no tiene API pública soportada para crear/enviar posts, así que ese último
paso es manual y deliberado.)

## Pipeline

```
find_vod → download_audio → transcribe (Groq whisper) → write_email (Claude) → send_draft (Resend)
```

Cada etapa es un módulo independiente y testeable por separado en `src/recap/`.

## Requisitos

- Python 3.12+
- [`ffmpeg`](https://ffmpeg.org/) instalado en el sistema (lo usa `yt-dlp` y el chunking de audio)
- Cuentas / API keys de Groq, Anthropic y Resend

## Configuración

El proyecto se configura por variables de entorno (ver `.env.example`):

| Variable | Qué es |
|----------|--------|
| `GROQ_API_KEY` | Cuenta de Groq (whisper-large-v3) |
| `ANTHROPIC_API_KEY` | Cuenta de Anthropic (claude-opus-4-8) |
| `RESEND_API_KEY` | Cuenta de Resend (remitente de prueba `onboarding@resend.dev`) |
| `YOUTUBE_CHANNEL` | Handle (`@canal`) o ID (`UC...`) del canal |
| `REVIEW_EMAIL` | Casilla destino del borrador |
| `TITLE_KEYWORD` | (Opcional) Filtra el VOD por palabra en el título en vez de por fecha |

En GitHub Actions se cargan como **Secrets** (Settings → Secrets → Actions). En local,
se leen de un archivo `.env` (cargado automáticamente con `python-dotenv`).

## Uso

### En la nube (GitHub Actions)

Actions → `weekly-recap` → **Run workflow** (`workflow_dispatch`), o esperar al cron semanal.

### En local

```bash
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
cp .env.example .env   # completá los valores

# Modo programado: busca el VOD de la semana por canal + fecha (o por TITLE_KEYWORD)
.venv/bin/python -m recap

# Modo episodio puntual: corre el pipeline completo sobre una URL específica
# (saltea find_vod). Ideal para probar con un episodio cualquiera.
.venv/bin/python -m recap "https://www.youtube.com/watch?v=XXXXXXXXXXX"
```

Ambos modos descargan, transcriben, redactan y mandan el mail de borrador a `REVIEW_EMAIL`.

## Tests

```bash
.venv/bin/pytest
```

Cada pieza se prueba por separado con datos de ejemplo, sin llamar a servicios externos
(los clientes de Groq, Anthropic y Resend se mockean).

## Licencia

MIT — ver [LICENSE](LICENSE).
