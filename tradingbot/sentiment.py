"""Headline -> (event, coins, score). Rule-based baseline; swap in an LLM scorer with the same interface.
Score in [-1, 1]. Events that matter for a carry book are tail risks: hack, depeg, regulatory, delisting."""
import re
from dataclasses import dataclass

COINS = {"BTC": r"\b(bitcoin|btc)\b", "ETH": r"\b(ethereum|eth)\b", "SOL": r"\b(solana|sol)\b",
         "XRP": r"\b(xrp|ripple)\b", "BNB": r"\b(bnb|binance coin)\b"}
EVENTS = {
    "hack":       (r"\b(hack(ed)?|exploit(ed)?|drain(ed)?|stolen|breach)\b", -1.0),
    "depeg":      (r"\b(de-?peg(ged)?|loses? peg)\b", -1.0),
    "delisting":  (r"\bdelist(s|ing|ed)?\b", -0.8),
    "regulatory": (r"\b(sec sues|lawsuit|ban(s|ned)?|crackdown|subpoena|charges)\b", -0.7),
    "listing":    (r"\b(will list|lists|listing)\b", 0.6),
    "etf":        (r"\betf (approv|inflow)", 0.5),
}

@dataclass
class Scored:
    event: str | None
    coins: tuple
    score: float

def score_headline(title: str) -> Scored:
    t = title.lower()
    coins = tuple(c for c, p in COINS.items() if re.search(p, t))
    best = (None, 0.0)
    for ev, (p, s) in EVENTS.items():
        if re.search(p, t) and abs(s) > abs(best[1]): best = (ev, s)
    return Scored(best[0], coins, best[1])
