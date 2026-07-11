import datetime

from .models import VideoMeta


def channel_uploads_url(channel: str) -> str:
    if channel.startswith("@"):
        return f"https://www.youtube.com/{channel}/videos"
    if channel.startswith("UC"):
        return f"https://www.youtube.com/channel/{channel}/videos"
    return f"https://www.youtube.com/@{channel}/videos"


def channel_streams_url(channel: str) -> str:
    if channel.startswith("@"):
        return f"https://www.youtube.com/{channel}/streams"
    if channel.startswith("UC"):
        return f"https://www.youtube.com/channel/{channel}/streams"
    return f"https://www.youtube.com/@{channel}/streams"


def channel_tab_urls(channel: str) -> list[str]:
    return [channel_uploads_url(channel), channel_streams_url(channel)]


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
    valid_dates = {
        target_date.strftime("%Y%m%d"),
        (target_date + datetime.timedelta(days=1)).strftime("%Y%m%d"),
    }
    for entry in entries:
        if entry.get("upload_date") not in valid_dates:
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


def _extract_video(url: str) -> dict:
    import yt_dlp

    opts = {"quiet": True, "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.extract_info(url, download=False)


def video_from_url(url: str, *, extract=_extract_video) -> VideoMeta:
    """Construye un VideoMeta a partir de la URL de un episodio puntual.

    Saltea los filtros de find_vod: úsalo para correr el pipeline a mano sobre
    un video específico (testeo). El `extract` es inyectable para tests.
    """
    return _entry_to_video(extract(url))


def select_vod_by_title(
    entries: list[dict],
    *,
    title_keyword: str,
    min_duration_seconds: int,
) -> VideoMeta | None:
    keyword = title_keyword.lower()
    for entry in entries:
        if keyword not in (entry.get("title") or "").lower():
            continue
        if int(entry.get("duration") or 0) < min_duration_seconds:
            continue
        return _entry_to_video(entry)
    return None


def find_vod_by_title(
    channel: str,
    *,
    title_keyword: str,
    min_duration_seconds: int = 2700,
    list_uploads=_list_uploads,
) -> VideoMeta | None:
    entries: list[dict] = []
    seen: set = set()
    for url in channel_tab_urls(channel):
        try:
            tab_entries = list_uploads(url)
        except Exception:  # noqa: BLE001
            continue
        for entry in tab_entries:
            eid = entry.get("id")
            if eid in seen:
                continue
            seen.add(eid)
            entries.append(entry)
    return select_vod_by_title(entries, title_keyword=title_keyword, min_duration_seconds=min_duration_seconds)


def find_vod(
    channel: str,
    *,
    target_date: datetime.date,
    min_duration_seconds: int = 2700,
    list_uploads=_list_uploads,
) -> VideoMeta | None:
    entries: list[dict] = []
    seen: set = set()
    for url in channel_tab_urls(channel):
        try:
            tab_entries = list_uploads(url)
        except Exception:  # noqa: BLE001 - a missing /streams tab must not kill the run
            continue
        for entry in tab_entries:
            eid = entry.get("id")
            if eid in seen:
                continue
            seen.add(eid)
            entries.append(entry)
    return select_vod(entries, target_date=target_date, min_duration_seconds=min_duration_seconds)
