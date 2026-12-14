"""Cross-sectional long/short on the liquid universe: each rebalance, rank the top-N coins by trailing dollar volume on a
signal (lagged info only), go long top quantile / short bottom quantile, dollar-neutral, both legs via perps (funding paid/received).
Costs: per-side fee+slip on turnover. Anomalous bars (delist/swap artifacts) are untradable and have zero pnl."""
import numpy as np, pandas as pd

def run(P, signal, n_liq=30, q=0.2, rebal=21, cost=0.0007, gross=1.0, start=100):
    PP, F, QV = P["PP"], P["F"], P["QV"]; T, S = PP.shape
    liq = QV.shift(1).rolling(90, min_periods=60).mean()
    ret = (PP / PP.shift(1) - 1).values
    if "ANOM" in P: ret = np.where(P["ANOM"].values, 0.0, ret)
    ret = np.nan_to_num(ret)
    f = np.nan_to_num(F.shift(-1).values)             # funding paid at end of bar i (known only after) for position held over bar i
    sig = signal.shift(1).values                      # decided with info up to close_{i-1}
    w = np.zeros(S); pnl = np.zeros(T); turn = np.zeros(T)
    bad = np.zeros(S, bool)
    for i in range(start, T - 1):
        if (i - start) % rebal == 0:
            ok = liq.iloc[i].rank(ascending=False).values <= n_liq
            if "ANOM" in P: ok &= ~P["ANOM"].iloc[max(0, i - 4):i].any().values
            s = np.where(ok & np.isfinite(sig[i]), sig[i], np.nan)
            nv = int(np.isfinite(s).sum())
            neww = np.zeros(S)
            if nv >= 10:
                k = max(1, int(nv * q)); order = np.argsort(np.where(np.isfinite(s), s, np.inf))
                neww[order[:k]] = -gross / 2 / k          # lowest signal -> short
                top = order[nv - k:nv]; neww[top] = gross / 2 / k
            turn[i] = np.abs(neww - w).sum(); w = neww
        pnl[i] = (w * ret[i]).sum() - (w * f[i]).sum() - turn[i] * cost    # long pays funding, short receives
    idx = PP.index
    return pd.Series(pnl, index=idx).iloc[start:T - 1]

def stats(x, per_year=1095):
    eq = (1 + x).cumprod()
    return {"ann_%": round(x.mean() * per_year * 100, 1), "vol_%": round(x.std() * np.sqrt(per_year) * 100, 1),
            "sharpe": round(x.mean() / x.std() * np.sqrt(per_year), 2) if x.std() > 0 else 0, "maxDD_%": round((1 - eq / eq.cummax()).max() * 100, 1)}
