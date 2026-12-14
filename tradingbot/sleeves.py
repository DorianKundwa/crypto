"""Daily return series for each strategy sleeve (UTC days), built from the cached Binance/Deribit data."""
import numpy as np, pandas as pd
from . import data, panel, portfolio as pf, options as op

def _day(idx_ms): return pd.to_datetime(idx_ms, unit="ms", utc=True).normalize()

def carry_sleeve():
    """Universe funding-rank carry (rule from demo_train): enter funding>=0.02%/8h, exit <=0.003%, K=10 liquid coins, anomaly-filtered."""
    P = panel.load_panel(); P["ANOM"] = panel.flag_anomalies(P)
    r = pf.simulate(P, P["F"].rolling(9).mean(), 0.00020, 0.00003, K=10, start=1)
    eq = pd.Series([10_000.0] + r["curve"], index=_day(P["F"].index[:len(r["curve"]) + 1]))
    return eq.groupby(level=0).last().pct_change().dropna().rename("carry")

def trend_sleeve(coins=("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"), pairs=((10, 50), (20, 100)), cost=0.001):
    px = pd.DataFrame({c: data.load_intraday(c, "1h").close for c in coins}); px.index = _day(px.index)
    d = px.groupby(level=0).last(); r = d.pct_change(); outs = []
    for f, s in pairs:
        pos = (d.rolling(f).mean() > d.rolling(s).mean()).astype(float).shift(1) / len(coins)
        outs.append((pos * r).sum(axis=1) - pos.diff().abs().sum(axis=1) * cost)
    return pd.concat(outs, axis=1).mean(axis=1).dropna().rename("trend")

def options_sleeve(haircut=0.10):
    spot = data.load_intraday("BTCUSDT", "1h").close
    dv = pd.read_csv(data.DATA / "deribit" / "BTC_DVOL_1h.csv").set_index("ts_ms").close
    w = op.weekly(spot, dv, "put", haircut=haircut).opt_only
    w.index = w.index.normalize() + pd.Timedelta(days=7)                  # P&L realised at expiry
    return w.rename("options")
