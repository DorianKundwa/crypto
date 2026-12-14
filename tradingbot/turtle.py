"""Turtle-style Donchian trend system on the liquid perp universe (daily bars built from 8h closes).
System 1: enter 20-day breakout, exit 10-day opposite channel. System 2: 55/20. Long and short. Sizing: inverse-vol weights,
gross exposure capped at `gross` (no leverage by default). Pays/receives funding, costs on turnover. Closes (not highs/lows) used for channels.
Sources disagree on the exact historical parameters; these are the commonly cited ones - verify against Faith's 'Original Turtle Trading Rules'."""
import numpy as np, pandas as pd

def daily(P):
    d = lambda x: x.groupby(pd.to_datetime(x.index, unit="ms", utc=True).normalize())
    return d(P["PP"]).last(), d(P["F"]).sum(min_count=1), d(P["QV"]).sum(min_count=1), d(P["ANOM"].astype(float)).max()

def positions(close, n_in, n_out):
    hi, lo = close.rolling(n_in).max().shift(1), close.rolling(n_in).min().shift(1)
    xl, xh = close.rolling(n_out).min().shift(1), close.rolling(n_out).max().shift(1)
    pos = pd.DataFrame(0.0, index=close.index, columns=close.columns); cur = np.zeros(close.shape[1])
    c, H, L, XL, XH = (x.values for x in (close, hi, lo, xl, xh))
    for i in range(len(close)):
        long_in, short_in = c[i] > H[i], c[i] < L[i]
        cur = np.where((cur > 0) & (c[i] < XL[i]), 0, cur); cur = np.where((cur < 0) & (c[i] > XH[i]), 0, cur)
        cur = np.where((cur == 0) & long_in, 1, np.where((cur == 0) & short_in, -1, cur))
        pos.iloc[i] = cur
    return pos

def run(P, n_in=20, n_out=10, n_liq=30, gross=1.0, cost=0.0007, universe=None):
    close, F, QV, anom = daily(P); r = close.pct_change(); r = r.mask(anom > 0).fillna(0)
    liq = QV.shift(1).rolling(30, min_periods=20).mean().rank(axis=1, ascending=False) <= n_liq
    if universe is not None: liq[:] = False; liq[universe] = True
    s = positions(close, n_in, n_out).where(liq & (anom.shift(1).fillna(0) == 0), 0.0).shift(1).fillna(0)   # signal known at prior close
    vol = r.rolling(20).std().shift(1).replace(0, np.nan)
    raw = (s / vol).fillna(0); w = raw.div(raw.abs().sum(axis=1).clip(lower=1e-9), axis=0) * gross
    w = w * (raw.abs().sum(axis=1) > 0).astype(float).values[:, None]
    pnl = (w * r).sum(axis=1) - (w * F.fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1) * cost
    return pnl.iloc[60:], w

def stats(x, py=365):
    eq = (1 + x).cumprod()
    return {"ann_%": round(x.mean() * py * 100, 1), "vol_%": round(x.std() * np.sqrt(py) * 100, 1), "sharpe": round(x.mean() / x.std() * np.sqrt(py), 2) if x.std() else 0,
            "maxDD_%": round((1 - eq / eq.cummax()).max() * 100, 1)}
