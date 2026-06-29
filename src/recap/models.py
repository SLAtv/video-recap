import datetime

from pydantic import BaseModel


class VideoMeta(BaseModel):
    id: str
    title: str
    url: str
    duration_seconds: int
    upload_date: datetime.date


class TranscriptSegment(BaseModel):
    start: float
    end: float
    text: str


class Transcript(BaseModel):
    language: str
    segments: list[TranscriptSegment]

    @property
    def full_text(self) -> str:
        return " ".join(s.text.strip() for s in self.segments)


class EmailDraft(BaseModel):
    subject: str
    markdown: str
    html: str
