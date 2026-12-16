"""Naver daily bars (fchart sise.nhn, the source FinanceDataReader reads; up to 3,000 latest bars, about 12 years) for every
candidate code: first and last trading day, and the bar on each start date. Raw XML stays outside the repo (cache);
step0/naver_trading.csv keeps the extract. Not DART: no pull window applies. Paced at about 3 requests a second."""
import os, re, sys, time, csv
import requests
import pandas as pd
from common import DATES, STEP0

CACHE = os.path.join(os.environ.get("BR02_CACHE", "/tmp/claude-0/-home-user-baepsae/1e263423-8dac-53f1-985c-907b07f88dab/scratchpad/br02"), "naver")
os.makedirs(CACHE, exist_ok=True)
URL = "https://fchart.stock.naver.com/sise.nhn?timeframe=day&count=3000&requestType=0&symbol={c}"
cand = pd.read_csv(os.path.join(STEP0, "work_candidates.csv"), dtype=str)
cand = cand[~cand.kind.fillna("").str.contains("우선|종류")]
extra = sys.argv[1:]
codes = sorted(set(cand.code) | set(extra))
s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0"
rows, fails = [], 0
for i, c in enumerate(codes):
    p = os.path.join(CACHE, f"{c}.xml")
    if not os.path.exists(p):
        for att in range(3):
            try:
                r = s.get(URL.format(c=c), timeout=30)
                r.raise_for_status()
                open(p, "wb").write(r.content)
                break
            except Exception as e:
                time.sleep(2 * (att + 1))
        else:
            fails += 1
            print("FAIL", c, flush=True)
            continue
        time.sleep(0.33)
    t = open(p, "rb").read().decode("euc-kr", errors="replace")
    bars = re.findall(r'item data="(\d{8})\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^"]*)"', t)
    dmap = {b[0]: b for b in bars}
    row = {"code": c, "n_bars": len(bars), "first": bars[0][0] if bars else "", "last": bars[-1][0] if bars else ""}
    for D in DATES:
        b = dmap.get(D.replace("-", ""))
        row[f"close_{D}"] = b[4] if b else ""
        row[f"vol_{D}"] = b[5] if b else ""
    rows.append(row)
    if i % 200 == 0:
        print(i, len(codes), flush=True)
pd.DataFrame(rows).to_csv(os.path.join(STEP0, "naver_trading.csv"), index=False)
print("done", len(rows), "fails", fails)
