from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    # Carry strategy (per 8h funding interval, as a fraction e.g. 0.0001 = 0.01%)
    entry_funding: float = 0.00015      # open when funding >= this
    exit_funding: float = 0.00003       # close when funding <= this
    taker_fee: float = 0.0005           # per leg per side (spot + perp => 4 fills round trip)
    slippage: float = 0.0002            # per fill
    # Risk
    max_position_frac: float = 0.25     # of equity per coin
    max_total_frac: float = 0.60        # of equity across coins
    max_drawdown: float = 0.10          # kill switch
    veto_ttl_hours: int = 24            # a bearish event vetoes entries for this long
    paper_only: bool = True             # live trading intentionally not implemented
