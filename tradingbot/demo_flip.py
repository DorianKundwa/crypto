"""Can we 'reverse the losers'? Decide flip from the FIRST 60% (day trading) / first half (cross-section) GROSS return, judge on the rest.
Run: python3 -m tradingbot.demo_flip"""
import numpy as np
from . import data, daytrade as dt, panel, xsection as xs
COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
D = {c: data.load_intraday(c, "1h") for c in COINS}; n = len(D["BTCUSDT"]); cut = int(n * .6)
S = {"momentum 4h": lambda d: dt.momentum(d, 4, .5, 1), "momentum 12h": lambda d: dt.momentum(d, 12, .5, 1),
     "ORB 2h": lambda d: dt.opening_range_breakout(d, 2), "VWAP reversion": lambda d: dt.vwap_reversion(d),
     "RSI reversion": lambda d: dt.rsi_reversion(d), "Donchian": lambda d: dt.donchian_breakout(d), "taker flow": lambda d: dt.taker_flow(d)}
print("DAY TRADING (6 coins avg, %/yr)")
print(f"{'strategy':<16}{'IS gross':>9}{'flip?':>7}{'OOS gross':>10}{'OOS gross(after flip)':>22}{'OOS net(flip)@0.07%':>21}{'@0.03%':>8}")
for name, fn in S.items():
    isg, oog, nets = [], [], {0.0007: [], 0.0003: []}
    for c, d in D.items():
        net, gross, turn = dt.evaluate(d, fn(d), 0.0)
        isg.append(gross.iloc[:cut].mean() * 8760 * 100); oog.append(gross.iloc[cut:].mean() * 8760 * 100)
    flip = -1 if np.mean(isg) < 0 else 1
    for cst in nets:
        for c, d in D.items():
            net, gross, turn = dt.evaluate(d, flip * fn(d), cst); nets[cst].append(net.iloc[cut:].mean() * 8760 * 100)
    print(f"{name:<16}{np.mean(isg):>9.1f}{('FLIP' if flip < 0 else 'keep'):>7}{np.mean(oog):>10.1f}{flip*np.mean(oog):>22.1f}{np.mean(nets[0.0007]):>21.1f}{np.mean(nets[0.0003]):>8.1f}")
print("\nCROSS-SECTION (top-30 liquid perps, weekly)")
P = panel.load_panel(); P["ANOM"] = panel.flag_anomalies(P); PS = P["PS"]
sigs = {"reversal 1w": -(PS / PS.shift(21) - 1), "reversal 3d": -(PS / PS.shift(9) - 1),
        "momentum 4w": (PS.shift(21) / PS.shift(105) - 1), "momentum 12w": (PS.shift(21) / PS.shift(273) - 1)}
for name, s in sigs.items():
    g = xs.run(P, s, cost=0.0); h = len(g) // 2; isg = g.iloc[:h].mean() * 1095 * 100; flip = -1 if isg < 0 else 1
    f = lambda x: x.iloc[h:].mean() * 1095 * 100
    print(f"{name:<14} IS gross {isg:6.1f} {'FLIP' if flip < 0 else 'keep'} | OOS gross {f(xs.run(P, flip*s, cost=0.0)):6.1f}  "
          f"OOS net@0.07% {f(xs.run(P, flip*s, cost=0.0007)):6.1f}  @0.03% {f(xs.run(P, flip*s, cost=0.0003)):6.1f}")
