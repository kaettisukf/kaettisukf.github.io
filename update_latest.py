"""Write latest.js for the link page of the YouTube channel ไอ เอฟ.

- window.FEED:   the newest public clips (up to 15) with views and publish time
- window.LATEST: the newest 6 of them (the "คลิปล่าสุด" grid)
- window.SUBS:   subscriber count read from the public channel page (rounded by YouTube, e.g. 6.21K)

No key needed. Runs on GitHub Actions every hour, and by hand: py -3 update_latest.py
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

CHANNEL = "UCEBmubemSCiXw6bNTWy1L3w"
KEEP = 6
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
OUT = Path(__file__).with_name("latest.js")


def get(url):
    # SOCS/CONSENT cookies skip YouTube's cookie-consent page that cloud servers often get
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en",
                                               "Cookie": "SOCS=CAI; CONSENT=YES+1"})
    return urllib.request.urlopen(req, timeout=30).read()


def feed():
    root = ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}"))
    clips = []
    for e in root.findall("a:entry", NS):
        link = e.find("a:link", NS).get("href")
        stats = e.find("m:group/m:community/m:statistics", NS)
        clips.append({
            "id": e.findtext("yt:videoId", namespaces=NS),
            "title": re.sub(r"\s*#\w+", "", e.findtext("a:title", namespaces=NS) or "").strip(),
            "url": link,
            "short": "/shorts/" in link,
            "published": e.findtext("a:published", namespaces=NS),
            "views": int(stats.get("views", 0)) if stats is not None else 0,
        })
    return clips


def subs(old):
    """Read '6.21K subscribers' from the channel page; keep the old value if YouTube changes the page."""
    try:
        html = get(f"https://www.youtube.com/channel/{CHANNEL}?hl=en&gl=US&persist_hl=1").decode("utf-8", "replace")
        m = re.search(r'"([\d.,]+)\s*(K|M|thousand|million)?\s*subscribers', html)
        if not m:
            print("subscriber count not found on page; page size", len(html), "title", re.findall(r"<title>([^<]*)", html)[:1])
        if m:
            unit = {"K": "K", "thousand": "K", "M": "M", "million": "M"}.get(m.group(2) or "", "")
            n = float(m.group(1).replace(",", "")) * {"": 1, "K": 1e3, "M": 1e6}[unit]
            return {"n": int(round(n)), "text": m.group(1) + unit,
                    "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    except Exception as e:  # network or page change: keep the last known count
        print("subscriber count not read:", e)
    return old


def old_subs():
    if not OUT.exists():
        return None
    m = re.search(r"window\.SUBS = (.*?);\n", OUT.read_text(encoding="utf-8"))
    return json.loads(m.group(1)) if m else None


def main():
    clips = feed()
    if not clips:
        sys.exit("feed had no clips; keeping the old latest.js")
    s = subs(old_subs())
    js = ("window.FEED = " + json.dumps(clips, ensure_ascii=False, indent=1) + ";\n"
          "window.LATEST = window.FEED.slice(0, %d);\n" % KEEP +
          "window.SUBS = " + json.dumps(s, ensure_ascii=False) + ";\n")
    OUT.write_text(js, encoding="utf-8")
    print(f"wrote {len(clips)} clips, subs={s and s['text']}")


if __name__ == "__main__":
    main()
