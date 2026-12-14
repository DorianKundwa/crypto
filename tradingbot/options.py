"""Weekly short-option backtests on BTC using Deribit DVOL as the implied vol input and BTC spot as the settlement path.
APPROXIMATIONS (read before trusting): DVOL is a 30-day ATM IV used for 7-day options; no skew/term structure; Black-Scholes r=0;
fees = 0.03% of underlying per open + 0.015% on ITM settlement, plus a spread haircut of `haircut` x premium; cash earns 0.
Real option chains/history (e.g. paid vendors) are needed for a trustworthy result."""
import math, numpy as np, pandas as pd
from statistics import NormalDist
N = NormalDist()

def bs(S, K, T, sig, call=True):
    d1 = (math.log(S / K) + 0.5 * sig * sig * T) / (sig * math.sqrt(T)); d2 = d1 - sig * math.sqrt(T)
    return S * N.cdf(d1) - K * N.cdf(d2) if call else K * N.cdf(-d2) - S * N.cdf(-d1)

def strike_for_delta(S, T, sig, delta, call=True):
    d1 = N.inv_cdf(delta if call else 1 - delta)
    return S * math.exp(-d1 * sig * math.sqrt(T) + 0.5 * sig * sig * T)

def weekly(spot: pd.Series, dvol: pd.Series, kind, delta=0.25, haircut=0.10, fee=0.0003, settle_fee=0.00015, hour=8, days=7):
    """spot/dvol: hourly series indexed by ts_ms. Returns per-week P&L as fraction of entry spot (premium - payoff - costs)."""
    idx = pd.to_datetime(spot.index, unit="ms", utc=True); s = pd.Series(spot.values, index=idx); v = pd.Series(dvol.reindex(spot.index).ffill().values, index=idx)
    entries = s.index[(s.index.hour == hour)][::days]
    rows = []
    for t0 in entries:
        t1 = t0 + pd.Timedelta(days=days)
        if t1 not in s.index or pd.isna(v.get(t0)): continue
        S0, S1, sig, T = s[t0], s[t1], v[t0] / 100, days / 365
        pnl = 0.0; cost = 0.0
        legs = {"put": [("p", False)], "call": [("c", True)], "straddle": [("c", True), ("p", False)]}[kind]
        for _, is_call in legs:
            K = S0 if kind == "straddle" else strike_for_delta(S0, T, sig, delta, is_call)
            prem = bs(S0, K, T, sig, is_call); payoff = max(S1 - K, 0) if is_call else max(K - S1, 0)
            pnl += prem * (1 - haircut) - payoff; cost += fee * S0 + (settle_fee * S0 if payoff > 0 else 0)
        base = (S1 / S0 - 1) if kind == "call" else 0.0                   # covered call also holds the coin
        rows.append({"t": t0, "ret": base + (pnl - cost) / S0, "opt_only": (pnl - cost) / S0, "btc": S1 / S0 - 1,
                     "iv": sig, "rv": float(np.log(s[t0:t1]).diff().std() * math.sqrt(8760))})
    return pd.DataFrame(rows).set_index("t")

def summarize(x, per_year=52):
    eq = (1 + x).cumprod(); dd = (1 - eq / eq.cummax()).max()
    return {"ann_%": round(x.mean() * per_year * 100, 1), "vol_%": round(x.std() * math.sqrt(per_year) * 100, 1),
            "sharpe": round(x.mean() / x.std() * math.sqrt(per_year), 2) if x.std() else 0, "worst_wk_%": round(x.min() * 100, 1),
            "maxDD_%": round(dd * 100, 1), "win_%": round((x > 0).mean() * 100)}
