"""Offline test of reread.py, xbrl1.py and gate1.py (no network, no DART call): mock replies, a fake clock, temporary
folders. The mock serves the four XBRL zips the pull's probe cached (2017-12-17) as its bodies.
    python step1/scripts/test_reread_offline.py <the pull's raw cache folder, C/raw> [more folders with cached replies]
Checks: the parser reproduces the cached fnlttSinglAcntAll values from the latest-version zips; the original of a
corrected report gives its own values; every try is counted (errors and retries included) and the count matches the
mock's requests; the window (no call before 15:30, none after CLOSE_AT, --wait waits); the day cap; an over-limit
reply in XML or JSON stops the day and the next start makes no call; 15 failed calls in a row stop the run; a broken
zip is not cached; 013 falls back to the version before; resume from the cache costs no call; --estimate and
--reextract make no call; the key never reaches a log, a counter, the cache or an output file."""
import os, sys, json, glob, tempfile, datetime as dt, io, contextlib, shutil, csv, zipfile

T = tempfile.mkdtemp(prefix="br02rrtest_", dir=os.environ.get("BR02_SCRATCH", "/tmp/claude-0/-home-user-baepsae/1e263423-8dac-53f1-985c-907b07f88dab/scratchpad"))
KEY = "SECRETKEY0123456789abcdef0123456789abcd"
os.environ.update({"BR02S1_CACHE": f"{T}/cache", "BR02_COUNT": f"{T}/calls.json", "BR02_CALLS_CSV": f"{T}/calls.csv",
                   "BR02S1_READ_DIRS": "", "BR02S1_OUT": f"{T}/out", "DART_API_KEY": KEY, "BR02_GAP": "0",
                   "BR02_VALIDATE_N": "2", "BR02_VALIDATE_MIN_N": "2"})
os.makedirs(f"{T}/out")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dart1, pull, s1lib as L, xbrl1, reread as R, gate1          # noqa: E402

SRC = [a for a in sys.argv[1:]] or ["/tmp/claude-0/-home-user-baepsae/1e263423-8dac-53f1-985c-907b07f88dab/scratchpad/br02cache/raw"]
KST = dart1.KST
XEP = "fnlttXbrl.xml"


def src(name):
    for d in SRC:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    raise SystemExit("not in the given cache folders: " + name)


ZIPS = {}                                         # rcept_no -> zip bytes (the probe's cached zips)
for rc in ("20180402004048", "20180614000626", "20170331004435", "20170810000569"):
    ZIPS[rc] = open(src(dart1.cache_name(XEP, {"rcept_no": rc, "reprt_code": "11011"})[0] + ".zip"), "rb").read()
REPLY = {}                                        # the cached latest answers, copied into the test cache (hints)
os.makedirs(dart1.RAW, exist_ok=True)
for corp, y in (("00100717", "2016"), ("00100258", "2017")):
    prm = {"corp_code": corp, "bsns_year": y, "reprt_code": "11011", "fs_div": "CFS"}
    n = dart1.cache_name("fnlttSinglAcntAll.json", prm)[0] + ".json"
    shutil.copy(src(n), os.path.join(dart1.RAW, n))
    REPLY[corp] = json.load(open(src(n)))["reply"]


class Clock:
    def __init__(self, t):
        self.t = t

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += dt.timedelta(seconds=s)


XML013 = "<?xml version='1.0' encoding='UTF-8'?><result><status>013</status><message>조회된 데이타가 없습니다.</message></result>"
XML020 = "<?xml version='1.0' encoding='UTF-8'?><result><status>020</status><message>사용한도를 초과하였습니다.</message></result>"


class Mock:
    def __init__(self, clock=None, secs=0):
        self.n = 0
        self.seen = []
        self.script = {}          # rcept_no or corp_code -> list of scripted answers (consumed first)
        self.clock, self.secs = clock, secs

    def __call__(self, ep, params, timeout):
        self.n += 1
        self.seen.append((ep, dict(params)))
        assert "crtfc_key" not in params
        if self.clock and self.secs:
            self.clock.sleep(self.secs)           # a zip takes time
        k = params.get("rcept_no") or params.get("corp_code")
        if self.script.get(k):
            a = self.script[k].pop(0)
            if isinstance(a, Exception):
                raise a
            return a
        if ep == XEP:
            if params["rcept_no"] in ZIPS:
                return 200, ZIPS[params["rcept_no"]]
            return 200, XML013.encode()
        if ep == "irdsSttus.json":
            if params["corp_code"] == "00100717":
                return 200, json.dumps({"status": "000", "message": "정상", "list": [
                    {"rcept_no": "20170331004435", "corp_code": "00100717", "isu_dcrs_de": "2016.06.01",
                     "isu_dcrs_stle": "무상증자", "isu_dcrs_stock_knd": "보통주", "isu_dcrs_qy": "1,000,000",
                     "isu_dcrs_mstvdv_fval_amount": "500", "isu_dcrs_mstvdv_amount": "-", "stlm_dt": "2016-12-31"},
                    {"rcept_no": "20170331004435", "corp_code": "00100717", "isu_dcrs_de": "2016.09.01",
                     "isu_dcrs_stle": "유상증자(제3자배정)", "isu_dcrs_stock_knd": "보통주", "isu_dcrs_qy": "200,000",
                     "isu_dcrs_mstvdv_fval_amount": "500", "isu_dcrs_mstvdv_amount": "3,000",
                     "stlm_dt": "2016-12-31"}]}, ensure_ascii=False).encode()
            return 200, json.dumps({"status": "013", "message": "조회된 데이타가 없습니다."}, ensure_ascii=False).encode()
        return 200, json.dumps({"status": "013", "message": "조회된 데이타가 없습니다."}).encode()


# ── the study's inputs, made up around the four real zips ──────────────────────────────────────────────────────────
def rep_row(corp, nm, rc, d, per, kind):
    return {"corp_code": corp, "stock_code": "0" + corp[-5:], "corp_name": corp, "corp_cls_now": "K", "report_nm": nm,
            "period": per, "kind": kind, "rcept_no": rc, "rcept_dt": d, "rm": ""}


REPORTS = [rep_row("00100717", "사업보고서 (2016.12)", "20170331004435", "20170331", "2016.12", "orig"),
           rep_row("00100717", "[기재정정]사업보고서 (2016.12)", "20170810000569", "20170811", "2016.12", "corr"),
           # made-up dates for 00100258, so its original is the version known at 2018-04-02
           rep_row("00100258", "사업보고서 (2017.12)", "20180402004048", "20180330", "2017.12", "orig"),
           rep_row("00100258", "[기재정정]사업보고서 (2017.12)", "20180614000626", "20180614", "2017.12", "corr"),
           # a made-up company: its original (A) has a zip, the 첨부정정 before the date (B) has none, the latest (C)
           # was filed after the date
           rep_row("00000009", "사업보고서 (2016.12)", "20170331004435", "20170331", "2016.12", "orig"),
           rep_row("00000009", "[첨부정정]사업보고서 (2016.12)", "20170401000001", "20170401", "2016.12", "corr"),
           rep_row("00000009", "[기재정정]사업보고서 (2016.12)", "20170901000002", "20170901", "2016.12", "corr"),
           # a company whose served version was received before the date: nothing to re-read
           rep_row("00000008", "사업보고서 (2016.12)", "20170330000003", "20170330", "2016.12", "orig")]


def fin_rows(corp, per, served, served_dt, reply, kind="corr"):
    got, _ = L.read_fin(reply)
    out = []
    for i, x in enumerate(got):
        out.append({"corp_code": corp, "stock_code": "0" + corp[-5:], "bsns_year": per[:4], "fs": "CFS",
                    "cfs_status": "000", "period": per, "served_rcept_no": served, "served_dt": served_dt,
                    "served_kind": kind, "first_dt": "", "fy": int(per[:4]) - i, "col": str(i),
                    **{k: ("" if x.get(k) is None else str(x.get(k))) for k in R.FIN_COLS}})
    return out


FIN = (fin_rows("00100717", "2016.12", "20170810000569", "20170811", REPLY["00100717"])
       + fin_rows("00100258", "2017.12", "20180614000626", "20180614", REPLY["00100258"])
       + fin_rows("00000009", "2016.12", "20170901000002", "20170901", REPLY["00100717"])
       + fin_rows("00000008", "2016.12", "20170330000003", "20170330", REPLY["00100717"], "orig"))
for r in FIN:
    if r["corp_code"] == "00000009":
        r["bsns_year"] = "2016"
PLAN = [{"corp_code": "00100717", "latest_report": "2017:2016.12 2018:2016.12"},
        {"corp_code": "00100258", "latest_report": "2018:2017.12"},
        {"corp_code": "00000009", "latest_report": "2017:2016.12"},
        {"corp_code": "00000008", "latest_report": "2017:2016.12"}]
U = {"00100717": {"stock": "100717", "name": "A", "dates": ["2017-04-03", "2018-04-02"]},
     "00100258": {"stock": "100258", "name": "B", "dates": ["2018-04-02"]},
     "00000009": {"stock": "000009", "name": "C", "dates": ["2017-04-03"]},
     "00000008": {"stock": "000008", "name": "D", "dates": ["2017-04-03"]}}
TARGETS = [{"corp_code": "00100717", "stock_code": "100717", "report_year": "2016", "target": "무상증자 / 주식배당 ratio"},
           {"corp_code": "00000009", "stock_code": "000009", "report_year": "2016", "target": "unmatched"}]
R.load_inputs = lambda: {"reports": REPORTS, "fin": FIN, "plan": PLAN, "targets": TARGETS, "U": U}
R.validation_sample = lambda I, n=2: [("00100717", "2016.12", "2016", "CFS", "20170810000569"),
                                      ("00100258", "2017.12", "2017", "CFS", "20180614000626")]

ok = []
logs = []


def check(cond, what):
    ok.append((bool(cond), what))
    print(("PASS " if cond else "FAIL ") + what)


def day(clock):
    st = json.load(open(dart1.COUNT_PATH)) if os.path.exists(dart1.COUNT_PATH) else {"days": {}}
    return st["days"].get(clock.now().date().isoformat(), {"total": 0})


def csv_total(clock):
    if not os.path.exists(dart1.CALLS_CSV):
        return 0
    return sum(int(r["calls"]) for r in csv.DictReader(open(dart1.CALLS_CSV)) if r["kst_date"] == clock.now().date().isoformat())


def run(clock, mock, **kw):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        c = dart1.Dart(transport=mock, now=clock.now, sleep=clock.sleep)
        why, P = R.run(c, git=False, sleep=clock.sleep, now=clock.now, **kw)
    logs.append(buf.getvalue())
    return why, c, buf.getvalue()


def rows(name):
    p = f"{T}/out/{name}"
    return list(csv.DictReader(open(p, encoding="utf-8"))) if os.path.exists(p) else []


# 0. xml status, the parser on the four zips, with no call
check(dart1.xml_status(XML020.encode()) == {"status": "020", "message": "사용한도를 초과하였습니다."}, "XML status parsed")
check(dart1.xml_status(b"<html>gateway</html>") is None, "an HTML page is no status")
cl0 = dart1.Dart(transport=lambda *a: (_ for _ in ()).throw(AssertionError("no call")))
for corp, y, rc in (("00100717", "2016", "20170810000569"), ("00100258", "2017", "20180614000626")):
    z = zipfile.ZipFile(io.BytesIO(ZIPS[rc]))
    files = {n: z.read(n) for n in z.namelist()}
    ref, _ = L.read_fin(REPLY[corp])
    for mode in ("report", "cache"):
        got = R.read_version(files, rc, corp, y, cl0, ("CFS",), modes=(mode,))["CFS"]
        same = got["status"] == "ok" and all(R.same(R.fnum(ref[i].get(k)), R.fnum(got["rows"][i].get(k)))
                                             for i in range(3) for k in R.KEY + R.MORE)
        check(same, f"latest-version zip {rc} reproduces the cached fnlttSinglAcntAll values ({mode} statement map)")

# 1. before 15:30: no call
clk = Clock(dt.datetime(2026, 12, 29, 15, 0, tzinfo=KST))
m = Mock()
why, c, out = run(clk, m)
check(m.n == 0 and why.startswith("stopped: outside"), f"no call before 15:30 ({why})")

# 2. --wait from 14:00: the first call is at 15:30 or later; the whole run is counted
clk = Clock(dt.datetime(2026, 12, 29, 14, 0, tzinfo=KST))
m = Mock(clk, secs=2)
first_t = []


def timed(ep, params, timeout):
    first_t.append(clk.now())
    return m(ep, params, timeout)


why, c, out = run(clk, timed, wait=True)
check(first_t and first_t[0].time() >= dt.time(15, 30), f"--wait: first call at {first_t[0]:%H:%M:%S}")
check(why.startswith("finished"), f"run finishes ({why})")
check(m.n == day(clk)["total"] == csv_total(clk) == c.made, f"every try counted: mock {m.n}, counter "
      f"{day(clk)['total']}, calls.csv {csv_total(clk)}, client {c.made}")
calls_log = open(dart1.LOG_PATH).read().strip().splitlines()
check(len(calls_log) == m.n, f"calls.log has one line per call ({len(calls_log)})")
V = rows("xbrl_validation.csv")
check(len(V) == 2 and all(r["report_key_match"] == "1" for r in V), "parser check: 2 of 2 latest versions match")
A = rows("fin_asof.csv")
a717 = [r for r in A if r["corp_code"] == "00100717" and r["fs"] == "CFS" and r["col"] == "0"]
check(len(a717) == 1 and a717[0]["read_rcept_no"] == "20170331004435" and a717[0]["nio"] == "-36244701362"
      and a717[0]["eqo"] == "109176331213" and a717[0]["status"] == "ok",
      "00100717 FY2016 as known on 2017-04-03: the original's own values")
a258 = [r for r in A if r["corp_code"] == "00100258" and r["fs"] == "CFS" and r["col"] == "0"]
ref258, _ = L.read_fin(REPLY["00100258"])
check(len(a258) == 1 and a258[0]["read_rcept_no"] == "20180402004048"
      and R.same(R.fnum(a258[0]["nio"]), ref258[0]["nio"]), "00100258 FY2017 original = latest (unchanged)")
a9 = [r for r in A if r["corp_code"] == "00000009" and r["col"] == "0" and r["fs"] == "CFS"]
check(len(a9) == 1 and a9[0]["version_rcept_no"] == "20170401000001" and a9[0]["read_rcept_no"] == "20170331004435"
      and "earlier version" in a9[0]["status"], "013 for the 첨부정정: the version before it is read, and said so")
check(dart1.Dart(transport=m).cached(XEP, {"rcept_no": "20170401000001", "reprt_code": "11011"}) is not None,
      "the 013 answer is cached")
check(not any(r["corp_code"] == "00000008" for r in A), "a report served before the date is not re-read")
S = {r["start_date"]: r for r in rows("fin_asof_changes.csv")}
check(S["2017-04-03"]["re-read needed"] == "2" and S["2017-04-03"]["changed > 1% (nio or eqo, this year)"] == "2"
      and S["2018-04-02"]["re-read needed"] == "1" and S["2018-04-02"]["changed > 1% (nio or eqo, this year)"] == "0",
      "per start date: re-read and changed counts")
I_ = rows("irds.csv")
check(len([r for r in I_ if r["corp_code"] == "00100717" and r["item"]]) == 2
      and [r["status"] for r in I_ if r["corp_code"] == "00000009"] == ["013"], "irds.csv: items and a 013 row")
check(len(glob.glob(f"{dart1.RAW}/*.zip")) == 4, "the four zips are cached")

# 3. resume: nothing new to call
n0 = m.n
why, c, out = run(clk, timed)
check(m.n == n0 and c.made == 0, f"resume from the cache makes no call ({why})")

# 4. --estimate and --reextract make no call
c_est = dart1.Dart(transport=lambda *a: (_ for _ in ()).throw(AssertionError("estimate called")), now=clk.now)
res, _ = R.run(c_est, git=False, estimate=True)
check(res["total"] == 0, f"estimate after the run: 0 calls left ({res['total']})")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    c_rx = dart1.Dart(transport=lambda *a: (_ for _ in ()).throw(AssertionError("reextract called")), now=clk.now)
    why_rx, _ = R.run(c_rx, git=False, reextract=True, now=clk.now)
logs.append(buf.getvalue())
check(why_rx.startswith("finished") and c_rx.made == 0, f"--reextract reads the cache only ({why_rx})")

# 5. a fresh cache for the stop tests
def fresh():
    shutil.rmtree(f"{T}/cache", ignore_errors=True)
    os.makedirs(dart1.RAW)
    for corp, y in (("00100717", "2016"), ("00100258", "2017")):
        prm = {"corp_code": corp, "bsns_year": y, "reprt_code": "11011", "fs_div": "CFS"}
        n = dart1.cache_name("fnlttSinglAcntAll.json", prm)[0] + ".json"
        shutil.copy(src(n), os.path.join(dart1.RAW, n))
    for f in glob.glob(f"{T}/out/*"):
        os.remove(f)


# 5a. XML over-limit reply on a zip: the day stops; the next start that day makes no call
fresh()
clk = Clock(dt.datetime(2026, 12, 30, 16, 0, tzinfo=KST))
m = Mock()
m.script["20170331004435"] = [(200, XML020.encode())]
why, c, out = run(clk, m)
check("stop reply" in why and "020" in why, f"XML 020 stops ({why})")
n1 = m.n
why, c, out = run(clk, m)
check(m.n == n1 and "stopped for today" in why, f"next start the same day makes no call ({why})")
check(m.n == day(clk)["total"] == csv_total(clk), "stop day counted")

# 5b. JSON over-limit reply on irdsSttus
fresh()
clk = Clock(dt.datetime(2026, 12, 31, 16, 0, tzinfo=KST))
m = Mock()
m.script["00100717"] = [(200, json.dumps({"status": "020", "message": "사용한도를 초과하였습니다."}).encode())]
why, c, out = run(clk, m)
check("stop reply" in why and m.n == 1, f"JSON 020 stops at the first call ({why})")

# 5c. 15 failed calls in a row (zip endpoint; the JSON endpoint uses pull.py's own get, tested there)
fresh()
clk = Clock(dt.datetime(2027, 1, 4, 16, 0, tzinfo=KST))
m = Mock()
for i in range(10):
    m.script[f"2017010100{i:04d}"] = [(500, b"<html>error</html>")] * 3
P5 = R.Rereader(dart1.Dart(transport=m, now=clk.now, sleep=clk.sleep), git=False, sleep=clk.sleep)
why = ""
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    try:
        for i in range(10):
            P5.get_zip(XEP, {"rcept_no": f"2017010100{i:04d}", "reprt_code": "11011"})
    except dart1.Stop as e:
        why = str(e)
logs.append(buf.getvalue())
check("15 failed calls in a row" in why and m.n == 15 == day(clk)["total"], f"15 failures stop ({why}, {m.n} calls)")

# 5d. a broken zip is not cached and is tried again
fresh()
clk = Clock(dt.datetime(2027, 1, 5, 16, 0, tzinfo=KST))
m = Mock()
m.script["20170810000569"] = [(200, b"PK\x03\x04broken")]
why, c, out = run(clk, m, jobs=("V",))
ss = [p for e, p in m.seen if p.get("rcept_no") == "20170810000569"]
check(len(ss) == 2 and c.by_status.get("EXC-BadZipFile") == 1 and rows("xbrl_validation.csv")[0]["xbrl_status"] == "000-zip",
      "a broken zip is counted, not cached, and tried again")

# 5e. no new call after CLOSE_AT; the client refuses after 23:30
fresh()
clk = Clock(dt.datetime(2027, 1, 6, 23, 26, 50, tzinfo=KST))
m = Mock(clk, secs=8)
why, c, out = run(clk, m)
check(why.startswith("stopped: no new call after 23:27") and clk.now().time() < dt.time(23, 30)
      and m.n == 2, f"no new call after 23:27 ({why}, {m.n} calls, ends {clk.now():%H:%M:%S})")
clk = Clock(dt.datetime(2027, 1, 6, 23, 31, tzinfo=KST))
c2 = dart1.Dart(transport=m, now=clk.now, sleep=clk.sleep)
try:
    c2.get("irdsSttus.json", {"corp_code": "x", "bsns_year": "2016", "reprt_code": "11011"})
    check(False, "the client refuses after 23:30")
except dart1.Stop as e:
    check("outside" in str(e), "the client refuses after 23:30")

# 5f. the day cap
fresh()
clk = Clock(dt.datetime(2027, 1, 7, 16, 0, tzinfo=KST))
m = Mock()
cap0 = dart1.DAY_CAP
dart1.DAY_CAP = 3
why, c, out = run(clk, m)
dart1.DAY_CAP = cap0
check("day cap 3 reached" in why and m.n == 3 == day(clk)["total"], f"day cap ({why})")

# 6. gate1 pieces
check(gate1.sce_kind("유상증자") == "유상증자" and gate1.sce_kind("무상증자") == "무상증자/주식배당"
      and gate1.sce_kind("주식배당") == "무상증자/주식배당" and gate1.sce_kind("자기주식소각") == "소각"
      and gate1.sce_kind("기초자본") is None and gate1.sce_kind("연차배당") is None, "statement-of-changes line kinds")
_bs = gate1.bs_lines
gate1.bs_lines = lambda corp, y, fs: ((5_000_000_000.0, 5_000_000_000.0), "", None, "")
rws = {2019: {"out": 10_000_000.0, "rescaled": ""}, 2020: {"out": 10_000_000_000.0, "rescaled": ""},
       2021: {"out": 10_100_000.0, "rescaled": ""}}
lg = gate1.rescale_unit_errors("x", rws, {("x", 2020): "CFS"}, {2020: 500.0})
check(rws[2020]["out"] == 10_000_000.0 and lg[0]["check"] == "ok", "a x1,000 count is rescaled when 자본금 / 액면가 agrees")
rws = {2019: {"out": 10_000_000.0, "rescaled": ""}, 2020: {"out": 10_000_000_000.0, "rescaled": ""},
       2021: {"out": 10_100_000.0, "rescaled": ""}}
lg = gate1.rescale_unit_errors("x", rws, {("x", 2020): "CFS"}, {2020: 100.0})
check(2020 not in rws and lg[0]["check"] == "over 5%", "else that year has no share count")
gate1.bs_lines = _bs
check(gate1.needs_ratio("2 statements: 무상증자 / 주식배당 (basis, needs a ratio)")
      and not gate1.needs_ratio("2 statements: real issue (자본변동표)"), "which pairs need a ratio")

# 7. no key anywhere
blob = "".join(logs)
for p in glob.glob(f"{T}/**/*", recursive=True):
    if os.path.isfile(p):
        blob += open(p, "rb").read().decode("utf-8", "replace")
check(KEY not in blob, "the key is in no log, counter, cache or output file")

print(f"\n{sum(1 for a, _ in ok if a)} passed, {sum(1 for a, _ in ok if not a)} failed · temp {T}")
sys.exit(0 if all(a for a, _ in ok) else 1)
