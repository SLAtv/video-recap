import os
from collections.abc import Mapping

from pydantic import BaseModel

_REQUIRED = (
    "GROQ_API_KEY",
    "ANTHROPIC_API_KEY",
    "RESEND_API_KEY",
    "YOUTUBE_CHANNEL",
    "REVIEW_EMAIL",
)


class Settings(BaseModel):
    groq_api_key: str
    anthropic_api_key: str
    resend_api_key: str
    youtube_channel: str
    review_email: str


def load_settings(env: Mapping[str, str] = os.environ) -> Settings:
    missing = [k for k in _REQUIRED if not env.get(k)]
    if missing:
        raise RuntimeError(f"Faltan variables de entorno: {', '.join(missing)}")
    return Settings(
        groq_api_key=env["GROQ_API_KEY"],
        anthropic_api_key=env["ANTHROPIC_API_KEY"],
        resend_api_key=env["RESEND_API_KEY"],
        youtube_channel=env["YOUTUBE_CHANNEL"],
        review_email=env["REVIEW_EMAIL"],
    )
