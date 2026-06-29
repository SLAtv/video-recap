import datetime
from recap.models import VideoMeta, TranscriptSegment, Transcript, EmailDraft


def test_video_meta_fields():
    v = VideoMeta(
        id="abc123",
        title="Programa",
        url="https://youtu.be/abc123",
        duration_seconds=4000,
        upload_date=datetime.date(2026, 6, 24),
    )
    assert v.id == "abc123"
    assert v.duration_seconds == 4000


def test_transcript_full_text_joins_segments():
    t = Transcript(
        language="es",
        segments=[
            TranscriptSegment(start=0.0, end=2.0, text=" hola "),
            TranscriptSegment(start=2.0, end=4.0, text="mundo"),
        ],
    )
    assert t.full_text == "hola mundo"


def test_email_draft_fields():
    d = EmailDraft(subject="S", markdown="**md**", html="<b>md</b>")
    assert d.subject == "S"
    assert d.markdown == "**md**"
    assert d.html == "<b>md</b>"
