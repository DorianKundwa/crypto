"""Paper-trading runner for the daily trend sleeve (spot prices only; NO orders are ever sent anywhere).
Run once per UTC day (cron / scheduler):   python3 -m tradingbot.paper_run --state paper_state.json
Idempotent per day. Keeps a JSON ledger: cash, quantities, equity history, drawdown kill switch."""
import argparse, json, time, urllib.request, pathlib
COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
PAIRS = [(10, 50), (20, 100)]; COST = 0.001; DD_HALF, DD_OFF = 0.10, 0.15

def fetch_daily(symbol, limit=250):
    u = f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval=1d&limit={limit}"
    rows = json.load(urllib.request.urlopen(u, timeout=20))
    now_ms = time.time() * 1000
    return [(r[0], float(r[4])) for r in rows if r[6] < now_ms]        # completed daily bars only

def target_weights(closes: dict):
    """Each coin: average of the two long-only MA-cross signals, /N coins (max 100% invested)."""
    w = {}
    for c, series in closes.items():
        px = [p for _, p in series]; sig = 0.0
        for f, s in PAIRS:
            if len(px) >= s: sig += (sum(px[-f:]) / f > sum(px[-s:]) / s) / len(PAIRS)
        w[c] = sig / len(closes)
    return w

def step(state, closes, today):
    if state.get("last_day") == today: return state, "already ran today"
    last = {c: s[-1][1] for c, s in closes.items()}
    equity = state["cash"] + sum(q * last[c] for c, q in state["qty"].items())
    state["peak"] = max(state.get("peak", equity), equity); dd = 1 - equity / state["peak"]
    mult = 0.0 if dd >= DD_OFF else (0.5 if dd >= DD_HALF else 1.0)
    w = {c: x * mult for c, x in target_weights(closes).items()}
    fills = []
    for c, wt in w.items():
        cur = state["qty"].get(c, 0.0) * last[c]; diff = wt * equity - cur
        if abs(diff) < 0.01 * equity: continue                         # rebalancing band: ignore <1% drift
        fee = abs(diff) * COST; state["cash"] -= diff + fee
        state["qty"][c] = state["qty"].get(c, 0.0) + diff / last[c]; fills.append((c, round(diff, 2)))
    equity2 = state["cash"] + sum(q * last[c] for c, q in state["qty"].items())
    state["last_day"] = today; state.setdefault("history", []).append({"day": today, "equity": round(equity2, 2), "dd": round(dd, 4), "mult": mult})
    return state, f"equity {equity2:,.2f} dd {dd:.1%} exposure x{mult} fills {fills or 'none'}"

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--state", default="paper_state.json"); ap.add_argument("--capital", type=float, default=10_000)
    a = ap.parse_args(argv); path = pathlib.Path(a.state)
    state = json.loads(path.read_text()) if path.exists() else {"cash": a.capital, "qty": {}}
    closes = {c: fetch_daily(c) for c in COINS}
    today = time.strftime("%Y-%m-%d", time.gmtime())
    state, msg = step(state, closes, today); path.write_text(json.dumps(state, indent=1)); print(today, msg)

if __name__ == "__main__": main()
