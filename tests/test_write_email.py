import datetime
from types import SimpleNamespace

from recap.models import Transcript, TranscriptSegment, VideoMeta, EmailDraft
from recap.write_email import (
    youtube_timestamp_url,
    linkify_timestamps,
    render_markdown,
    build_system_prompt,
    format_transcript_for_prompt,
    write_email,
)

VIDEO = VideoMeta(
    id="abc123",
    title="Programa",
    url="https://www.youtube.com/watch?v=abc123",
    duration_seconds=5400,
    upload_date=datetime.date(2026, 6, 24),
)
TRANSCRIPT = Transcript(
    language="es",
    segments=[
        TranscriptSegment(start=0.0, end=65.0, text="Arranca el programa"),
        TranscriptSegment(start=3725.0, end=3730.0, text="Cierra el debate"),
    ],
)


def test_youtube_timestamp_url():
    assert youtube_timestamp_url("abc123", 125) == "https://www.youtube.com/watch?v=abc123&t=125s"


def test_linkify_mm_ss():
    md = "Mirá esto [02:05] que estuvo bueno."
    out = linkify_timestamps(md, "abc123")
    assert "[02:05](https://www.youtube.com/watch?v=abc123&t=125s)" in out


def test_linkify_h_mm_ss():
    md = "Y el cierre [1:02:05]."
    out = linkify_timestamps(md, "abc123")
    assert "[1:02:05](https://www.youtube.com/watch?v=abc123&t=3725s)" in out


def test_linkify_leaves_other_brackets_untouched():
    md = "Esto [no es timestamp] queda igual."
    assert linkify_timestamps(md, "abc123") == md


def test_render_markdown_produces_html():
    assert "<strong>fuerte</strong>" in render_markdown("Esto es **fuerte**")


def test_system_prompt_contains_the_two_rules():
    sp = build_system_prompt()
    assert "Empaquetar, no resumir" in sp
    assert "CTA" in sp


def test_format_transcript_includes_timestamps():
    out = format_transcript_for_prompt(TRANSCRIPT)
    assert "[00:00] Arranca el programa" in out
    assert "[1:02:05] Cierra el debate" in out


def test_write_email_assembles_draft():
    captured = {}

    def fake_parse(**kwargs):
        captured.update(kwargs)
        parsed = SimpleNamespace(subject="¿Vale la pena la IA local?", body_markdown="Tremendo [02:05].")
        return SimpleNamespace(parsed_output=parsed)

    client = SimpleNamespace(messages=SimpleNamespace(parse=fake_parse))

    draft = write_email(TRANSCRIPT, VIDEO, client=client)
    assert isinstance(draft, EmailDraft)
    assert draft.subject == "¿Vale la pena la IA local?"
    assert "watch?v=abc123&t=125s" in draft.markdown
    assert "<a href" in draft.html
    assert captured["model"] == "claude-opus-4-8"
