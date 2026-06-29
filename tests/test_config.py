import pytest
from recap.config import Settings, load_settings

FULL_ENV = {
    "GROQ_API_KEY": "g",
    "ANTHROPIC_API_KEY": "a",
    "RESEND_API_KEY": "r",
    "YOUTUBE_CHANNEL": "@canal",
    "REVIEW_EMAIL": "me@example.com",
}


def test_load_settings_reads_all_fields():
    s = load_settings(FULL_ENV)
    assert isinstance(s, Settings)
    assert s.groq_api_key == "g"
    assert s.youtube_channel == "@canal"
    assert s.review_email == "me@example.com"


def test_load_settings_raises_on_missing():
    env = dict(FULL_ENV)
    del env["RESEND_API_KEY"]
    with pytest.raises(RuntimeError) as exc:
        load_settings(env)
    assert "RESEND_API_KEY" in str(exc.value)
