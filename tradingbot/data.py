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

def _get(url, tries=4):
    import time
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None      # not published (symbol not listed that month)
            if k == tries - 1: raise
        except Exception:
            if k == tries - 1: raise
        time.sleep(1.5 * (k + 1))

def _rows(blob):
    z = zipfile.ZipFile(io.BytesIO(blob))
    for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
        if r and r[0].strip().lstrip("-").replace(".", "").isdigit(): yield r   # skips header

def fetch(kind, symbol, start, end):
    """kind: funding | perp | spot. Returns list of rows (ts_ms, value...)."""
    paths = {"funding": f"futures/um/monthly/fundingRate/{symbol}/{symbol}-fundingRate-{{m}}.zip",
             "perp": f"futures/um/monthly/klines/{symbol}/8h/{symbol}-8h-{{m}}.zip",
             "spot": f"spot/monthly/klines/{symbol}/8h/{symbol}-8h-{{m}}.zip"}
    def month(m):
        blob = _get(f"{BASE}/{paths[kind].format(m=m)}")
        res = []
        if blob is None: return res
        for r in _rows(blob):
            ts = int(r[0]); ts = ts // 1000 if ts > 10**14 else ts   # spot archive uses microseconds from 2025
            res.append((ts, float(r[2]) if kind == "funding" else (float(r[4]), float(r[7]))))  # funding rate | (close, quote volume)
        return res
    with ThreadPoolExecutor(8) as ex: out = [x for part in ex.map(month, list(months(start, end))) for x in part]
    return sorted(set(out))

def fetch_intraday(symbol, interval, start="2024-01", end="2026-11"):
    """Spot klines at `interval` (1h, 15m ...) from the archive -> rows (ts_ms, o, h, l, c, quote_vol, taker_buy_quote_vol)."""
    def month(m):
        blob = _get(f"{BASE}/spot/monthly/klines/{symbol}/{interval}/{symbol}-{interval}-{m}.zip")
        out = []
        for r in (_rows(blob) if blob else []):
            ts = int(r[0]); ts = ts // 1000 if ts > 10**14 else ts
            out.append((ts, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[7]), float(r[10])))
        return out
    with ThreadPoolExecutor(8) as ex: rows = [x for part in ex.map(month, list(months(start, end))) for x in part]
    return sorted(set(rows))

def build_intraday(symbols, interval, **kw):
    (DATA / "intraday").mkdir(parents=True, exist_ok=True)
    for s in symbols:
        rows = fetch_intraday(s, interval, **kw)
        with open(DATA / "intraday" / f"{s}_{interval}.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["ts_ms", "open", "high", "low", "close", "qvol", "taker_buy_qvol"]); w.writerows(rows)
        print(s, interval, len(rows), flush=True)

def load_intraday(symbol, interval):
    import pandas as pd
    return pd.read_csv(DATA / "intraday" / f"{symbol}_{interval}.csv").set_index("ts_ms")

def build(symbols, start="2024-01", end="2026-11"):
    DATA.mkdir(exist_ok=True)
    def one(s):
        f, p, sp = (fetch(k, s, start, end) for k in ("funding", "perp", "spot"))
        with open(DATA / f"{s}.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["ts_ms", "funding", "perp_close", "spot_close", "spot_qvol", "perp_qvol"])
            P, S = dict(p), dict(sp)
            for ts, rate in f:
                key = (ts // 28_800_000) * 28_800_000     # align funding time to 8h bar open
                if key in P and key in S: w.writerow([key, rate, P[key][0], S[key][0], S[key][1], P[key][1]])
        return s
    with ThreadPoolExecutor(6) as ex: return list(ex.map(one, symbols))

def load(symbol):
    with open(DATA / f"{symbol}.csv") as fh:
        return [(int(r["ts_ms"]), float(r["funding"]), float(r["perp_close"]), float(r["spot_close"]))
                for r in csv.DictReader(fh)]

def load_full(symbol):
    """Rows as dicts incl. quote volumes (8h, USDT)."""
    with open(DATA / f"{symbol}.csv") as fh:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(fh)]

def list_prefix(prefix):
    """Directory listing of the archive via its public S3 bucket (amazonaws.com is reachable; the futures API is geo-blocked)."""
    import re
    out, marker = [], None
    while True:
        u = f"https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix={prefix}&max-keys=1000" + (f"&marker={marker}" if marker else "")
        x = urllib.request.urlopen(u, timeout=30).read().decode()
        out += re.findall(r"<Prefix>([^<]+)</Prefix>", x)[1:]
        if "<IsTruncated>true" not in x: return out
        marker = re.findall(r"<NextMarker>([^<]+)", x)[0]

def universe():
    """USDT perpetuals that also trade on spot (so the carry can be hedged)."""
    perps = {p.split("/")[-2] for p in list_prefix("data/futures/um/monthly/fundingRate/")}
    spot = {p.split("/")[-2] for p in list_prefix("data/spot/monthly/klines/")}
    return sorted(s for s in perps & spot if s.endswith("USDT"))

def build_universe(start="2024-01", end="2026-11", workers=12, min_rows=300):
    """Resumable: skips symbols already cached. Symbols with < min_rows aligned bars are dropped."""
    DATA.mkdir(exist_ok=True)
    todo = [s for s in universe() if not (DATA / f"{s}.csv").exists()]
    print(f"{len(todo)} symbols to fetch", flush=True)
    done = 0
    def one(s):
        try: build([s], start, end)
        except Exception as e: print("FAIL", s, type(e).__name__, flush=True)
    with ThreadPoolExecutor(workers) as ex:
        for _ in ex.map(one, todo):
            done += 1
            if done % 25 == 0: print(f"{done}/{len(todo)}", flush=True)
    for f in DATA.glob("*.csv"):
        if sum(1 for _ in open(f)) - 1 < min_rows: f.unlink()
    print("symbols cached:", len(list(DATA.glob("*.csv"))))

if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["--intraday"]: build_intraday(sys.argv[3:], sys.argv[2]); sys.exit()
    if sys.argv[1:] == ["--all"]: build_universe(); sys.exit()
    syms = sys.argv[1:] or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
    print("built", build(syms))
