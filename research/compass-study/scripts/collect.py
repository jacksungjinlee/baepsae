"""Parts b and c: DART reads for the 200-company sample. Resumable: every reply is cached under raw/, per-company
results under res/. Usage: python collect.py PHASE [PHASE...]  (phases: list fin div shr cb e004 det doc)."""
import json, os, re, sys, time, datetime as dt
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(S, "scripts"))
sys.path.insert(0, os.path.join(os.path.dirname(S), "wt_compass"))
from dartc import Dart, Stop
import fetch_data as fd

TODAY = dt.date(2026, 12, 16)
END = "20261216"
d = Dart()
sample = json.load(open(os.path.join(S, "sample.json")))["sample"]
RES = os.path.join(S, os.environ.get("COLLECT_RES", "res"))


def load(t):
    p = os.path.join(RES, f"{t}.json")
    return json.load(open(p)) if os.path.exists(p) else {}


def save(t, r):
    json.dump(r, open(os.path.join(RES, f"{t}.json"), "w"), ensure_ascii=False, indent=1)


def tri(r):
    return [fd._num(r.get("thstrm_amount")), fd._num(r.get("frmtrm_amount")), fd._num(r.get("bfefrmtrm_amount"))]


def norm(rows):
    for r in rows:
        aid = (r.get("account_id") or "").strip()
        if aid.startswith("ifrs_"):
            r["account_id"] = "ifrs-full_" + aid[5:]     # older filings use the ifrs_ prefix (taxonomy before 2019)
    return rows


def fy_of(name):
    m = re.search(r"\((\d{4})\.(\d{2})\)", name or "")
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def phase_list(c, r):
    j = d.get("list.json", {"corp_code": c["corp_code"], "bgn_de": "19990101", "end_de": END, "pblntf_detail_ty": "A001",
                            "last_reprt_at": "Y", "page_count": "100"})
    items = (j or {}).get("list") or []
    fys = {}
    for it in items:
        y, m = fy_of(it.get("report_nm"))
        if y:
            fys.setdefault(str(y), {"m": m, "rc": it.get("rcept_no"), "nm": it.get("report_nm")})
    r["list"] = {"st": (j or {}).get("status"), "n": len(items), "total": (j or {}).get("total_count"), "fys": fys}


def reports_for(A):
    """Annual reports to read for the fin/div fields: from 2022 down by 3 while >= first year, plus the first year itself
    (each report carries three years; 2023-2025 come from corp.json / data.json, the pipeline's own read of the 2025 report)."""
    yrs = sorted(y for y in A if 2015 <= y <= 2022)
    if not yrs:
        return []
    e = yrs[0]
    R, r = [], 2022
    while r >= e:
        pick = r if r in A else next((y for y in (r - 1, r + 1) if y in A and e <= y <= 2022), None)
        if pick and pick not in R:
            R.append(pick)
        r -= 3
    if min(R) > e:
        R.append(e)
    return sorted(R)


def parse_fin(rows, fs):
    rows = norm(rows)
    ni, how = fd.income_line(rows, "ni", tri)
    eq = next((fd._num(x.get("thstrm_amount")) for x in rows if (x.get("account_nm") or "").replace(" ", "") == "자본총계"), None)
    nio, nhow = (None, None)
    if fs == "CFS":
        eqo = fd.owners_equity(rows, lambda x: fd._num(x.get("thstrm_amount")))
        nio, nhow = fd.owners_profit(rows, tri, ni, eq, eqo)
    eps = [fd.eps_reported(rows, (lambda col: (lambda x: fd._num(x.get(col))))(col))
           for col in ("thstrm_amount", "frmtrm_amount", "bfefrmtrm_amount")]
    return {"ni": ni, "nhow": how, "nio": nio, "niohow": nhow, "eps": eps}


def phase_fin(c, r):
    A = {int(y) for y in r["list"]["fys"]}
    r.setdefault("fin", {})
    for y in reports_for(A):
        if str(y) in r["fin"]:
            continue
        out = {"st": None}
        for fs in ("CFS", "OFS"):
            j = d.get("fnlttSinglAcntAll.json", {"corp_code": c["corp_code"], "bsns_year": str(y), "reprt_code": "11011", "fs_div": fs})
            st = (j or {}).get("status")
            out["st_" + fs] = st
            if st == "000":
                out.update(parse_fin(j.get("list") or [], fs), st="000", fs=fs)
                break
        r["fin"][str(y)] = out


def phase_div(c, r):
    A = {int(y) for y in r["list"]["fys"]}
    r.setdefault("div", {})
    for y in reports_for(A):
        if str(y) in r["div"]:
            continue
        j = d.get("alotMatter.json", {"corp_code": c["corp_code"], "bsns_year": str(y), "reprt_code": "11011"})
        st = (j or {}).get("status")
        out = {"st": st}
        if st == "000":
            p = fd.parse_dart_dividend(j.get("list") or [])
            out["dps3"] = p.get("dps3")
            out["rows"] = len(j.get("list") or [])
        r["div"][str(y)] = out


def shr_read(c, y):
    j = d.get("stockTotqySttus.json", {"corp_code": c["corp_code"], "bsns_year": str(y), "reprt_code": "11011"})
    st = (j or {}).get("status")
    out = {"st": st}
    if st == "000":
        rows = j.get("list") or []
        out["rows"] = len(rows)
        out["nonempty"] = any(fd._num(x.get("istc_totqy")) or fd._num(x.get("distb_stock_co")) for x in rows)
        out["p"] = fd.parse_dart_shares(rows)
        out["stlm"] = next((x.get("stlm_dt") for x in rows if x.get("stlm_dt")), None)
    return out


def phase_shr(c, r):
    A = sorted(int(y) for y in r["list"]["fys"] if 2015 <= int(y) <= 2025)
    r.setdefault("shr", {})
    if not A:
        return
    steps = 0
    found = None
    for y in A:                     # earliest first; step forward only while the table is missing or blank
        if y > 2019 or steps >= 4:
            break
        if str(y) not in r["shr"]:
            r["shr"][str(y)] = shr_read(c, y)
        steps += 1
        o = r["shr"][str(y)]
        if o.get("nonempty"):
            found = y
            break
    for y in (2020, 2025):          # continuity check and the latest year
        if y in A and str(y) not in r["shr"]:
            r["shr"][str(y)] = shr_read(c, y)
    if found is None:               # nothing up to 2019: try every other year from 2021 up to find the first
        for y in (2021, 2023):
            if y in A and str(y) not in r["shr"] and not r["shr"].get("2020", {}).get("nonempty"):
                r["shr"][str(y)] = shr_read(c, y)


def ddate(s):
    m = re.search(r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})", s or "")
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def phase_cb(c, r):
    r.setdefault("c", {})
    for kind, ep in (("cb", "cvbdIsDecsn.json"), ("bw", "bdwtIsDecsn.json"), ("eb", "exbdIsDecsn.json")):
        if kind in r["c"]:
            continue
        j = d.get(ep, {"corp_code": c["corp_code"], "bgn_de": "20150101", "end_de": END})
        r["c"][kind] = {"st": (j or {}).get("status"), "rows": (j or {}).get("list") or []}


def phase_e004(c, r):
    r.setdefault("c", {})
    if "e004" in r["c"]:
        return
    items, page, st, total = [], 1, None, None
    while True:
        j = d.get("list.json", {"corp_code": c["corp_code"], "bgn_de": "20150101", "end_de": END, "pblntf_detail_ty": "E004",
                                "page_count": "100", "page_no": str(page)})
        st, total = (j or {}).get("status"), (j or {}).get("total_count")
        items += (j or {}).get("list") or []
        if st != "000" or page >= int((j or {}).get("total_page") or 1):
            break
        page += 1
    r["c"]["e004"] = {"st": st, "n": len(items), "total": total, "dates": sorted(x.get("rcept_dt") for x in items)}


PHASES = {"list": phase_list, "fin": phase_fin, "div": phase_div, "shr": phase_shr, "cb": phase_cb, "e004": phase_e004}

if __name__ == "__main__":
    t0 = time.time()
    for ph in sys.argv[1:]:
        n0 = d.st["total"]
        try:
            for i, c in enumerate(sample):
                r = load(c["t"])
                r.update({k: c[k] for k in ("t", "nk", "grp", "corp_code")})
                if ph != "list" and "list" not in r:
                    continue
                PHASES[ph](c, r)
                save(c["t"], r)
                if i % 25 == 0:
                    print(f"{ph} {i}/{len(sample)} calls so far {d.st['total']} ({time.time() - t0:.0f}s)", flush=True)
        except Stop as e:
            print("STOPPED:", e, "calls", d.st["total"], flush=True)
            sys.exit(2)
        print(f"== phase {ph} done: {d.st['total'] - n0} calls (total {d.st['total']}) {time.time() - t0:.0f}s", flush=True)
    print(json.dumps(d.st, ensure_ascii=False))
