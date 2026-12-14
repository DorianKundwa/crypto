"""Aligned (time x symbol) panels from the cached Binance CSVs. NaN where a symbol isn't listed/has no data."""
import numpy as np, pandas as pd
from . import data

BAR = 28_800_000

def load_panel(symbols=None):
    syms = symbols or sorted(p.stem for p in data.DATA.glob("*.csv"))
    frames = {}
    for s in syms:
        df = pd.read_csv(data.DATA / f"{s}.csv")
        # symbols with 4h/1h funding intervals produce several funding events per 8h bar: a holder receives their SUM
        df = df.groupby("ts_ms").agg({"funding": "sum", "perp_close": "first", "spot_close": "first", "spot_qvol": "first"})
        if len(df) >= 300: frames[s] = df        # skip empty / too-short histories
    t0 = min(f.index[0] for f in frames.values()); t1 = max(f.index[-1] for f in frames.values())
    idx = np.arange(t0, t1 + BAR, BAR)
    get = lambda col: pd.DataFrame({s: f[col].reindex(idx) for s, f in frames.items()}, index=idx)
    return {"F": get("funding"), "PP": get("perp_close"), "PS": get("spot_close"), "QV": get("spot_qvol")}


def flag_anomalies(P, big=0.25, wide_prem=0.05, frozen_move=0.02):
    """Bars that look like delisting/settlement/token-swap artifacts rather than tradable moves:
    frozen perp while spot moves, |basis pnl| > 25% in one bar, or |perp premium| > 5%. Returns boolean frame."""
    PP, PS = P["PP"], P["PS"]
    frozen = (PP == PP.shift(1)) & ((PS / PS.shift(1) - 1).abs() > frozen_move)
    bp = (PS / PS.shift(1) - 1) - (PP / PP.shift(1) - 1)
    return (frozen | (bp.abs() > big) | ((PP / PS - 1).abs() > wide_prem)).fillna(False)
