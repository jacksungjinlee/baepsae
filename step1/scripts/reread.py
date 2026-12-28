"""Test 02, step 1: the last two DART steps (spec 2026-12-23 items 3 and 4). Research only.

    python step1/scripts/reread.py [--wait] [--no-git] [--max-calls N] [--estimate] [--jobs V,J2,J1] [--reextract]

Phases, in this order, each resumable from the cache (a re-run makes no call for anything already answered):
  V   parser check: fnlttXbrl.xml of the LATEST version of VALIDATE_N reports (a fixed random sample over fiscal years
      and CFS / OFS), read with xbrl1 + the pull's own reader (s1lib.read_fin), compared with the cached
      fnlttSinglAcntAll answer of the same report -> step1/xbrl_validation.csv. Job 1 runs only if at least
      VALIDATE_MIN (90%) of the compared reports match on every key value (ni, nio, nci_pl, eqo, eq, nci_bs, eps, all three
      columns) and at least VALIDATE_MIN_N reports could be compared. Otherwise Job 1 is not run and the log says so.
  J2  증자(감자) 현황 (irdsSttus.json), one call per company and report year in step1/irds_targets.csv (written by
      gate1.py from the share-count gate, before the window) -> step1/irds.csv, every item DART returns, raw.
  J1  statements as known on each start date: for every report the study can use at a start date D (first version
      received before D, fiscal year up to the latest report L(D)) whose version served by fnlttSinglAcntAll was
      received on or after D, the version DART had received before D (the last one in reports.csv with rcept_dt < D)
      is read with fnlttXbrl.xml; when DART has no XBRL for that version (013), the version before it, and so on.
      Both CFS and OFS are read from the zip -> step1/fin_asof.csv (fin.csv's columns, one row per company, report,
      version read, fs and column) and step1/fin_asof_changes.csv (per start date: how many company-reports and
      company-dates changed by more than 1% between that version and the latest one). No measure is computed and no
      price is read.
DART rules: pull.py's client (dart1.Dart: the 15:30-23:30 KST window checked before every call, the 8,000-a-day cap
shared with every other step of test 02, every try counted in calls.log / step0/calls.csv, the first over-limit or key
reply stops the day) and pull.py's retry rule (15 failed calls in a row stop the run); the same lock as pull.py, so
the two never run at once. --wait sleeps until 15:30 KST. Results are committed and pushed every COMMIT_EVERY calls
and when the run stops. --estimate makes no call: it counts what each job still needs from the cache alone.
"""
import os, sys, csv, json, time, glob, fcntl, random, argparse, subprocess, collections, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dart1                                   # noqa: E402
from dart1 import Dart, Stop, clean, kst_now   # noqa: E402
import s1lib as L                              # noqa: E402
import pull                                    # noqa: E402
import xbrl1                                   # noqa: E402

OUT = os.environ.get("BR02S1_OUT", L.STEP1)
XEXT = os.path.join(dart1.CACHE, "xbrl_ext")
GLOBAL_HINTS = os.path.join(dart1.CACHE, "xbrl_hints_global.json")
COMMIT_EVERY = int(os.environ.get("BR02S1_COMMIT_EVERY", "500"))
VALIDATE_N = int(os.environ.get("BR02_VALIDATE_N", "40"))
VALIDATE_MIN = 0.90      # 2026-12-29 (lead): at least 90% of the compared reports match on every key value (was > 50%)
CLOSE_AT = dt.time(23, 27)  # no new call after this (one zip can take a minute; the run must be done by 23:30 KST)
NO_XBRL = ("013", "014")    # no data / no file for this version
VALIDATE_MIN_N = int(os.environ.get("BR02_VALIDATE_MIN_N", "20"))
SEED = 20261229
KEY = ("ni", "nio", "nci_pl", "eqo", "eq", "nci_bs", "eps")
MORE = ("div_paid", "share_issue")
CHANGE = 0.01
XEP = "fnlttXbrl.xml"
IEP = "irdsSttus.json"
FILES = ["step0/calls.csv", "step1/xbrl_validation.csv", "step1/irds_targets.csv", "step1/irds.csv",
         "step1/fin_asof.csv", "step1/fin_asof_changes.csv"]
log = pull.log


# ── inputs (files written by the pull; tests replace load_inputs) ──────────────────────────────────────────────────
def _rows(name):
    p = os.path.join(OUT if os.path.exists(os.path.join(OUT, name)) else L.STEP1, name)
    return list(csv.DictReader(open(p, encoding="utf-8"))) if os.path.exists(p) else []


def load_inputs():
    return {"reports": _rows("reports.csv"), "fin": _rows("fin.csv"), "plan": _rows("plan.csv"),
            "targets": _rows("irds_targets.csv"), "U": L.load_universe()}


def fnum(x):
    if x in (None, ""):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and v not in (float("inf"), float("-inf")) else None


def index_versions(reports):
    """{(corp, period): [(rcept_no, rcept_dt, kind, report_nm)...] sorted by rcept_no}, {rcept_no: rcept_dt}"""
    vers, dt_of = collections.defaultdict(list), {}
    for r in reports:
        if r["kind"] in ("orig", "corr") and r["period"]:
            k = (r["corp_code"], r["period"])
            if all(v[0] != r["rcept_no"] for v in vers[k]):
                vers[k].append((r["rcept_no"], r["rcept_dt"], r["kind"], r["report_nm"]))
            dt_of[r["rcept_no"]] = r["rcept_dt"]
    for v in vers.values():
        v.sort()
    return dict(vers), dt_of


def fin_index(fin):
    """{(corp, period): {"fs": fs used, "bsns_year": .., "served": rc, "stock": .., "cols": {col: row}}}"""
    out = {}
    for r in fin:
        if not r.get("period"):
            continue
        e = out.setdefault((r["corp_code"], r["period"]), {"fs": r["fs"], "bsns_year": r["bsns_year"],
                                                          "served": (r["served_rcept_no"] or "").split(";")[0],
                                                          "served_dt": r.get("served_dt") or "",
                                                          "stock": r["stock_code"], "cols": {}})
        e["cols"][int(r["col"])] = r
    return out


def plan_job1(I):
    """-> (versions, uses). versions: {rcept_no: {...}} to read; uses: [(corp, period, D, rcept_no or None)] for every
    report the study can use at D (None: the served version was already received before D, nothing to re-read)."""
    vers, dt_of = index_versions(I["reports"])
    F = fin_index(I["fin"])
    plan = {r["corp_code"]: r for r in I["plan"]}
    U = I["U"]
    versions, uses = {}, []
    for (corp, per), f in sorted(F.items()):
        if corp not in U or corp not in plan:
            continue
        v = vers.get((corp, per), [])
        srv = f["served"]
        sdt = dt_of.get(srv) or f["served_dt"] or srv[:8]
        first = min((x[1] for x in v), default="")
        Lr = dict(x.split(":") for x in plan[corp]["latest_report"].split())
        for D in U[corp]["dates"]:
            d = D.replace("-", "")
            Ld = Lr.get(D[:4])
            if not Ld or Ld == "-" or per > Ld or not first or first >= d:
                continue                                    # not a report the study can use at D
            if sdt and sdt < d:
                uses.append((corp, per, D, None))
                continue
            known = [x for x in v if x[1] < d]
            if not known:
                uses.append((corp, per, D, "?"))
                continue
            rc = known[-1][0]
            uses.append((corp, per, D, rc))
            e = versions.setdefault(rc, {"rc": rc, "corp": corp, "period": per, "stock": f["stock"],
                                         "bsns_year": f["bsns_year"], "fs_used": f["fs"], "served": srv,
                                         "served_dt": sdt, "dt": known[-1][1], "kind": known[-1][2],
                                         "nm": known[-1][3], "dates": [],
                                         "chain": [x[0] for x in reversed(known)]})
            e["dates"].append(D)
    return versions, uses, dt_of


def validation_sample(I, n=VALIDATE_N):
    """A fixed random sample of reports whose served version is in the report list, spread over fiscal years and
    CFS / OFS: [(corp, period, bsns_year, fs, served rcept_no)]."""
    vers, dt_of = index_versions(I["reports"])
    F = fin_index(I["fin"])
    strata = collections.defaultdict(list)
    for (corp, per), f in sorted(F.items()):
        if f["served"] in dt_of and f["fs"] in ("CFS", "OFS"):
            strata[(per[:4], f["fs"])].append((corp, per, f["bsns_year"], f["fs"], f["served"]))
    rnd = random.Random(SEED)
    keys = sorted(strata)
    for k in keys:
        rnd.shuffle(strata[k])
    out = []
    while len(out) < n and any(strata[k] for k in keys):
        for k in keys:
            if strata[k] and len(out) < n:
                out.append(strata[k].pop())
    return out


# ── reading one version ────────────────────────────────────────────────────────────────────────────────────────────
_G = None


def global_hints(client):
    global _G
    if _G is None:
        if os.path.exists(GLOBAL_HINTS):
            _G = json.load(open(GLOBAL_HINTS))
        else:
            paths = []
            for d_ in dart1.READ_DIRS:
                paths += glob.glob(os.path.join(d_, "fnlttSinglAcntAll_json__*.json"))
            _G = xbrl1.build_global_hints(paths, GLOBAL_HINTS)
            log(f"statement map built from {_G['replies']:,} cached fnlttSinglAcntAll replies (no call)")
    return _G


def cached_reply(client, corp, year, fs):
    p = client.cached("fnlttSinglAcntAll.json", {"corp_code": corp, "bsns_year": str(year), "reprt_code": "11011",
                                                  "fs_div": fs})
    if not p:
        return None
    j = json.load(open(p))["reply"]
    return j if str(j.get("status")) == "000" else None


def _read_fs(model, fs, rc, hint, G):
    rows, info = xbrl1.to_rows(model, fs, hint, G, rc)
    info["hint"] = "report" if hint else "cache"
    if not rows:
        return {"status": f"no {fs} figures in the XBRL", "rows": [], "info": info}
    got, note = L.read_fin({"list": rows})
    rev, rev_how = L.fd.income_line(L.norm_ids(rows), "rev", L.tri)
    return {"status": "ok" if got else f"unreadable ({note})", "rows": got, "info": info,
            "rev": rev if isinstance(rev, list) else [None] * 3, "rev_how": rev_how or ""}


def read_version(files, rc, corp, year, client, fs_list=("CFS", "OFS"), modes=("report", "cache")):
    """-> {fs: {"status", "info", "rows": [read_fin row per column], "rev": [3], "alt": {...}}}
    The statement map (which statement each element is on, and its name) comes from the cached fnlttSinglAcntAll
    answer of the same report ("report") when there is one, else from all cached answers ("cache"); with both modes,
    the "cache" read is kept as "alt" so the two can be compared. Every value is the XBRL's own."""
    out = {}
    try:
        model = xbrl1.parse_zip(files)
    except Exception as e:
        return {fs: {"status": f"parse error: {type(e).__name__} {clean(str(e))[:120]}", "rows": [], "info": {}}
                for fs in fs_list}
    G = global_hints(client)
    for fs in fs_list:
        try:
            rep = cached_reply(client, corp, year, fs) if "report" in modes else None
            hint = xbrl1.reply_hints(rep) if rep else None
            r = _read_fs(model, fs, rc, hint, G)
            if hint is not None and "cache" in modes:
                a = _read_fs(model, fs, rc, None, G)
                r["alt"] = {"status": a["status"], "rows": [{k: x.get(k) for k in KEY} for x in a["rows"]]}
            out[fs] = r
        except Exception as e:
            out[fs] = {"status": f"read error: {type(e).__name__} {clean(str(e))[:120]}", "rows": [], "info": {}}
    return out


def same(a, b, rel=1e-9):
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    return abs(a - b) <= max(0.5 if abs(a) > 100 or abs(b) > 100 else 0.005, rel * max(abs(a), abs(b)))


def changed(a, b):
    """more than 1% apart (or one of the two missing)"""
    if a is None and b is None:
        return False
    if a is None or b is None:
        return True
    return abs(a - b) > CHANGE * max(abs(a), abs(b)) and abs(a - b) > 0.5


class Rereader(pull.Puller):
    """pull.py's puller (its client, retry rule and 15-failures stop) plus the zip endpoint, and no new call after
    CLOSE_AT, so the run is done by 23:30 KST (the client itself refuses any call outside 15:30-23:30)."""

    cache_only = False                            # --reextract: read what is cached, never call

    def closing(self, ep, params, ext=".json"):
        """-> True when the answer is cached. Else, with cache_only, False (no call); else Stop after CLOSE_AT."""
        if self.c.cached(ep, params, ext) or (ext != ".json" and self.c.cached(ep, params)):
            return True
        if self.cache_only:
            return False
        if self.c.now().time() >= CLOSE_AT:
            raise Stop(f"no new call after {CLOSE_AT:%H:%M} KST (the window closes at 23:30)")
        return True

    def get(self, ep, params):
        if not self.closing(ep, params):
            return None, "not fetched", "none"
        return super().get(ep, params)

    def get_zip(self, ep, params):
        files, st, how = None, None, None
        if not self.closing(ep, params, ".zip"):
            return None, "not fetched", "none"
        for attempt in range(3):
            self.closing(ep, params, ".zip")
            if self.max_calls is not None and self.c.made >= self.max_calls and not (
                    self.c.cached(ep, params, ".zip") or self.c.cached(ep, params)):
                raise Stop(f"--max-calls {self.max_calls} reached")
            files, st, how = self.c.get_zip(ep, params)
            self.stats[f"{ep}:{how}:{st}"] += 1
            if how == "cache" or st in ("000-zip", "013"):
                self.fail_run = 0
                return files, st, how
            transient = st.startswith("EXC-") or st.startswith("HTTP") or st in pull.TRANSIENT
            if not transient:
                self.fail_run = 0
                return files, st, how
            self.fail_run += 1
            log(f"  ! {ep} {clean(json.dumps(params, ensure_ascii=False))} -> {st} (try {attempt + 1} of 3)")
            if self.fail_run >= pull.MAX_FAIL_RUN:
                raise Stop(f"{pull.MAX_FAIL_RUN} failed calls in a row (last {st})")
            self.sleep(2 * (attempt + 1))
        return files, st, how

    def commit_results(self, msg):
        if not self.git:
            return
        files = [f for f in FILES if os.path.exists(os.path.join(L.BRANCH, f))]
        g = ["git", "-C", L.BRANCH]
        r = subprocess.run(g + ["add", "--"] + files, capture_output=True, text=True)
        if r.returncode:
            log("  ! git add failed:", r.stderr.strip()[:300])
            return
        if subprocess.run(g + ["diff", "--cached", "--quiet"]).returncode == 0:
            return
        r = subprocess.run(g + ["commit", "-q", "-m", f"{msg}\n\n{pull.TRAILER}"], capture_output=True, text=True)
        if r.returncode:
            log("  ! git commit failed:", r.stderr.strip()[:300])
            return
        for k in range(4):
            r = subprocess.run(g + ["push", "-q", "origin", pull.BRANCH_NAME], capture_output=True, text=True,
                               timeout=180)
            if r.returncode == 0:
                log("  committed and pushed")
                return
            self.sleep(2 ** (k + 1))
        log(f"  committed (push failed: {clean(r.stderr.strip())[:200]})")


# ── phase V ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def phase_validate(P, I, estimate=False):
    sample = validation_sample(I)
    F = fin_index(I["fin"])
    rows, missing = [], 0
    for corp, per, year, fs, rc in sample:
        params = {"rcept_no": rc, "reprt_code": "11011"}
        if estimate:
            missing += 0 if (P.c.cached(XEP, params, ".zip") or P.c.cached(XEP, params)) else 1
            continue
        try:
            files, st, how = P.get_zip(XEP, params)
        except Stop:
            pull.write_csv(os.path.join(OUT, "xbrl_validation.csv"), rows)
            raise
        rec = {"corp_code": corp, "period": per, "bsns_year": year, "fs": fs, "rcept_no": rc, "xbrl_status": st,
               "how": how}
        rep = cached_reply(P.c, corp, year, fs)
        if not files or rep is None:
            rec["result"] = "not compared: " + (f"no zip ({st})" if not files else "no cached reply")
            rows.append(rec)
            continue
        ref, _ = L.read_fin(rep)
        for mode in ("report", "cache"):
            got = read_version(files, rc, corp, year, P.c, (fs,), modes=(mode,))[fs]
            k_bad, m_bad = [], []
            for i in range(3):
                a = ref[i] if i < len(ref) else {}
                b = got["rows"][i] if i < len(got["rows"]) else {}
                for k in KEY:
                    if not same(fnum(a.get(k)), fnum(b.get(k))):
                        k_bad.append(f"{k}[{i}] {a.get(k)} vs {b.get(k)}")
                for k in MORE:
                    if not same(fnum(a.get(k)), fnum(b.get(k))):
                        m_bad.append(f"{k}[{i}] {a.get(k)} vs {b.get(k)}")
            rec[f"{mode}_key_match"] = int(not k_bad and got["status"] == "ok")
            rec[f"{mode}_more_match"] = int(not m_bad)
            rec[f"{mode}_diffs"] = " | ".join(k_bad + m_bad)[:600]
            rec[f"{mode}_status"] = got["status"]
            rec[f"{mode}_unplaced"] = got["info"].get("unplaced", "")
        fcsv = F.get((corp, per), {}).get("cols", {})
        rec["fin_csv_same"] = int(all(same(fnum(fcsv.get(i, {}).get(k)), fnum(ref[i].get(k)))
                                      for i in range(min(3, len(ref))) for k in KEY))
        rec["result"] = "compared"
        rows.append(rec)
    if estimate:
        return {"calls": missing, "sample": len(sample)}
    pull.write_csv(os.path.join(OUT, "xbrl_validation.csv"), rows)
    comp = [r for r in rows if r["result"] == "compared"]
    k = sum(r["report_key_match"] for r in comp)
    kc = sum(r["cache_key_match"] for r in comp)
    m = sum(r["report_more_match"] for r in comp)
    rate = k / len(comp) if comp else 0.0
    ok = len(comp) >= VALIDATE_MIN_N and rate >= VALIDATE_MIN
    log(f"parser check: {len(comp)} of {len(rows)} reports compared · key values match {k} ({rate:.0%}) · with the "
        f"cache-wide statement map only {kc} · cash-flow lines match {m} · fin.csv = cached reply in "
        f"{sum(r['fin_csv_same'] for r in comp)} · {'PASSED' if ok else 'FAILED: job 1 is not run'}")
    return {"ok": ok, "compared": len(comp), "match": k, "rate": rate}


# ── phase J2 ────────────────────────────────────────────────────────────────────────────────────────────────────────
IRDS_FIELDS = ("isu_dcrs_de", "isu_dcrs_stle", "isu_dcrs_stock_knd", "isu_dcrs_qy", "isu_dcrs_mstvdv_fval_amount",
               "isu_dcrs_mstvdv_amount", "stlm_dt")


def irds_calls(I):
    seen, out = set(), []
    for t in I["targets"]:
        k = (t["corp_code"], str(t["report_year"]))
        if k not in seen:
            seen.add(k)
            out.append((t["corp_code"], t["stock_code"], str(t["report_year"]),
                        sorted({x["target"] for x in I["targets"] if (x["corp_code"], str(x["report_year"])) == k})))
    return out


def phase_irds(P, I, estimate=False):
    calls = irds_calls(I)
    rows, missing, done = [], 0, 0
    for corp, stock, y, why in calls:
        params = {"corp_code": corp, "bsns_year": y, "reprt_code": "11011"}
        if estimate:
            missing += 0 if P.c.cached(IEP, params) else 1
            continue
        try:
            j, st, how = P.get(IEP, params)
        except Stop:
            pull.write_csv(os.path.join(OUT, "irds.csv"), rows)
            raise
        base = {"corp_code": corp, "stock_code": stock, "bsns_year": y, "why": "; ".join(why), "status": st,
                "how": how}
        items = (j or {}).get("list") or [] if st == "000" else []
        if st in ("000", "013"):
            done += 1
        if not items:
            rows.append({**base, "rcept_no": "", **{k: "" for k in IRDS_FIELDS}, "item": ""})
        for x in items:
            rows.append({**base, "rcept_no": x.get("rcept_no", ""), **{k: x.get(k, "") for k in IRDS_FIELDS},
                         "item": json.dumps(x, ensure_ascii=False)})
    if estimate:
        return {"calls": missing, "reports": len(calls)}
    pull.write_csv(os.path.join(OUT, "irds.csv"), rows)
    n = collections.Counter(r["status"] for r in rows if r["item"] or r["status"] != "000")
    log(f"증자(감자) 현황: {done} of {len(calls)} reports answered · {sum(1 for r in rows if r['item']):,} items · "
        f"status {dict(n)}")
    return {"done": done, "of": len(calls)}


# ── phase J1 ────────────────────────────────────────────────────────────────────────────────────────────────────────
def ext_path(rc):
    return os.path.join(XEXT, rc + ".json")


def read_one(P, v, reextract=False):
    """Read the version known at v's start dates; fall back to the version before it when DART has no XBRL (013)."""
    p = ext_path(v["rc"])
    if os.path.exists(p) and not reextract:
        e = json.load(open(p))
        if e.get("final"):
            return e
    tried, files, read_rc, final, why = [], None, None, True, ""
    for rc in v["chain"]:
        params = {"rcept_no": rc, "reprt_code": "11011"}
        files, st, how = P.get_zip(XEP, params)
        if st == "not fetched":
            final, why = False, "not fetched yet"
            break
        tried.append(f"{rc}:{st}:{how}")
        if files:
            read_rc = rc
            break
        if st in NO_XBRL:
            continue                                     # no XBRL with this version: the one before it
        final, why = False, f"no answer ({st})"
        break
    if read_rc:
        res = read_version(files, read_rc, v["corp"], v["bsns_year"], P.c)
        status = "ok" if res.get(v["fs_used"], {}).get("status") == "ok" else \
            f"{v['fs_used']}: {res.get(v['fs_used'], {}).get('status')}"
        if read_rc != v["rc"]:
            status = ("read an earlier version (no XBRL with " + v["rc"] + ")") if status == "ok" else status
    elif final:
        res, status = {}, "no XBRL in any version received before the date"
    else:
        res, status = {}, why
    e = {"rc": v["rc"], "read_rc": read_rc or "", "tried": tried, "final": final, "status": status, "res": res,
         "at": f"{kst_now():%Y-%m-%d %H:%M:%S}"}
    if final or (not os.path.exists(p) and why != "not fetched yet"):   # an unanswered one is tried again later
        os.makedirs(XEXT, exist_ok=True)
        json.dump(e, open(p + ".tmp", "w"), ensure_ascii=False)
        os.replace(p + ".tmp", p)
    return e


FIN_COLS = ("ni", "ni_how", "nio", "nio_how", "nci_pl", "nci_pl_lines", "eqo", "eqo_how", "eq", "nci_bs",
            "nci_bs_lines", "eps", "eps_how", "hyb_ok", "hyb_eq", "hyb_dist", "div_paid", "div_paid_how", "share_issue",
            "share_issue_how", "cur", "n_rows", "old_ids")


def flush_job1(versions, uses, dt_of, I):
    F = fin_index(I["fin"])
    out, ext = [], {}
    for rc, v in sorted(versions.items(), key=lambda kv: (kv[1]["corp"], kv[1]["period"], kv[0])):
        p = ext_path(rc)
        e = json.load(open(p)) if os.path.exists(p) else None
        ext[rc] = e
        base = {"corp_code": v["corp"], "stock_code": v["stock"], "bsns_year": v["bsns_year"], "period": v["period"],
                "version_rcept_no": rc, "version_rcept_dt": v["dt"], "version_kind": v["kind"],
                "version_nm": v["nm"], "known_at": " ".join(v["dates"]), "served_rcept_no": v["served"],
                "served_dt": v["served_dt"], "fs_used_by_pull": v["fs_used"]}
        if e is None:
            out.append({**base, "read_rcept_no": "", "read_rcept_dt": "", "status": "not read yet", "fs": "", "col": ""})
            continue
        rr = e.get("read_rc") or ""
        any_row = False
        for fs in ("CFS", "OFS"):
            r = (e.get("res") or {}).get(fs)
            if not r:
                continue
            if not r["rows"]:
                if fs == v["fs_used"]:
                    out.append({**base, "read_rcept_no": rr, "read_rcept_dt": dt_of.get(rr, rr[:8]),
                                "status": e["status"] + (f" · {r['status']}" if r["status"] not in e["status"] else ""),
                                "fs": fs, "col": ""})
                    any_row = True
                continue
            alt = (r.get("alt") or {}).get("rows") or []
            for i, x in enumerate(r["rows"]):
                same_alt = "" if not r.get("alt") else int(i < len(alt) and all(
                    same(fnum(x.get(k)), fnum(alt[i].get(k))) for k in KEY))
                out.append({**base, "read_rcept_no": rr, "read_rcept_dt": dt_of.get(rr, rr[:8]),
                            "status": e["status"] if fs == v["fs_used"] else r["status"], "fs": fs, "col": i,
                            "fy": int(v["period"][:4]) - i, **{k: x.get(k) for k in FIN_COLS},
                            "rev": (r.get("rev") or [None] * 3)[i], "rev_how": r.get("rev_how", ""),
                            "xbrl_contexts": r["info"].get("contexts"), "xbrl_unplaced": r["info"].get("unplaced"),
                            "xbrl_hint": r["info"].get("hint"), "same_with_cache_wide_map": same_alt})
                any_row = True
        if not any_row:
            out.append({**base, "read_rcept_no": rr, "read_rcept_dt": dt_of.get(rr, rr[:8]) if rr else "",
                        "status": e["status"], "fs": "", "col": ""})
    pull.write_csv(os.path.join(OUT, "fin_asof.csv"), out)
    # per start date: the changes (no measure, no price)
    t = {D: collections.Counter() for D in L.DATES}
    cd_re, cd_ch = collections.defaultdict(set), collections.defaultdict(set)
    plan = {r["corp_code"]: dict(x.split(":") for x in r["latest_report"].split()) for r in I["plan"]}
    for corp, per, D, rc in uses:
        c = t[D]
        c["reports used"] += 1
        if rc is None:
            continue
        c["re-read needed"] += 1
        cd_re[D].add(corp)
        is_latest = plan.get(corp, {}).get(D[:4]) == per
        c["latest report L(D): re-read needed"] += int(is_latest)
        e = ext.get(rc) if rc != "?" else None
        fs = F[(corp, per)]["fs"]
        r = ((e or {}).get("res") or {}).get(fs)
        if not r or not r.get("rows"):
            c["not read"] += 1
            continue
        c["read"] += 1
        lat = F[(corp, per)]["cols"]
        anyc = any(changed(fnum(lat.get(i, {}).get(k)), fnum(r["rows"][i].get(k)))
                   for i in range(min(3, len(r["rows"]))) for k in KEY if i in lat)
        core = any(changed(fnum(lat.get(0, {}).get(k)), fnum(r["rows"][0].get(k))) for k in ("nio", "eqo"))
        c["changed > 1% (any key value, any column)"] += int(anyc)
        c["changed > 1% (nio or eqo, this year)"] += int(core)
        if is_latest:
            c["latest report L(D): changed > 1% (any key value)"] += int(anyc)
        if anyc:
            cd_ch[D].add(corp)
    rows = []
    for D in L.DATES:
        rows.append({"start_date": D, **t[D], "company-dates with a re-read report": len(cd_re[D]),
                     "company-dates with a change > 1%": len(cd_ch[D])})
    pull.write_csv(os.path.join(OUT, "fin_asof_changes.csv"), rows)
    return collections.Counter((e or {}).get("status", "not read yet").split(" (")[0] for e in ext.values())


def phase_reread(P, I, versions, uses, dt_of, U, reextract=False):
    order = {c: i for i, c in enumerate(L.company_order(U))}
    todo = sorted(versions.values(), key=lambda v: (order.get(v["corp"], 10 ** 9), v["period"], v["rc"]))
    n = 0
    for k, v in enumerate(todo, 1):
        made0 = P.c.made
        e = read_one(P, v, reextract=reextract)
        n += int(bool(e.get("final")))
        if P.c.made - made0 or k % 100 == 0 or k == len(todo):
            log(f"[{k}/{len(todo)}] {v['corp']} {v['period']} {v['rc']}: {e['status'][:80]} · "
                f"calls {P.c.made - made0} · day {P.c.day_total()} · read {n}")
        if P.c.made - P.at_commit >= COMMIT_EVERY:
            flush_job1(versions, uses, dt_of, I)
            P.commit_results(f"Test 02 step 1: statements as known on each start date, {n} of {len(todo)} versions read")
            P.at_commit = P.c.made
    return n, len(todo)


def estimate_all(P, I):
    versions, uses, dt_of = plan_job1(I)
    miss = sum(1 for v in versions.values()
               if not (P.c.cached(XEP, {"rcept_no": v["rc"], "reprt_code": "11011"}, ".zip")
                       or P.c.cached(XEP, {"rcept_no": v["rc"], "reprt_code": "11011"})))
    att = sum(1 for v in versions.values() if "첨부" in v["nm"] and len(v["chain"]) > 1)
    per_d = collections.Counter(D for _, _, D, rc in uses if rc)
    V = phase_validate(P, I, estimate=True)
    J2 = phase_irds(P, I, estimate=True)
    return {"V parser check (fnlttXbrl.xml, latest versions)": V["calls"],
            "J2 irdsSttus.json (one per company and report year)": J2["calls"],
            "J1 fnlttXbrl.xml (versions known on a start date)": miss,
            "J1 at most this many more if a 첨부정정 version has no XBRL (013 -> the version before it)": att,
            "total": V["calls"] + J2["calls"] + miss, "total with every fallback": V["calls"] + J2["calls"] + miss + att,
            "J1 company-report-dates to re-read, per start date": dict(sorted(per_d.items())),
            "J1 versions": len(versions), "J2 reports": J2["reports"]}


def run(client, git=True, max_calls=None, estimate=False, wait=False, sleep=time.sleep, now=kst_now,
        jobs=("V", "J2", "J1"), reextract=False):
    P = Rereader(client, git=git, max_calls=max_calls, sleep=sleep)
    P.cache_only = reextract
    I = load_inputs()
    if estimate:
        return estimate_all(P, I), P
    if wait:
        log("waiting for the 15:30 KST window")
        if not pull.wait_window(now, sleep):
            log("past 23:30 KST: nothing to do today")
            return "closed", P
    why, val, j1 = "finished", None, False
    versions, uses, dt_of = plan_job1(I)
    log(f"start: {client.day_total()} calls already counted today (cap {dart1.DAY_CAP}); stopped today: "
        f"{client.stopped_today()} · job 2: {len(irds_calls(I))} reports · job 1: {len(versions)} versions for "
        f"{sum(1 for u in uses if u[3])} company-report-dates")
    P.at_commit = client.made
    try:
        if "J2" in jobs:                          # the short job first, so it is done whatever happens to job 1
            phase_irds(P, I)
            P.commit_results("Test 02 step 1: 증자(감자) 현황 for the share-count gate")
        if "V" in jobs or "J1" in jobs:
            val = phase_validate(P, I)
            P.commit_results(f"Test 02 step 1: XBRL parser check, {val['match']} of {val['compared']} reports match")
        P.at_commit = client.made
        if "J1" in jobs:
            if not val or not val["ok"]:
                why = "job 1 not run: the parser check did not pass"
                log("!! " + why)
            else:
                j1 = True
                n, of = phase_reread(P, I, versions, uses, dt_of, I["U"], reextract=reextract)
                why = f"finished: {n} of {of} versions read"
    except Stop as e:
        why = f"stopped: {e}"
    except Exception as e:                        # log (without the key), still write and commit what is done
        import traceback
        why = f"error: {type(e).__name__} {clean(str(e))[:200]}"
        log(clean(traceback.format_exc())[-3000:])
    st = {}
    if j1 or os.path.isdir(XEXT) and os.listdir(XEXT):
        try:
            st = flush_job1(versions, uses, dt_of, I)
        except Exception as e:
            log("  ! writing fin_asof.csv failed:", type(e).__name__, clean(str(e))[:200])
    log(f"{why} · calls made by this run {client.made} · by status {dict(client.by_status)} · day total "
        f"{client.day_total()} · job 1 versions by status {dict(st)}")
    P.commit_results(f"Test 02 step 1: statements as known on each start date and 증자(감자) 현황 ({why[:70]})")
    return why, P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--no-git", action="store_true")
    ap.add_argument("--max-calls", type=int)
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--jobs", default="V,J2,J1")
    ap.add_argument("--reextract", action="store_true", help="read the cached zips again (no call)")
    a = ap.parse_args()
    os.makedirs(dart1.CACHE, exist_ok=True)
    lock = open(os.path.join(dart1.CACHE, "pull.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log("another pull is running (lock held): not starting")
        return 2
    try:
        jobs = tuple(x.strip() for x in a.jobs.split(",") if x.strip())
        if a.estimate:
            os.environ.setdefault("DART_API_KEY", "")
            client = Dart(transport=lambda *x: (_ for _ in ()).throw(RuntimeError("estimate makes no call")))
            res, _ = run(client, git=False, estimate=True)
            log("estimate: " + json.dumps(res, ensure_ascii=False))
            return 0
        if a.reextract:
            os.environ.setdefault("DART_API_KEY", "")
            client = Dart(transport=lambda *x: (_ for _ in ()).throw(RuntimeError("--reextract makes no call")))
        else:
            client = Dart()
        if a.reextract:
            why, _ = run(client, git=not a.no_git, jobs=jobs, reextract=True)
        else:
            why, _ = run(client, git=not a.no_git, max_calls=a.max_calls, wait=a.wait, jobs=jobs)
        log("EXIT", why)
        return 0
    except Exception as e:                       # never let a traceback carry a URL with the key
        log("EXIT error:", type(e).__name__, clean(str(e))[:500])
        import traceback
        log(clean(traceback.format_exc())[-3000:])
        return 1


if __name__ == "__main__":
    sys.exit(main())
