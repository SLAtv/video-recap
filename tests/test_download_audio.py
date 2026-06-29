import datetime
from pathlib import Path

from recap.download_audio import build_ydl_audio_opts, download_audio
from recap.models import VideoMeta

VIDEO = VideoMeta(
    id="abc123",
    title="Programa",
    url="https://www.youtube.com/watch?v=abc123",
    duration_seconds=5400,
    upload_date=datetime.date(2026, 6, 24),
)


def test_build_opts_extracts_16k_mono_wav(tmp_path):
    opts = build_ydl_audio_opts(tmp_path)
    assert opts["format"] == "bestaudio/best"
    assert any(pp["key"] == "FFmpegExtractAudio" and pp["preferredcodec"] == "wav"
               for pp in opts["postprocessors"])
    assert opts["postprocessor_args"] == ["-ar", "16000", "-ac", "1"]
    assert str(tmp_path) in opts["outtmpl"]


def test_download_audio_returns_wav_path(tmp_path):
    class FakeYDL:
        def __init__(self, opts):
            self.opts = opts

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def download(self, urls):
            # Simula a ffmpeg dejando el .wav en dest_dir
            (tmp_path / "abc123.wav").write_bytes(b"RIFF")

    path = download_audio(VIDEO, dest_dir=tmp_path, ydl_factory=FakeYDL)
    assert path == tmp_path / "abc123.wav"
    assert path.exists()
