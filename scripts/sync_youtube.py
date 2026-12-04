import json
import pathlib
import subprocess
import sys

CHANNEL_URL = "https://www.youtube.com/@sameerbaberwal7200/videos"
command = [
    sys.executable, "-m", "yt_dlp",
    "--flat-playlist",
    "--dump-single-json",
    "--playlist-end", "50",
    CHANNEL_URL,
]
try:
    raw = subprocess.check_output(command, text=True, stderr=subprocess.PIPE, timeout=240)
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
        })
    pathlib.Path("data").mkdir(exist_ok=True)
    pathlib.Path("data/music.json").write_text(
        json.dumps({"channel": CHANNEL_URL, "videos": videos}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Synced {len(videos)} public videos.")
except Exception as exc:
    print(f"YouTube sync failed: {exc}", file=sys.stderr)
    raise
