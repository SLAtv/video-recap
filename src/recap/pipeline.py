import datetime
import html
import tempfile
from collections.abc import Mapping
from pathlib import Path
from zoneinfo import ZoneInfo

from anthropic import Anthropic
from groq import Groq

from .config import Settings
from .download_audio import download_audio
from .find_vod import find_vod, find_vod_by_title, video_from_url
from .send_draft import send_draft, send_notice
from .transcribe import transcribe
from .write_email import write_email

_ART = ZoneInfo("America/Argentina/Buenos_Aires")


def build_run_url(env: Mapping[str, str]) -> str | None:
    server = env.get("GITHUB_SERVER_URL")
    repo = env.get("GITHUB_REPOSITORY")
    run_id = env.get("GITHUB_RUN_ID")
    if server and repo and run_id:
        return f"{server}/{repo}/actions/runs/{run_id}"
    return None


def _error_html(error: Exception, run_url: str | None) -> str:
    parts = [f"<p>Algo falló generando el recap:</p><pre>{html.escape(repr(error))}</pre>"]
    if run_url:
        safe_url = html.escape(run_url, quote=True)
        parts.append(f'<p>Log del run: <a href="{safe_url}">{safe_url}</a></p>')
    return "".join(parts)


def run_pipeline(
    settings: Settings,
    *,
    now: datetime.datetime | None = None,
    run_url: str | None = None,
    work_dir: Path | None = None,
    video_url: str | None = None,
) -> None:
    now = now or datetime.datetime.now(tz=_ART)
    work_dir = work_dir or Path(tempfile.mkdtemp(prefix="recap_"))

    try:
        if video_url is not None:
            # Modo manual: un episodio puntual, salteando find_vod.
            video = video_from_url(video_url)
        elif settings.title_keyword:
            video = find_vod_by_title(settings.youtube_channel, title_keyword=settings.title_keyword)
            if video is None:
                send_notice(
                    "No encontré el programa de esta semana",
                    f"<p>No apareció ningún VOD con '{settings.title_keyword}' en el título "
                    f"(duración ≥ 45 min) en los últimos uploads del canal. "
                    f"Revisá manualmente el canal.</p>",
                    to=settings.review_email,
                    api_key=settings.resend_api_key,
                )
                return
        else:
            target_date = now.astimezone(_ART).date() - datetime.timedelta(days=1)
            video = find_vod(settings.youtube_channel, target_date=target_date)
            if video is None:
                send_notice(
                    "No encontré el programa de esta semana",
                    "<p>No apareció ningún VOD que cumpla los filtros (duración ≥ 45 min y "
                    "subido ayer). Revisá manualmente el canal.</p>",
                    to=settings.review_email,
                    api_key=settings.resend_api_key,
                )
                return

        audio = download_audio(video, dest_dir=work_dir)
        transcript = transcribe(audio, client=Groq(api_key=settings.groq_api_key))
        draft = write_email(transcript, video, client=Anthropic(api_key=settings.anthropic_api_key))
        send_draft(draft, to=settings.review_email, api_key=settings.resend_api_key)
    except Exception as error:
        send_notice(
            "Falló la generación del recap",
            _error_html(error, run_url),
            to=settings.review_email,
            api_key=settings.resend_api_key,
        )
        raise
