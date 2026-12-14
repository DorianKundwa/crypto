from .config import Config

class RiskEngine:
    def __init__(self, cfg: Config, equity: float):
        self.cfg, self.peak, self.halted = cfg, equity, False
    def update(self, equity: float):
        self.peak = max(self.peak, equity)
        if (self.peak - equity) / self.peak >= self.cfg.max_drawdown: self.halted = True
    def allowed_notional(self, equity: float, open_total: float) -> float:
        if self.halted: return 0.0
        room_total = self.cfg.max_total_frac * equity - open_total
        return max(0.0, min(self.cfg.max_position_frac * equity, room_total))
