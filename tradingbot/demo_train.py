"""Train the bot on the full Binance USDT-perp universe and evaluate strictly out-of-sample (walk-forward).
Run: python3 -m tradingbot.demo_train
Compares on the SAME out-of-sample window: majors-only rule, universe funding-rank rule, ML model, random-pick control."""
import datetime as dt, numpy as np, pandas as pd
from dataclasses import replace
from .config import Config
from .strategy import round_trip_cost
from . import panel, train, portfolio as pf, features as ft

cfg = Config()
P = panel.load_panel()
P["ANOM"] = panel.flag_anomalies(P)
print(f"Anomalous bars flagged (delist/settlement/token-swap artifacts): {int(P['ANOM'].sum().sum())} of {int(P['F'].notna().sum().sum())}")
T, S = P["F"].shape
day = lambda i: dt.datetime.fromtimestamp(P["F"].index[i] / 1000, dt.UTC).date()
print(f"Universe: {S} symbols x {T} bars ({day(0)} -> {day(T-1)})\n")

print("Walk-forward training (expanding window, retrain every ~90 days, purge gap = target horizon):")
pred, y, models, cols = train.walk_forward(P)
first = int(np.argmax(pred.notna().any(axis=1).values)); END = T - 1 - ft.H
print(f"\nOut-of-sample window: {day(first)} -> {day(END)}  ({END-first} bars)\n")

# prediction quality on OOS rows
m = pred.iloc[first:END].stack(future_stack=True).to_frame("p").join(y.iloc[first:END].stack(future_stack=True).rename("y")).dropna()
ic = m.groupby(level=0).apply(lambda d: d.p.corr(d.y, method="spearman") if len(d) > 20 else np.nan).dropna()
print(f"Prediction skill OOS: rank-IC mean {ic.mean():.3f} (t={ic.mean()/ (ic.std()/np.sqrt(len(ic))):.1f}), pooled corr {m.p.corr(m.y):.3f}")
print(f"Realised mean gross carry of top-decile predictions: {m[m.p >= m.p.quantile(.9)].y.mean()*100:.3f}% / 3d "
      f"vs all {m.y.mean()*100:.3f}% / 3d  (round trip cost {round_trip_cost(cfg)*100:.2f}%)\n")

rt = round_trip_cost(cfg)
rows = {}
majors = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
mask_major = pd.DataFrame(False, index=P["F"].index, columns=P["F"].columns); mask_major[majors] = True
rule = P["F"].rolling(9).mean()                          # trailing 3-day funding, no ML
run = lambda sc, en, ex, **k: pf.summarize(pf.simulate(P, sc, en, ex, start=first, end=END, **k))
rows["1 majors only, funding rule"] = run(rule, 0.00015, 0.00003, K=6, tradable=mask_major.values)
rows["2 universe, funding-rank rule"] = run(rule, 0.00020, 0.00003, K=10)
rows["3 universe, ML model"] = run(pred, 1.5 * rt, 0.3 * rt, K=10)
rng = np.random.default_rng(0)
rnd = pd.DataFrame(rng.random(pred.shape), index=pred.index, columns=pred.columns).where(pred.notna())
rows["4 control: random picks (same count)"] = run(rnd, 0.0, -1.0, K=10)
print(pd.DataFrame(rows).T.to_string())

print("\nSensitivity of the ML row (NOT used to choose anything; thresholds were fixed a priori):")
for en, ex, K, mq in [(1.0, 0.3, 10, 2e6), (2.0, 0.3, 10, 2e6), (1.5, 0.3, 5, 2e6), (1.5, 0.3, 10, 2e7)]:
    print(f"  enter={en}xRT exit={ex}xRT K={K} min_qvol=${mq:,.0f}: ", run(pred, en * rt, ex * rt, K=K, min_qv=mq))
print("\nFee tiers on ML row:")
for name, fee, slip in [("taker 0.05%", .0005, .0002), ("taker 0.03%", .0003, .0001), ("maker 0.02%", .0002, .0001)]:
    print(f"  {name}: ", pf.summarize(pf.simulate(P, pred, 1.5 * round_trip_cost(replace(cfg, taker_fee=fee, slippage=slip)),
          0.3 * round_trip_cost(replace(cfg, taker_fee=fee, slippage=slip)), cfg=replace(cfg, taker_fee=fee, slippage=slip), start=first, end=END)))
if models:
    print("\nWhat the last model leans on (permutation importance):")
    X = ft.stack(ft.build(P), y); X = X.iloc[-60000:].dropna(subset=["y"])
    for c, v in train.feature_importance(models, cols, X, X.y): print(f"  {c:<10} {v:.5f}")
