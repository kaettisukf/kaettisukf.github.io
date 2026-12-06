"""Write latest.js with the newest public clips of the YouTube channel ไอ เอฟ.

Reads the channel's public feed (no key needed) and keeps the newest N clips.
Runs on GitHub Actions every hour, and can be run by hand: py -3 update_latest.py
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL = "UCEBmubemSCiXw6bNTWy1L3w"
KEEP = 6
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}


def main():
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 linkpage-updater"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    clips = []
    for e in root.findall("a:entry", NS)[:KEEP]:
        vid = e.findtext("yt:videoId", namespaces=NS)
        title = re.sub(r"\s*#\w+", "", e.findtext("a:title", namespaces=NS) or "").strip()
        link = e.find("a:link", NS).get("href")
        stats = e.find("m:group/m:community/m:statistics", NS)
        clips.append({
            "id": vid,
            "title": title,
            "url": link,
            "short": "/shorts/" in link,
            "published": e.findtext("a:published", namespaces=NS),
            "views": int(stats.get("views", 0)) if stats is not None else 0,
        })
    if not clips:
        sys.exit("feed had no clips; keeping the old latest.js")
    out = Path(__file__).with_name("latest.js")
    out.write_text("window.LATEST = " + json.dumps(clips, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    print(f"wrote {len(clips)} clips to {out.name}")


if __name__ == "__main__":
    main()
