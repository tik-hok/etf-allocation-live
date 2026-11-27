"""Fetch latest ETF prices and write prices.json for the page.

Runs in GitHub Actions (server side, so no browser CORS limits).
Source: Yahoo Finance chart API, falling back to Stooq CSV.
"""
import json, sys, time, urllib.request
from datetime import datetime, timezone

SYMBOLS = ["VT", "VNQ", "AGG", "QQQM", "VTI", "VOO", "VXUS", "BND", "BNDW", "SPY", "QQQ", "VEA", "VWO", "TLT", "GLD"]
UA = {"User-Agent": "Mozilla/5.0 (etf-allocation price fetcher)"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8")

def yahoo(sym):
    d = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1d&interval=1d"))
    m = d["chart"]["result"][0]["meta"]
    return {"price": round(float(m["regularMarketPrice"]), 4),
            "prevClose": round(float(m.get("chartPreviousClose") or m.get("previousClose") or 0), 4),
            "time": int(m["regularMarketTime"]), "src": "Yahoo Finance"}

def stooq(sym):
    rows = get(f"https://stooq.com/q/l/?s={sym.lower()}.us&f=sd2t2c&h&e=csv").strip().splitlines()
    _, d, t, c = rows[1].split(",")
    ts = int(datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
    return {"price": round(float(c), 4), "prevClose": 0, "time": ts, "src": "Stooq"}

out = {"updated": int(time.time()), "quotes": {}}
for s in SYMBOLS:
    for fn in (yahoo, stooq):
        try:
            out["quotes"][s] = fn(s)
            break
        except Exception as e:
            print(f"{s} via {fn.__name__} failed: {e}", file=sys.stderr)

dest = sys.argv[1] if len(sys.argv) > 1 else "prices.json"
with open(dest, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)
print(json.dumps(out, indent=1))
if not out["quotes"]:
    sys.exit("no quotes fetched")
