import datetime
import json
from pathlib import Path

from recap.find_vod import channel_uploads_url, select_vod, find_vod, video_from_url

ENTRIES = json.loads((Path(__file__).parent / "fixtures" / "uploads_entries.json").read_text())
WEDNESDAY = datetime.date(2026, 6, 24)


def test_channel_uploads_url_handle():
    assert channel_uploads_url("@miprograma") == "https://www.youtube.com/@miprograma/videos"


def test_channel_uploads_url_channel_id():
    assert channel_uploads_url("UC123abc") == "https://www.youtube.com/channel/UC123abc/videos"


def test_select_vod_picks_long_video_from_target_date():
    v = select_vod(ENTRIES, target_date=WEDNESDAY, min_duration_seconds=2700)
    assert v is not None
    assert v.id == "good01"
    assert v.url == "https://www.youtube.com/watch?v=good01"
    assert v.duration_seconds == 5400
    assert v.upload_date == WEDNESDAY


def test_select_vod_rejects_short_video():
    short_only = [e for e in ENTRIES if e["id"] == "short1"]
    assert select_vod(short_only, target_date=WEDNESDAY, min_duration_seconds=2700) is None


def test_select_vod_rejects_wrong_date():
    assert select_vod(ENTRIES, target_date=datetime.date(2026, 6, 17), min_duration_seconds=2700) is None


def test_find_vod_queries_both_tabs():
    captured = []

    def fake_list(url):
        captured.append(url)
        return ENTRIES

    v = find_vod("@miprograma", target_date=WEDNESDAY, list_uploads=fake_list)
    assert v.id == "good01"
    assert captured == [
        "https://www.youtube.com/@miprograma/videos",
        "https://www.youtube.com/@miprograma/streams",
    ]


def test_select_vod_accepts_next_day_for_utc_boundary():
    # Show aired Wed 20hs ART but yt-dlp reports Thursday (UTC). target_date is Wednesday.
    thursday_entry = [{
        "id": "late01",
        "title": "Programa que cruzó la medianoche UTC",
        "webpage_url": "https://www.youtube.com/watch?v=late01",
        "duration": 5400,
        "upload_date": "20260625",  # Thursday = WEDNESDAY + 1
    }]
    v = select_vod(thursday_entry, target_date=WEDNESDAY, min_duration_seconds=2700)
    assert v is not None
    assert v.id == "late01"


def test_find_vod_survives_a_failing_tab():
    def fake_list(url):
        if url.endswith("/streams"):
            raise RuntimeError("no streams tab")
        return ENTRIES

    v = find_vod("@miprograma", target_date=WEDNESDAY, list_uploads=fake_list)
    assert v.id == "good01"


def test_find_vod_dedupes_across_tabs():
    calls = {"n": 0}

    def fake_list(url):
        calls["n"] += 1
        return ENTRIES  # same entries from both tabs

    v = find_vod("@miprograma", target_date=WEDNESDAY, list_uploads=fake_list)
    assert v.id == "good01"
    assert calls["n"] == 2  # both tabs were queried


def test_video_from_url_builds_video():
    info = {
        "id": "ep123",
        "title": "Episodio de prueba",
        "webpage_url": "https://www.youtube.com/watch?v=ep123",
        "duration": 4200,
        "upload_date": "20260624",
    }
    v = video_from_url("https://youtu.be/ep123", extract=lambda url: info)
    assert v.id == "ep123"
    assert v.url == "https://www.youtube.com/watch?v=ep123"
    assert v.duration_seconds == 4200
    assert v.upload_date == datetime.date(2026, 6, 24)


def test_video_from_url_passes_url_to_extractor():
    captured = {}

    def fake_extract(url):
        captured["url"] = url
        return {
            "id": "ep123",
            "title": "x",
            "webpage_url": "https://www.youtube.com/watch?v=ep123",
            "duration": 4200,
            "upload_date": "20260624",
        }

    video_from_url("https://youtu.be/ep123", extract=fake_extract)
    assert captured["url"] == "https://youtu.be/ep123"
