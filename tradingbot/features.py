"""Features for decision at bar i use ONLY: funding up to f_i, and prices/volumes up to close_{i-1}. Target = realised
gross carry over bars i..i+H-1 (price convergence of long-spot/short-perp + the next H funding payments f_{i+1..i+H})."""
import numpy as np, pandas as pd

H = 9   # 3 days

def basis_pnl(P):   # per-bar pnl of long spot / short perp, fraction of notional, for bar k (close_{k-1} -> close_k)
    bp = (P["PS"] / P["PS"].shift(1) - 1) - (P["PP"] / P["PP"].shift(1) - 1)
    return bp.mask(P["ANOM"]) .fillna(0.0).where(P["F"].notna()) if "ANOM" in P else bp

def target(P, h=H):
    gross = basis_pnl(P) + P["F"].shift(-1)          # bar k: price pnl over bar k + funding paid at end of bar k
    y = gross.rolling(h).sum().shift(-(h - 1))       # sum over k = i..i+h-1
    return y.clip(-0.05, 0.05)

def build(P):
    F, PP, PS, QV = P["F"], P["PP"], P["PS"], P["QV"]
    prem = (PP / PS - 1).shift(1)                    # perp premium at close_{i-1}
    ret = (PP / PP.shift(1) - 1).shift(1)            # last completed bar return
    feats = {
        "f0": F, "f3": F.rolling(3).mean(), "f9": F.rolling(9).mean(), "f27": F.rolling(27).mean(),
        "f90": F.rolling(90, min_periods=30).mean(), "fstd27": F.rolling(27).std(),
        "fdev": F - F.rolling(27).mean(),
        "prem": prem, "dprem3": prem - prem.shift(3), "prem_ma9": prem.rolling(9).mean(),
        "absret1": ret.abs(), "vol27": ret.rolling(27).std(), "ret9": (PP / PP.shift(9) - 1).shift(1),
        "logqv": np.log1p(QV.shift(1).rolling(9).mean()), "age": F.notna().cumsum(),
    }
    feats["xrank_f0"] = F.rank(axis=1, pct=True)
    feats["xrank_f9"] = feats["f9"].rank(axis=1, pct=True)
    feats["mkt_f0"] = pd.DataFrame(np.repeat(F.median(axis=1).values[:, None], F.shape[1], 1), index=F.index, columns=F.columns)
    return feats

def stack(feats, y=None):
    """Long format DataFrame (rows with all features finite)."""
    X = pd.concat({k: v.stack(future_stack=True) for k, v in feats.items()}, axis=1)
    if y is not None: X["y"] = y.stack(future_stack=True)
    return X.dropna(subset=list(feats))
