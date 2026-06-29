import subprocess
from pathlib import Path

from .models import Transcript, TranscriptSegment
from .retry import call_with_retries


def compute_chunk_ranges(total_seconds: float, max_chunk_seconds: float) -> list[tuple[float, float]]:
    if total_seconds <= 0:
        return []
    ranges: list[tuple[float, float]] = []
    start = 0.0
    while start < total_seconds:
        end = min(start + max_chunk_seconds, float(total_seconds))
        ranges.append((start, end))
        start = end
    return ranges


def build_split_cmd(src: Path, start: float, end: float, dest: Path) -> list[str]:
    return [
        "ffmpeg", "-y", "-i", str(src),
        "-ss", str(start), "-to", str(end),
        "-c", "copy", str(dest),
    ]


def split_audio(src: Path, start: float, end: float, dest: Path) -> Path:
    subprocess.run(build_split_cmd(src, start, end, dest), check=True, capture_output=True)
    return dest


def _probe_duration(audio_path: Path) -> float:
    out = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(out.stdout.strip())


def merge_segments(
    chunk_results: list[tuple[float, list]],
) -> list[TranscriptSegment]:
    merged: list[TranscriptSegment] = []
    for offset, segments in chunk_results:
        for seg in segments:
            start = (seg.start if isinstance(seg, TranscriptSegment) else seg["start"]) + offset
            end = (seg.end if isinstance(seg, TranscriptSegment) else seg["end"]) + offset
            text = seg.text if isinstance(seg, TranscriptSegment) else seg["text"]
            merged.append(TranscriptSegment(start=start, end=end, text=text))
    return merged


def _transcribe_chunk(chunk_path: Path, *, client, model: str, language: str) -> list[dict]:
    def _call():
        with open(chunk_path, "rb") as f:
            return client.audio.transcriptions.create(
                file=(chunk_path.name, f.read()),
                model=model,
                response_format="verbose_json",
                timestamp_granularities=["segment"],
                language=language,
            )

    resp = call_with_retries(_call)
    return list(resp.segments)


def transcribe(
    audio_path: Path,
    *,
    client,
    model: str = "whisper-large-v3",
    max_chunk_seconds: float = 600,
    language: str = "es",
    probe_duration=_probe_duration,
    split=split_audio,
) -> Transcript:
    duration = probe_duration(audio_path)
    ranges = compute_chunk_ranges(duration, max_chunk_seconds)
    work_dir = audio_path.parent
    chunk_results: list[tuple[float, list]] = []
    for i, (start, end) in enumerate(ranges):
        chunk = split(audio_path, start, end, work_dir / f"{audio_path.stem}_chunk_{i}.wav")
        raw = _transcribe_chunk(chunk, client=client, model=model, language=language)
        segs = [
            TranscriptSegment(start=float(s["start"]), end=float(s["end"]), text=s["text"])
            for s in raw
        ]
        chunk_results.append((start, segs))
    return Transcript(language=language, segments=merge_segments(chunk_results))
