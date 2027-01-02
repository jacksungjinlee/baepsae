"""Test 02, step 2, stage A: the inputs as known on each start date (spec.md "Inputs", "Data checks", "Measures", and
the "Changes before results" of 12-20, 12-21, 12-23 and 12-30). Research only.

No DART call: every DART value comes from step 1's files and its cache, read through gate1's client, whose transport
raises on any call. No price after a start date is read: naver_close(code, D) reads the Naver bars line by line and
stops at the first bar dated after D, and returns only the bar dated D.

Stage A computes no outcome. It does not read step1/delisting_classes.csv or any price after a start date.
"""
import os, sys, csv, re, json, math, collections, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
STEP2 = os.path.dirname(HERE)
BRANCH = os.path.dirname(STEP2)
STEP1 = os.path.join(BRANCH, "step1")
STEP0 = os.path.join(BRANCH, "step0")
sys.path.insert(0, os.path.join(STEP1, "scripts"))
os.environ.setdefault("DART_API_KEY", "")           # no call is made; gate1's client refuses every call
import s1lib as L                                   # noqa: E402
import gate1                                        # noqa: E402
import dart1                                        # noqa: E402
import functools                                    # noqa: E402

# memo for the small cached replies and the statement lines gate1 reads many times (read-only cache files)
_raw0 = gate1.raw
_SMALL = ("alotMatter.json", "stockTotqySttus.json")


@functools.lru_cache(maxsize=None)
def _raw_small(ep, key):
    return _raw0(ep, dict(key))


def _raw(ep, params):
    if ep in _SMALL:
        return _raw_small(ep, tuple(sorted(params.items())))
    return _raw0(ep, params)


gate1.raw = _raw
gate1.bs_lines = functools.lru_cache(maxsize=None)(gate1.bs_lines)
gate1.sce = functools.lru_cache(maxsize=None)(gate1.sce)

SCRATCH = dart1.SCRATCH
NAVER = os.path.join(SCRATCH, "br02", "naver")
DATA_JSON = os.path.join(dart1.CACHE, "databranch", "data_18007ffd173a.json")   # the gate's refreshed event table
DATA_COMMIT = "18007ffd173a"
DATES = L.DATES
R = 0.08
UP, DN = gate1.UP, gate1.DN
SUM_TOL_REL, SUM_TOL_ABS = 0.01, 1e8                # 1% of 연결 순이익 and 1억원 (spec "Data checks")
EPS_FACTOR = 3.0
BONUS_KINDS = ("bonus", "sdiv", "fricDecsn:무상증자", "pifricDecsn:무상 part", "hold_seed:bonus", "irds:무상증자",
               "irds:주식배당", "stmt:무상증자")


def per_end(p):
    """'YYYY.MM' -> last day of that month"""
    y, m = int(p[:4]), int(p[5:7])
    nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
    return nxt - dt.timedelta(days=1)


def months(p):
    return int(p[:4]) * 12 + int(p[5:7])


def shift(p, k):
    """period p moved by k months"""
    m = months(p) + k - 1
    return f"{m // 12}.{m % 12 + 1:02d}"


def fnum(x):
    if x in (None, ""):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def rows(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


# ── inputs ─────────────────────────────────────────────────────────────────────────────────────────────────────────
class Inputs:
    def __init__(self):
        self.univ = collections.defaultdict(list)          # D -> [universe row]
        for r in rows(os.path.join(STEP0, "universe.csv")):
            if r["in_universe"] == "Y":
                self.univ[r["start_date"]].append(r)
        self.plan = {r["corp_code"]: r for r in rows(os.path.join(STEP1, "plan.csv"))}
        self.Lr = {c: dict(x.split(":") for x in p["latest_report"].split()) for c, p in self.plan.items()}
        rep = rows(os.path.join(STEP1, "reports.csv"))
        self.ridx = L.report_index(rep)                    # corp -> period -> {first_dt, versions}
        self.P = {c: sorted(v) for c, v in self.ridx.items()}
        self.fin = {}                                      # (corp, period) -> {"fs", "served_dt", "cols": {col: row}}
        for r in rows(os.path.join(STEP1, "fin.csv")):
            e = self.fin.setdefault((r["corp_code"], r["period"]), {"fs": r["fs"], "bsns_year": r["bsns_year"],
                                                                   "served": (r["served_rcept_no"] or "").split(";")[0],
                                                                   "served_dt": r["served_dt"], "cols": {}})
            e["cols"][int(r["col"])] = r
        self.asof = {}                                     # (corp, period, version) -> {"status", "cols"}
        for r in rows(os.path.join(STEP1, "fin_asof.csv")):
            k = (r["corp_code"], r["period"], r["version_rcept_no"])
            e = self.asof.setdefault(k, {"status": None, "cols": {}, "read_rc": r["read_rcept_no"],
                                         "read_dt": r["read_rcept_dt"], "known_at": r["known_at"]})
            if r["fs"] == "" or r["fs"] == r["fs_used_by_pull"]:
                e["status"] = r["status"]
                if r["col"] != "":
                    e["cols"][int(r["col"])] = r
        # which version each usable report is read in at each start date: reread.plan_job1, the rule the re-read used
        import reread
        I = reread.load_inputs()
        self.versions, uses, self.dt_of = reread.plan_job1(I)
        self.use = collections.defaultdict(dict)           # (corp, D) -> {period: None | rcept_no | "?"}
        for corp, per, D, rc in uses:
            self.use[(corp, D)][per] = rc
        self.div = {(r["corp_code"], r["period"]): r for r in rows(os.path.join(STEP1, "div.csv"))}
        self.irds = collections.defaultdict(list)          # (corp, report year) -> items
        for r in rows(os.path.join(STEP1, "irds.csv")):
            if r["item"]:
                self.irds[(r["corp_code"], r["bsns_year"])].append(r)
        self.G = gate1.load_inputs(DATA_JSON, DATA_COMMIT)   # ext, plan, event tables (refreshed, 12-23 item 7)
        D_ = json.load(open(DATA_JSON))
        sk = D_.get("splitsKr") or {}
        self.holds_now = collections.defaultdict(list)     # stock -> [(date, kind)] unresolved days on today's data
        for h in sk.get("hold") or []:
            self.holds_now[h[0]].append((h[1], "hold:" + str(h[2])))
        self.bonus_px = {}                                 # (stock, day) -> price ratio of a held-back 무상증자 (receipt)
        for r in (sk.get("bonus") or {}).get("rec") or []:
            if len(r) > 6 and isinstance(r[6], dict) and fnum(r[6].get("px")):
                self.bonus_px[(r[0], r[1])] = fnum(r[6]["px"])
        self.manual = dict(L.fd.KR_HOLD_MANUAL)             # the pipeline's hand-checked hold days (worktree copy)
        if not self.manual:
            raise SystemExit("KR_HOLD_MANUAL is empty: the price basis of its days would be unresolved")


# ── prices (the bar on D only) ─────────────────────────────────────────────────────────────────────────────────────
_BAR = re.compile(r'item data="(\d{8})\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^"]*)"')
NAVER_LOG = collections.Counter()                   # lines read per outcome: "date", "before", "stop" (no other line)


def naver_close(code, D):
    """The Naver bar dated D: (close, volume) or None. Reads the file line by line; of each line it first reads only
    the 8-digit date, and stops at the first date after D without parsing that line's numbers, so no bar after D is
    read. A date with two different values, or a close that is not a positive number, gives None (the pipeline's
    naver_clean drops those bars)."""
    p = os.path.join(NAVER, f"{code}.xml")
    if not os.path.exists(p):
        return None
    d = D.replace("-", "").encode()
    got = []
    with open(p, "rb") as f:
        for raw in f:
            k = raw.find(b'item data="')
            if k < 0:
                continue
            day = raw[k + 11:k + 19]
            if day > d:
                NAVER_LOG["stop"] += 1
                break
            if day < d:
                NAVER_LOG["before"] += 1
                continue
            NAVER_LOG["date"] += 1
            m = _BAR.search(raw.decode("euc-kr", errors="replace"))
            if m and m.group(1) == D.replace("-", ""):
                got.append((fnum(m.group(5)), fnum(m.group(6))))
    vals = {g for g in got if g[0] is not None and g[0] > 0}
    if len(vals) != 1:
        return None
    return next(iter(vals))


# ── statements as known on D ───────────────────────────────────────────────────────────────────────────────────────
VAL = ("ni", "nio", "nci_pl", "eqo", "eq", "eps", "cur", "nio_how", "eqo_how", "eps_how", "ni_how", "hyb_eq",
       "hyb_dist", "div_paid", "share_issue", "col_nm")


def report_values(I, corp, per, D):
    """-> (cols {col: row}, fs, how, version) for report (corp, per) as known at D, or (None, fs, why, version)."""
    u = I.use.get((corp, D), {})
    if per not in u:
        return None, "", "not usable at D", ""
    f = I.fin[(corp, per)]
    rc = u[per]
    if rc is None:
        return f["cols"], f["fs"], "served (received before D)", f["served"]
    if rc == "?":
        return None, f["fs"], "no version received before D in the report list", ""
    a = I.asof.get((corp, per, rc))
    if not a or not a["cols"] or not (a["status"] == "ok" or str(a["status"]).startswith("read an earlier version")):
        return None, f["fs"], "version known at D not readable (" + str((a or {}).get("status")) + ")", rc
    how = "re-read: version known at D" + (" (an earlier version: no XBRL with the known one)"
                                          if a["status"] != "ok" else "")
    return a["cols"], f["fs"], how, a["read_rc"] or rc


def period_keys(I, corp, per):
    """fiscal period end of each column of report per: col 0 = per, col k = the k-th earlier 사업보고서 period in the
    report list (so a short year after a year-end change lines up), else 12 months back per missing report."""
    P = I.P.get(corp, [per])
    if per not in P:
        P = sorted(set(P) | {per})
    i = P.index(per)
    out = {}
    for c in (0, 1, 2):
        out[c] = P[i - c] if i - c >= 0 else shift(P[0], -12 * (c - i))
    return out


def short_periods(I, corp):
    """12-30 rule: a 사업보고서 period ending less than 12 months after the company's previous one. -> (set, first)"""
    P = I.P.get(corp, [])
    s = {P[i] for i in range(1, len(P)) if months(P[i]) - months(P[i - 1]) < 12}
    return s, (P[0] if P else None)


def ki(col_nm):
    """fiscal-period number of a column label: '제 62 기' -> 62; '제 68 기초' (opening balance of period 68, i.e. the
    end of period 67) -> 67"""
    m = re.search(r"(\d+)\s*기(초)?", col_nm or "")
    if not m:
        return None
    return int(m.group(1)) - (1 if m.group(2) else 0)


def years_at(I, corp, D):
    """Every fiscal period known at D, from the reports usable at D (first version received before D, period up to
    L(D)), each period from its own report's current-year column when that report is usable, else from the latest
    later report that carries it as a prior-year column (smallest column first). -> {period: dict}"""
    u = I.use.get((corp, D), {})
    cand = collections.defaultdict(list)
    bad = {}
    for per in sorted(u):
        cols, fs, how, ver = report_values(I, corp, per, D)
        if cols is None:
            bad[per] = how
            continue
        keys = period_keys(I, corp, per)
        for c, row in cols.items():
            if c not in keys:
                continue
            k = keys[c]
            cand[k].append((c, per, row, fs, how, ver))
    out = {}
    for k, lst in cand.items():
        lst.sort(key=lambda x: (x[0], x[1]))
        kis = {ki(x[2].get("col_nm")) for x in lst} - {None}
        c, per, row, fs, how, ver = lst[0]
        v = {x: (row.get(x) if x in ("cur", "nio_how", "eqo_how", "eps_how", "ni_how", "col_nm") else fnum(row.get(x)))
             for x in VAL}
        v.update({"period": k, "src_report": per, "src_col": c, "fs": fs, "how": how, "version": ver,
                  "ki_conflict": int(len(kis) > 1), "n_sources": len(lst)})
        out[k] = v
    return out, bad


# ── data checks ────────────────────────────────────────────────────────────────────────────────────────────────────
def sum_check(v):
    """지배주주 순이익 + 비지배지분 순이익 vs 연결 순이익: fails when the gap is more than 1% of 연결 순이익 and more than
    1억원. A filing with no minority line counts its minority profit as 0 (the sweep's finding: the check must also
    run there, 아크릴 2023). -> 'ok' | 'fail' | 'n/a'"""
    nio, ni = v.get("nio"), v.get("ni")
    if nio is None or ni is None:
        return "n/a"
    nci = v.get("nci_pl") or 0.0
    gap = abs(nio + nci - ni)
    return "fail" if (gap > SUM_TOL_REL * abs(ni) and gap > SUM_TOL_ABS) else "ok"


def eps_check(eps, n, nio, cur):
    """지배주주 EPS x shares vs 지배주주 순이익: fails when they differ by more than a factor of 3 whatever the EPS
    rounding (EPS is reported to 1 원; 0.005 for a USD filing), or have opposite signs. -> 'ok' | 'fail' | 'n/a'"""
    if eps is None or n is None or nio is None or n <= 0:
        return "n/a"
    t = 0.005 if (cur or "") == "USD" else 0.5
    lo, hi = (eps - t) * n, (eps + t) * n
    if nio == 0:
        return "ok" if lo <= 0 <= hi else "fail"
    q = sorted([lo / nio, hi / nio])
    return "ok" if (q[1] >= 1 / EPS_FACTOR and q[0] <= EPS_FACTOR) else "fail"


# ── share counts, share basis and the gate ─────────────────────────────────────────────────────────────────────────
def ext_at(I, corp, D):
    """gate1's per-company extract cut to what is known at D: share counts and dividend tables from reports whose first
    version was received before D and whose period is up to L(D); statements of the same years (structure only)."""
    e = I.G["ext"][corp]
    Ld = I.Lr.get(corp, {}).get(D[:4])
    d = D.replace("-", "")
    if not Ld or Ld == "-":
        return None
    ok = lambda r: (r.get("first_dt") or "99999999") < d and (r.get("period") or "9999.99") <= Ld   # noqa: E731
    return {**e, "shr": [r for r in e["shr"] if ok(r)], "div": [r for r in e["div"] if ok(r)],
            "fin": [r for r in e["fin"] if ok(r)]}


def price_window(e):
    """Dates between which the price basis of event e changes (Naver adjusts every bar before it)."""
    k = e["kind"]
    alt = sorted(e["alt"])
    if k.startswith("crDecsn"):
        return alt[0], alt[-1]
    if k.startswith("fricDecsn") or k.startswith("pifricDecsn"):
        return e["date"] - dt.timedelta(days=4), e["date"]
    if k.startswith("irds:"):
        return e["date"] - dt.timedelta(days=45), e["date"]
    return e["date"], e["date"]


def events(I, corp, stock, extra):
    """gate1's event list (repo tables, the refreshed data branch rows, DART decisions) plus the basis events derived
    in stage A (extra: 증자(감자) 현황 무상증자 ratios, par-value changes, statement ratios)."""
    ev = gate1.company_events(I.G, corp, stock) + list(extra.get(corp, []))
    notes = {(r["date"], r["kind"]): r.get("note") or "" for r in I.G["er"].get(stock, [])}
    for e in ev:
        e["pxf"], e["kind0"] = None, e["kind"]
        if e["kind"].startswith("hold_seed:"):
            m = re.search(r"close (\S+) base (\S+)", notes.get((e["date"].isoformat(), e["kind"]), ""))
            c, b = (fnum(m.group(1)), fnum(m.group(2))) if m else (None, None)
            e["pxf"] = (c / b) if (c and b) else None
        elif e["cls"] == "hold":
            mv = I.manual.get((stock, e["date"].isoformat()))
            if mv:
                c, b, s0, s1 = mv[0], mv[1], mv[2], mv[3]
                e["pxf"] = (c / b) if (c and b) else ((s1 / s0) if (s0 and s1) else None)
                e["manual"] = True
                if "인적분할" in (mv[4] or ""):         # KR_HOLD_MANUAL: an 인적분할 day (rule 2), not a share-count day
                    e["cls"], e["kind"] = "struct", "manual:인적분할"
                elif "주식병합" in (mv[4] or "") and s0 and s1:   # a 병합 the pipeline confirmed with DART (대림제지)
                    e["cls"], e["kind"], e["ratio"] = "basis", "manual:주식병합", s1 / s0
            elif I.bonus_px.get((stock, e["date"].isoformat())):
                e["pxf"] = I.bonus_px[(stock, e["date"].isoformat())]
    known = {(e["date"], e["kind0"]) for e in ev}
    for day, kind in I.holds_now.get(stock, []):       # today's unresolved days (data branch of the gate run)
        dd = gate1.d(day)
        if dd and (dd, kind) not in known:
            mv = I.manual.get((stock, day))
            e = {"date": dd, "alt": [dd], "ratio": None, "kind": kind, "kind0": kind, "cls": "hold",
                 "src": f"hold@{DATA_COMMIT}", "rc": "", "pxf": None}
            if mv:
                c, b, s0, s1 = mv[0], mv[1], mv[2], mv[3]
                e["pxf"], e["manual"] = ((c / b) if (c and b) else ((s1 / s0) if (s0 and s1) else None)), True
                if "인적분할" in (mv[4] or ""):
                    e["cls"], e["kind"] = "struct", "manual:인적분할"
                elif "주식병합" in (mv[4] or "") and s0 and s1:
                    e["cls"], e["kind"], e["ratio"] = "basis", "manual:주식병합", s1 / s0
            elif I.bonus_px.get((stock, day)):
                e["pxf"] = I.bonus_px[(stock, day)]
            ev.append(e)
    return ev


def after_d(evs, D):
    """The price basis after D: Naver's close on D is on the basis of the last bar (수정주가: every earlier bar is put on
    the new basis). -> (factor B with P_D = Naver close x B, [events used], [unresolved], [events at D])
    Basis events with a ratio multiply by the ratio; 인적분할 / restructure days and KR_HOLD_MANUAL days by the
    previous close / 기준가 of that day; a share-count day nobody confirmed (no ratio, no 기준가) leaves the basis
    unresolved unless a confirmed event of the same company lies within 45 days of it."""
    Dd = dt.date.fromisoformat(D)
    B, used, unres, at = 1.0, [], [], []
    conf = [e["date"] for e in evs if (e["cls"] == "basis" and e.get("ratio")) or e.get("pxf")]
    for e in evs:
        lo, hi = price_window(e) if e["cls"] == "basis" else (e["date"], e["date"])
        if hi <= Dd:
            continue
        if lo <= Dd < hi:
            at.append(e)
            continue
        if e["cls"] == "basis" and e.get("ratio"):
            B *= e["ratio"]
            used.append(e)
        elif e.get("pxf"):
            B *= e["pxf"]
            used.append(e)
        elif e["cls"] in ("hold", "struct"):
            if not any(abs((c - e["date"]).days) <= 45 for c in conf):
                unres.append(e)
    return B, used, unres, at


def assign_eff(evs, A, ys, rows_):
    """Effective date of every basis event with a ratio: inside its pair when gate1.assign placed it in one (the count
    at that pair's later year-end holds it), else its own date. -> list of (event, eff_date, pair index or None)"""
    placed = {}
    for i, lst in (A or {}).items():
        for e in lst:
            placed[id(e)] = i
    out = []
    for e in evs:
        if e["cls"] != "basis" or not e.get("ratio"):
            continue
        i = placed.get(id(e))
        if i is not None:
            y0, y1 = ys[i], ys[i + 1]
            lo, hi = rows_[y0]["stlm"], rows_[y1]["stlm"]
            eff = e["date"] if lo < e["date"] <= hi else (hi - dt.timedelta(days=1) if e["date"] > hi
                                                         else lo + dt.timedelta(days=1))
            out.append((e, eff, i))
        else:
            out.append((e, e["date"], None))
    return out


def factor(effs, t1, t2):
    """product of basis ratios with t1 < effective date <= t2 (t1 < t2)"""
    f = 1.0
    for e, eff, _ in effs:
        if t1 < eff <= t2:
            f *= e["ratio"]
    return f


def gate_at(I, corp, D, extra, with_layers=True):
    """The share-count gate at D on the year-ends known at D (gate1's code: counts, rescale of DART unit errors, basis
    events and their assignment, pairs beyond +30% / -20%, and the layers of evidence)."""
    e = ext_at(I, corp, D) if D else I.G["ext"][corp]      # D None: every year held (the share table, not a test input)
    if e is None:
        return None
    unit = []
    stock = I.G["plan"][corp]["stock_code"]
    fs_of = {(corp, int(r["bsns_year"])): r["fs"] for r in e["fin"] if r["col"] == 0}
    par = gate1.par_by_year(e)
    rws = gate1.year_rows(corp, e)
    unit += gate1.rescale_unit_errors(corp, rws, fs_of, par)
    evs = events(I, corp, stock, extra)
    ys = sorted(rws)
    A = gate1.assign(evs, ys, rws) if len(ys) > 1 else {}
    effs = assign_eff(evs, A, ys, rws)
    fin = {int(r["fy"]): r for r in e["fin"] if r["col"] == 0}
    pairs = []
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        r0, r1 = rws[a], rws[b]
        f = 1.0
        for x in A.get(i, []):
            f *= x["ratio"]
        adj = r1["out"] / (r0["out"] * f) - 1

        def win(x):
            return any((r0["stlm"] - dt.timedelta(days=gate1.TOL)) < t <= (r1["stlm"] + dt.timedelta(days=gate1.TOL))
                       for t in x["alt"])
        real = [x for x in evs if x["cls"] == "real" and win(x)]
        struct = [x for x in evs if x["cls"] == "struct" and win(x)]
        hold = [x for x in evs if x["cls"] == "hold" and win(x)]
        pk = par[a] / par[b] if (a in par and b in par and par[a] and par[b]) else None
        fy = fin.get(b) or {}
        dci = (r1["cum_isu"] - r0["cum_isu"]) if (r1["cum_isu"] is not None and r0["cum_isu"] is not None) else None
        p = {"corp_code": corp, "stock_code": stock, "name": I.G["plan"][corp]["name"], "y0": a, "y1": b,
             "ye0": r0["stlm"], "ye1": r1["stlm"], "out0": r0["out"], "out1": r1["out"],
             "rescaled": (r0["rescaled"] + " " + r1["rescaled"]).strip(), "raw_chg": r1["out"] / r0["out"] - 1,
             "basis_factor": f, "basis_events": "; ".join(f"{x['date']} {x['kind']} x{x['ratio']:.4g} ({x['src']})"
                                                         for x in A.get(i, [])),
             "basis_kinds": [x["kind"] for x in A.get(i, [])],
             "adj_chg": adj, "adj_flag": int(adj > UP or adj < DN),
             "real_events": "; ".join(f"{x['date']} {x['kind']}" for x in real),
             "struct_events": "; ".join(f"{x['date']} {x['kind']}" for x in struct),
             "hold_days": "; ".join(f"{x['date']} {x['kind']}" for x in hold),
             "par0": par.get(a, ""), "par1": par.get(b, ""), "par_ratio": pk, "iss0": r0["iss"], "iss1": r1["iss"],
             "tes0": r0["tes"], "tes1": r1["tes"], "d_cum_issued": dci, "d_cum_decreased": r1["cum_dcrs"] - r0["cum_dcrs"],
             "d_redc": r1["redc"] - r0["redc"], "d_incnr": r1["incnr"] - r0["incnr"],
             "cf_share_issue_won": fy.get("share_issue"), "other_out0": r0["other_out"], "other_out1": r1["other_out"],
             "fs1": fs_of.get((corp, b)), "fs0": fs_of.get((corp, a))}
        if p["adj_flag"] and with_layers:
            fin_, det = gate1.layer(p)
            p.update(det)
            p["final"] = fin_
        pairs.append(p)
    return {"rows": rws, "ys": ys, "A": A, "effs": effs, "evs": evs, "pairs": pairs, "unit": unit, "fs_of": fs_of,
            "par": par}


IRDS_REAL = ("유상증자", "전환권", "신주인수권", "주식매수선택권", "상환권", "출자전환", "현물출자")
IRDS_DOWN = ("감자", "병합", "소각")


def irds_items(I, corp, y1, lo, hi):
    """증자(감자) 현황 items of report year y1, common shares only, dated in (lo, hi]. -> [(date, kind, qty)]"""
    out = []
    for r in I.irds.get((corp, str(y1)), []):
        knd = re.sub(r"\s+", "", r["isu_dcrs_stock_knd"] or "")
        if not (("보통" in knd and "우선" not in knd) or knd in ("", "-")):
            continue
        m = re.match(r"(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})", (r["isu_dcrs_de"] or "").strip())
        if not m:
            continue
        try:
            day = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        q = fnum((r["isu_dcrs_qy"] or "").replace(",", ""))
        if not q or not (lo < day <= hi):
            continue
        out.append((day, re.sub(r"\s+", "", r["isu_dcrs_stle"] or ""), q))
    # the same item is sometimes listed twice in one reply
    return sorted(set(out))


CLEAN_X = sorted({round(k / 20, 4) for k in range(1, 201)} | {round(1 / 3, 4), round(2 / 3, 4)})


def clean_ratio(xs):
    """the 'clean' per-share allotment (0.05 steps, 1/3, 2/3) within 1.5% of one of the estimates, else None"""
    best = None
    for x in xs:
        if not x or x <= 0:
            continue
        for c in CLEAN_X:
            if abs(c / x - 1) <= 0.015 and (best is None or abs(c / x - 1) < best[1]):
                best = (c, abs(c / x - 1))
    return best[0] if best else None


def derive_extra(I, corp, D_last):
    """Basis events that the event tables do not hold, derived once per company from the evidence already held
    (12-21 item 4, 12-23 items 1, 4 and 5), on the year-ends known at the company's last start date:
    1. 무상증자 / 주식배당 ratios from the 증자(감자) 현황 table (irds.csv), for pairs the gate flags;
    2. 액면분할 / 병합 from the par value (alotMatter 주당액면가액) when the count moved by the same factor;
    3. a 무상증자 that only the statements show: 1 + 무상증자 자본금 / 자본금 before (the geometric middle of the range
       gate1 keeps, because the order of events inside the year is not known).
    -> (list of events, list of notes)"""
    extra, notes = [], []
    g = gate_at(I, corp, D_last, {}, with_layers=True)
    if g is None:
        return extra, notes
    stock = I.G["plan"][corp]["stock_code"]

    def held_near(day, up, days=45):
        """a basis event with a ratio already held within `days` of day, pointing the same way (up: ratio > 1)"""
        return any(x["cls"] == "basis" and x.get("ratio") and (x["ratio"] > 1) == up
                   and any(abs((t - day).days) <= days for t in x["alt"] + [x["date"]]) for x in g["evs"])

    def held_in(p, up):
        lo, hi = p["ye0"] - dt.timedelta(days=gate1.TOL), p["ye1"] + dt.timedelta(days=gate1.TOL)
        return any(x["cls"] == "basis" and x.get("ratio") and (x["ratio"] > 1) == up and lo < x["date"] <= hi
                   for x in g["evs"])
    for p in g["pairs"]:
        if not p["adj_flag"]:
            continue
        new = []
        lo, hi = p["ye0"] - dt.timedelta(days=gate1.TOL), p["ye1"] + dt.timedelta(days=gate1.TOL)
        items = irds_items(I, corp, p["y1"], lo, hi)
        bon = [x for x in items if "무상증자" in x[1] or "주식배당" in x[1]]
        if bon and not any(k in BONUS_KINDS for k in p["basis_kinds"]):
            for day, kind, q in bon:
                if held_near(day, True):                 # the event tables already hold it (placed elsewhere by assign)
                    continue
                rb = sum(qq for dd, kk, qq in items if dd < day and any(w in kk for w in IRDS_REAL))
                base_out = p["out0"] * 1.0 + rb
                base_iss = (p["iss0"] or p["out0"]) * 1.0 + rb
                x = clean_ratio([q / base_out, q / base_iss])
                how = "clean ratio" if x else "shares before (outstanding)"
                x = x or q / base_out
                kind_ = "irds:" + ("무상증자" if "무상증자" in kind else "주식배당")
                ev = {"date": day, "alt": [day], "ratio": 1 + x, "kind": kind_, "cls": "basis",
                      "src": f"irds.csv {p['y1']}", "rc": ""}
                new.append(ev)
                notes.append({"corp_code": corp, "stock_code": stock, "y0": p["y0"], "y1": p["y1"], "kind": kind_,
                              "date": day, "ratio": 1 + x, "how": how, "qty": q})
        elif (p.get("tier", "").startswith("T3 par value") and p["par_ratio"]
              and abs(math.log(p["par_ratio"])) > 0.05 and not held_in(p, p["par_ratio"] > 1)):
            r_ = p["par_ratio"]
            day = p["ye1"] - dt.timedelta(days=1)
            ev = {"date": day, "alt": [day], "ratio": r_, "kind": "par:" + ("액면분할" if r_ > 1 else "액면병합"),
                  "cls": "basis", "src": f"alotMatter par {p['par0']} -> {p['par1']}", "rc": ""}
            new.append(ev)
            notes.append({"corp_code": corp, "stock_code": stock, "y0": p["y0"], "y1": p["y1"], "kind": ev["kind"],
                          "date": day, "ratio": r_, "how": "par value change, count moved by the same factor", "qty": ""})
        elif gate1.needs_ratio(p.get("final", "")) and not any(k in BONUS_KINDS for k in p["basis_kinds"]) \
                and p.get("bonus_fac") and not held_in(p, True):
            lo_, hi_ = p["bonus_fac"]
            r_ = math.sqrt(lo_ * hi_)
            day = p["ye1"] - dt.timedelta(days=1)
            ev = {"date": day, "alt": [day], "ratio": r_, "kind": "stmt:무상증자", "cls": "basis",
                  "src": f"자본변동표 {p['y1']} range {lo_:.4f}-{hi_:.4f}", "rc": ""}
            new.append(ev)
            notes.append({"corp_code": corp, "stock_code": stock, "y0": p["y0"], "y1": p["y1"], "kind": "stmt:무상증자",
                          "date": day, "ratio": r_, "how": f"statement range {lo_:.4f}-{hi_:.4f} (geometric middle)",
                          "qty": ""})
        extra += new
    return extra, notes


def irds_match(I, p):
    """A pair still unmatched after the statements: the 증자(감자) 현황 table of the same report (12-23 item 4). An
    increase is matched by real issues (유상증자, 전환, 행사, 출자전환, 현물출자) covering at least half of the new
    shares on one basis; a decrease by a 감자, 병합 or 소각 item. -> (matched?, why)"""
    lo, hi = p["ye0"] - dt.timedelta(days=gate1.TOL), p["ye1"] + dt.timedelta(days=gate1.TOL)
    items = irds_items(I, p["corp_code"], p["y1"], lo, hi)
    if not items:
        return False, "no item in the interval" if I.irds.get((p["corp_code"], str(p["y1"]))) else "not read"
    if p["adj_chg"] > 0:
        new = p["out1"] / p["basis_factor"] - p["out0"]
        real = sum(q for _, k, q in items if any(w in k for w in IRDS_REAL))
        if new > 0 and real >= 0.5 * new:
            return True, f"real issues {real:,.0f} of {new:,.0f} new shares"
        return False, f"real issues {real:,.0f} of {new:,.0f} new shares"
    dn = [k for _, k, _ in items if any(w in k for w in IRDS_DOWN)]
    return (True, "decrease item: " + ", ".join(sorted(set(dn)))) if dn else (False, "no decrease item")


def rule2_events(I, g, corp, ys_win):
    """12-20 item 2: 인적분할 and mergers inside the share-count window: the repo's 인적분할 / restructure / merger days,
    and the same year's 자본변동표 lines for 합병 / 사업결합 / 분할 that moved 자본금. -> [(year-end index after the
    event, why)]"""
    out = []
    rws = g["rows"]
    for j in range(1, len(ys_win)):
        y0, y1 = ys_win[j - 1], ys_win[j]
        lo, hi = rws[y0]["stlm"], rws[y1]["stlm"]
        for x in g["evs"]:
            if x["cls"] == "struct" and any(lo < t <= hi for t in x["alt"]):
                out.append((j, f"{x['date']} {x['kind']}"))
        s = gate1.sce(corp, y1, g["fs_of"].get((corp, y1)))
        if s:
            mv = s["mv"]
            for k in ("합병/사업결합", "분할"):
                if mv.get(k):
                    out.append((j, f"자본변동표 {y1}: {k} line moved 자본금 {mv[k]:,.0f}"))
    return out
