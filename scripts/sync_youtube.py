import json
import pathlib
import subprocess
import sys

CHANNELS = [
    "https://www.youtube.com/@sameerbaberwal7200/videos",
    "https://www.youtube.com/channel/UCBvmOrdVxqDwSFr2VZZg43Q/videos",
]

def fetch_videos(channel_url):
    command = [
        sys.executable, "-m", "yt_dlp",
        "--flat-playlist",
        "--dump-single-json",
        "--playlist-end", "50",
        channel_url,
    ]
    raw = subprocess.check_output(
        command, text=True, stderr=subprocess.PIPE, timeout=240
    )
    channel = json.loads(raw)
    videos = []
    for item in channel.get("entries") or []:
        if not item or not item.get("id"):
            continue
        video_id = item["id"]
        videos.append({
            "id": video_id,
            "title": item.get("title") or "Untitled",
            "thumbnail": item.get("thumbnail") or f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
            "upload_date": item.get("upload_date") or "",
            "source": channel_url,
        })
    return videos

try:
    combined = []
    seen = set()
    for channel_url in CHANNELS:
        channel_videos = fetch_videos(channel_url)
        print(f"Found {len(channel_videos)} videos in {channel_url}")
        for video in channel_videos:
            if video["id"] not in seen:
                seen.add(video["id"])
                combined.append(video)

    pathlib.Path("data").mkdir(exist_ok=True)
    pathlib.Path("data/music.json").write_text(
        json.dumps(
            {"channels": CHANNELS, "videos": combined},
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    print(f"Synced {len(combined)} unique public videos from {len(CHANNELS)} channels.")
except Exception as exc:
    print(f"YouTube sync failed: {exc}", file=sys.stderr)
    raise
