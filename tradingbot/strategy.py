"""Delta-neutral funding carry (long spot / short perp) with a news veto.
Funding is paid by longs to shorts when positive, so the short perp collects it."""
from .config import Config

class CarryStrategy:
    def __init__(self, cfg: Config): self.cfg = cfg
    def decide(self, funding: float, in_position: bool, vetoed: bool) -> str:
        """Returns 'open', 'close' or 'hold'."""
        if in_position:
            if vetoed or funding <= self.cfg.exit_funding: return "close"
            return "hold"
        if vetoed: return "hold"
        return "open" if funding >= self.cfg.entry_funding else "hold"

def round_trip_cost(cfg: Config) -> float:
    """Fraction of notional: 4 fills (spot+perp, open+close), each fee+slippage."""
    return 4 * (cfg.taker_fee + cfg.slippage)

def breakeven_intervals(cfg: Config, funding: float) -> float:
    """How many 8h funding payments are needed just to pay costs at a given funding rate."""
    return float("inf") if funding <= 0 else round_trip_cost(cfg) / funding
