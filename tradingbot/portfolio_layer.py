"""Combine sleeves: inverse-vol weights (lagged), portfolio volatility target (de-lever only, no leverage), drawdown kill switch.
Kill switch: dd>=dd_half -> exposure 50%; dd>=dd_off -> flat for `cool` days, then peak resets."""
import numpy as np, pandas as pd

def combine(sleeves: pd.DataFrame, scheme="invvol", target_vol=0.10, dd_half=0.10, dd_off=0.15, cool=30, lookback=60):
    R = sleeves.fillna(0.0)
    vol = R.rolling(lookback, min_periods=20).std().shift(1)
    w = (1 / vol) if scheme == "invvol" else pd.DataFrame(1.0, index=R.index, columns=R.columns)   # "equal" = capital-equal
    w = w.div(w.sum(axis=1), axis=0).fillna(1 / R.shape[1])
    raw = (w * R).sum(axis=1)
    pv = raw.rolling(lookback, min_periods=20).std().shift(1) * np.sqrt(365)
    scale = (target_vol / pv).clip(upper=1.0).fillna(1.0)
    out, eq, peak, off_until, exposure = [], 1.0, 1.0, -1, []
    for i, (t, r) in enumerate(raw.items()):
        dd = 1 - eq / peak
        m = 0.0 if i < off_until else (0.5 if dd >= dd_half else 1.0)
        if dd >= dd_off and i >= off_until: off_until = i + cool; m = 0.0
        x = r * scale.iloc[i] * m; eq *= 1 + x; peak = max(peak, eq)
        if i == off_until: peak = eq
        out.append(x); exposure.append(scale.iloc[i] * m)
    return pd.Series(out, index=raw.index, name="portfolio"), pd.Series(exposure, index=raw.index), w

def stats(x, per_year=365):
    eq = (1 + x).cumprod()
    return {"ann_%": round(x.mean() * per_year * 100, 1), "vol_%": round(x.std() * np.sqrt(per_year) * 100, 1),
            "sharpe": round(x.mean() / x.std() * np.sqrt(per_year), 2) if x.std() else 0, "maxDD_%": round((1 - eq / eq.cummax()).max() * 100, 1),
            "total_%": round((eq.iloc[-1] - 1) * 100, 1)}
