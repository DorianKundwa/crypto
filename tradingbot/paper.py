"""Live loop skeleton: poll news -> score -> veto set; poll funding (plug an exchange client in). PAPER ONLY."""
import time
from .config import Config
from .news import NewsStore, fetch_rss
from .sentiment import score_headline

FEEDS = [("https://www.coindesk.com/arc/outboundfeeds/rss/", "coindesk")]  # verify feed URLs before use

def poll_news(store: NewsStore, feeds=FEEDS, scorer=score_headline):
    """scorer: score_headline (rules) or ai_sentiment.ClaudeScorer() (Claude, rules fallback)."""
    new = 0
    for url, src in feeds:
        try: items = fetch_rss(url, src)
        except Exception as e: print("feed error", src, e); continue
        for it in items:
            s = scorer(it.title)
            new += store.add(it, s.score, s.event, s.coins)
    return new

def vetoed(store: NewsStore, coin: str, now: float, cfg=Config()) -> bool:
    since = now - cfg.veto_ttl_hours * 3600
    for ts, title, ev, coins, score in store.events_since(since):
        if score is not None and score <= -0.7 and coin in (coins or "").split(","):   # coin must be named; untagged headlines never veto
            return True
    return False
