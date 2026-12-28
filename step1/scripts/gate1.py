"""Test 02, step 1: which reports need DART's 증자(감자) 현황 table (irdsSttus.json), from the share-count gate of the
spec (2026-12-20 item 1, 12-21 items 1-5, 12-23 items 4-7). No DART call: the pull's values, its cached replies, and the
data branch of the day (read-only, for the refreshed event table, 12-23 item 7). No price and no outcome is read.

This is the gate check of 2026-12-20 (br02gate, run then on 638 companies) on all 2,377 companies, kept as it was:
  1. year-end 유통주식수 per report (stockTotqySttus, the pull's reader), the three DART counts that are x1,000 or
     x1,000,000 too big rescaled (12-23 item 6; the rescaled count must be within 5% of 자본금 / 액면가);
  2. one share basis: the basis events held (events_repo.csv split / merge / reduce / bonus / sdiv / fixed and the
     hold_seed rows with a ratio, the rows confirmed on today's data branch that events_repo.csv does not hold yet,
     events_dart.csv 감자 (병합) / 무상증자 / the 무상 part of 유무상증자); an event within 35 days of a year-end goes on
     the side that makes the company's yearly changes smallest;
  3. a pair of year-ends still beyond +30% / -20% is matched, in this order, by: a held event (유상 part of a
     유무상증자, 감자·소각 decision, the repo's 인적분할 / restructure / merger days); the same year's statements (a rise
     in 자본금 + 주식발행초과금 covering the new shares at par, a 유상증자 line in the cash flow, a fall in 자본금 of 5% or
     more, and the 자본변동표 line that points the same way, 12-23 item 5); other report evidence (par value change,
     cumulative 감자 / 이익소각 column, the company's own share trades, 12-23 item 7);
  4. what is left is "unmatched"; a pair the statements explain only as a 무상증자 / 주식배당 that no event table holds
     needs its exact ratio.
Targets for irdsSttus (12-23 item 4): the unmatched pairs (less the DART count errors of item 6, which a share table
cannot fix) and the 무상증자 / 주식배당 pairs without a ratio, inside the n window (year-ends L-3 to L, L the latest
report before the start date) of at least one start date. One call per company and report year (the later year-end
of the pair): that report's table lists the year's issues and decreases.
    python step1/scripts/gate1.py [--data-json PATH --data-commit SHA]   (prints the counts, writes irds_targets.csv)
"""
import os, sys, re, json, csv, math, glob, argparse, itertools, subprocess, datetime as dt, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("DART_API_KEY", "")
import dart1, s1lib as L          # noqa: E402

UP, DN = 0.30, -0.20
TOL = 35
BASIS_REPO = {"split", "merge", "reduce", "bonus", "sdiv", "fixed",
              "hold_seed:split", "hold_seed:bonus", "hold_seed:merge", "hold_seed:reduce"}
STRUCT_REPO = {"hold_seed:spin", "hold_seed:restructure", "hold_seed:unclear"}
_CLIENT = None


def client():
    global _CLIENT
    if _CLIENT is None:
        _CLIENT = dart1.Dart(transport=lambda *a: (_ for _ in ()).throw(RuntimeError("gate1 makes no call")))
    return _CLIENT


def raw(ep, params):
    p = client().cached(ep, params)
    return json.load(open(p))["reply"] if p else None


def num(x):
    if x is None:
        return None
    s = str(x).replace(",", "").strip()
    if s in ("", "-", "－", "—", "–"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def d(s):
    s = (s or "").strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s) or re.match(r"(\d{4})(\d{2})(\d{2})$", s)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = re.match(r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일", s)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


# ── inputs ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def load_inputs(data_json=None, data_commit=""):
    plan = {r["corp_code"]: r for r in csv.DictReader(open(os.path.join(L.STEP1, "plan.csv"), encoding="utf-8"))}
    ext = {}
    for p in glob.glob(os.path.join(dart1.CACHE, "ext", "*.json")):
        e = json.load(open(p))
        if e.get("done"):
            ext[e["corp"]] = e
    er = collections.defaultdict(list)
    held = set()
    for r in csv.DictReader(open(os.path.join(L.STEP1, "events_repo.csv"), encoding="utf-8")):
        er[r["stock_code"]].append(r)
        held.add((r["stock_code"], r["date"], r["kind"]))
    refreshed = []
    if data_json:
        D = json.load(open(data_json))
        codes = {p["stock_code"] for p in plan.values()}
        for r in (D.get("splitsKr") or {}).get("rows") or []:
            if r[0] in codes and (r[0], r[1], r[3]) not in held:
                row = {"stock_code": r[0], "date": r[1], "kind": r[3], "ratio": r[2],
                       "source": f"splitsKr.rows@{data_commit[:12]}", "rcept_no": r[4] if len(r) > 4 else "",
                       "note": json.dumps(r[6], ensure_ascii=False) if len(r) > 6 else ""}
                er[r[0]].append(row)
                refreshed.append(row)
    ed = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(L.STEP1, "events_dart.csv"), encoding="utf-8")):
        r["f"] = json.loads(r["fields"])
        ed[r["corp_code"]].append(r)
    return {"plan": plan, "ext": ext, "er": er, "ed": ed, "refreshed": refreshed}


def company_events(I, corp, stock):
    out = []
    for r in I["er"].get(stock, []):
        k = r["kind"]
        day = d(r["date"])
        if day is None:
            continue
        note = {}
        try:
            note = json.loads(r["note"]) if str(r["note"]).startswith("{") else {}
        except Exception:
            pass
        ratio = float(r["ratio"]) if r["ratio"] not in ("", None) else None
        if k in BASIS_REPO and ratio:
            alt = [day]
            for key in ("dr", "dl", "dx", "dShr"):
                if note.get(key) and d(note[key]):
                    alt.append(d(note[key]))
            if k == "sdiv":
                m = re.search(r"record (\S+)", r["note"] or "")
                if m and d(m.group(1)):
                    alt.append(d(m.group(1)))
            out.append({"date": day, "alt": alt, "ratio": ratio, "kind": k, "cls": "basis", "src": r["source"],
                        "rc": r["rcept_no"]})
        elif k in STRUCT_REPO or k == "hold_seed:merge":
            out.append({"date": day, "alt": [day], "ratio": ratio, "kind": k, "cls": "struct", "src": r["source"],
                        "rc": r["rcept_no"]})
        elif k.startswith("hold:"):
            out.append({"date": day, "alt": [day], "ratio": None, "kind": k, "cls": "hold", "src": r["source"], "rc": ""})
    for r in I["ed"].get(corp, []):
        f, ep = r["f"], r["ep"]
        if ep == "crDecsn.json":
            b, a = num(f.get("bfcr_tisstk_ostk")), num(f.get("atcr_tisstk_ostk"))
            day = d(f.get("cr_std")) or d(r["date"])
            mth = f.get("cr_mth") or ""
            if not (b and a is not None) or day is None:
                out.append({"date": d(r["date"]), "alt": [d(r["date"])], "ratio": None, "kind": "crDecsn(blank)",
                            "cls": "hold", "src": ep, "rc": r["rcept_no"]})
                continue
            real = any(w in mth for w in ("소각", "유상"))
            ratio = a / b if b else None
            if "변동 없음" in mth or "변동없음" in mth:
                ratio = 1.0
            out.append({"date": day, "alt": [day, d(f.get("crsc_nstklstprd")) or day], "ratio": ratio,
                        "kind": "crDecsn:" + ("소각/유상감자" if real else "감자(병합)"), "cls": "real" if real else "basis",
                        "src": ep, "rc": r["rcept_no"]})
        elif ep == "fricDecsn.json":
            x = num(f.get("nstk_ascnt_ps_ostk"))
            day = d(f.get("nstk_asstd")) or d(r["date"])
            if x:
                out.append({"date": day, "alt": [day, d(f.get("nstk_lstprd")) or day], "ratio": 1 + x,
                            "kind": "fricDecsn:무상증자", "cls": "basis", "src": ep, "rc": r["rcept_no"]})
        elif ep == "pifricDecsn.json":
            x = num(f.get("fric_nstk_ascnt_ps_ostk"))
            day = d(f.get("fric_nstk_asstd")) or d(r["date"])
            if x:
                out.append({"date": day, "alt": [day], "ratio": 1 + x, "kind": "pifricDecsn:무상 part", "cls": "basis",
                            "src": ep, "rc": r["rcept_no"]})
            n, b = num(f.get("piic_nstk_ostk_cnt")), num(f.get("piic_bfic_tisstk_ostk"))
            out.append({"date": d(r["date"]), "alt": [d(r["date"])], "ratio": (1 + n / b) if (n and b) else None,
                        "kind": "pifricDecsn:유상 part", "cls": "real", "src": ep, "rc": r["rcept_no"]})
    for e in out:
        e["alt"] = [x for x in e["alt"] if x]
    return [e for e in out if e["date"]]


def par_by_year(ext):
    p, p_old = {}, {}
    for r in ext["div"]:
        y = int(r["bsns_year"])
        rp = raw("alotMatter.json", {"corp_code": ext["corp"], "bsns_year": str(y), "reprt_code": "11011"}) or {}
        for x in rp.get("list") or []:
            se = (x.get("se") or "").replace(" ", "")
            if se.startswith("주당액면가액"):
                for k, yy in (("thstrm", y), ("frmtrm", y - 1), ("lwfr", y - 2)):
                    v = num(x.get(k))
                    if v and v > 0:
                        (p if k == "thstrm" else p_old).setdefault(yy, v)
                break
    for yy, v in p_old.items():
        p.setdefault(yy, v)
    return p


CAP_IDS = ("ifrs-full_IssuedCapital", "ifrs_IssuedCapital", "dart_ContributedEquity")
PREM_IDS = ("ifrs-full_SharePremium", "ifrs_SharePremium")
SURP_IDS = ("dart_CapitalSurplus",)


def _nm(x):
    return re.sub(r"^[ⅠⅡⅢⅣⅤ\dIVX]+[.\s]*", "", re.sub(r"\s+", "", x.get("account_nm") or ""))


def _two(x):
    return num(x.get("thstrm_amount")), num(x.get("frmtrm_amount"))


def _pick(bs, ids, names):
    for r in bs:
        if (r.get("account_id") or "").strip() in ids:
            return _two(r), r.get("account_id")
    for r in bs:
        if _nm(r) in names:
            return _two(r), "name:" + _nm(r)
    return None, ""


def bs_lines(corp, y, fs):
    rp = raw("fnlttSinglAcntAll.json", {"corp_code": corp, "bsns_year": str(y), "reprt_code": "11011", "fs_div": fs}) or {}
    rows = [x for x in (rp.get("list") or []) if x.get("sj_div") == "BS"]
    cap, cap_how = _pick(rows, CAP_IDS, ("자본금",))
    if cap is None:
        c = [_two(r) for r in rows if _nm(r) in ("보통주자본금", "우선주자본금")]
        if c:
            cap, cap_how = (sum(v[0] or 0 for v in c), sum(v[1] or 0 for v in c)), "sum:보통주+우선주자본금"
    prem, prem_how = _pick(rows, PREM_IDS, ("주식발행초과금",))
    if prem is None:
        prem, prem_how = _pick(rows, SURP_IDS, ("자본잉여금", "기타불입자본"))
        prem_how = ("surplus:" + prem_how) if prem is not None else ""
    return cap, cap_how, prem, prem_how


def year_rows(corp, ext):
    rows = {}
    for r in ext["shr"]:
        y = int(r["bsns_year"])
        o = r["common_out"] if r["parse_ok"] else (r["common_out_raw"] if r["common_out_raw"] else r["total_out_raw"])
        how = "parsed" if r["parse_ok"] else ("common_raw" if r["common_out_raw"] else ("total_raw" if r["total_out_raw"] else "none"))
        if not o or o <= 0:
            continue
        rp = raw("stockTotqySttus.json", {"corp_code": corp, "bsns_year": str(y), "reprt_code": "11011"}) or {}
        cm = tot = None
        for x in rp.get("list") or []:
            se = re.sub(r"\s+", "", x.get("se") or "")
            if tot is None and (se.startswith("합계") or se in ("총계", "계")):
                tot = x
            if cm is None and ("보통주" in se or "의결권있는" in se) and not any(w in se for w in ("우선", "종류", "전환", "상환", "없는")):
                cm = x
        src = cm or tot or {}
        rows[y] = {"y": y, "stlm": d(r["stlm_dt"]) or dt.date(y, 12, 31), "out": o, "how": how,
                   "iss": r["common_issued"] or r["common_issued_raw"] or r["total_issued_raw"],
                   "tes": r["common_treasury_raw"] or 0.0,
                   "cum_isu": num(src.get("now_to_isu_stock_totqy")), "cum_dcrs": num(src.get("now_to_dcrs_stock_totqy")) or 0.0,
                   "redc": num(src.get("redc")) or 0.0, "incnr": num(src.get("profit_incnr")) or 0.0,
                   "other_out": r["other_out"], "rescaled": ""}
    return rows


def rescale_unit_errors(corp, rows, fs_of, par):
    """12-23 item 6: a year-end count x1,000 or x1,000,000 its neighbours is divided by that factor; the result must be
    within 5% of 자본금 / 액면가 (same report), else that year has no share count (dropped, listed)."""
    ys = sorted(rows)
    out = []
    for i, y in enumerate(ys):
        nb = [rows[ys[j]]["out"] for j in (i - 1, i + 1) if 0 <= j < len(ys)]
        if not nb:
            continue
        for fac in (1e6, 1e3):
            if all(0.5 < (rows[y]["out"] / fac) / n < 2.0 for n in nb):
                new = rows[y]["out"] / fac
                cap = None
                fs = fs_of.get((corp, y))
                if fs:
                    c, _, _, _ = bs_lines(corp, y, fs)
                    cap = c[0] if c else None
                pv = par.get(y)
                chk = (cap / pv) if (cap and pv) else None
                ok = chk is not None and abs(new / chk - 1) <= 0.05
                out.append({"corp_code": corp, "year": y, "count": rows[y]["out"], "factor": fac, "rescaled": new,
                            "cap_over_par": chk, "check": "ok" if ok else ("no 자본금 / 액면가" if chk is None else "over 5%")})
                if ok:
                    rows[y]["out"] = new
                    rows[y]["rescaled"] = f"/{fac:.0e}"
                else:
                    rows[y]["drop"] = True
                break
    for y in [y for y in ys if rows[y].get("drop")]:
        del rows[y]
    return out


def assign(evs, ys, rows):
    bounds = [rows[y]["stlm"] for y in ys]
    fixed, edge = collections.defaultdict(list), []
    for e in evs:
        if e["cls"] != "basis" or not e["ratio"]:
            continue
        ds = e["alt"]
        idx = set()
        for x in ds:
            for i in range(len(bounds) - 1):
                if bounds[i] - dt.timedelta(days=TOL) < x <= bounds[i + 1] + dt.timedelta(days=TOL):
                    idx.add(i)
        if not idx:
            continue
        strict = {i for x in ds for i in range(len(bounds) - 1) if bounds[i] < x <= bounds[i + 1]}
        near = any(abs((x - b).days) <= TOL for x in ds for b in bounds)
        if len(strict) == 1 and not near:
            fixed[next(iter(strict))].append(e)
        else:
            edge.append((e, sorted(idx | strict) + ([None] if not strict else [])))
    best, best_s = None, None
    if len(edge) > 12:                       # guard: never enumerate more than 3^12 assignments
        edge = edge[:12]
    for choice in itertools.product(*[opts for _, opts in edge]):
        a = collections.defaultdict(list, {k: list(v) for k, v in fixed.items()})
        for (e, _), i in zip(edge, choice):
            if i is not None:
                a[i].append(e)
        s = 0.0
        for i in range(len(ys) - 1):
            f = 1.0
            for e in a[i]:
                f *= e["ratio"]
            s += abs(math.log(rows[ys[i + 1]]["out"] / (rows[ys[i]]["out"] * f)))
        if best_s is None or s < best_s - 1e-12:
            best, best_s = a, s
    return best if best is not None else fixed


def pairs_for(I, corp, ext, unit_log):
    pl = I["plan"][corp]
    stock = pl["stock_code"]
    fs_of = {(corp, int(r["bsns_year"])): r["fs"] for r in ext["fin"] if r["col"] == 0}
    par = par_by_year(ext)
    rows = year_rows(corp, ext)
    unit_log += rescale_unit_errors(corp, rows, fs_of, par)
    evs = company_events(I, corp, stock)
    fin = {int(r["fy"]): r for r in ext["fin"] if r["col"] == 0}
    ys = sorted(rows)
    A = assign(evs, ys, rows)
    out = []
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        r0, r1 = rows[a], rows[b]
        raw_chg = r1["out"] / r0["out"] - 1
        f = 1.0
        for e in A.get(i, []):
            f *= e["ratio"]
        adj = r1["out"] / (r0["out"] * f) - 1

        def win(e):
            return any((r0["stlm"] - dt.timedelta(days=TOL)) < x <= (r1["stlm"] + dt.timedelta(days=TOL)) for x in e["alt"])
        real = [e for e in evs if e["cls"] == "real" and win(e)]
        struct = [e for e in evs if e["cls"] == "struct" and win(e)]
        hold = [e for e in evs if e["cls"] == "hold" and win(e)]
        pk = par[a] / par[b] if (a in par and b in par and par[a] and par[b]) else None
        fy = fin.get(b) or {}
        dci = (r1["cum_isu"] - r0["cum_isu"]) if (r1["cum_isu"] is not None and r0["cum_isu"] is not None) else None
        out.append({"corp_code": corp, "stock_code": stock, "name": pl["name"], "y0": a, "y1": b,
                    "out0": r0["out"], "out1": r1["out"], "rescaled": (r0["rescaled"] + " " + r1["rescaled"]).strip(),
                    "raw_chg": raw_chg, "basis_factor": f,
                    "basis_events": "; ".join(f"{e['date']} {e['kind']} x{e['ratio']:.4g} ({e['src']})" for e in A.get(i, [])),
                    "adj_chg": adj, "adj_flag": int(adj > UP or adj < DN),
                    "real_events": "; ".join(f"{e['date']} {e['kind']}" for e in real),
                    "struct_events": "; ".join(f"{e['date']} {e['kind']}" for e in struct),
                    "hold_days": "; ".join(f"{e['date']} {e['kind']}" for e in hold),
                    "par0": par.get(a, ""), "par1": par.get(b, ""), "par_ratio": pk,
                    "iss0": r0["iss"], "iss1": r1["iss"], "tes0": r0["tes"], "tes1": r1["tes"],
                    "d_cum_issued": dci, "d_cum_decreased": r1["cum_dcrs"] - r0["cum_dcrs"],
                    "d_redc": r1["redc"] - r0["redc"], "d_incnr": r1["incnr"] - r0["incnr"],
                    "cf_share_issue_won": fy.get("share_issue"), "other_out0": r0["other_out"],
                    "other_out1": r1["other_out"], "fs1": fs_of.get((corp, b)), "fs0": fs_of.get((corp, a))})
    return out


def band(x):
    return DN <= x <= UP


def tier(p):
    iss0, iss1, f = p["iss0"] or None, p["iss1"] or None, p["basis_factor"]
    iss_adj = (iss1 / (iss0 * f) - 1) if (iss0 and iss1) else None
    out_adj = p["adj_chg"]
    r_ = 1 + out_adj
    if r_ > 500 or r_ < 1 / 500:
        return "T4 DART unit error", f"x{r_:.3g}", iss_adj
    if p["real_events"]:
        return "T1 event table (events_dart 유상 part / 감자·소각 decision)", p["real_events"], iss_adj
    if p["struct_events"]:
        return "T1 event table (repo hold_seed: 인적분할 / restructure / merge day)", p["struct_events"], iss_adj
    if p["hold_days"]:
        return "T2 repo hold day", p["hold_days"], iss_adj
    dci, ddc, par_r = p["d_cum_issued"], p["d_cum_decreased"], p["par_ratio"]
    if par_r and abs(math.log(par_r)) > 0.05 and abs(math.log((1 + out_adj) / par_r)) < 0.15:
        return "T3 par value change", f"par {p['par0']}->{p['par1']}", iss_adj
    if iss_adj is not None and band(iss_adj) and not band(out_adj):
        return "T3 treasury shares", f"issued {iss_adj:+.1%}", iss_adj
    if out_adj > 0 and dci is not None and dci > 0:
        return "T3 cumulative issued", f"d_cum_issued {dci:,.0f}", iss_adj
    if out_adj < 0 and (p["d_redc"] > 0 or p["d_incnr"] > 0 or (ddc and ddc > 0)):
        return "T3 cumulative decrease", f"d_dcrs {ddc:,.0f}", iss_adj
    if (p["other_out0"] or 0) > 0 and (p["other_out1"] or 0) < (p["other_out0"] or 0) and out_adj > 0:
        return "T3 other classes converted", "", iss_adj
    return "T4 nothing held explains it", "", iss_adj


def sce_kind(name):
    n = re.sub(r"\s+", "", name)
    if any(k in n for k in ("기초", "기말", "합계", "소계", "총포괄", "당기순", "포괄손익", "배당금", "현금배당", "연차배당", "중간배당")):
        return None
    if "종속" in n and "증자" in n:
        return None
    if "무상감자" in n or "감자" in n:
        return "감자"
    if "병합" in n and "합병" not in n.replace("병합", "", 1) and "주식병합" in n:
        return "병합/분할(basis)"
    if "주식분할" in n or "액면분할" in n:
        return "병합/분할(basis)"
    if "소각" in n:
        return "소각"
    if "무상증자" in n or "주식배당" in n or "준비금의자본전입" in n or "자본전입" in n:
        return "무상증자/주식배당"
    if "분할합병" in n or "합병" in n or "사업결합" in n:
        return "합병/사업결합"
    if "분할" in n:
        return "분할"
    if any(k in n for k in ("유상증자", "지분의발행", "주식의발행", "신주발행", "보통주발행", "우선주발행", "주식발행", "출자전환",
                            "현물출자", "제3자배정", "신주청약", "출자")):
        return "유상증자"
    if any(k in n for k in ("전환", "행사", "청구", "신주인수권")):
        return "전환/행사"
    return "기타"


def _cap_col(det):
    last = re.sub(r"\s*\[member\]\s*$", "", (det or "").split("|")[-1]).strip().replace(" ", "")
    return last in ("자본금", "보통주자본금", "우선주자본금", "납입자본")


def sce(corp, y, fs):
    if not fs:
        return None
    rp = raw("fnlttSinglAcntAll.json", {"corp_code": corp, "bsns_year": str(y), "reprt_code": "11011", "fs_div": fs}) or {}
    rows = [x for x in (rp.get("list") or []) if x.get("sj_div") == "SCE"]
    if not rows:
        return None
    mv = collections.Counter()
    open_ = None
    for x in rows:
        if not _cap_col(x.get("account_detail")):
            continue
        a = num(x.get("thstrm_amount"))
        nm = re.sub(r"\s+", "", x.get("account_nm") or "")
        if "기초" in nm and a is not None:
            open_ = (open_ or 0) + a
            continue
        if "기말" in nm:
            continue
        k = sce_kind(x.get("account_nm") or "")
        if k and a:
            mv[k] += a
    return {"mv": dict(mv), "open": open_}


def layer(p):
    """-> (final layer, details) for one flagged pair (stmt.py + sce.py + final.py of 2026-12-20)."""
    t, why, iss_adj = tier(p)
    corp, y0, y1 = p["corp_code"], p["y0"], p["y1"]
    cap = prem = None
    if p["fs1"]:
        cap, _, prem, _ = bs_lines(corp, y1, p["fs1"])
    cap1, cap0 = (cap or (None, None))
    prem1, prem0 = (prem or (None, None))
    if (cap0 is None or cap1 is None) and p["fs0"]:
        c0, _, p0, _ = bs_lines(corp, y0, p["fs0"])
        if c0 and cap0 is None:
            cap0 = c0[0]
        if p0 and prem0 is None:
            prem0 = p0[0]
    cash = p["cf_share_issue_won"] if isinstance(p["cf_share_issue_won"], (int, float)) else 0
    up = p["adj_chg"] > 0
    have = cap0 is not None and cap1 is not None
    dcap = (cap1 - cap0) if have else None
    dsum = (cap1 + prem1 - cap0 - prem0) if (have and prem0 is not None and prem1 is not None) else None
    mat, bonus_like = "", False
    if up:
        if have and dcap > 0 and dsum is not None and dsum >= 0.9 * dcap:
            mat = "자본금 + 주식발행초과금 rise"
        elif cash and cash > 0 and (dcap is None or dcap <= 0 or cash >= 0.9 * dcap):
            mat = "유상증자 line in cash flow"
        if not mat and have and dcap > 0 and dsum is not None and abs(dsum) <= 0.2 * dcap:
            bonus_like = True
    elif have and cap0 and cap1 < 0.95 * cap0:
        mat = "자본금 fall (5% or more)"
    other = ""
    if "par value" in t:
        other = "par value change"
    elif "cumulative decrease" in t:
        other = "cumulative 감자 / 이익소각"
    elif "treasury" in t:
        other = "treasury column (12-23 item 7)"
    if t.startswith("T1"):
        lay = "1"
    elif "unit error" in t:
        lay = "3u"
    elif mat:
        lay = "2"
    elif other:
        lay = "2b"
    elif bonus_like:
        lay = "2c"
    else:
        lay = "3"
    s = sce(corp, y1, p["fs1"])
    r = 1 + p["adj_chg"]
    res, bonus_fac = "", None
    if s is None:
        res = "no SCE"
    else:
        mv = s["mv"]
        base = s["open"] or cap0
        b = mv.get("무상증자/주식배당", 0)
        realv = mv.get("유상증자", 0) + mv.get("전환/행사", 0)
        mg = mv.get("합병/사업결합", 0)
        dn = mv.get("감자", 0) + mv.get("소각", 0) + mv.get("분할", 0) + mv.get("병합/분할(basis)", 0)
        rest_lo = rest_hi = None
        if base and b > 0:
            hi = 1 + b / base
            lo = 1 + b / (base + max(realv + mg, 0))
            bonus_fac = (lo, hi)
            rest_lo, rest_hi = r / hi - 1, r / lo - 1
        if up:
            if b > 0 and -0.20 <= rest_hi and rest_lo <= 0.30 and not (realv > 0 or mg > 0):
                res = "basis: 무상증자/주식배당 explains it"
            elif b > 0 and (realv > 0 or mg > 0):
                res = "mixed" if (rest_lo > 0.30 or rest_hi > 0.30) else "basis: 무상증자/주식배당 explains it; a small real issue too"
            elif b > 0:
                res = "basis: 무상증자 line, but it does not explain the size"
            elif mg > 0:
                res = "real: 합병/사업결합 line"
            elif realv > 0:
                res = "real: 유상증자 / 전환 / 행사 line"
            else:
                res = "no 자본금-raising line"
        else:
            if mv.get("병합/분할(basis)", 0) < 0 or (mv.get("감자", 0) < 0 and not mv.get("소각")):
                res = "decrease: 감자 / 병합 line"
            elif dn < 0:
                res = "decrease: 소각 / 분할 line"
            else:
                res = "no 자본금-reducing line"
    if lay == "1":
        fin = "1 held event table"
    elif lay == "3u":
        fin = "3 unmatched: DART count error"
    elif res.startswith("real: 유상"):
        fin = "2 statements: real issue (자본변동표)"
    elif res.startswith("real: 합병"):
        fin = "2 statements: merger / 사업결합 (rule 2)"
    elif res.startswith("basis: 무상증자/주식배당 explains"):
        fin = "2 statements: 무상증자 / 주식배당 (basis, needs a ratio)"
    elif res.startswith("mixed"):
        fin = "2 statements: 무상증자 + real issue (needs the 무상 ratio)"
    elif res.startswith("decrease"):
        fin = "2 statements: 감자 / 병합 / 소각 / 분할 line"
    elif lay == "2":
        fin = "2 statements: balance sheet only"
    elif lay == "2c":
        fin = "2 statements: balance sheet only, 무상증자 signature (basis, needs a ratio)"
    elif lay == "2b":
        fin = "2b other report evidence"
    else:
        fin = "3 unmatched"
    return fin, {"tier": t, "why": why, "stmt_match": mat, "other_evidence": other, "sce": res,
                 "sce_mv": json.dumps(s["mv"], ensure_ascii=False) if s else "", "bonus_fac": bonus_fac,
                 "cap0": cap0, "cap1": cap1, "prem0": prem0, "prem1": prem1}


def needs_ratio(fin):
    return "needs a ratio" in fin or "needs the 무상 ratio" in fin


def run(data_json=None, data_commit="", write=True):
    I = load_inputs(data_json, data_commit)
    unit_log, flagged = [], []
    n_pairs = 0
    for corp, ext in sorted(I["ext"].items()):
        for p in pairs_for(I, corp, ext, unit_log):
            n_pairs += 1
            if p["adj_flag"]:
                fin, det = layer(p)
                flagged.append({**p, **det, "final": fin})
    # windows: year-ends L-3 .. L at each start date the company is in
    fl = collections.defaultdict(list)
    for q in flagged:
        fl[q["corp_code"]].append(q)
    tab = collections.OrderedDict((D[:4], collections.Counter()) for D in L.DATES)
    in_window = set()
    for corp in I["ext"]:
        p = I["plan"][corp]
        Lr = dict(x.split(":") for x in p["latest_report"].split())
        for D in p["dates"].split():
            Ld = Lr.get(D)
            tab[D]["company-dates"] += 1
            if not Ld or Ld == "-":
                continue
            Ly = int(Ld[:4])
            inside = [q for q in fl.get(corp, []) if q["y0"] >= Ly - 3 and q["y1"] <= Ly]
            if inside:
                tab[D]["touched"] += 1
            if any(q["final"].startswith("3") for q in inside):
                tab[D]["unmatched"] += 1
            if any(q["final"].startswith("3") and "count error" not in q["final"] for q in inside):
                tab[D]["unmatched, less count errors"] += 1
            if any(needs_ratio(q["final"]) for q in inside):
                tab[D]["무상증자 without a ratio"] += 1
            for q in inside:
                in_window.add((q["corp_code"], q["y0"], q["y1"]))
    targets = []
    for q in flagged:
        if (q["corp_code"], q["y0"], q["y1"]) not in in_window:
            continue
        why = ""
        if q["final"].startswith("3") and "count error" not in q["final"]:
            why = "unmatched"
        elif needs_ratio(q["final"]):
            why = "무상증자 / 주식배당 ratio"
        if why:
            targets.append({**q, "target": why, "report_year": q["y1"]})
    calls = sorted({(t["corp_code"], t["report_year"]) for t in targets})
    res = {"companies": len(I["ext"]), "pairs": n_pairs, "flagged": len(flagged),
           "by_final": dict(collections.Counter(q["final"] for q in flagged)),
           "targets": len(targets), "target_companies": len({t["corp_code"] for t in targets}),
           "by_target": dict(collections.Counter(t["target"] for t in targets)),
           "calls": len(calls), "unit_errors": unit_log, "refreshed_rows": len(I["refreshed"]),
           "per_date": {D: dict(c) for D, c in tab.items()}, "data_commit": data_commit[:12]}
    if write:
        cols = ["corp_code", "stock_code", "name", "report_year", "target", "y0", "y1", "out0", "out1", "rescaled",
                "raw_chg", "basis_factor", "basis_events", "adj_chg", "final", "tier", "why", "sce", "sce_mv", "bonus_fac",
                "stmt_match", "other_evidence", "cap0", "cap1", "prem0", "prem1", "cf_share_issue_won", "real_events",
                "struct_events", "hold_days", "par0", "par1", "d_cum_issued", "d_cum_decreased"]
        rows = []
        for t in sorted(targets, key=lambda x: (x["corp_code"], x["y1"])):
            r = {k: t.get(k) for k in cols}
            for k in ("raw_chg", "adj_chg", "basis_factor"):
                r[k] = round(r[k], 6) if isinstance(r[k], float) else r[k]
            r["bonus_fac"] = json.dumps([round(x, 4) for x in t["bonus_fac"]]) if t.get("bonus_fac") else ""
            r["data_commit"] = data_commit[:12]
            rows.append(r)
        from pull import write_csv
        write_csv(os.path.join(L.STEP1, "irds_targets.csv"), rows)
    return res, calls, targets


def data_branch_json(out_dir):
    """Copy today's data branch data.json to a folder outside the branch (read-only). -> (path, commit) or (None, '')."""
    try:
        sha = subprocess.run(["git", "-C", L.BRANCH, "rev-parse", "origin/data"], capture_output=True, text=True,
                             timeout=60).stdout.strip()
        if not sha:
            return None, ""
        os.makedirs(out_dir, exist_ok=True)
        p = os.path.join(out_dir, f"data_{sha[:12]}.json")
        if not os.path.exists(p):
            r = subprocess.run(["git", "-C", L.BRANCH, "show", f"{sha}:data.json"], capture_output=True, timeout=300)
            if r.returncode:
                return None, ""
            open(p + ".tmp", "wb").write(r.stdout)
            os.replace(p + ".tmp", p)
        return p, sha
    except Exception:
        return None, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-json")
    ap.add_argument("--data-commit", default="")
    ap.add_argument("--no-refresh", action="store_true")
    a = ap.parse_args()
    dj, sha = a.data_json, a.data_commit
    if not dj and not a.no_refresh:
        dj, sha = data_branch_json(os.path.join(dart1.CACHE, "databranch"))
    res, calls, _ = run(dj, sha)
    print(json.dumps({k: v for k, v in res.items() if k != "unit_errors"}, ensure_ascii=False, indent=1))
    print("unit errors:", json.dumps(res["unit_errors"], ensure_ascii=False, default=str))
    print("irdsSttus calls:", len(calls))


if __name__ == "__main__":
    main()
