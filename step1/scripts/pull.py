"""Test 02, step 1: the resumable DART pull (research only).

    python step1/scripts/pull.py [--wait] [--no-git] [--max-calls N] [--estimate]

Phases, in order, each resumable from the cache (a re-run makes no call for anything already answered):
  L  the all-company 사업보고서 list (receipt dates of every version) -> step1/reports.csv, then the plan -> step1/plan.csv
  D  the delisting classes (failed / merged or taken over; spec change of 2026-12-17) -> step1/delisting_classes.*,
     step1/delisting_dart.csv (see delist_classes.py; DART only for 21 companies whose KRX reason needs it)
  M  company by company, in a fixed random order (seed in s1lib.SEED): alotMatter for each latest report, then per report
     from FY2015: fnlttSinglAcntAll CFS (OFS when CFS has no data) and stockTotqySttus; for companies delisted since,
     the share-count decisions and exchange-filing titles. A company is "done" when every task has a final answer.
Extracted values are rebuilt into step1/*.csv from the per-company files and committed (and pushed) at least every
500 calls and when the pull stops.

Stops cleanly (flush, commit, push) on: 23:30 KST, the day cap (8,000 calls including step 0's), the first
over-limit / key reply (no retry that day), 15 failed calls in a row, or --max-calls. --wait sleeps until 15:30 KST
first. --estimate makes no call: it counts what is still to pull from the cache alone.
"""
import os, sys, csv, json, time, glob, fcntl, argparse, subprocess, datetime as dt, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dart1                                   # noqa: E402
from dart1 import Dart, Stop, clean, KST, WINDOW, kst_now   # noqa: E402
import s1lib as L                              # noqa: E402

OUT = os.environ.get("BR02S1_OUT", L.STEP1)
EXT = os.path.join(dart1.CACHE, "ext")
COMMIT_EVERY = int(os.environ.get("BR02S1_COMMIT_EVERY", "500"))
MAX_FAIL_RUN = 15
TRANSIENT = ("900", "None", "")
BRANCH_NAME = "research/br-test-02"
TRAILER = ("Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
           "Claude-Session: https://claude.ai/code/session_01THEDvaVgXEGTc51bivEoJb")


def log(*a):
    print(clean(f"{kst_now():%m-%d %H:%M:%S} " + " ".join(str(x) for x in a)), flush=True)


class Puller:
    def __init__(self, client, git=True, max_calls=None, sleep=time.sleep):
        self.c = client
        self.git = git
        self.max_calls = max_calls
        self.sleep = sleep
        self.fail_run = 0
        self.at_commit = 0
        self.stats = collections.Counter()
        self.errs = {}
        os.makedirs(EXT, exist_ok=True)

    # ---- one call with retries (every try is counted by the client) ----------------------------------------------
    def get(self, ep, params):
        st, j, how = None, None, None
        for attempt in range(3):
            if self.max_calls is not None and self.c.made >= self.max_calls and not self.c.cached(ep, params):
                raise Stop(f"--max-calls {self.max_calls} reached")
            j, st, how = self.c.get(ep, params)
            self.stats[f"{ep}:{how}:{st}"] += 1
            if how == "cache" or st in ("000", "013"):
                self.fail_run = 0
                return j, st, how
            transient = st.startswith("EXC-") or st.startswith("HTTP") or st in TRANSIENT
            if not transient:
                self.fail_run = 0
                return j, st, how                 # a definite answer that is not data (e.g. 100 bad field): no retry
            self.fail_run += 1
            log(f"  ! {ep} {clean(json.dumps(params, ensure_ascii=False))} -> {st} (try {attempt + 1} of 3)")
            if self.fail_run >= MAX_FAIL_RUN:
                raise Stop(f"{MAX_FAIL_RUN} failed calls in a row (last {st})")
            self.sleep(2 * (attempt + 1))
        return j, st, how

    # ---- phase L ---------------------------------------------------------------------------------------------------
    def phase_list(self, estimate=False):
        rows, missing = [], 0
        for a, b in L.list_windows():
            page, tp = 1, 1
            while page <= tp:
                params = L.list_params(a, b, page)
                if estimate:
                    p = self.c.cached("list.json", params)
                    if not p:
                        missing += 1 if page == 1 else 0
                        break
                    j, st = json.load(open(p))["reply"], None
                    st = str(j.get("status"))
                else:
                    j, st, _ = self.get("list.json", params)
                if st == "013":
                    break
                if st != "000":
                    raise Stop(f"list.json {a}-{b} page {page}: status {st} — the report list must be complete before the plan")
                tp = int(j.get("total_page") or 1)
                rows += L.parse_list_items(j.get("list"))
                page += 1
        return rows, missing

    # ---- phase D: delisting classes (spec change of 2026-12-17) ---------------------------------------------------
    def phase_delist(self):
        """Classify the companies that left the market (DART lookups only for KRX reasons that need them). Writes the
        three delisting files only when every lookup has a final answer. A Stop (window, cap, over-limit) propagates;
        any other failure is logged loudly and the pull goes on without the classification."""
        import delist_classes as DC
        try:
            rows = DC.load_delisted()
            out, lg = DC.classify(rows, self.get)
        except Stop:
            raise
        except Exception as e:
            log(f"!! delisting classes NOT written: {type(e).__name__}: {clean(str(e))[:300]}")
            self.stats["delist_failed"] += 1
            return False
        DC.write_all(OUT, out, lg, write_csv)
        n = collections.Counter((r["class"], r["source"]) for r in out)
        log(f"delisting classes: {len(out)} companies · lookups {len(lg)} "
            f"(new calls {sum(1 for x in lg if x['how'] == 'call')}) · {dict(n)}")
        return True

    # ---- one company -----------------------------------------------------------------------------------------------
    def company(self, corp, info, plan, idx):
        tasks = L.tasks_for(corp, info, plan)
        ext = {"corp": corp, "stock": info["stock"], "fin": [], "div": [], "shr": [], "evt": [], "tasks": []}
        final = True
        periods = idx.get(corp, {})
        by_rc = {v[0]: (p, v) for p, d in periods.items() for v in d["versions"]}
        year_period = {int(p[:4]): p for p in periods}

        def meta(rc_field, year):
            rc = (rc_field or "").split(";")[0]
            hit = by_rc.get(rc)
            per = hit[0] if hit else year_period.get(year, "")
            return {"period": per, "served_rcept_no": rc_field, "served_dt": rc[:8],
                    "served_kind": hit[1][2] if hit else ("" if not rc else "not_in_list"),
                    "first_dt": periods.get(per, {}).get("first_dt", "")}

        for kind, ep, params in tasks:
            y = int(params.get("bsns_year") or 0)
            if kind == "fin":
                j, st, how = self.get(ep, params)
                cfs_st, fs = st, "CFS"
                if st == "013":
                    j, st, how2 = self.get(ep, {**params, "fs_div": "OFS"})
                    fs, how = "OFS", f"{how}+{how2}"
                ext["tasks"].append([kind, y, ep, fs, cfs_st, st, how])
                if st == "000":
                    rows = self.safe(L.read_fin, corp, kind, y, j)
                    rows = rows[0] if rows else []
                    for r in rows:
                        m = meta(r["rcept_no"], y)
                        fy = (int(m["period"][:4]) if m["period"] else y) - r["col"]
                        ext["fin"].append({"corp_code": corp, "stock_code": info["stock"], "bsns_year": y, "fs": fs,
                                           "cfs_status": cfs_st, **m, "fy": fy,
                                           **{k: v for k, v in r.items() if k != "rcept_no"}})
                elif st != "013":
                    final = False
            elif kind in ("div", "shr"):
                j, st, how = self.get(ep, params)
                ext["tasks"].append([kind, y, ep, "", "", st, how])
                if st == "000":
                    r = self.safe(L.read_div if kind == "div" else L.read_shr, corp, kind, y, j)
                    if r:
                        m = meta(r["rcept_no"], y)
                        ext[kind].append({"corp_code": corp, "stock_code": info["stock"], "bsns_year": y, **m,
                                          **{k: v for k, v in r.items() if k != "rcept_no"}})
                elif st != "013":
                    final = False
            elif kind == "evt":
                j, st, how = self.get(ep, params)
                ext["tasks"].append([kind, 0, ep, "", "", st, how])
                if st == "000":
                    for e in self.safe(lambda x: L.read_evt(ep, x), corp, kind, ep, j) or []:
                        ext["evt"].append({"corp_code": corp, "stock_code": info["stock"], **e})
                elif st != "013":
                    final = False
        ext["done"] = final
        ext["parse_errors"] = self.errs.pop(corp, [])
        ext["at"] = f"{kst_now():%Y-%m-%d %H:%M:%S}"
        tmp = os.path.join(EXT, corp + ".json.tmp")
        json.dump(ext, open(tmp, "w"), ensure_ascii=False)
        os.replace(tmp, os.path.join(EXT, corp + ".json"))
        return ext

    def safe(self, fn, corp, kind, y, j):
        """A reader that fails on one odd reply must not stop the pull: the reply stays cached, the error is logged
        loudly and kept with the company (re-read later with --reextract, no call)."""
        try:
            return fn(j)
        except Exception as e:
            self.errs.setdefault(corp, []).append(f"{kind} {y}: {type(e).__name__} {clean(str(e))[:200]}")
            self.stats["parse_errors"] += 1
            log(f"  !! reader error {corp} {kind} {y}: {type(e).__name__} {clean(str(e))[:200]}")
            return None

    # ---- look-ahead probe -------------------------------------------------------------------------------------------
    def probe_xbrl(self, U, idx, n):
        """DART serves a report's latest version. Where a correction came after a start date, the values as known on
        that date are in the earlier version. Probe: fnlttXbrl.xml for the first and the last version of n reports
        corrected 30+ days after they were filed (2 calls each), to see whether the original is still served."""
        picks = []
        for corp in sorted(U):
            for per, d in sorted(idx.get(corp, {}).items()):
                v = d["versions"]
                if per >= "2016" and len(v) >= 2 and v[0][2] == "orig" and \
                        (dt.date.fromisoformat(f"{v[-1][1][:4]}-{v[-1][1][4:6]}-{v[-1][1][6:]}")
                         - dt.date.fromisoformat(f"{v[0][1][:4]}-{v[0][1][4:6]}-{v[0][1][6:]}")).days > 30:
                    picks.append((corp, per, v[0][0], v[-1][0]))
                    break
            if len(picks) >= n:
                break
        for corp, per, a, b in picks:
            for rc in (a, b):
                files, st, how = self.c.get_zip("fnlttXbrl.xml", {"rcept_no": rc, "reprt_code": "11011"})
                log(f"  xbrl probe {corp} {per} {rc}: {st} ({how}) files "
                    f"{sorted((k, len(v)) for k, v in (files or {}).items())[:6]}")

    # ---- output ----------------------------------------------------------------------------------------------------
    def flush(self, U, plans, order):
        exts = {}
        for p in glob.glob(os.path.join(EXT, "*.json")):
            e = json.load(open(p))
            exts[e["corp"]] = e
        tables = {"fin": [], "div": [], "shr": [], "evt": []}
        tasks = []
        comp = []
        pos = {c: i + 1 for i, c in enumerate(order)}
        for corp in sorted(U):
            e = exts.get(corp)
            info, pl = U[corp], plans.get(corp, {})
            st = "not started" if e is None else ("done" if e.get("done") else "partial")
            comp.append({"corp_code": corp, "stock_code": info["stock"], "name": info["name"],
                         "order": pos[corp], "dates": " ".join(d[:4] for d in info["dates"]),
                         "delisted_on": info["delisted_on"] or "", "status": st,
                         "latest_report": " ".join(f"{D[:4]}:{(pl.get('L') or {}).get(D) or '-'}" for D in info["dates"]),
                         "fin_years": " ".join(map(str, pl.get("fin_years", []))),
                         "div_years": " ".join(map(str, pl.get("div_years", []))),
                         "pulled_at": (e or {}).get("at", ""),
                         "parse_errors": " | ".join((e or {}).get("parse_errors") or [])})
            if e is None:
                continue
            for k in tables:
                tables[k] += e.get(k, [])
            for t in e.get("tasks", []):
                tasks.append({"corp_code": corp, "kind": t[0], "year_or_page": t[1], "endpoint": t[2], "fs": t[3],
                              "cfs_status": t[4], "status": t[5], "source": t[6]})
        names = {"fin": "fin.csv", "div": "div.csv", "shr": "shares.csv", "evt": "events_dart.csv"}
        for k, rows in tables.items():
            write_csv(os.path.join(OUT, names[k]), rows)
        write_csv(os.path.join(OUT, "tasks.csv"), tasks)
        write_csv(os.path.join(OUT, "companies.csv"), comp)
        n = collections.Counter(c["status"] for c in comp)
        return n

    def commit(self, msg):
        files = ["step0/calls.csv"] + [f"step1/{f}" for f in ("reports.csv", "plan.csv", "fin.csv", "div.csv",
                                                            "shares.csv", "events_dart.csv", "events_repo.csv",
                                                            "repo_codes.txt", "tasks.csv", "companies.csv",
                                                            "delisting_classes.md", "delisting_classes.csv",
                                                            "delisting_dart.csv")]
        files = [f for f in files if os.path.exists(os.path.join(L.BRANCH, f))]
        if not self.git:
            return
        g = ["git", "-C", L.BRANCH]
        r = subprocess.run(g + ["add", "--"] + files, capture_output=True, text=True)
        if r.returncode:
            log("  ! git add failed:", r.stderr.strip()[:300])
            return
        if subprocess.run(g + ["diff", "--cached", "--quiet"]).returncode == 0:
            return
        r = subprocess.run(g + ["commit", "-q", "-m", f"{msg}\n\n{TRAILER}"], capture_output=True, text=True)
        if r.returncode:
            log("  ! git commit failed:", r.stderr.strip()[:300])
            return
        r = subprocess.run(g + ["push", "-q", "origin", BRANCH_NAME], capture_output=True, text=True, timeout=180)
        log("  committed" + (" and pushed" if r.returncode == 0 else f" (push failed: {r.stderr.strip()[:200]})"))


def write_csv(path, rows):
    tmp = path + ".tmp"
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["empty"])
        w.writeheader()
        for r in rows:
            w.writerow({k: fmt(r.get(k)) for k in keys})
    os.replace(tmp, path)


def fmt(v):
    if isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")):
            return ""
        return str(int(v)) if v.is_integer() and abs(v) < 1e18 else repr(v)
    return "" if v is None else v


def wait_window(now=kst_now, sleep=time.sleep):
    while True:
        t = now()
        if t.time() >= WINDOW[1]:
            return False
        if t.time() >= WINDOW[0]:
            return True
        start = t.replace(hour=WINDOW[0].hour, minute=WINDOW[0].minute, second=5, microsecond=0)
        sleep(max(1.0, min(300.0, (start - t).total_seconds())))


def run(client, git=True, max_calls=None, estimate=False, wait=False, sleep=time.sleep, now=kst_now, probe_xbrl=0,
        reextract=False):
    P = Puller(client, git=git, max_calls=max_calls, sleep=sleep)
    if wait and not estimate:
        log("waiting for the 15:30 KST window")
        if not wait_window(now, sleep):
            log("past 23:30 KST: nothing to do today")
            return "closed", P
    why = "finished"
    U = L.load_universe()
    order = L.company_order(U)
    plans = {}
    try:
        if not estimate:
            log(f"start: {client.day_total()} calls already counted today (cap {dart1.DAY_CAP}); "
                f"stopped today: {client.stopped_today()}")
        rows, missing = P.phase_list(estimate=estimate)
        uni = set(U)
        write_csv(os.path.join(OUT, "reports.csv"),
                  [r for r in rows if r["corp_code"] in uni and r["kind"] in ("orig", "corr", "ext")])
        idx = L.report_index(rows)
        log(f"report list: {len(rows)} rows, {sum(len(v) for v in idx.values())} company-periods"
            + (f" (estimate: {missing} windows not cached yet)" if estimate else ""))
        for corp in order:
            plans[corp] = L.plan_company(corp, U[corp], idx.get(corp, {}))
        write_csv(os.path.join(OUT, "plan.csv"), plan_rows(U, plans, order))
        if estimate:
            return estimate_calls(client, U, plans, order), P
        P.commit("Test 02 step 1: the annual-report list (all versions, receipt dates) and the pull plan")
        P.at_commit = client.made
        if P.phase_delist():
            P.commit("Test 02 step 1: how each company that left the market is classified (failed or merged / taken "
                     "over), before any outcome")
            P.at_commit = client.made
        if probe_xbrl:
            P.probe_xbrl(U, idx, probe_xbrl)
        n_done = 0
        for k, corp in enumerate(order, 1):
            p = os.path.join(EXT, corp + ".json")
            if os.path.exists(p) and json.load(open(p)).get("done"):
                if reextract:                      # read the cached replies again (no call: max_calls is 0)
                    P.company(corp, U[corp], plans[corp], idx)
                n_done += 1
                continue
            if reextract:
                continue
            made0 = client.made
            e = P.company(corp, U[corp], plans[corp], idx)
            n_done += int(e["done"])
            fs = collections.Counter(r["fs"] for r in e["fin"] if r["col"] == 0)
            log(f"[{k}/{len(order)}] {corp} {U[corp]['stock']} {U[corp]['name']}: {'done' if e['done'] else 'PARTIAL'}"
                f" · calls {client.made - made0} · reports {len(e['fin']) // 3} (CFS {fs['CFS']}, OFS {fs['OFS']})"
                f" · div {len(e['div'])} · shares {len(e['shr'])} · events {len(e['evt'])}"
                f" · day {client.day_total()} · companies done {n_done}")
            if client.made - P.at_commit >= COMMIT_EVERY:
                n = P.flush(U, plans, order)
                P.commit(f"Test 02 step 1: pulled values, {n['done']} of {len(U)} companies done")
                P.at_commit = client.made
    except Stop as e:
        why = f"stopped: {e}"
    n = P.flush(U, plans, order)
    if P.stats["parse_errors"]:
        log(f"!! {P.stats['parse_errors']} replies could not be read (kept in the cache; see parse_errors in companies.csv)")
    log(f"{why} · calls made by this run {client.made} · by status {dict(client.by_status)} · "
        f"day total {client.day_total() if not estimate else '-'} · companies {dict(n)}")
    if not estimate:
        P.commit(f"Test 02 step 1: pulled values, {n['done']} of {len(U)} companies done ({why[:60]})")
    return why, P


def plan_rows(U, plans, order):
    out = []
    pos = {c: i + 1 for i, c in enumerate(order)}
    for corp in sorted(U):
        info, pl = U[corp], plans[corp]
        out.append({"corp_code": corp, "stock_code": info["stock"], "name": info["name"],
                    "order": pos[corp], "dates": " ".join(d[:4] for d in info["dates"]),
                    "listed_today": info["listed_today"], "delisted_on": info["delisted_on"] or "",
                    "events_from": "repo" if info["repo_events"] else "dart",
                    "latest_report": " ".join(f"{D[:4]}:{pl['L'].get(D) or '-'}" for D in info["dates"]),
                    "no_report_dates": " ".join(D[:4] for D in info["dates"] if not pl["L"].get(D)),
                    "fin_years": " ".join(map(str, pl["fin_years"])), "div_years": " ".join(map(str, pl["div_years"])),
                    "tasks": len(L.tasks_for(corp, info, pl))})
    return out


def estimate_calls(client, U, plans, order):
    """Calls still to make (cache only, no call): statements are counted once per report plus the OFS calls the
    cache already shows are needed; uncached CFS calls get the OFS share seen in the cache."""
    c = collections.Counter()
    for corp in order:
        for kind, ep, params in L.tasks_for(corp, U[corp], plans[corp]):
            p = client.cached(ep, params)
            if not p:
                c[kind] += 1
                if kind == "fin":
                    c["fin_cfs_uncached"] += 1
                continue
            c[kind + "_cached"] += 1
            if kind == "fin" and str(json.load(open(p))["reply"].get("status")) == "013":
                c["fin_cfs013_cached"] += 1
                if not client.cached(ep, {**params, "fs_div": "OFS"}):
                    c["fin_ofs"] += 1
    return dict(c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--no-git", action="store_true")
    ap.add_argument("--max-calls", type=int)
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--probe-xbrl", type=int, default=0)
    ap.add_argument("--reextract", action="store_true", help="re-read every done company from the cache (no call)")
    a = ap.parse_args()
    os.makedirs(dart1.CACHE, exist_ok=True)
    lock = open(os.path.join(dart1.CACHE, "pull.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log("another pull is running (lock held): not starting")
        return 2
    try:
        if a.estimate:
            os.environ.setdefault("DART_API_KEY", "")
            client = Dart(transport=lambda *x: (_ for _ in ()).throw(RuntimeError("estimate makes no call")))
            why, _ = run(client, git=False, estimate=True)
            log("estimate:", json.dumps(why))
            return 0
        client = Dart()
        if a.reextract:
            why, _ = run(client, git=not a.no_git, max_calls=0, reextract=True)
        else:
            why, _ = run(client, git=not a.no_git, max_calls=a.max_calls, wait=a.wait, probe_xbrl=a.probe_xbrl)
        log("EXIT", why)
        return 0
    except Exception as e:                       # never let a traceback carry a URL with the key
        log("EXIT error:", type(e).__name__, clean(str(e))[:500])
        import traceback
        log(clean(traceback.format_exc())[-3000:])
        return 1


if __name__ == "__main__":
    sys.exit(main())
