import json
import pathlib
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET

CHANNELS = [
    {
        "url": "https://www.youtube.com/@sameerbaberwal7200/videos",
        "type": "yt-dlp",
    },
    {
        "url": "https://www.youtube.com/channel/UCBvmOrdVxqDwSFr2VZZg43Q",
        "type": "rss",
        "feed": "https://www.youtube.com/feeds/videos.xml?channel_id=UCBvmOrdVxqDwSFr2VZZg43Q",
    },
]

def fetch_with_ytdlp(channel_url):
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

def fetch_with_rss(feed_url, channel_url):
    request = urllib.request.Request(
        feed_url,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        xml_data = response.read()
    root = ET.fromstring(xml_data)
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
        "media": "http://search.yahoo.com/mrss/",
    }
    videos = []
    for entry in root.findall("atom:entry", ns):
        video_id = entry.findtext("yt:videoId", default="", namespaces=ns)
        if not video_id:
            continue
        title = entry.findtext("atom:title", default="Untitled", namespaces=ns)
        published = entry.findtext("atom:published", default="", namespaces=ns)
        thumb = entry.find("media:group/media:thumbnail", ns)
        videos.append({
            "id": video_id,
            "title": title,
            "thumbnail": thumb.get("url") if thumb is not None else f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
            "upload_date": published[:10].replace("-", "") if published else "",
            "source": channel_url,
        })
    return videos

combined = []
seen = set()
errors = []

for channel in CHANNELS:
    try:
        if channel["type"] == "rss":
            channel_videos = fetch_with_rss(channel["feed"], channel["url"])
        else:
            channel_videos = fetch_with_ytdlp(channel["url"])
        print(f"Found {len(channel_videos)} videos in {channel['url']}")
        for video in channel_videos:
            if video["id"] not in seen:
                seen.add(video["id"])
                combined.append(video)
    except Exception as exc:
        message = f"Could not sync {channel['url']}: {exc}"
        print(message, file=sys.stderr)
        errors.append(message)

if not combined:
    raise RuntimeError("No videos could be synced from any configured channel.")

pathlib.Path("data").mkdir(exist_ok=True)
pathlib.Path("data/music.json").write_text(
    json.dumps(
        {"channels": [channel["url"] for channel in CHANNELS], "videos": combined},
        ensure_ascii=False,
        indent=2,
    ) + "\n",
    encoding="utf-8",
)
print(f"Synced {len(combined)} unique public videos.")
if errors:
    print(f"Warning: {len(errors)} channel(s) could not be synced.", file=sys.stderr)
