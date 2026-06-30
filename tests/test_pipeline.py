import datetime
from types import SimpleNamespace

import pytest

import recap.pipeline as pipeline
from recap.config import Settings
from recap.models import VideoMeta, Transcript, TranscriptSegment, EmailDraft

SETTINGS = Settings(
    groq_api_key="g",
    anthropic_api_key="a",
    resend_api_key="r",
    youtube_channel="@canal",
    review_email="me@example.com",
)
NOW = datetime.datetime(2026, 6, 25, 4, 0, tzinfo=datetime.timezone.utc)  # jueves 1 AM ART
VIDEO = VideoMeta(
    id="abc", title="P", url="https://youtu.be/abc",
    duration_seconds=5400, upload_date=datetime.date(2026, 6, 24),
)
TRANSCRIPT = Transcript(language="es", segments=[TranscriptSegment(start=0.0, end=1.0, text="hola")])
DRAFT = EmailDraft(subject="S", markdown="md", html="<p>md</p>")


def _patch_components(monkeypatch, *, found=VIDEO):
    calls = {"target_date": None, "draft_sent": False, "notices": []}

    def fake_find(channel, *, target_date, **kw):
        calls["target_date"] = target_date
        calls["channel"] = channel
        return found

    monkeypatch.setattr(pipeline, "find_vod", fake_find)
    monkeypatch.setattr(pipeline, "download_audio", lambda v, *, dest_dir, **kw: dest_dir / "a.wav")
    monkeypatch.setattr(pipeline, "transcribe", lambda p, *, client, **kw: TRANSCRIPT)
    monkeypatch.setattr(pipeline, "write_email", lambda t, v, *, client, **kw: DRAFT)
    monkeypatch.setattr(pipeline, "Groq", lambda api_key: SimpleNamespace())
    monkeypatch.setattr(pipeline, "Anthropic", lambda api_key: SimpleNamespace())

    def fake_send_draft(draft, *, to, api_key, **kw):
        calls["draft_sent"] = True
        calls["draft"] = draft

    def fake_notice(subject, html_body, *, to, api_key, **kw):
        calls["notices"].append(subject)

    monkeypatch.setattr(pipeline, "send_draft", fake_send_draft)
    monkeypatch.setattr(pipeline, "send_notice", fake_notice)
    return calls


def test_target_date_is_yesterday_in_art(monkeypatch, tmp_path):
    calls = _patch_components(monkeypatch)
    pipeline.run_pipeline(SETTINGS, now=NOW, work_dir=tmp_path)
    assert calls["target_date"] == datetime.date(2026, 6, 24)  # miércoles


def test_happy_path_sends_draft(monkeypatch, tmp_path):
    calls = _patch_components(monkeypatch)
    pipeline.run_pipeline(SETTINGS, now=NOW, work_dir=tmp_path)
    assert calls["draft_sent"] is True
    assert calls["notices"] == []


def test_no_vod_sends_notice(monkeypatch, tmp_path):
    calls = _patch_components(monkeypatch, found=None)
    pipeline.run_pipeline(SETTINGS, now=NOW, work_dir=tmp_path)
    assert calls["draft_sent"] is False
    assert len(calls["notices"]) == 1
    assert "no encontr" in calls["notices"][0].lower()


def test_failure_sends_error_notice_and_reraises(monkeypatch, tmp_path):
    calls = _patch_components(monkeypatch)
    monkeypatch.setattr(pipeline, "transcribe",
                        lambda p, *, client, **kw: (_ for _ in ()).throw(RuntimeError("groq down")))
    with pytest.raises(RuntimeError, match="groq down"):
        pipeline.run_pipeline(SETTINGS, now=NOW, run_url="http://run/1", work_dir=tmp_path)
    assert len(calls["notices"]) == 1
    assert "falló" in calls["notices"][0].lower()


def test_build_run_url():
    env = {
        "GITHUB_SERVER_URL": "https://github.com",
        "GITHUB_REPOSITORY": "gian/recap",
        "GITHUB_RUN_ID": "42",
    }
    assert pipeline.build_run_url(env) == "https://github.com/gian/recap/actions/runs/42"
    assert pipeline.build_run_url({}) is None


def test_video_url_skips_find_vod(monkeypatch, tmp_path):
    calls = _patch_components(monkeypatch)

    def fail_find(*a, **k):
        raise AssertionError("find_vod no debe llamarse cuando se pasa video_url")

    monkeypatch.setattr(pipeline, "find_vod", fail_find)
    monkeypatch.setattr(pipeline, "video_from_url", lambda url: VIDEO)

    pipeline.run_pipeline(
        SETTINGS, now=NOW, work_dir=tmp_path, video_url="https://youtu.be/ep123"
    )
    assert calls["draft_sent"] is True
    assert calls["notices"] == []


def test_video_url_failure_sends_error_notice(monkeypatch, tmp_path):
    calls = _patch_components(monkeypatch)
    monkeypatch.setattr(
        pipeline, "video_from_url",
        lambda url: (_ for _ in ()).throw(RuntimeError("url inválida")),
    )
    with pytest.raises(RuntimeError, match="url inválida"):
        pipeline.run_pipeline(
            SETTINGS, now=NOW, work_dir=tmp_path, video_url="https://youtu.be/bad"
        )
    assert len(calls["notices"]) == 1
    assert "falló" in calls["notices"][0].lower()
