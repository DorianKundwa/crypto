"""Multi-symbol carry portfolio simulator. Timing identical to backtest.run_real: at bar i decide with info known at i,
execute at close_{i-1}, earn price pnl over bar i and funding f_{i+1}. Costs: half round trip per open and per close.
Not modeled: intra-bar liquidation, borrow/shorting limits, funding impact of our size, delisting gaps (position PnL set 0)."""
import numpy as np
from .config import Config
from .strategy import round_trip_cost
from . import features as ft

def simulate(P, score, enter, exit_, K=10, cfg=Config(), equity=10_000.0, min_qv=2e6, start=1, end=None, tradable=None):
    F, PP, PS, QV = (P[k].values for k in ("F", "PP", "PS", "QV")); T, S = F.shape; end = end or T - 1
    bp = ft.basis_pnl(P).values; sc = score.values
    liq = np.nan_to_num(P["QV"].shift(1).rolling(9).mean().values) >= min_qv
    ok = liq & np.isfinite(sc) & np.isfinite(F)
    if "ANOM" in P:
        recent = P["ANOM"].astype(float).shift(1).rolling(4, min_periods=1).max().fillna(0).values > 0   # bars i-4..i-1 only
        ok &= ~recent
    if tradable is not None: ok &= tradable
    half = round_trip_cost(cfg) / 2
    N = np.zeros(S); eq = peak = equity; dd = 0.0; halted = False
    curve, trades, fpnl, bpnl, cost = [], 0, 0.0, 0.0, 0.0
    for i in range(start, end):
        held = N > 0
        keep = held & ok[i] & (sc[i] >= exit_)
        for j in np.where(held & ~keep)[0]: eq -= N[j] * half; cost += N[j] * half; trades += 1; N[j] = 0
        if not halted:
            slots = K - int(keep.sum())
            if slots > 0:
                cand = np.where(ok[i] & ~keep & (sc[i] >= enter))[0]
                cand = cand[np.argsort(-sc[i][cand])][:slots]
                w = min(cfg.max_position_frac * eq, cfg.max_total_frac * eq / K)
                for j in cand: N[j] = w; eq -= w * half; cost += w * half
        h = N > 0
        if h.any():
            b = np.nan_to_num(bp[i][h]); f = np.nan_to_num(F[i + 1][h])
            eq += (N[h] * b).sum() + (N[h] * f).sum(); bpnl += (N[h] * b).sum(); fpnl += (N[h] * f).sum()
        peak = max(peak, eq); dd = max(dd, (peak - eq) / peak); curve.append(eq)
        if dd >= cfg.max_drawdown: halted = True
    return {"curve": curve, "final": eq, "max_dd": dd, "trades": trades, "funding_pnl": fpnl, "basis_pnl": bpnl, "costs": cost,
            "halted": halted, "bars": end - start}

def summarize(r, equity=10_000.0, bars_per_year=1095):
    c = np.array([equity] + r["curve"]); rets = c[1:] / c[:-1] - 1
    sd = rets.std() or 1e-12; yrs = r["bars"] / bars_per_year
    return {"return_%": round((r["final"] / equity - 1) * 100, 2),
            "annual_%": round(((r["final"] / equity) ** (1 / yrs) - 1) * 100, 2), "max_dd_%": round(r["max_dd"] * 100, 2),
            "sharpe": round(rets.mean() / sd * np.sqrt(bars_per_year), 2), "trades": r["trades"],
            "funding": round(r["funding_pnl"]), "basis": round(r["basis_pnl"]), "costs": round(r["costs"]), "halted": r["halted"]}
