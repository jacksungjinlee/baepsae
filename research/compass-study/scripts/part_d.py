"""Part d: how far back daily prices go, in our published data and in the sources fetch_data.py uses.
Reads the published files and the 7 replies saved in d_raw/ (requests made once on 2026-12-16 ~15:04 KST)."""
import json, os, re, csv, datetime as dt
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(S, "d_raw")
D = json.load(open(os.path.join(S, "data", "data.json")))
M = json.load(open(os.path.join(S, "data", "macro.json")))
rows = []


def add(scope, item, earliest, latest, n, how, note):
    rows.append({"scope": scope, "item": item, "earliest": earliest, "latest": latest, "n_days": n, "how_checked": how, "note": note})


# --- our published data
import collections
bn = collections.Counter((s["cls"], s.get("betaN")) for s in D["stocks"] if s["cls"] in ("kr", "us"))
kr_b = max((n for (c, b), n in bn.items() if c == "kr" and b), default=0)
start = dt.date(2026, 12, 16) - dt.timedelta(days=int(365.25 * 3) + 40)
add("our data (published)", "stock daily prices (data.json)", "", "", "",
    "read data.json", "No daily price series is published for any stock: data.json carries only numbers computed from them "
    "(beta, volatility, 52-week high/low, 1/3/36-month returns, MDD). The run that made the 2026-12-16 publish fetched from "
    f"{start} (today − 3 years − 40 days, fetch_data.py YEARS = 3) and keeps nothing between runs (the workflow caches only .dart-cache).")
add("our data (published)", "window behind the KR stock numbers", "", D["pxDate"], 756,
    "betaN in data.json", f"betaN = 756 trading days for {bn.get(('kr', 756), 0):,} KR stocks (3 years); shorter for newer listings.")
add("our data (published)", "window behind the US stock numbers", "", D["usPxDate"], 778,
    "betaN in data.json", f"betaN = 778 trading days for {bn.get(('us', 778), 0):,} US stocks (3 years).")
for k, v in M["idxHist"].items():
    add("our data (published)", f"macro.json idxHist {k} (daily close)", v["rows"][0][0], v["rows"][-1][0], len(v["rows"]),
        "read macro.json", "3 years, the same window as the stock numbers")
fx = M["fxHist"]["rows"]
add("our data (published)", "macro.json fxHist USD/KRW (daily close)", fx[0][0], fx[-1][0], len(fx), "read macro.json",
    f"source {M.get('fxHistSrc')} (ECOS) · the only daily series we publish that goes back to 2016")
add("our data (published)", "data.json splits (share-count events, not prices)", D["splitsFrom"], D["splitsAsOf"], len(D["splits"]),
    "read data.json", "KR rows from DART-confirmed events, US rows from Yahoo; the events a long price history would need to be adjusted with")

# --- sources the pipeline uses
t = open(os.path.join(R, "naver_005930_6000.xml"), encoding="euc-kr", errors="replace").read()
it = re.findall(r'<item data="(.*?)" />', t)
t2 = open(os.path.join(R, "naver_005930_20000.xml"), encoding="euc-kr", errors="replace").read()
it2 = re.findall(r'<item data="(.*?)" />', t2)
fmt = lambda s: f"{s[:4]}-{s[4:6]}-{s[6:8]}"
add("source", "Naver fchart daily (KR stock series · FinanceDataReader 0.9.202 NaverDailyReader · fetch_data.fetch_korea)",
    fmt(it[0][:8]), fmt(it[-1][:8]), len(it), "2 requests: 005930 with count=6000 (as FinanceDataReader asks) and count=20000",
    f"Naver now returns at most 3,000 trading days whatever count asks ({len(it)} and {len(it2)} rows): about 12 years, from 2014-09-26 "
    "for 삼성전자. Split-adjusted (2014 close 23,700 = 1,185,000 ÷ 50). Stocks listed later start at listing. The last bar is today's "
    "unfinished one during market hours (the pipeline cuts every series at pxDate).")
for f, nm in (("yahoo_005930KS.json", "Yahoo chart daily 005930.KS (KR fallback / cross-check · KR_FB_YAHOO_CHART_PERIOD)"),
              ("yahoo_AAPL.json", "Yahoo chart daily AAPL (US prices · yfinance 1.7.0 yf.download in fetch_us)")):
    j = json.load(open(os.path.join(R, f)))["chart"]["result"][0]
    ts = j["timestamp"]
    d0 = dt.datetime.fromtimestamp(ts[0], dt.timezone.utc).date()
    d1 = dt.datetime.fromtimestamp(ts[-1], dt.timezone.utc).date()
    add("source", nm, str(d0), str(d1), len(ts), "1 request: period1=0, interval=1d",
        f"firstTradeDate {dt.datetime.fromtimestamp(j['meta']['firstTradeDate'], dt.timezone.utc).date()} · per stock: from its Yahoo first trade "
        "date (AAPL 1980, 005930.KS 2000). Yahoo's daily bars are split-adjusted; the pipeline uses auto_adjust=True closes for US.")
add("source", "fdr_krx_data_cache daily listing files (KR official closes · LISTING_URL)", "not found", D["pxDate"], "",
    "2 HEAD requests (2016-01-04, 2010-01-04 → 404) + 1 folder listing via api.github.com (refused by this session's proxy: "
    "'GitHub access to this repository is not enabled for this session'; not retried another way)",
    "One file per trading day; the pipeline reads only the last 10 days (LISTING_LOOKBACK_DAYS). Earliest file not determined.")
add("source", "Daum days API (KR second source · KR_FB_DAUM_URL)", "2016-01-01 or earlier", "", "",
    "no request today: the commit-ed seed data/kr_hold_seed.csv says it read Daum daily rows 2016-01-01 ~ 2026-12-08",
    "Unadjusted closes with KRX 기준가 and listed shares; the pipeline asks only the last 25-130 days.")
add("source", "Naver api.stock.naver.com chart (KONEX two-source check · KR_KNX_NAVER_URL)", "not checked", "", "", "no request", "")
add("source", "KOSPI index (FinanceDataReader KS11 = fdr_krx_data_cache index/year_ks11/{year}.csv)", "not checked", "", "",
    "no request", "The pipeline asks from the same 3-year start.")
out = os.path.join(S, "out", "d.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["item"][:70], "|", r["earliest"], "|", r["latest"], "|", r["n_days"])
