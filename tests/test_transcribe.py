import json
from pathlib import Path
from types import SimpleNamespace

from recap.models import TranscriptSegment
from recap.transcribe import (
    compute_chunk_ranges,
    build_split_cmd,
    merge_segments,
    transcribe,
)

GROQ = json.loads((Path(__file__).parent / "fixtures" / "groq_segments.json").read_text())


def test_compute_chunk_ranges_exact_multiple():
    assert compute_chunk_ranges(1200, 600) == [(0.0, 600.0), (600.0, 1200.0)]


def test_compute_chunk_ranges_with_remainder():
    assert compute_chunk_ranges(700, 600) == [(0.0, 600.0), (600.0, 700.0)]


def test_compute_chunk_ranges_single_short():
    assert compute_chunk_ranges(300, 600) == [(0.0, 300.0)]


def test_compute_chunk_ranges_empty_for_zero():
    assert compute_chunk_ranges(0, 600) == []


def test_build_split_cmd():
    cmd = build_split_cmd(Path("in.wav"), 600.0, 900.0, Path("out.wav"))
    assert cmd == [
        "ffmpeg", "-y", "-i", "in.wav",
        "-ss", "600.0", "-to", "900.0",
        "-c", "copy", "out.wav",
    ]


def test_merge_segments_offsets_by_chunk_start():
    chunk_results = [
        (0.0, [TranscriptSegment(start=0.0, end=3.0, text="a")]),
        (600.0, [TranscriptSegment(start=2.0, end=5.0, text="b")]),
    ]
    merged = merge_segments(chunk_results)
    assert [(s.start, s.end, s.text) for s in merged] == [
        (0.0, 3.0, "a"),
        (602.0, 605.0, "b"),
    ]


def test_transcribe_single_chunk(tmp_path):
    audio = tmp_path / "video.wav"
    audio.write_bytes(b"RIFF")

    # Cliente Groq fake: client.audio.transcriptions.create(...) -> objeto con .segments
    def fake_create(**kwargs):
        return SimpleNamespace(segments=GROQ["segments"])

    client = SimpleNamespace(audio=SimpleNamespace(transcriptions=SimpleNamespace(create=fake_create)))

    splits = []

    def fake_split(src, start, end, dest):
        dest.write_bytes(b"RIFF")
        splits.append((start, end))
        return dest

    t = transcribe(
        audio,
        client=client,
        max_chunk_seconds=600,
        probe_duration=lambda p: 7.0,
        split=fake_split,
    )
    assert t.language == "es"
    assert len(t.segments) == 2
    assert t.segments[0].text == "Hola, arrancamos el programa."
    assert splits == [(0.0, 7.0)]


def test_transcribe_two_chunks_offsets_timestamps(tmp_path):
    audio = tmp_path / "video.wav"
    audio.write_bytes(b"RIFF")

    def fake_create(**kwargs):
        return SimpleNamespace(segments=[{"start": 1.0, "end": 2.0, "text": "x"}])

    client = SimpleNamespace(audio=SimpleNamespace(transcriptions=SimpleNamespace(create=fake_create)))

    def fake_split(src, start, end, dest):
        dest.write_bytes(b"RIFF")
        return dest

    t = transcribe(
        audio,
        client=client,
        max_chunk_seconds=600,
        probe_duration=lambda p: 1200.0,
        split=fake_split,
    )
    # dos chunks: segundo arranca en 600 -> segmento offseteado a 601
    assert [s.start for s in t.segments] == [1.0, 601.0]


def test_transcribe_handles_attribute_style_segments(tmp_path):
    audio = tmp_path / "video.wav"
    audio.write_bytes(b"RIFF")

    def fake_create(**kwargs):
        return SimpleNamespace(segments=[SimpleNamespace(start=1.0, end=2.0, text="x")])

    client = SimpleNamespace(audio=SimpleNamespace(transcriptions=SimpleNamespace(create=fake_create)))

    def fake_split(src, start, end, dest):
        dest.write_bytes(b"RIFF")
        return dest

    t = transcribe(
        audio,
        client=client,
        max_chunk_seconds=600,
        probe_duration=lambda p: 5.0,
        split=fake_split,
    )
    assert len(t.segments) == 1
    assert t.segments[0].start == 1.0
    assert t.segments[0].text == "x"
