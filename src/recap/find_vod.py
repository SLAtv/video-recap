import datetime

from .models import VideoMeta


def channel_uploads_url(channel: str) -> str:
    if channel.startswith("@"):
        return f"https://www.youtube.com/{channel}/videos"
    if channel.startswith("UC"):
        return f"https://www.youtube.com/channel/{channel}/videos"
    return f"https://www.youtube.com/@{channel}/videos"


def _entry_to_video(entry: dict) -> VideoMeta:
    return VideoMeta(
        id=entry["id"],
        title=entry.get("title", ""),
        url=entry.get("webpage_url") or f"https://www.youtube.com/watch?v={entry['id']}",
        duration_seconds=int(entry["duration"]),
        upload_date=datetime.datetime.strptime(entry["upload_date"], "%Y%m%d").date(),
    )


def select_vod(
    entries: list[dict],
    *,
    target_date: datetime.date,
    min_duration_seconds: int,
) -> VideoMeta | None:
    target_str = target_date.strftime("%Y%m%d")
    for entry in entries:
        if entry.get("upload_date") != target_str:
            continue
        if int(entry.get("duration") or 0) < min_duration_seconds:
            continue
        return _entry_to_video(entry)
    return None


def _list_uploads(uploads_url: str) -> list[dict]:
    import yt_dlp

    opts = {
        "quiet": True,
        "skip_download": True,
        "extract_flat": False,
        "playlistend": 10,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(uploads_url, download=False)
    return info.get("entries") or []


def find_vod(
    channel: str,
    *,
    target_date: datetime.date,
    min_duration_seconds: int = 2700,
    list_uploads=_list_uploads,
) -> VideoMeta | None:
    entries = list_uploads(channel_uploads_url(channel))
    return select_vod(entries, target_date=target_date, min_duration_seconds=min_duration_seconds)
