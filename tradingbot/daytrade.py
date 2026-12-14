"""Intraday strategies on spot-kline data (24/7 market). Each returns a position series in {-1,0,+1} decided at the CLOSE of bar t
(using bars <= t only) and held over bar t+1 (open->close of the next bar). Long/short assumed available (perp-like).
Costs: |position change| x (fee + slippage) per side."""
import numpy as np, pandas as pd

def _stateful(n, enter_l, exit_l, enter_s, exit_s):
    pos = np.zeros(n); cur = 0
    for i in range(n):
        if cur == 1 and exit_l[i]: cur = 0
        elif cur == -1 and exit_s[i]: cur = 0
        if cur == 0:
            if enter_l[i]: cur = 1
            elif enter_s[i]: cur = -1
        pos[i] = cur
    return pos

def momentum(df, L=4, k=0.5, sign=1):
    """sign(+1) = intraday time-series momentum (Shen-Urquhart-Wang style); sign(-1) = reversal."""
    r = df.close / df.close.shift(L) - 1
    sd = df.close.pct_change().rolling(24 * 14).std() * np.sqrt(L)
    s = np.where(r > k * sd, 1, np.where(r < -k * sd, -1, 0))
    return pd.Series(sign * s, index=df.index).where(sd.notna(), 0)

def opening_range_breakout(df, or_hours=2):
    """UTC day. Opening range = first `or_hours` hours; after it forms, go long above its high / short below its low; flat at 23:00."""
    idx = pd.to_datetime(df.index, unit="ms", utc=True); day = idx.normalize(); hr = idx.hour
    hi = df.high.where(hr < or_hours).groupby(day).transform("max"); lo = df.low.where(hr < or_hours).groupby(day).transform("min")
    formed = hr >= or_hours - 1                      # known at close of the last range bar
    long_, short_ = (df.close > hi) & formed & (hr >= or_hours), (df.close < lo) & formed & (hr >= or_hours)
    state = pd.Series(0.0, index=df.index); cur, last = 0, None
    for i, (l, s, d, h) in enumerate(zip(long_.values, short_.values, day, hr)):
        if d != last: cur, last = 0, d
        if cur == 0: cur = 1 if l else (-1 if s else 0)
        state.iloc[i] = 0 if h >= 23 else cur
    return state

def vwap_reversion(df, win=24, z_in=2.0, z_out=0.2, zwin=72):
    tp = (df.high + df.low + df.close) / 3
    vwap = (tp * df.qvol).rolling(win).sum() / df.qvol.rolling(win).sum()   # dollar-volume weighted
    dev = df.close - vwap; z = (dev / dev.rolling(zwin).std()).fillna(0).values
    return pd.Series(_stateful(len(df), z < -z_in, z > -z_out, z > z_in, z < z_out), index=df.index)

def rsi_reversion(df, n=14, lo=25, hi=75):
    d = df.close.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rsi = (100 - 100 / (1 + up / dn)).fillna(50).values
    return pd.Series(_stateful(len(df), rsi < lo, rsi > 50, rsi > hi, rsi < 50), index=df.index)

def donchian_breakout(df, n_in=48, n_out=24):
    hi = df.high.rolling(n_in).max().shift(1); lo = df.low.rolling(n_in).min().shift(1)
    xl = df.low.rolling(n_out).min().shift(1); xh = df.high.rolling(n_out).max().shift(1)
    c = df.close
    return pd.Series(_stateful(len(df), (c > hi).values, (c < xl).values, (c < lo).values, (c > xh).values), index=df.index)

def taker_flow(df, L=6, zwin=24 * 7, z_in=1.0):
    imb = (2 * df.taker_buy_qvol / df.qvol - 1).rolling(L).mean()
    z = ((imb - imb.rolling(zwin).mean()) / imb.rolling(zwin).std()).fillna(0)
    return pd.Series(np.where(z > z_in, 1, np.where(z < -z_in, -1, 0)), index=df.index)

def evaluate(df, pos, cost=0.0007, bars_per_year=8760):
    """Net per-bar returns of holding pos_t over bar t+1 (open->close), minus turnover costs."""
    r_next = (df.close / df.open - 1).shift(-1)
    p = pos.reindex(df.index).fillna(0)
    turn = p.diff().abs().fillna(p.abs())
    gross = (p * r_next).fillna(0); net = gross - turn * cost
    return net, gross, turn

def metrics(net, gross, turn, bars_per_year=8760):
    sd = net.std() or 1e-12
    daily = net.groupby(pd.to_datetime(net.index, unit="ms", utc=True).normalize()).sum()
    tstat = daily.mean() / (daily.std() / np.sqrt(len(daily))) if daily.std() > 0 else 0
    eq = (1 + net).cumprod(); dd = (1 - eq / eq.cummax()).max()
    return {"net_%/yr": round(net.mean() * bars_per_year * 100, 1), "gross_%/yr": round(gross.mean() * bars_per_year * 100, 1),
            "sharpe": round(net.mean() / sd * np.sqrt(bars_per_year), 2), "trades/day": round(turn.sum() / 2 / (len(net) / (bars_per_year / 365)), 2),
            "maxDD_%": round(dd * 100, 1), "t(daily)": round(tstat, 2)}
