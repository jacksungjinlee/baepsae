"""Step 0: who was listed at each start date, and who is in the test universe.

Sources (see step0/README.md):
- KRX lists via FinanceData/fdr_krx_data_cache, 2026-12-16 files: today's listed companies with the date each was
  listed on its current market (src/krx_desc_*.csv) and every delisting with listing and delisting dates
  (src/krx_delisting_*.csv).
- Naver daily bars (naver_trading.csv): first and last trading day and the bar on each start date.
- DART company.json (dart_company.csv): KSIC industry code and founding date; corpCode.xml (corpcodes.csv).
- DART list.json (dart_ar_filers.csv): who had filed a 사업보고서 by each date (cross-check only).

Writes step0/universe.csv and step0/counts.csv.
"""
import os, re
import pandas as pd
from common import intervals, DATES, STEP0

iv = intervals()
nav = pd.read_csv(os.path.join(STEP0, "naver_trading.csv"), dtype=str).set_index("code")
comp = pd.read_csv(os.path.join(STEP0, "dart_company.csv"), dtype=str)
cc = pd.read_csv(os.path.join(STEP0, "corpcodes.csv"), dtype=str)
code2corp = dict(zip(cc.stock_code, cc.corp_code))
comp = comp.set_index("corp_code")
arf = None
if os.path.exists(os.path.join(STEP0, "dart_ar_filers.csv")):
    arf = pd.read_csv(os.path.join(STEP0, "dart_ar_filers.csv"), dtype=str)
desc_now = iv[iv.src == "krx_desc"].set_index("code")
TODAY_MAIN = set(desc_now[desc_now.market.isin(["KOSPI", "KOSDAQ"])].index)
TODAY_KONEX = set(desc_now[desc_now.market == "KONEX"].index)
SPAC_RE = re.compile(r"스팩|기업인수목적|SPAC", re.I)
REIT_RE = re.compile(r"리츠|REIT|부동산투자회사", re.I)
FINHOLD_RE = re.compile(r"금융지주|금융그룹|신한지주|KB금융|하나금융|우리금융|메리츠금융|한국금융지주|iM금융")
INFRA_CODES = {"088980": "맥쿼리인프라", "415640": "KB발해인프라"}
FUND_CODES = {"094800": "맵스리얼티1 (부동산 펀드)"}
MERGER_RE = re.compile(r"합병|완전자회사|지주회사|주식교환|주식이전")
FAIL_RE = re.compile(r"감사의견|자본전액잠식|자본잠식|부도|상장적격성|계속성|투명성|영업활동정지|회생|정리절차|파산|"
                     r"분산기준|거래량|매출액|시가총액|불성실|공시|관리종목|사업보고서|반기보고서|분기보고서|미제출|해산|"
                     r"상장폐지유예|횡령|배임|존속기간|예비심사")
VOL_RE = re.compile(r"신청")


def reason_group(reason):
    r = str(reason or "")
    if not r or r == "nan":
        return "unknown"
    if "스팩" in r and "합병" in r:
        return "merger"
    if MERGER_RE.search(r):
        return "merger_or_takeover"
    if VOL_RE.search(r) and "미제출" not in r:
        return "voluntary"
    if FAIL_RE.search(r):
        return "failure_or_forced"
    return "other"


def ksic(code):
    corp = code2corp.get(code)
    if corp and corp in comp.index:
        return str(comp.at[corp, "induty_code"] or ""), corp, str(comp.at[corp, "est_dt"] or "")
    return "", corp or "", ""


def financial(code, name, k):
    """KSIC 64/65/66 (finance, insurance, finance services). 64992 / 649 (지주회사 · 기타 금융업) count only for financial
    holding companies (by name): the other holding companies have ordinary statements."""
    if not k or k[:2] not in ("64", "65", "66"):
        return False
    if k.startswith("64992") or k == "649":
        return bool(FINHOLD_RE.search(name))
    return True


def nbar(code, D):
    if code not in nav.index:
        return None
    return bool(str(nav.at[code, f"close_{D}"]).strip() not in ("", "nan"))


def traded_span(code):
    if code not in nav.index:
        return None, None, 0
    r = nav.loc[code]
    return r["first"], r["last"], int(r["n_bars"] or 0)


rows = []
for D in DATES:
    Dn = D.replace("-", "")
    filers = set()
    if arf is not None:
        a = arf[(arf.start_date == D) & (arf.rcept_dt <= Dn) & arf.stock_code.notna()]
        filers = set(a.stock_code.str.strip())
    seen = set()
    # 1. listing intervals that cover D
    on = iv[(iv.frm <= D) & (iv.to.isna() | (iv.to > D))]
    for r in on.itertuples():
        seen.add(r.code)
        rows.append(dict(start_date=D, stock_code=r.code, name=r.name, market_then=r.market, market_basis=r.src,
                         listed_then="Y", listed_from=r.frm, delisted_on=r.to or "", delist_reason=r.reason or "",
                         secu=r.secu, kind=r.kind, industry_krx=r.industry_krx))
    # 2. codes listed later on KOSPI (or KOSDAQ) that already traded on D: an earlier listing on another market that
    #    neither KRX list records (KOSDAQ -> KOSPI and KONEX -> KOSDAQ moves). Market then is inferred below.
    later = iv[(iv.frm > D) & iv.market.isin(["KOSPI", "KOSDAQ"])]
    for r in later.itertuples():
        if r.code in seen or not nbar(r.code, D):
            continue
        seen.add(r.code)
        mt = "KOSDAQ (moved to KOSPI later; inferred)" if r.market == "KOSPI" else "KONEX or earlier form (inferred)"
        rows.append(dict(start_date=D, stock_code=r.code, name=r.name, market_then=mt, market_basis="naver_bar+krx_later",
                         listed_then="Y", listed_from="", delisted_on=r.to or "", delist_reason=r.reason or "",
                         secu=r.secu, kind=r.kind, industry_krx=r.industry_krx, later_listing=f"{r.market} {r.frm}"))
    for x in rows:
        if x["start_date"] != D:
            continue
        x["filed_ar_by_date"] = "Y" if x["stock_code"] in filers else "N"
    # 3. annual-report filers with a stock code that neither list places on a market at D
    for code in sorted(filers - seen):
        rows.append(dict(start_date=D, stock_code=code, name="", market_then="", market_basis="dart_filer_only",
                         listed_then="?", filed_ar_by_date="Y"))

U = pd.DataFrame(rows)
out = []
for x in U.to_dict("records"):
    code, name, D = x["stock_code"], str(x.get("name") or ""), x["start_date"]
    k, corp, est = ksic(code)
    x["corp_code"], x["ksic"], x["est_dt"] = corp, k, est
    f, l, n = traded_span(code)
    x["naver_first"], x["naver_last"], x["traded_on_date"] = f or "", l or "", {True: "Y", False: "N", None: ""}[nbar(code, D)]
    x["still_listed_today"] = "Y" if code in TODAY_MAIN else ("KONEX" if code in TODAY_KONEX else "N")
    x["delist_group"] = reason_group(x.get("delist_reason")) if x["still_listed_today"] != "Y" else ""
    mt = str(x.get("market_then") or "")
    ex = ""
    if x["listed_then"] != "Y":
        ex = "other: not placed on a market at this date"
    elif mt.startswith("KONEX"):
        ex = "KONEX"
    elif str(x.get("kind") or "") not in ("보통주", "") or not code.endswith("0"):
        ex = "우선주"
    elif code.startswith("9") or x.get("secu") in ("외국주권", "주식예탁증권"):
        ex = "foreign"
    elif SPAC_RE.search(name):
        ex = "SPAC"
    elif x.get("secu") in ("투자회사", "선박투자회사") or code in FUND_CODES:
        ex = "ETF/fund"
    elif x.get("secu") in ("부동산투자회사", "인프라투융자회사") or REIT_RE.search(name) or code in INFRA_CODES:
        ex = "REIT/infra"
    elif financial(code, name, k):
        ex = "financial"
    x["excluded"] = ex
    x["in_universe"] = "Y" if not ex and mt.split(" ")[0] in ("KOSPI", "KOSDAQ") else "N"
    out.append(x)
U = pd.DataFrame(out)
cols = ["start_date", "stock_code", "corp_code", "name", "market_then", "market_basis", "listed_then", "listed_from",
        "later_listing", "still_listed_today", "delisted_on", "delist_reason", "delist_group", "excluded", "in_universe",
        "ksic", "industry_krx", "est_dt", "secu", "kind", "traded_on_date", "naver_first", "naver_last", "filed_ar_by_date"]
for c in cols:
    if c not in U.columns:
        U[c] = ""
U = U[cols].sort_values(["start_date", "stock_code"])
U.to_csv(os.path.join(STEP0, "universe.csv"), index=False)

# counts per date
cnt = []
for D in DATES:
    u = U[U.start_date == D]
    m = u[(u.listed_then == "Y") & u.market_then.str.match(r"^(KOSPI|KOSDAQ)")]
    uni = u[u.in_universe == "Y"]
    row = {"start_date": D, "listed_kospi_kosdaq_all_securities": len(m),
           "in_universe": len(uni), "universe_kospi": int((uni.market_then == "KOSPI").sum()),
           "universe_kosdaq": int(uni.market_then.str.startswith("KOSDAQ").sum()),
           "universe_no_longer_listed": int((uni.still_listed_today != "Y").sum())}
    row["universe_no_longer_listed_pct"] = round(100 * row["universe_no_longer_listed"] / max(1, len(uni)), 1)
    for g in ("merger_or_takeover", "merger", "failure_or_forced", "voluntary", "other", "unknown"):
        row[f"gone_{g}"] = int(((uni.still_listed_today != "Y") & (uni.delist_group == g)).sum())
    for e in ("우선주", "SPAC", "ETF/fund", "REIT/infra", "foreign", "financial"):
        row[f"excl_{e}"] = int((m.excluded == e).sum())
    row["konex_listed"] = int(((u.listed_then == "Y") & u.market_then.str.startswith("KONEX")).sum())
    row["movers_inferred"] = int(u.market_basis.eq("naver_bar+krx_later").sum())
    row["dart_filer_unplaced"] = int(u.market_basis.eq("dart_filer_only").sum())
    row["universe_no_ar_by_date"] = int((uni.filed_ar_by_date == "N").sum())
    row["universe_no_bar_on_date"] = int((uni.traded_on_date != "Y").sum())
    cnt.append(row)
C = pd.DataFrame(cnt)
C.to_csv(os.path.join(STEP0, "counts.csv"), index=False)
print(C.T.to_string())
