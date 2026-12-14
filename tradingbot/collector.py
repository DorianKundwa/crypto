"""News collector: polls RSS feeds, scores headlines (rules, or Claude if ANTHROPIC_API_KEY is set), stores first-seen time in SQLite.
Run on a machine that stays on:   python3 -m tradingbot.collector --loop 300 --db news.db
One pass:                         python3 -m tradingbot.collector --once
Why: honest backtests of a news filter need timestamps of when WE first saw each headline."""
import argparse, time, sys
from .news import NewsStore, fetch_rss
from .sentiment import score_headline

FEEDS = [("https://cointelegraph.com/rss", "cointelegraph"),
         ("https://decrypt.co/feed", "decrypt"),
         ("https://www.coindesk.com/arc/outboundfeeds/rss/", "coindesk")]   # coindesk rate-limits (429): keep polls >= 5 min

def poll(store, feeds=FEEDS, scorer=score_headline, fetch=fetch_rss):
    new, errs = 0, []
    for url, src in feeds:
        try: items = fetch(url, src)
        except Exception as e: errs.append(f"{src}: {type(e).__name__} {e}"); continue
        for it in items:
            s = scorer(it.title); new += store.add(it, s.score, s.event, s.coins)
    return new, errs

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--db", default="news.db"); ap.add_argument("--once", action="store_true")
    ap.add_argument("--loop", type=int, default=300, help="seconds between polls"); a = ap.parse_args(argv)
    scorer = score_headline
    try:
        from .ai_sentiment import ClaudeScorer; c = ClaudeScorer(); scorer = c if c.client else score_headline
    except Exception: pass
    store = NewsStore(a.db)
    while True:
        n, errs = poll(store, scorer=scorer)
        total = store.db.execute("select count(*) from news").fetchone()[0]
        print(time.strftime("%Y-%m-%d %H:%M:%S"), f"new={n} total={total}", *(["errors:"] + errs if errs else []), flush=True)
        if a.once: return
        time.sleep(max(60, a.loop))

if __name__ == "__main__": main()
