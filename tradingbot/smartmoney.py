"""Log aggregate positioning of historically profitable Hyperliquid wallets (public on-chain data) so we can TEST later whether it predicts returns.
Wallet list is frozen at --init using PRIOR pnl (allTime minus last 30d) so selection never peeks at the outcome window. Read-only; no orders.
  python3 -m tradingbot.smartmoney --init --top 100      # download leaderboard, freeze wallet list
  python3 -m tradingbot.smartmoney --snap                # one positioning snapshot -> SQLite
  python3 -m tradingbot.smartmoney --loop 3600           # snapshot hourly (run on an always-on machine)"""
import argparse, json, sqlite3, time, urllib.request, pathlib, collections

LB = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"; INFO = "https://api.hyperliquid.xyz/info"

def pick_wallets(rows, top=100, min_av=50_000, max_turn=150):
    out = []
    for r in rows:
        w = {k: v for k, v in r["windowPerformances"]}; av = float(r["accountValue"]); mv = float(w["month"]["vlm"])
        prior = float(w["allTime"]["pnl"]) - float(w["month"]["pnl"])
        if av >= min_av and 0 < mv / av < max_turn and float(w["allTime"]["vlm"]) > 1e6 and prior > 0 and float(w["allTime"]["roi"]) > 0:
            out.append((prior, r["ethAddress"]))
    return [a for _, a in sorted(out, reverse=True)[:top]]

def aggregate(states):
    """states: list of clearinghouseState dicts -> {coin: (net_notional, long_notional, short_notional, n_wallets)}"""
    agg = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0])
    for st in states:
        for ap in st.get("assetPositions", []):
            p = ap["position"]; v = float(p["positionValue"]); sz = float(p["szi"])
            if sz == 0: continue
            a = agg[p["coin"]]; sgn = 1 if sz > 0 else -1
            a[0] += sgn * v; a[1 if sgn > 0 else 2] += v; a[3] += 1
    return {c: tuple(v) for c, v in agg.items()}

def _post(body):
    req = urllib.request.Request(INFO, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))

def snapshot(db, wallets, post=_post, pause=0.25):
    states = []
    for a in wallets:
        try: states.append(post({"type": "clearinghouseState", "user": a}))
        except Exception as e: print("skip", a[:8], type(e).__name__)
        time.sleep(pause)
    ts = int(time.time()); agg = aggregate(states)
    db.executemany("INSERT INTO snaps VALUES(?,?,?,?,?,?)", [(ts, c, *v) for c, v in agg.items()]); db.commit()
    return ts, agg, len(states)

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--db", default="smartmoney.db"); ap.add_argument("--wallets", default="smartmoney_wallets.json")
    ap.add_argument("--init", action="store_true"); ap.add_argument("--top", type=int, default=100); ap.add_argument("--snap", action="store_true"); ap.add_argument("--loop", type=int)
    a = ap.parse_args(argv); db = sqlite3.connect(a.db)
    db.execute("CREATE TABLE IF NOT EXISTS snaps(ts INT, coin TEXT, net REAL, long_ REAL, short_ REAL, n INT)")
    wp = pathlib.Path(a.wallets)
    if a.init:
        rows = json.load(urllib.request.urlopen(LB, timeout=120))["leaderboardRows"]
        wp.write_text(json.dumps({"frozen_at": int(time.time()), "wallets": pick_wallets(rows, a.top)})); print("froze", a.top, "wallets ->", wp)
    if a.snap or a.loop:
        wallets = json.loads(wp.read_text())["wallets"]
        while True:
            ts, agg, n = snapshot(db, wallets); top = sorted(agg.items(), key=lambda kv: -abs(kv[1][0]))[:5]
            print(time.strftime("%F %T", time.gmtime(ts)), f"wallets ok={n}", [(c, round(v[0] / 1e6, 1)) for c, v in top], flush=True)
            if not a.loop: break
            time.sleep(a.loop)

if __name__ == "__main__": main()
