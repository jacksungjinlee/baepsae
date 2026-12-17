"""Test 02, step 1: what to pull from DART and how to read it (no DART calls here; pull.py makes them).

Plan (spec.md "Inputs, as known on the start date" and "Data checks"):
- reports: every 사업보고서 version DART received from 2015-04-01 to the last start date (2023-04-03), from list.json
  without a corp code (ten-week windows, all markets, delisted companies included). A report counts at a start date D
  when its first version was received before D (rcept_dt < D). The latest such report is L(D); when last year's report
  came late this is automatically the year before.
- per company (in the universe at one or more start dates), for every report from FY2015 up to its latest L(D):
  fnlttSinglAcntAll CFS (OFS when CFS has no data: no subsidiaries), stockTotqySttus (year-end shares);
  and alotMatter for each L(D) (주당 배당금 of the latest year). Each statement reply carries 3 years (당기, 전기, 전전기),
  so FY2015 reaches back to FY2013 (the structured API starts with the FY2015 report).
- share-count events: the repo's confirmed tables (data branch splitsKr, seeds) for companies still listed; for
  the others (delisted since, or not in the publication) DART decisions (crDecsn 감자 and 병합, fricDecsn 무상증자,
  pifricDecsn 유무상증자). 액면분할 has no structured DART endpoint; for those companies a split shows as a change of
  par value (alotMatter 주당액면가액) together with the year-end share count, which the compute step checks.
Every extracted value keeps the rcept_no (and its date) of the report version DART served, for the look-ahead check.
"""
import os, sys, csv, re, json, random, datetime as dt, collections

HERE = os.path.dirname(os.path.abspath(__file__))
STEP1 = os.path.dirname(HERE)
BRANCH = os.path.dirname(STEP1)
STEP0 = os.path.join(BRANCH, "step0")
sys.path.insert(0, BRANCH)
import fetch_data as fd           # noqa: E402  the pipeline's own statement readers (pure functions)

DATES = ["2017-04-03", "2018-04-02", "2019-04-01", "2020-04-01", "2021-04-01", "2022-04-01", "2023-04-03"]
FIRST_FY = 2015                   # structured statements start with the FY2015 report
SEED = 20261217                   # company order (random, so a part-finished pull is a fair sample)
LIST_PARAMS = {"pblntf_detail_ty": "A001", "page_count": "100"}


def list_windows():
    """(bgn_de, end_de) windows for the all-company 사업보고서 list, 2015-04-01 to the last start date. Without a corp
    code DART allows at most 3 months per search; the new windows are 2 months at most. Step 0's windows (1 January to
    the end of February, 1 March to the start date) are kept as they were, so their cached pages are reused."""
    w = [("20150401", "20150531"), ("20150601", "20150731"), ("20150801", "20150930"), ("20151001", "20151130"),
         ("20151201", "20151231"),
         ("20160101", "20160229"), ("20160301", "20160430"), ("20160501", "20160630"), ("20160701", "20160831"),
         ("20160901", "20161031"), ("20161101", "20161231")]
    for D in DATES:
        y, d = D[:4], D.replace("-", "")
        w += [(f"{y}0101", f"{y}0228")]
        if int(y) % 4 == 0:
            w += [(f"{y}0229", f"{y}0229")]           # step 0's windows skip 29 February (2020)
        w += [(f"{y}0301", d)]
        if y != DATES[-1][:4]:
            nxt = (dt.date.fromisoformat(D) + dt.timedelta(days=1)).strftime("%Y%m%d")
            w += [(nxt, f"{y}0531"), (f"{y}0601", f"{y}0731"), (f"{y}0801", f"{y}0930"), (f"{y}1001", f"{y}1130"),
                  (f"{y}1201", f"{y}1231")]
    return w


def list_params(a, b, page):
    return {"bgn_de": a, "end_de": b, **LIST_PARAMS, "page_no": str(page)}


# ── universe ───────────────────────────────────────────────────────────────────────────────────────────────────────
def repo_event_codes():
    """Stock codes the repo's share-count tables cover: the companies in the data branch publication the events were
    read from (step1/repo_codes.txt, written by repo_events.py)."""
    p = os.path.join(STEP1, "repo_codes.txt")
    return set(open(p).read().split()) if os.path.exists(p) else set()


def load_universe():
    """{corp_code: {"stock": code, "name": ..., "dates": [D...], "delisted_on": str|None, "repo_events": bool}}
    for in_universe = Y rows."""
    covered = repo_event_codes()
    out = {}
    with open(os.path.join(STEP0, "universe.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["in_universe"] != "Y":
                continue
            c = out.setdefault(r["corp_code"], {"stock": r["stock_code"], "name": r["name"], "dates": [],
                                                "delisted_on": r["delisted_on"] or None,
                                                "listed_today": r["still_listed_today"],
                                                "repo_events": r["stock_code"] in covered})
            c["dates"].append(r["start_date"])
    for c in out.values():
        c["dates"].sort()
    return out


def company_order(corps):
    order = sorted(corps)
    random.Random(SEED).shuffle(order)
    return order


# ── the report list ────────────────────────────────────────────────────────────────────────────────────────────────
PERIOD_RE = re.compile(r"\((\d{4})\.(\d{2})\)")


def report_kind(nm):
    n = nm.replace(" ", "")
    if "연장" in n:
        return "ext"            # 사업보고서제출기한연장신고서 — not a report
    if "사업보고서" not in n:
        return "other"
    if n.startswith("["):
        return "corr"           # [기재정정] [첨부정정] [첨부추가] …
    return "orig"


def parse_list_items(items):
    """list.json items -> rows (only 사업보고서 versions and extension notices)."""
    rows = []
    for x in items or []:
        nm = x.get("report_nm") or ""
        m = PERIOD_RE.search(nm)
        rows.append({"corp_code": x.get("corp_code", ""), "stock_code": (x.get("stock_code") or "").strip(),
                     "corp_name": x.get("corp_name", ""), "corp_cls_now": x.get("corp_cls", ""),
                     "report_nm": nm, "period": f"{m.group(1)}.{m.group(2)}" if m else "",
                     "kind": report_kind(nm), "rcept_no": x.get("rcept_no", ""), "rcept_dt": x.get("rcept_dt", ""),
                     "rm": x.get("rm", "")})
    return rows


def report_index(rows):
    """{corp_code: {period: {"first_dt": earliest version date, "versions": [(rcept_no, rcept_dt, kind)]}}}
    Extension notices and non-reports are left out. Versions sorted by rcept_no."""
    idx = collections.defaultdict(dict)
    for r in rows:
        if r["kind"] not in ("orig", "corr") or not r["period"]:
            continue
        p = idx[r["corp_code"]].setdefault(r["period"], {"versions": []})
        if all(v[0] != r["rcept_no"] for v in p["versions"]):
            p["versions"].append((r["rcept_no"], r["rcept_dt"], r["kind"]))
    for per in idx.values():
        for p in per.values():
            p["versions"].sort()
            p["first_dt"] = min(v[1] for v in p["versions"])
            p["has_orig"] = any(v[2] == "orig" for v in p["versions"])
    return idx


def latest_report(periods, D):
    """L(D): the latest-period report whose first version was received before D (rcept_dt < D, as YYYYMMDD).
    -> period "YYYY.MM" or None."""
    d = D.replace("-", "")
    ok = [p for p, v in periods.items() if v["first_dt"] < d]
    return max(ok) if ok else None


def plan_company(corp, info, periods):
    """What to pull for one company. -> dict with
    L: {D: period or None}, fin_years: [bsns_year...] (statements + shares), div_years: [bsns_year...]."""
    L = {D: latest_report(periods, D) for D in info["dates"]}
    years_avail = {int(p[:4]): p for p in periods}
    top = max((int(p[:4]) for p in L.values() if p), default=None)
    fin_years, div_years = [], []
    if top is not None:
        last_d = max(D for D in info["dates"] if L[D])
        d_last = last_d.replace("-", "")
        for y in range(FIRST_FY, top + 1):
            p = years_avail.get(y)
            if p and periods[p]["first_dt"] < d_last:      # received before the last start date that can use it
                fin_years.append(y)
        div_years = sorted({int(p[:4]) for p in L.values() if p and int(p[:4]) >= FIRST_FY})
    return {"L": L, "fin_years": fin_years, "div_years": div_years}


def tasks_for(corp, info, plan):
    """Ordered list of (kind, endpoint, params) for one company. CFS first; OFS is added by the puller on 013.
    Share-count decisions only for companies the repo's event tables don't cover (info["repo_events"] False)."""
    t = []
    for y in plan["div_years"]:
        t.append(("div", "alotMatter.json", {"corp_code": corp, "bsns_year": str(y), "reprt_code": "11011"}))
    for y in plan["fin_years"]:
        t.append(("fin", "fnlttSinglAcntAll.json", {"corp_code": corp, "bsns_year": str(y), "reprt_code": "11011",
                                                    "fs_div": "CFS"}))
        t.append(("shr", "stockTotqySttus.json", {"corp_code": corp, "bsns_year": str(y), "reprt_code": "11011"}))
    if not info.get("repo_events"):
        for ep in ("crDecsn.json", "fricDecsn.json", "pifricDecsn.json"):
            t.append(("evt", ep, {"corp_code": corp, "bgn_de": "20150101", "end_de": "20261216"}))
    return t


# ── reading the replies ────────────────────────────────────────────────────────────────────────────────────────────
COLS = ("thstrm_amount", "frmtrm_amount", "bfefrmtrm_amount")
NUM = fd._num


def tri(r):
    return [NUM(r.get(c)) for c in COLS]


def _sj(r):
    return (r.get("sj_div") or "").strip()


def _aid(r):
    return (r.get("account_id") or "").strip()


def _distinct(vals):
    d = {}
    for v in vals:
        if v is not None and any(x is not None for x in v):
            d.setdefault(tuple(v), v)
    return list(d.values())


def equity_tri(rows):
    bs = [r for r in rows if _sj(r) in ("BS", "")]
    for r in bs:
        if _aid(r) == "ifrs-full_Equity":
            return tri(r)
    for r in bs:
        if (r.get("account_nm") or "").replace(" ", "") == "자본총계":
            return tri(r)
    return None


def nci_bs_tri(rows):
    bs = [r for r in rows if _sj(r) == "BS"]
    c = [tri(r) for r in bs if _aid(r) == fd.NCI_BS_ID
         or (_aid(r) in fd._NO_ID and fd.acct_name(r.get("account_nm")).startswith("비지배")
             and "부채" not in fd.acct_name(r.get("account_nm")))]
    c = _distinct(c)
    return (c[0] if len(c) == 1 else None), len(c)


def owners_equity3(rows, eq, nci_bs, nci_bs_n):
    """지배기업 소유주지분 [3]: the pipeline's reader (standard code, else a name with 지배기업 + 자본), else one
    coded-free BS line named 지배…지분/자본 (지배기업 주주지분, 지배기업 소유주지분), else 자본총계 − 비지배지분 (both
    lines shown), else 자본총계 when the statements show no 비지배지분 line at all. -> ([3] | None, how)"""
    v = fd.owners_equity(rows, tri)
    if v is not None and any(x is not None for x in v):
        return v, "pipeline"
    bs = [r for r in rows if _sj(r) == "BS"]
    c = _distinct([tri(r) for r in bs if _aid(r) in fd._NO_ID and "지배" in fd.acct_name(r.get("account_nm"))
                   and "비지배" not in fd.acct_name(r.get("account_nm")) and "부채" not in fd.acct_name(r.get("account_nm"))
                   and any(w in fd.acct_name(r.get("account_nm")) for w in ("지분", "자본"))])
    if len(c) == 1:
        return c[0], "name"
    if eq is not None and nci_bs is not None:
        return [None if a is None or b is None else a - b for a, b in zip(eq, nci_bs)], "eq-nci"
    if eq is not None and nci_bs_n == 0 and not any("Noncontrolling" in _aid(r) or "비지배" in fd.acct_name(r.get("account_nm"))
                                                    for r in rows if _sj(r) in ("BS", "IS", "CIS")):
        return list(eq), "nci0"
    return None, ""


CF_DIV_IDS = ("ifrs-full_DividendsPaidClassifiedAsFinancingActivities",
              "ifrs-full_DividendsPaidClassifiedAsOperatingActivities", "ifrs-full_DividendsPaid")
CF_ISSUE_IDS = ("ifrs-full_ProceedsFromIssuingShares",)


def cf_line(rows, ids, name_ok):
    """One cash-flow line: first standard code with exactly one distinct value, else a coded-free line by name.
    -> ([3 values] | None, how)"""
    cf = [r for r in rows if _sj(r) == "CF"]
    for aid in ids:
        c = _distinct([tri(r) for r in cf if _aid(r) == aid])
        if len(c) == 1:
            return c[0], "id"
        if len(c) > 1:
            return None, "many"
    c = _distinct([tri(r) for r in cf if _aid(r) in fd._NO_ID and name_ok(fd.acct_name(r.get("account_nm")))])
    if len(c) == 1:
        return c[0], "name"
    return None, ("many" if c else None)


def _div_name(n):
    return "배당금" in n and any(w in n for w in ("지급", "지출")) and not any(w in n for w in ("수취", "수입", "수령", "미지급"))


def _issue_name(n):
    return ("유상증자" in n or "주식의발행" in n or "신주발행" in n or "주식발행" in n) and "비용" not in n \
        and "비지배" not in n


def norm_ids(rows):
    """FY2015-2017 reports use the older taxonomy prefix 'ifrs_' (ifrs_ProfitLossAttributableToOwnersOfParent); the
    pipeline's readers look for 'ifrs-full_'. Same element names, so the prefix is rewritten (copies, not in place)."""
    out = []
    for r in rows:
        a = (r.get("account_id") or "").strip()
        if a.startswith("ifrs_"):
            r = {**r, "account_id": "ifrs-full_" + a[5:], "account_id_orig": a}
        out.append(r)
    return out


def eps_common(rows):
    """EPS when the pipeline's eps_basic3 finds none: one coded-free basic EPS line named for 보통주 (not 우선주).
    -> ([3] | None, how)"""
    v = fd.eps_basic3(rows, tri)
    if v is not None:
        return v, "pipeline"
    inc = [r for r in rows if _sj(r) in ("IS", "CIS")]
    c = _distinct([tri(r) for r in inc if _aid(r) in fd._NO_ID and fd._eps_name_ok(fd.acct_name(r.get("account_nm")))
                   and "보통" in fd.acct_name(r.get("account_nm")) and "우선" not in fd.acct_name(r.get("account_nm"))])
    return (c[0], "common_name") if len(c) == 1 else (None, "")


def read_fin(reply):
    """fnlttSinglAcntAll reply -> (rows per column, note). One row per column i (0 당기, 1 전기, 2 전전기)."""
    rows = norm_ids((reply or {}).get("list") or [])
    if not rows:
        return [], "empty"
    n_old = sum(1 for r in rows if "account_id_orig" in r)
    rc = sorted({(r.get("rcept_no") or "").strip() for r in rows})
    nm = {c: next((r.get(c.replace("_amount", "_nm")) for r in rows if r.get(c.replace("_amount", "_nm"))), "")
          for c in COLS}
    ni, ni_how = fd.income_line(rows, "ni", tri)
    eq = equity_tri(rows)
    nci_bs, nci_bs_n = nci_bs_tri(rows)
    eqo, eqo_how = owners_equity3(rows, eq, nci_bs, nci_bs_n)
    eq0 = eq[0] if eq else None
    eqo0 = eqo[0] if isinstance(eqo, list) else None
    nio, nio_how = fd.owners_profit(rows, tri, ni, eq0, eqo0)
    _, pl = fd.nci_lines(rows, tri)
    pl_d = _distinct([v for v in pl if isinstance(v, list)])
    nci_pl = pl_d[0] if len(pl_d) == 1 else None
    if ni is None and nio is not None:          # the pipeline's rule: total = owners + NCI, or owners when no NCI
        if nci_pl is not None:
            ni, ni_how = fd._plus(nio, nci_pl), "parts"
        elif fd.no_nci(rows, tri, eq0, eqo0):
            ni, ni_how = list(nio), "nci0"
    eps, eps_how = eps_common(rows)
    hyb = fd.hybrid_info(rows)
    divp, divp_how = cf_line(rows, CF_DIV_IDS, _div_name)
    iss, iss_how = cf_line(rows, CF_ISSUE_IDS, _issue_name)
    cur = fd.stmt_currency(rows)
    out = []
    for i, c in enumerate(COLS):
        g = lambda v: (v[i] if isinstance(v, list) and i < len(v) else None)   # noqa: E731
        out.append({"col": i, "col_nm": (nm[c] or "").strip(), "rcept_no": ";".join(rc),
                    "ni": g(ni), "ni_how": ni_how or "", "nio": g(nio), "nio_how": nio_how or "",
                    "nci_pl": g(nci_pl), "nci_pl_lines": len(pl_d), "eqo": g(eqo), "eqo_how": eqo_how, "eq": g(eq),
                    "nci_bs": g(nci_bs), "nci_bs_lines": nci_bs_n, "eps": g(eps), "eps_how": eps_how,
                    "hyb_ok": "" if not hyb else int(bool(hyb["ok"])),
                    "hyb_eq": (hyb["eq"] if hyb and i == 0 else None),
                    "hyb_dist": (hyb["dist3"][i] if hyb and hyb.get("dist3") and i < len(hyb["dist3"]) else None),
                    "div_paid": (abs(g(divp)) if g(divp) is not None else None), "div_paid_how": divp_how or "",
                    "share_issue": g(iss), "share_issue_how": iss_how or "",
                    "cur": cur or "", "n_rows": len(rows), "old_ids": n_old})
    return out, ""


def read_div(reply):
    """alotMatter reply -> one row: 보통주 주당 현금배당금 3 years and the raw lines kept for checking."""
    rows = (reply or {}).get("list") or []
    if not rows:
        return None
    d = fd.parse_dart_dividend(rows)
    bas = d.get("bas") or {}
    rc = sorted({(r.get("rcept_no") or "").strip() for r in rows})
    raw = []
    for r in rows:
        se = (r.get("se") or "").replace(" ", "")
        if "주당" in se and ("배당" in se):
            raw.append(f"{se}|{(r.get('stock_knd') or '').strip()}|{r.get('thstrm')}|{r.get('frmtrm')}|{r.get('lwfr')}")
    sdiv = [None, None, None]
    for r in rows:
        se = (r.get("se") or "").replace(" ", "")
        knd = (r.get("stock_knd") or "").strip()
        if "주당주식배당" in se and (not knd or knd in fd.DASHES or "보통" in knd):
            sdiv = [fd._num_or_dash0(r.get(k)) for k in ("thstrm", "frmtrm", "lwfr")]
            break
    dps3 = d.get("dps3") or [None, None, None]
    return {"rcept_no": ";".join(rc), "stlm_dt": next((r.get("stlm_dt") for r in rows if r.get("stlm_dt")), ""),
            "dps0": dps3[0], "dps1": dps3[1], "dps2": dps3[2],
            "cash_total0": (bas.get("cash3") or [None] * 3)[0], "cash_total1": (bas.get("cash3") or [None] * 3)[1],
            "cash_total2": (bas.get("cash3") or [None] * 3)[2],
            "sdiv0": sdiv[0], "sdiv1": sdiv[1], "sdiv2": sdiv[2],
            "par0": (bas.get("par3") or [None] * 3)[0], "n_rows": len(rows), "lines": " ; ".join(raw)[:900]}


def read_shr(reply):
    """stockTotqySttus reply -> one row: 보통주 issued / treasury / outstanding (pipeline reader) and all lines raw."""
    rows = (reply or {}).get("list") or []
    if not rows:
        return None
    p = fd.parse_dart_shares(rows)
    rc = sorted({(r.get("rcept_no") or "").strip() for r in rows})
    raw, cm = [], None
    for r in rows:
        se = re.sub(r"\s+", "", r.get("se") or "")
        raw.append(f"{se}|{r.get('istc_totqy')}|{r.get('tesstk_co')}|{r.get('distb_stock_co')}")
        if cm is None and ("보통주" in se or "의결권있는" in se) and not any(w in se for w in fd.STK_NOT_COMMON):
            cm = r
    tot = next((r for r in rows if re.sub(r"\s+", "", r.get("se") or "").lower() in fd.STK_TOTAL
                or re.sub(r"\s+", "", r.get("se") or "").startswith("합계")), None)
    return {"rcept_no": ";".join(rc), "stlm_dt": next((r.get("stlm_dt") for r in rows if r.get("stlm_dt")), ""),
            "parse_ok": int(p is not None),
            "common_out": p["cmo"] if p else None, "common_issued": p["cmi"] if p else None,
            "other_out": p["pfo"] if p else None,
            "common_issued_raw": NUM(cm.get("istc_totqy")) if cm else None,
            "common_treasury_raw": NUM(cm.get("tesstk_co")) if cm else None,
            "common_out_raw": NUM(cm.get("distb_stock_co")) if cm else None,
            "total_issued_raw": NUM(tot.get("istc_totqy")) if tot else None,
            "total_treasury_raw": NUM(tot.get("tesstk_co")) if tot else None,
            "total_out_raw": NUM(tot.get("distb_stock_co")) if tot else None,
            "n_rows": len(rows), "lines": " ; ".join(raw)[:900]}


EVT_KEEP = {
    "crDecsn.json": ("rcept_no", "cr_mth", "cr_rt_ostk", "bfcr_tisstk_ostk", "atcr_tisstk_ostk", "cr_std",
                     "crsc_nstklstprd", "crsc_trnmsppd", "bddd"),
    "fricDecsn.json": ("rcept_no", "nstk_ostk_cnt", "nstk_ascnt_ps_ostk", "nstk_asstd", "nstk_lstprd", "bfic_tisstk_ostk",
                       "bddd"),
    "pifricDecsn.json": ("rcept_no", "fric_nstk_ostk_cnt", "fric_nstk_ascnt_ps_ostk", "fric_nstk_asstd",
                         "fric_nstk_lstprd", "piic_nstk_ostk_cnt", "piic_bfic_tisstk_ostk", "piic_ic_mthn", "bddd"),
}
def read_evt(ep, reply):
    out = []
    for x in (reply or {}).get("list") or []:
        keep = {k: x.get(k) for k in EVT_KEEP.get(ep, ()) if k in x}
        out.append({"ep": ep, "rcept_no": x.get("rcept_no", ""), "date": (x.get("rcept_no") or "")[:8],
                    "what": ep.replace(".json", ""), "fields": json.dumps(keep, ensure_ascii=False)})
    return out


# ── the repo's share-count events (read-only copies, for companies still listed) ───────────────────────────────────
def repo_events(data_json_path, seeds_dir, codes):
    """Rows (stock_code, date, kind, ratio, source, rcept_no, note) from the data branch's splitsKr (confirmed rows and
    the unresolved 'hold' days) and the seed files (주식배당 kr_sdiv_seed, hand-judged kr_hold_seed)."""
    D = json.load(open(data_json_path))
    sk = D.get("splitsKr") or {}
    out = []
    for r in sk.get("rows") or []:
        if r[0] in codes:
            out.append({"stock_code": r[0], "date": r[1], "kind": r[3], "ratio": r[2], "source": "splitsKr.rows",
                        "rcept_no": r[4] if len(r) > 4 else "", "note": json.dumps(r[6], ensure_ascii=False) if len(r) > 6 else ""})
    for h in sk.get("hold") or []:
        if h[0] in codes:
            out.append({"stock_code": h[0], "date": h[1], "kind": "hold:" + str(h[2]), "ratio": "",
                        "source": "splitsKr.hold", "rcept_no": "", "note": json.dumps(h[3:], ensure_ascii=False)})
    for fn, kind in (("kr_sdiv_seed.csv", "sdiv"), ("kr_hold_seed.csv", None)):
        p = os.path.join(seeds_dir, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            for r in csv.DictReader(l for l in f if not l.startswith("#")):
                if r.get("code") not in codes:
                    continue
                if kind == "sdiv":
                    out.append({"stock_code": r["code"], "date": r["date"], "kind": "sdiv",
                                "ratio": round(1 + float(r["x"]), 7), "source": fn, "rcept_no": r.get("rcept_no", ""),
                                "note": f"record {r.get('record_date')} list {r.get('list_date')} shares {r.get('shares_before')}->{r.get('shares_after')}"})
                else:
                    try:
                        ratio = round(float(r["shares_after"]) / float(r["shares_before"]), 7)
                    except Exception:
                        ratio = ""
                    out.append({"stock_code": r["code"], "date": r["date"], "kind": "hold_seed:" + r.get("kind", ""),
                                "ratio": ratio, "source": fn, "rcept_no": r.get("rcept_no", ""),
                                "note": f"price_date {r.get('price_date')} close {r.get('close')} base {r.get('base')}"})
    out.sort(key=lambda x: (x["stock_code"], x["date"], x["kind"]))
    return out
