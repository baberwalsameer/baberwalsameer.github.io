import json
import pathlib
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET

PERSONAL_CHANNEL = "https://www.youtube.com/@sameerbaberwal7200/videos"
TOPIC_CHANNEL = "https://www.youtube.com/channel/UCBvmOrdVxqDwSFr2VZZg43Q"
TOPIC_FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCBvmOrdVxqDwSFr2VZZg43Q"
TOPIC_SAMPLE_VIDEO = "https://www.youtube.com/watch?v=RnWmDx9g3cE"

def fetch_with_ytdlp(channel_url, topic=False):
    command = [
        sys.executable, "-m", "yt_dlp",
        "--flat-playlist",
        "--dump-single-json",
        "--playlist-end", "50",
        "--no-warnings",
    ]
    if topic:
        command += ["--extractor-args", "youtube:player_client=android,web"]
        channel_url = TOPIC_CHANNEL + "/videos"
    command.append(channel_url)
    result = subprocess.run(
        command, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, timeout=240
    )
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout or "yt-dlp failed")[-1600:])
    channel = json.loads(result.stdout)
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
            "source": TOPIC_CHANNEL if topic else PERSONAL_CHANNEL,
        })
    return videos

def fetch_topic_releases():
    return fetch_with_ytdlp(TOPIC_CHANNEL + "/releases", topic=True)

def fetch_topic_rss():
    request = urllib.request.Request(
        TOPIC_FEED, headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        root = ET.fromstring(response.read())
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
        thumb = entry.find("media:group/media:thumbnail", ns)
        published = entry.findtext("atom:published", default="", namespaces=ns)
        videos.append({
            "id": video_id,
            "title": entry.findtext("atom:title", default="Untitled", namespaces=ns),
            "thumbnail": thumb.get("url") if thumb is not None else f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
            "upload_date": published[:10].replace("-", "") if published else "",
            "source": TOPIC_CHANNEL,
        })
    return videos

def fetch_sample_topic_video():
    command = [
        sys.executable, "-m", "yt_dlp",
        "--dump-single-json", "--no-warnings",
        TOPIC_SAMPLE_VIDEO,
    ]
    result = subprocess.run(
        command, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, timeout=120
    )
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout or "video lookup failed")[-1200:])
    item = json.loads(result.stdout)
    print(
        "Sample video metadata: "
        f"title={item.get('title')!r}; "
        f"uploader={item.get('uploader')!r}; "
        f"channel={item.get('channel')!r}; "
        f"channel_id={item.get('channel_id')!r}; "
        f"artist={item.get('artist')!r}"
    )
    video_id = item.get("id") or "RnWmDx9g3cE"
    return [{
        "id": video_id,
        "title": item.get("title") or "Sameer Baberwal",
        "thumbnail": item.get("thumbnail") or f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
        "upload_date": item.get("upload_date") or "",
        "source": TOPIC_CHANNEL,
    }]

combined = []
seen = set()
errors = []

def add(videos):
    for video in videos:
        if video["id"] not in seen:
            seen.add(video["id"])
            combined.append(video)

try:
    personal = fetch_with_ytdlp(PERSONAL_CHANNEL)
    print(f"Personal channel: {len(personal)} videos")
    add(personal)
except Exception as exc:
    errors.append(f"Personal channel sync failed: {exc}")
    print(errors[-1], file=sys.stderr)

topic_videos = []
try:
    topic_videos = fetch_topic_releases()
    print(f"Topic channel Releases tab: {len(topic_videos)} videos")
except Exception as exc:
    print(f"Topic Releases lookup failed: {exc}", file=sys.stderr)

if not topic_videos:
    try:
        topic_videos = fetch_with_ytdlp(TOPIC_CHANNEL, topic=True)
        print(f"Topic channel Videos tab: {len(topic_videos)} videos")
    except Exception as exc:
        print(f"Topic Videos lookup failed: {exc}", file=sys.stderr)

if not topic_videos:
    try:
        topic_videos = fetch_topic_rss()
        print(f"Topic channel via RSS: {len(topic_videos)} videos")
    except Exception as exc:
        errors.append(f"Topic RSS sync failed: {exc}")
        print(errors[-1], file=sys.stderr)

add(topic_videos)

try:
    sample_track = fetch_sample_topic_video()
    add(sample_track)
    print("Added the user-shared Topic track to the website list.")
except Exception as exc:
    print(f"Sample Topic track lookup failed: {exc}", file=sys.stderr)

if not combined:
    raise RuntimeError("No videos could be synced from any configured channel.")

pathlib.Path("data").mkdir(exist_ok=True)
pathlib.Path("data/music.json").write_text(
    json.dumps(
        {"channels": [PERSONAL_CHANNEL, TOPIC_CHANNEL], "videos": combined},
        ensure_ascii=False,
        indent=2,
    ) + "\n",
    encoding="utf-8",
)
print(f"Synced {len(combined)} unique public videos; Topic channel contributed {len(topic_videos)}.")
