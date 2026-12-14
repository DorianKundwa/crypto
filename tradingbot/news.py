"""Timestamped news log (SQLite) + RSS collector. Logging from day one enables honest backtests later."""
import sqlite3, time, hashlib, urllib.request, xml.etree.ElementTree as ET
from dataclasses import dataclass

@dataclass
class NewsItem:
    ts: float          # when WE first saw it (not publisher time): avoids look-ahead
    source: str
    title: str
    url: str = ""

class NewsStore:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS news(id TEXT PRIMARY KEY, ts REAL, source TEXT,
            title TEXT, url TEXT, score REAL, event TEXT, coins TEXT)""")
    def add(self, item: NewsItem, score=None, event=None, coins=()):
        h = hashlib.sha1((item.source + item.title).encode()).hexdigest()
        cur = self.db.execute("INSERT OR IGNORE INTO news VALUES(?,?,?,?,?,?,?,?)",
            (h, item.ts, item.source, item.title, item.url, score, event, ",".join(coins)))
        self.db.commit(); return cur.rowcount == 1   # True if new (dedupe)
    def events_since(self, ts, event=None):
        q = "SELECT ts,title,event,coins,score FROM news WHERE ts>=?"
        a = [ts]
        if event: q += " AND event=?"; a.append(event)
        return self.db.execute(q + " ORDER BY ts", a).fetchall()

def fetch_rss(url, source, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; research-bot)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        root = ET.fromstring(r.read())
    now = time.time()
    return [NewsItem(now, source, (i.findtext("title") or "").strip(), (i.findtext("link") or "").strip())
            for i in root.iter("item")]
