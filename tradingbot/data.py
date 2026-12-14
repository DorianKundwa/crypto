"""Binance public data archive (data.binance.vision): funding history + 8h spot/perp klines.
Static files, no API key, not subject to the futures API geo-block. Cached as CSV in tradingbot/data/."""
import csv, io, zipfile, urllib.request, urllib.error, pathlib
from concurrent.futures import ThreadPoolExecutor

BASE = "https://data.binance.vision/data"
DATA = pathlib.Path(__file__).parent / "data"

def months(start="2024-01", end="2026-11"):
    y, m = map(int, start.split("-")); ey, em = map(int, end.split("-"))
    while (y, m) <= (ey, em):
        yield f"{y}-{m:02d}"; m += 1
        if m > 12: y, m = y + 1, 1

def _get(url):
    try:
        with urllib.request.urlopen(url, timeout=30) as r: return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404: return None      # month not published yet
        raise

def _rows(blob):
    z = zipfile.ZipFile(io.BytesIO(blob))
    for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
        if r and r[0].strip().lstrip("-").replace(".", "").isdigit(): yield r   # skips header

def fetch(kind, symbol, start, end):
    """kind: funding | perp | spot. Returns list of rows (ts_ms, value...)."""
    paths = {"funding": f"futures/um/monthly/fundingRate/{symbol}/{symbol}-fundingRate-{{m}}.zip",
             "perp": f"futures/um/monthly/klines/{symbol}/8h/{symbol}-8h-{{m}}.zip",
             "spot": f"spot/monthly/klines/{symbol}/8h/{symbol}-8h-{{m}}.zip"}
    out = []
    for m in months(start, end):
        blob = _get(f"{BASE}/{paths[kind].format(m=m)}")
        if blob is None: continue
        for r in _rows(blob):
            ts = int(r[0]); ts = ts // 1000 if ts > 10**14 else ts   # spot archive uses microseconds from 2025
            out.append((ts, float(r[2]) if kind == "funding" else float(r[4])))  # funding rate | close
    return sorted(set(out))

def build(symbols, start="2024-01", end="2026-11"):
    DATA.mkdir(exist_ok=True)
    def one(s):
        f, p, sp = (fetch(k, s, start, end) for k in ("funding", "perp", "spot"))
        with open(DATA / f"{s}.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["ts_ms", "funding", "perp_close", "spot_close"])
            P, S = dict(p), dict(sp)
            for ts, rate in f:
                key = (ts // 28_800_000) * 28_800_000     # align funding time to 8h bar open
                if key in P and key in S: w.writerow([key, rate, P[key], S[key]])
        return s
    with ThreadPoolExecutor(6) as ex: return list(ex.map(one, symbols))

def load(symbol):
    with open(DATA / f"{symbol}.csv") as fh:
        return [(int(r["ts_ms"]), float(r["funding"]), float(r["perp_close"]), float(r["spot_close"]))
                for r in csv.DictReader(fh)]

if __name__ == "__main__":
    import sys
    syms = sys.argv[1:] or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
    print("built", build(syms))
