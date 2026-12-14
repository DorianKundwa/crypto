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
