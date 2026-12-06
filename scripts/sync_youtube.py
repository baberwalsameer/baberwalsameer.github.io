import json
import pathlib
import subprocess
import sys

# The artist's own public "ORIGINAL RELEASES" playlist is the single source
# of truth for the Music section on the website.
PLAYLIST_ID = "PLENDKW5yElsQ"
PLAYLIST_URL = f"https://www.youtube.com/playlist?list={PLAYLIST_ID}"

def fetch_playlist():
    command = [
        sys.executable, "-m", "yt_dlp",
        "--flat-playlist",
        "--dump-single-json",
        "--playlist-end", "100",
        "--no-warnings",
        PLAYLIST_URL,
    ]
    result = subprocess.run(
        command, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, timeout=300
    )
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout or "yt-dlp failed")[-2000:])

    playlist = json.loads(result.stdout)
    videos = []
    seen = set()
    for item in playlist.get("entries") or []:
        if not item or not item.get("id") or item["id"] in seen:
            continue
        video_id = item["id"]
        seen.add(video_id)
        videos.append({
            "id": video_id,
            "title": item.get("title") or "Untitled",
            "thumbnail": item.get("thumbnail") or f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
            "upload_date": item.get("upload_date") or "",
            "source": PLAYLIST_URL,
        })
    return videos

videos = fetch_playlist()
if not videos:
    raise RuntimeError("The ORIGINAL RELEASES playlist returned no public videos.")

pathlib.Path("data").mkdir(exist_ok=True)
pathlib.Path("data/music.json").write_text(
    json.dumps(
        {
            "playlist": PLAYLIST_URL,
            "playlist_id": PLAYLIST_ID,
            "videos": videos,
        },
        ensure_ascii=False,
        indent=2,
    ) + "\n",
    encoding="utf-8",
)
print(f"Synced {len(videos)} unique public videos from ORIGINAL RELEASES playlist.")
