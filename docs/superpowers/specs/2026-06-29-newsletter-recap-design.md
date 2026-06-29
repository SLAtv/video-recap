# Newsletter semanal de recap del programa — Diseño

**Fecha:** 2026-06-29
**Estado:** Aprobado (diseño), pendiente plan de implementación

## Resumen

Generar automáticamente un borrador de newsletter semanal que resuma, en texto, el
programa de streaming de tecnología (en vivo los miércoles 20 hs ART por YouTube).
El objetivo es que quienes prefieren leer puedan enterarse de lo que se habló y que
el mail invite a ver el programa completo.

Un job corre todos los **jueves a la 1 AM (hora Argentina)**, descarga el VOD del
miércoles, lo transcribe, redacta el email con un LLM y lo entrega **como borrador
a la casilla del autor** (giancarlobrusca@gmail.com) para revisión humana. Una vez
revisado, se copia y pega manualmente a Substack y se envía desde ahí.

> Substack no tiene API pública oficial para crear/enviar posts de forma soportada.
> Como igual se quiere revisar antes de enviar, el envío final queda manual en
> Substack. La automatización de punta a punta de Substack queda fuera de alcance.

## Decisiones tomadas

| Tema | Decisión |
|------|----------|
| Nivel de automatización | **Borrador con revisión humana** (no envía solo). Hasta tener confianza en el resultado. |
| Entrega del borrador | **Mail a la casilla del autor**, con HTML renderizado + Markdown para copiar a Substack. |
| Dónde corre el job | **GitHub Actions** (cron en la nube, sin infra que mantener). |
| Selección del VOD | **Automática**: último video del canal que cumpla filtros de **duración ≥ 45 min** y **fecha de subida = ayer (miércoles)**. |
| Transcripción | **Groq `whisper-large-v3`** (barato, rápido, buen español). Cuenta nueva. |
| Redacción del email | **Claude (API de Anthropic)**, modelo reciente. Cuenta existente. |
| Envío del mail de revisión | **Resend** (free tier, remitente de prueba `onboarding@resend.dev`, sin verificar dominio). |
| Duración típica del programa | 1 a 2 horas. |

## Formato del programa (contexto para el LLM)

- Mezcla informal: 4 conductores + 1 invitado por episodio.
- Recolectan noticias/temas hot de la semana tech (mayormente de Twitter) y los
  comentan, explican y debaten.
- Tono: informal, con la impronta del programa.

## Template del email

Basado en research de recaps de podcasts/video-shows (All-In, Hard Fork, The Hustle,
TLDR, Lenny's, y en español Xataka / Premios y Castigos / Tekio).

**Dos reglas que se graban en el system prompt del LLM:**
1. **Empaquetar, no resumir.** No hacer un resumen plano de punta a punta: agarrar la
   mejor idea, desarrollarla un toque, ponerle opinión, dar valor en ~2 min.
2. **Un solo CTA héroe:** ver el programa completo. Teasear el debate sin resolverlo
   en el texto, para que el premio esté en el video.

**Estructura:**

1. **Asunto** — el take más picante de la semana o una pregunta (6-10 palabras). Nunca
   "Episodio N".
2. **El hook (2-3 líneas)** — informal, "esto fue lo más fuerte de la semana y por qué
   te importa". Plantea la tesis de una.
3. **🔥 El tema de la semana** *(el que se desarrolla)* — 3-4 párrafos cortos: qué pasó,
   las posturas encontradas de los conductores, una frase destacada del debate, y un
   link con timestamp al momento. Cierra con el **CTA principal**.
4. **Lo demás que se habló** — lista tipo TLDR de 2-4 temas, ~2-3 oraciones cada uno,
   cada uno con su timestamp. **Sin nombres fijos de segmento** (el contenido varía
   cada semana).
5. **El invitado** — 2-3 líneas: quién es + la cosa no-obvia que dijo + link para
   seguirlo.
6. **Links y data que se mencionaron** — bullets con artículos, herramientas, links del
   invitado.
7. **Cierre + CTA repetida** — botón "ver el programa completo" + un "respondé y
   contanos qué pensás".

## Arquitectura

**Stack:** script en Python, corriendo en GitHub Actions con cron. Secrets como GitHub
Secrets. Diseñado por piezas independientes y testeables por separado.

### Componentes (piezas independientes)

1. **find_vod** — dado el canal de YouTube, lista uploads con `yt-dlp` y devuelve el VOD
   que cumple los filtros (duración ≥ 45 min, fecha de subida = ayer). Entrada: handle/ID
   del canal. Salida: URL + metadata del video (id, título, duración, fecha) o "no
   encontrado".
2. **download_audio** — dado el video, `yt-dlp` extrae solo el audio y lo convierte a
   16 kHz mono. Salida: ruta al archivo de audio.
3. **transcribe** — dado el audio, llama a Groq `whisper-large-v3` con timestamps por
   segmento. Si el archivo supera el límite de tamaño de Groq (~25 MB), lo parte en
   chunks y une los resultados. Salida: transcript con marcas de tiempo.
4. **write_email** — dado el transcript con timestamps + metadata del video, llama a
   Claude con el system prompt (template + reglas). Salida estructurada: asunto, cuerpo
   HTML, cuerpo Markdown. Los timestamps se convierten en links
   `youtube.com/watch?v=...&t=...`.
5. **send_draft** — dado asunto + HTML + Markdown, envía el mail de revisión vía Resend
   a la casilla del autor. El mail incluye el HTML renderizado para previsualizar y el
   Markdown en bloque para copiar a Substack.

### Flujo de datos

```
cron (jue 1 AM ART / 4 AM UTC)
  → find_vod(canal) → video
  → download_audio(video) → audio_16k_mono
  → transcribe(audio) → transcript_con_timestamps
  → write_email(transcript, video_meta) → {asunto, html, markdown}
  → send_draft(...) → mail a la casilla del autor
```

### Manejo de errores

Nunca falla en silencio: todo error termina en un mail al autor.

- **No se encontró VOD** que cumpla filtros → mail "no encontré el programa de esta
  semana, revisá manualmente".
- **Falla descarga / transcripción / LLM / envío** → mail con el error y link al log
  del run de Actions.
- **Reintentos automáticos** en las llamadas a APIs (Groq, Anthropic, Resend).

### Testing

- Cada pieza se prueba por separado con un video de ejemplo fijo, sin esperar al jueves.
- El workflow expone `workflow_dispatch` para disparar el pipeline end-to-end a mano.
- Caso de transcript largo (chunking) cubierto con un audio de +2 hs de ejemplo.

## Secrets / configuración necesaria

- `GROQ_API_KEY` — cuenta nueva de Groq.
- `ANTHROPIC_API_KEY` — cuenta existente.
- `RESEND_API_KEY` — cuenta nueva de Resend.
- `YOUTUBE_CHANNEL` — handle o ID del canal del programa.
- `REVIEW_EMAIL` — casilla destino del borrador (giancarlobrusca@gmail.com).

## Fuera de alcance (YAGNI)

- Envío automático directo a Substack (sin API oficial; queda manual).
- Envío automático a los suscriptores sin revisión humana (futuro, cuando haya
  confianza en el resultado).
- Generación de clips de video / quote-cards (mencionado en la research como "on-ramp"
  secundario; no en v1).
- Detección de múltiples videos/segmentos por semana más allá de los filtros definidos.
