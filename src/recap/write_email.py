import re

import markdown as md_lib
from pydantic import BaseModel

from .models import EmailDraft, Transcript, VideoMeta
from .retry import call_with_retries

_TS_RE = re.compile(r"\[(\d{1,2}:\d{2}(?::\d{2})?)\]")


class _LLMEmail(BaseModel):
    subject: str
    body_markdown: str


def youtube_timestamp_url(video_id: str, seconds: int) -> str:
    return f"https://www.youtube.com/watch?v={video_id}&t={seconds}s"


def _ts_to_seconds(ts: str) -> int:
    parts = [int(p) for p in ts.split(":")]
    if len(parts) == 2:
        m, s = parts
        return m * 60 + s
    h, m, s = parts
    return h * 3600 + m * 60 + s


def _seconds_to_ts(seconds: float) -> str:
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def linkify_timestamps(md: str, video_id: str) -> str:
    def repl(match: re.Match) -> str:
        ts = match.group(1)
        url = youtube_timestamp_url(video_id, _ts_to_seconds(ts))
        return f"[{ts}]({url})"

    return _TS_RE.sub(repl, md)


def render_markdown(md: str) -> str:
    return md_lib.markdown(md, extensions=["extra"])


def build_system_prompt() -> str:
    return (
        "Sos el redactor de un newsletter semanal que resume un programa de streaming de "
        "tecnología (en vivo los miércoles). El programa es informal: 4 conductores + 1 "
        "invitado que comentan, explican y debaten las noticias hot de la semana tech.\n\n"
        "DOS REGLAS INNEGOCIABLES:\n"
        "1. Empaquetar, no resumir. No hagas un resumen plano de punta a punta: agarrá la "
        "mejor idea, desarrollala un toque, ponele opinión, dale valor en ~2 minutos de lectura.\n"
        "2. Un solo CTA héroe: ver el programa completo. Teaseá el debate sin resolverlo en el "
        "texto, para que el premio esté en el video.\n\n"
        "ESTRUCTURA DEL CUERPO (en Markdown):\n"
        "- Hook (2-3 líneas): informal, 'esto fue lo más fuerte de la semana y por qué te importa'. "
        "Planteá la tesis de una.\n"
        "- 🔥 El tema de la semana: 3-4 párrafos cortos: qué pasó, las posturas encontradas de los "
        "conductores, una frase destacada del debate, y un timestamp al momento. Cerrá con el CTA principal.\n"
        "- Lo demás que se habló: lista tipo TLDR de 2-4 temas, ~2-3 oraciones cada uno, cada uno con "
        "su timestamp. SIN nombres fijos de segmento.\n"
        "- El invitado: 2-3 líneas: quién es + la cosa no-obvia que dijo + dónde seguirlo.\n"
        "- Links y data que se mencionaron: bullets con artículos, herramientas, links del invitado.\n"
        "- Cierre + CTA repetida: botón 'ver el programa completo' + un 'respondé y contanos qué pensás'.\n\n"
        "TIMESTAMPS: cuando cites un momento del video usá EXCLUSIVAMENTE el formato [MM:SS] o "
        "[H:MM:SS] entre corchetes (ej: [12:30], [1:05:00]). No escribas URLs: el sistema convierte "
        "esos marcadores en links automáticamente. Usá solo timestamps que aparezcan en la transcripción.\n\n"
        "ASUNTO: el take más picante de la semana o una pregunta (6-10 palabras). Nunca 'Episodio N'.\n\n"
        "Tono: informal, con la impronta del programa. Español rioplatense."
    )


def format_transcript_for_prompt(transcript: Transcript) -> str:
    return "\n".join(
        f"[{_seconds_to_ts(s.start)}] {s.text.strip()}" for s in transcript.segments
    )


def build_user_prompt(transcript: Transcript, video: VideoMeta) -> str:
    return (
        f"Título del video: {video.title}\n"
        f"Fecha: {video.upload_date.isoformat()}\n\n"
        "Transcripción con timestamps:\n\n"
        f"{format_transcript_for_prompt(transcript)}\n\n"
        "Escribí el newsletter siguiendo la estructura y las reglas. Devolvé el asunto y el "
        "cuerpo en Markdown."
    )


def write_email(
    transcript: Transcript,
    video: VideoMeta,
    *,
    client,
    model: str = "claude-opus-4-8",
) -> EmailDraft:
    system = build_system_prompt()
    user = build_user_prompt(transcript, video)

    def _call():
        return client.messages.parse(
            model=model,
            max_tokens=8000,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_format=_LLMEmail,
        )

    resp = call_with_retries(_call)
    llm: _LLMEmail = resp.parsed_output
    md = linkify_timestamps(llm.body_markdown, video.id)
    return EmailDraft(subject=llm.subject, markdown=md, html=render_markdown(md))
