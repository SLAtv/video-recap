from pathlib import Path

from .models import VideoMeta


def build_ydl_audio_opts(dest_dir: Path) -> dict:
    return {
        "format": "bestaudio/best",
        "outtmpl": str(dest_dir / "%(id)s.%(ext)s"),
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "wav"}],
        "postprocessor_args": ["-ar", "16000", "-ac", "1"],
        "quiet": True,
    }


def _default_ydl(opts: dict):
    import yt_dlp

    return yt_dlp.YoutubeDL(opts)


def download_audio(video: VideoMeta, *, dest_dir: Path, ydl_factory=_default_ydl) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    opts = build_ydl_audio_opts(dest_dir)
    with ydl_factory(opts) as ydl:
        ydl.download([video.url])
    return dest_dir / f"{video.id}.wav"
