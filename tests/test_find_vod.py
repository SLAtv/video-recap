import datetime
import json
from pathlib import Path

from recap.find_vod import channel_uploads_url, select_vod, find_vod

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


def test_find_vod_wires_list_uploads():
    captured = {}

    def fake_list(url):
        captured["url"] = url
        return ENTRIES

    v = find_vod("@miprograma", target_date=WEDNESDAY, list_uploads=fake_list)
    assert v.id == "good01"
    assert captured["url"] == "https://www.youtube.com/@miprograma/videos"
