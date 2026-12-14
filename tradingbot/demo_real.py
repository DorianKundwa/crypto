"""Demos on real Binance history. Run: python3 -m tradingbot.demo_real
1) default run  2) parameter sweep on first 60% (in-sample) then frozen on last 40% (out-of-sample)
3) fee-tier sensitivity  4) market-shock veto proxy (no historical news log exists yet)  5) BTC buy&hold benchmark"""
import itertools, datetime as dt
from dataclasses import replace
from . import data, backtest as bt
from .config import Config

COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
D = {s: data.load(s) for s in COINS}
N = min(len(v) for v in D.values()); SPLIT = int(N * 0.6)
day = lambda i: dt.datetime.fromtimestamp(D[COINS[0]][i][0] / 1000, dt.UTC).date()
show = lambda tag, r: print(f"{tag:<34}", bt.stats(r))

print(f"Data: {day(0)} -> {day(N-1)}, {N} bars x {len(COINS)} coins | in-sample to {day(SPLIT)}\n")
cfg = Config()
show("1) default, full period", bt.run_real(D, cfg))

print("\n2) sweep on in-sample, evaluate out-of-sample (best by in-sample sharpe)")
grid = []
for ent, ex in itertools.product([0.00005, 0.0001, 0.00015, 0.0003], [0.0, 0.00003, 0.00008]):
    if ex >= ent: continue
    c = replace(cfg, entry_funding=ent, exit_funding=ex)
    grid.append((bt.stats(bt.run_real(D, c, end=SPLIT))["sharpe"], ent, ex))
grid.sort(reverse=True)
for sh, ent, ex in grid[:3]:
    c = replace(cfg, entry_funding=ent, exit_funding=ex)
    show(f"   in-sample  ent={ent} ex={ex}", bt.run_real(D, c, end=SPLIT))
    show(f"   OUT-sample ent={ent} ex={ex}", bt.run_real(D, c, start=SPLIT))

print("\n3) fee-tier sensitivity (default thresholds, full period)")
for name, fee, slip in [("retail taker 0.05%", 0.0005, 0.0002), ("VIP-ish taker 0.03%", 0.0003, 0.0001), ("maker 0.02%", 0.0002, 0.0001)]:
    show(f"   {name}", bt.run_real(D, replace(cfg, taker_fee=fee, slippage=slip)))

print("\n4) shock veto PROXY: skip entries / exit when |perp 8h move| > 4% (stand-in for hack/depeg news)")
def shock(coin, ts):
    d = D[coin]; i = (ts - d[0][0]) // 28_800_000
    return i > 0 and abs(d[i][2] / d[i-1][2] - 1) > 0.04
show("   with proxy veto", bt.run_real(D, cfg, veto_fn=shock))

b0, b1 = D["BTCUSDT"][1][3], D["BTCUSDT"][N-2][3]
print(f"\n5) benchmark BTC buy&hold: {(b1/b0-1)*100:.1f}% (with far larger drawdowns than carry)")
