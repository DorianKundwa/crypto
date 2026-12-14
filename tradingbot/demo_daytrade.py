"""Run: python3 -m tradingbot.demo_daytrade   (needs: python3 -m tradingbot.data --intraday 1h <symbols>)"""
import pandas as pd, numpy as np
from . import data, daytrade as dt

COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
STRATS = {
    "momentum L=4h (follow)":      lambda d: dt.momentum(d, 4, 0.5, +1),
    "momentum L=12h (follow)":     lambda d: dt.momentum(d, 12, 0.5, +1),
    "reversal L=4h (fade)":        lambda d: dt.momentum(d, 4, 0.5, -1),
    "opening-range breakout 2h":   lambda d: dt.opening_range_breakout(d, 2),
    "VWAP reversion z=2":          lambda d: dt.vwap_reversion(d),
    "RSI(14) reversion 25/75":     lambda d: dt.rsi_reversion(d),
    "Donchian breakout 48/24h":    lambda d: dt.donchian_breakout(d),
    "taker-flow momentum":         lambda d: dt.taker_flow(d),
}
D = {c: data.load_intraday(c, "1h") for c in COINS}
n = len(D["BTCUSDT"]); cut = int(n * 0.6)
print(f"1h bars: {n} per coin | in-sample = first 60%, out-of-sample = last 40%\n")
for name_cost, cost in [("retail taker fee+slip 0.07%/side", 0.0007), ("low-fee 0.03%/side", 0.0003), ("ZERO cost (upper bound)", 0.0)]:
    print(f"=== {name_cost} === (mean across 6 coins; OOS = last 40%)")
    rows = {}
    for sname, fn in STRATS.items():
        ms, oos, pos_oos = [], [], 0
        for c, df in D.items():
            pos = fn(df); net, gross, turn = dt.evaluate(df, pos, cost)
            ms.append(dt.metrics(net, gross, turn)); oos.append(dt.metrics(net.iloc[cut:], gross.iloc[cut:], turn.iloc[cut:]))
            pos_oos += dt.metrics(net.iloc[cut:], gross.iloc[cut:], turn.iloc[cut:])["net_%/yr"] > 0
        avg = lambda L, k: round(float(np.mean([m[k] for m in L])), 2)
        rows[sname] = {"net%/yr": avg(ms, "net_%/yr"), "gross%/yr": avg(ms, "gross_%/yr"), "sharpe": avg(ms, "sharpe"),
                       "trades/day": avg(ms, "trades/day"), "maxDD%": avg(ms, "maxDD_%"),
                       "OOS net%/yr": avg(oos, "net_%/yr"), "OOS sharpe": avg(oos, "sharpe"), "OOS +coins": f"{pos_oos}/6"}
    print(pd.DataFrame(rows).T.to_string()); print()
bh = np.mean([(df.close.iloc[-1] / df.close.iloc[0]) ** (8760 / n) - 1 for df in D.values()]) * 100
print(f"Buy&hold average across the 6 coins: {bh:.1f}%/yr (long-only; strategies above are market-neutral-ish long/short)")
