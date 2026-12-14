"""Funding-carry backtester. Per-interval PnL = funding * notional, minus round-trip costs on entry/exit.
LIMITS: ignores basis PnL, liquidation/margin risk, borrow costs, funding-rate impact of our size.
Treat output as an upper bound until validated on real exchange history."""
import random
from dataclasses import dataclass, field
from .config import Config
from .strategy import CarryStrategy, round_trip_cost
from .risk import RiskEngine

@dataclass
class Result:
    final_equity: float; trades: int; max_dd: float; halted: bool
    curve: list = field(default_factory=list)

def run(rows, cfg=Config(), equity=10_000.0, veto_fn=lambda coin, ts: False) -> Result:
    """rows: iterable of (ts_seconds, coin, funding_rate), sorted by ts."""
    strat, risk = CarryStrategy(cfg), RiskEngine(cfg, equity)
    pos, trades, peak, dd, curve = {}, 0, equity, 0.0, []
    for ts, coin, f in rows:
        inpos = coin in pos
        if inpos: equity += pos[coin] * f                      # collect/pay funding
        act = strat.decide(f, inpos, veto_fn(coin, ts))
        if act == "close" and inpos:
            equity -= pos.pop(coin) * round_trip_cost(cfg) / 2; trades += 1   # half of round trip at exit
        elif act == "open" and not inpos:
            n = risk.allowed_notional(equity, sum(pos.values()))
            if n > 0:
                pos[coin] = n; equity -= n * round_trip_cost(cfg) / 2
        risk.update(equity); peak = max(peak, equity); dd = max(dd, (peak - equity) / peak)
        curve.append(equity)
    return Result(equity, trades, dd, risk.halted, curve)

def synthetic_funding(n=3000, coins=("BTC", "ETH", "SOL"), seed=1, mean=0.00008, phi=0.97, vol=0.00006):
    """SYNTHETIC mean-reverting funding. Only for plumbing tests — says nothing about real profitability."""
    rnd, rows = random.Random(seed), []
    state = {c: mean for c in coins}
    for i in range(n):
        for c in coins:
            state[c] = mean + phi * (state[c] - mean) + rnd.gauss(0, vol)
            rows.append((i * 8 * 3600, c, state[c]))
    return rows


# ---------------------------------------------------------------- real-data backtest
import math

def run_real(data: dict, cfg=Config(), equity=10_000.0, veto_fn=lambda coin, ts: False, start=0, end=None):
    """data: {coin: [(ts_ms, funding, perp_close, spot_close), ...]} aligned bar-for-bar (8h).
    Timing (no look-ahead): at bar i we see funding f_i (settled at bar open) and decide using only it;
    opens/closes execute at close_{i-1}; the position then earns spot-vs-perp price PnL over bar i
    and the NEXT funding payment f_{i+1}. Costs: half of round-trip at entry, half at exit.
    Not modeled: intra-bar squeeze/liquidation, borrow costs, funding impact of our size, withdrawal limits."""
    coins = list(data); n = min(len(v) for v in data.values()); end = end or n - 1
    strat, risk = CarryStrategy(cfg), RiskEngine(cfg, equity)
    pos, trades, peak, dd, curve, funding_pnl, price_pnl, cost_paid = {}, 0, equity, 0.0, [], 0.0, 0.0, 0.0
    half = round_trip_cost(cfg) / 2
    for i in range(max(start, 1), end):
        for c in coins:
            ts, f = data[c][i][0], data[c][i][1]
            inpos = c in pos
            act = strat.decide(f, inpos, veto_fn(c, ts))
            if act == "close" and inpos:
                cost = pos.pop(c) * half; equity -= cost; cost_paid += cost; trades += 1
            elif act == "open" and not inpos:
                notional = risk.allowed_notional(equity, sum(pos.values()))
                if notional > 0: pos[c] = notional; equity -= notional * half; cost_paid += notional * half
        for c, notional in pos.items():
            d = data[c]
            basis = notional * ((d[i][3] / d[i-1][3] - 1) - (d[i][2] / d[i-1][2] - 1))   # long spot, short perp
            fund = notional * d[i+1][1]
            equity += basis + fund; price_pnl += basis; funding_pnl += fund
        risk.update(equity); peak = max(peak, equity); dd = max(dd, (peak - equity) / peak)
        curve.append(equity)
    r = Result(equity, trades, dd, risk.halted, curve)
    r.funding_pnl, r.price_pnl, r.cost_paid, r.bars = funding_pnl, price_pnl, cost_paid, end - max(start, 1)
    return r

def stats(r, start_equity=10_000.0, bars_per_year=3 * 365):
    rets = [b / a - 1 for a, b in zip([start_equity] + r.curve[:-1], r.curve)]
    mu = sum(rets) / len(rets); sd = math.sqrt(sum((x - mu) ** 2 for x in rets) / len(rets)) or 1e-12
    years = r.bars / bars_per_year
    return {"return_%": round((r.final_equity / start_equity - 1) * 100, 2),
            "annualized_%": round(((r.final_equity / start_equity) ** (1 / years) - 1) * 100, 2),
            "max_dd_%": round(r.max_dd * 100, 2), "sharpe": round(mu / sd * math.sqrt(bars_per_year), 2),
            "trades": r.trades, "funding_pnl": round(r.funding_pnl, 1), "basis_pnl": round(r.price_pnl, 1),
            "costs": round(r.cost_paid, 1), "halted": r.halted}
