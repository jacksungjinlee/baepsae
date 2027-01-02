"""Test 02 step 2, stage A: the real (unadjusted) close on each start date, from Naver's daily price API
    https://m.stock.naver.com/api/stock/{code}/price?pageSize=1&page={k}     (newest first; unadjusted prices)

    python step2/scripts/px_api.py [--only CODE,CODE] [--sleep 0.3]

No price dated after a start date is read, parsed or stored:
  * the row index of D is worked out from the DATE fields of the pull's fchart file only (the number of trading days
    after D), and every request asks for one row (pageSize=1);
  * of each reply only the date is read first, by a regex on the raw bytes; a row not dated D is thrown away without
    its price being parsed, and only its date is kept (to correct the index); the reply is not stored;
  * only the row dated D is parsed, and only it is cached (close, open, high, low, volume of D).
A stock the API has no row for on D (an empty list, e.g. a delisted company, or a history that starts after D) gets no
close here; stage_a.py then tries a factor from the fchart bars dated on or before D (tick grid), else leaves the
company-date out and counts it.

Output: step2/px_d.csv (one row per in-universe company-date with an fchart bar on D).
Cache: $S/br02s2/naver_api/<code>.json = {"pages": {page: date}, "rows": {D: row dated D}, "none": {D: why}}.
"""
import os, sys, re, csv, json, time, argparse, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import a_lib as A                                    # noqa: E402

CACHE = os.path.join(A.SCRATCH, "br02s2", "naver_api")
LOG = os.path.join(A.SCRATCH, "br02s2", "naver_api_requests.log")
URL = "https://m.stock.naver.com/api/stock/{code}/price"
UA = "Mozilla/5.0"                                   # generic; no project or personal detail
_DATE = re.compile(rb'"localTradedAt"\s*:\s*"(\d{4})-(\d{2})-(\d{2})')
N_REQ = collections.Counter()
TODAY = __import__("datetime").datetime.now(__import__("zoneinfo").ZoneInfo("Asia/Seoul")).date().isoformat()


def fchart_dates(code):
    """the 8-digit DATE field of every bar of the pull's file (no price field is read)"""
    out = set()
    with open(os.path.join(A.NAVER, f"{code}.xml"), "rb") as f:
        for raw in f:
            k = raw.find(b'item data="')
            if k >= 0:
                out.add(raw[k + 11:k + 19].decode())
    return sorted(out)


class Api:
    def __init__(self, sleep):
        import requests
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA
        self.sleep, self.last = sleep, 0.0
        self.log = open(LOG, "a")

    def get(self, code, page):
        """-> (date 'YYYYMMDD' or None for an empty list, raw bytes). Only the date is read here."""
        for attempt in range(5):
            w = self.sleep - (time.time() - self.last)
            if w > 0:
                time.sleep(w)
            self.last = time.time()
            N_REQ["requests"] += 1
            self.log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {code} {page}\n")
            try:
                r = self.s.get(URL.format(code=code), params={"pageSize": 1, "page": page}, timeout=30)
            except Exception as e:                        # network trouble: wait, retry, then stop loudly
                N_REQ["error:" + type(e).__name__] += 1
                time.sleep(3 + 5 * attempt)
                continue
            if r.status_code != 200:
                N_REQ[f"http{r.status_code}"] += 1
                time.sleep(3 + 5 * attempt)
                continue
            b = r.content
            if not b.lstrip().startswith(b"["):
                N_REQ["not a list"] += 1
                time.sleep(3 + 5 * attempt)
                continue
            m = _DATE.search(b)
            if not m:
                N_REQ["empty list"] += 1
                return None, None
            return b"".join(m.groups()).decode(), b
        self.log.flush()
        raise SystemExit(f"Naver API: no usable answer for {code} page {page} after 5 tries ({dict(N_REQ)})")


def find(api, code, d, F, C, k0):
    """The API row dated d (YYYYMMDD) for one stock. F: the fchart dates; C: the stock's cache; k0: first guess.
    -> (row or None, why)"""
    after = lambda x: sum(1 for y in F if y > x)       # noqa: E731  (fchart trading days after x)
    inF = set(F)
    pages = C["pages"]

    def date_at(k):
        if str(k) in pages:
            return pages[str(k)], None
        r, raw = api.get(code, k)
        pages[str(k)] = r
        return r, raw

    k, seen = k0, set()
    for _ in range(12):
        if k < 1 or k in seen:
            return None, "index not found"
        seen.add(k)
        r, raw = date_at(k)
        if r is None:                                    # past the end of the API's list
            r1, _ = date_at(1)
            if r1 is None:
                return None, "API has no rows"
            lo, hi = 1, k                                # find the list's last row by halving (dates only)
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if date_at(mid)[0] is None:
                    hi = mid
                else:
                    lo = mid
            last = date_at(lo)[0]
            if last > d:
                return None, "API history starts after D"
            k, r, raw = lo, last, None
        if r == d:
            if raw is None:
                raw = api.get(code, k)[1]
            row = json.loads(raw.decode("utf-8"))[0]    # the row dated D: the only one parsed
            if row.get("localTradedAt", "").replace("-", "") != d:
                return None, "date check failed after parse"
            return row, ""
        raw = None                                       # not dated D: dropped, its price never parsed
        if r > F[-1]:                                    # after the pull's last bar: jump over the fchart days
            k = k + after(d) + 1
        elif r > d:
            k = k + after(d) - after(r) + (0 if r in inF else 1)
        else:
            k = k - (after(r) - after(d))
    return None, "index not found in 12 tries"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--sleep", type=float, default=0.3)
    a = ap.parse_args()
    os.makedirs(CACHE, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    need = collections.defaultdict(list)
    for r in A.rows(os.path.join(A.STEP0, "universe.csv")):     # only start_date, stock_code, in_universe are used
        if r["in_universe"] == "Y" and (not only or r["stock_code"] in only):
            need[r["stock_code"]].append(r["start_date"])
    api = Api(a.sleep)
    out = []
    for i, code in enumerate(sorted(need)):
        cp = os.path.join(CACHE, f"{code}.json")
        C = json.load(open(cp)) if os.path.exists(cp) else {"pages": {}, "rows": {}, "none": {}}
        if C.get("day") != TODAY:                        # page numbers move by one row each trading day
            C["pages"], C["day"] = {}, TODAY
            C["none"] = {d: w for d, w in C["none"].items() if w == "API has no rows"}
        F = None
        gap = None                                       # API rows after the pull's last bar, learnt from a found row
        for D in sorted(need[code], reverse=True):
            bar = A.naver_close(code, D)
            if bar is None:
                continue
            d = D.replace("-", "")
            if d not in C["rows"] and d not in C["none"]:
                F = F or fchart_dates(code)
                aft = sum(1 for y in F if y > d)
                k0 = aft + 1 + (gap if gap is not None else 9)   # 2026-12-17..30: 9 KRX trading days
                row, why = find(api, code, d, F, C, k0)
                if row is not None:
                    C["rows"][d] = row
                else:
                    C["none"][d] = why
                json.dump(C, open(cp + ".tmp", "w"), ensure_ascii=False)
                os.replace(cp + ".tmp", cp)
            if d in C["rows"] and gap is None:
                F = F or fchart_dates(code)
                kk = [int(p) for p, v in C["pages"].items() if v == d]
                if kk:
                    gap = kk[0] - sum(1 for y in F if y > d) - 1
            row = C["rows"].get(d) or {}
            num = lambda x: float(str(x).replace(",", "")) if x not in (None, "") else None   # noqa: E731
            out.append({"start_date": D, "stock_code": code, "px_api": num(row.get("closePrice")),
                        "open_api": num(row.get("openPrice")), "high_api": num(row.get("highPrice")),
                        "low_api": num(row.get("lowPrice")), "vol_api": num(row.get("accumulatedTradingVolume")),
                        "px_fchart_adj": bar[0], "why_none": C["none"].get(d, "")})
        if i % 100 == 0:
            api.log.flush()
            print(f"{i}/{len(need)} stocks {dict(N_REQ)}", flush=True)
    out.sort(key=lambda r: (r["start_date"], r["stock_code"]))
    p = os.path.join(A.STEP2, "px_d.csv") if not only else os.path.join(A.SCRATCH, "br02s2", "px_d_only.csv")
    with open(p + ".tmp", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        for r in out:
            w.writerow({k: ("" if v is None else (f"{v:.10g}" if isinstance(v, float) else v)) for k, v in r.items()})
    os.replace(p + ".tmp", p)
    api.log.close()
    res = {"requests_this_run": dict(N_REQ), "rows": len(out), "found": sum(1 for r in out if r["px_api"] is not None)}
    json.dump(res, open(os.path.join(A.SCRATCH, "br02s2", "px_api_run.json"), "w"))
    print("done", res, flush=True)


if __name__ == "__main__":
    main()
