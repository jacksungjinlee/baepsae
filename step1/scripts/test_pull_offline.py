"""Offline test of the step 1 pull (no network, no DART call): mock replies, a fake clock, temporary folders.
    python step1/scripts/test_pull_offline.py <folder with real cached replies to reuse as mock bodies>
Checks: every try is counted (errors and retries included) and the count matches the mock's requests; the window is
checked before every call and closes at 23:30; the day cap; the first over-limit reply stops the day and the next
start the same day makes no call; resume from the cache costs no call; the key never reaches a log, a counter, the
cache or an output file; the plan's receipt-date rule (late report -> the year before)."""
import os, sys, json, glob, tempfile, datetime as dt, io, contextlib, shutil, zipfile

T = tempfile.mkdtemp(prefix="br02s1test_", dir=os.environ.get("BR02_SCRATCH", "/tmp/claude-0/-home-user-baepsae/1e263423-8dac-53f1-985c-907b07f88dab/scratchpad"))
KEY = "SECRETKEY0123456789abcdef0123456789abcd"
os.environ.update({"BR02S1_CACHE": f"{T}/cache", "BR02_COUNT": f"{T}/calls.json", "BR02_CALLS_CSV": f"{T}/calls.csv",
                   "BR02S1_READ_DIRS": "", "BR02S1_OUT": f"{T}/out", "DART_API_KEY": KEY, "BR02_GAP": "0"})
os.makedirs(f"{T}/out")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dart1, pull, s1lib as L, delist_classes as DC          # noqa: E402

SRC = sys.argv[1]
KST = dart1.KST


def first(pattern, status="000", need=None):
    for f in sorted(glob.glob(os.path.join(SRC, pattern))):
        j = json.load(open(f))
        if str(j["reply"].get("status")) == status and (need is None or need(j)):
            return j["reply"]
    raise SystemExit("no sample for " + pattern)


CFS = first("fnlttSinglAcntAll_json__*", need=lambda j: "fs_div=CFS" in j["q"])
OFS = first("fnlttSinglAcntAll_json__*", need=lambda j: "fs_div=OFS" in j["q"] and "bsns_year=2016" in j["q"])
DIV = first("alotMatter_json__*")
SHR = first("stockTotqySttus_json__*")


class Clock:
    def __init__(self, t):
        self.t = t

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += dt.timedelta(seconds=s)


def item(corp, nm, rc, d):
    return {"corp_code": corp, "corp_name": corp, "stock_code": "0" + corp[-5:], "corp_cls": "K", "report_nm": nm,
            "rcept_no": rc, "rcept_dt": d, "rm": ""}


LIST1 = [item("00000001", "사업보고서 (2015.12)", "20160330000001", "20160330"),
         item("00000002", "사업보고서 (2015.12)", "20160330000002", "20160330")]
LIST2 = [item("00000001", "사업보고서 (2016.12)", "20170330000003", "20170330"),
         item("00000001", "[기재정정]사업보고서 (2016.12)", "20170501000004", "20170501"),
         item("00000002", "사업보고서 (2016.12)", "20170331000005", "20170331"),
         item("00000003", "사업보고서제출기한연장신고서 (2016.12)", "20170331000006", "20170331"),
         item("00000003", "사업보고서 (2015.12)", "20160331000007", "20160331"),
         item("00000003", "사업보고서 (2016.12)", "20170410000008", "20170410"),     # late: after 2017-04-03
         item("00000001", "사업보고서 (2017.12)", "20180330000009", "20180330"),
         item("00000003", "사업보고서 (2017.12)", "20180330000010", "20180330")]


class Mock:
    def __init__(self):
        self.n = 0
        self.seen = []
        self.script = {}          # (ep, key) -> list of scripted answers (consumed first)
        self.limit_after = None

    def __call__(self, ep, params, timeout):
        self.n += 1
        self.seen.append((ep, dict(params)))
        assert "crtfc_key" not in params
        if self.limit_after is not None and self.n > self.limit_after:
            return 200, json.dumps({"status": "020", "message": "사용한도를 초과하였습니다."}).encode()
        k = (ep, params.get("corp_code"), params.get("bsns_year"), params.get("fs_div"))
        if self.script.get(k):
            a = self.script[k].pop(0)
            if isinstance(a, Exception):
                raise a
            return a
        if ep == "fnlttXbrl.xml":
            zb = io.BytesIO()
            with zipfile.ZipFile(zb, "w") as z:
                z.writestr("x.xbrl", "<xbrl/>")
            return 200, zb.getvalue()
        if ep == "list.json":
            if params["bgn_de"] == "W1":
                body = {"status": "000", "total_page": 2, "page_no": int(params["page_no"]),
                        "list": LIST1 if params["page_no"] == "1" else LIST2}
            else:
                body = {"status": "013", "message": "조회된 데이타가 없습니다."}
        elif ep == "fnlttSinglAcntAll.json":
            if params["corp_code"] == "00000002" and params["fs_div"] == "CFS":
                body = {"status": "013", "message": "조회된 데이타가 없습니다."}
            else:
                body = CFS if params["fs_div"] == "CFS" else OFS
        elif ep == "alotMatter.json":
            body = DIV
        elif ep == "stockTotqySttus.json":
            body = SHR
        else:
            body = {"status": "013", "message": "조회된 데이타가 없습니다."}
        return 200, json.dumps(body, ensure_ascii=False).encode()


U = {"00000001": {"stock": "000001", "name": "A", "dates": ["2017-04-03", "2018-04-02"], "delisted_on": None,
                  "listed_today": "Y", "repo_events": True},
     "00000002": {"stock": "000002", "name": "B", "dates": ["2017-04-03"], "delisted_on": "2018-01-01",
                  "listed_today": "N", "repo_events": False},
     "00000003": {"stock": "000003", "name": "C", "dates": ["2017-04-03", "2018-04-02"], "delisted_on": None,
                  "listed_today": "Y", "repo_events": True}}
L.load_universe = lambda: {k: dict(v) for k, v in U.items()}


def drow(corp, reason, d="2020-06-30"):
    return {"stock_code": "1" + corp[-5:], "corp_code": corp, "name": "X" + corp[-2:], "delisted_on": d,
            "krx_reason": reason, "step0_group": "", "market_basis": "krx_delisting", "dates": ["2017-04-03"]}


DROWS = [drow("00000011", "피흡수합병"), drow("00000012", "해산 사유 발생"), drow("00000013", "해산 사유 발생"),
         drow("00000014", "해산 사유 발생", "2020-02-29"), drow("00000015", "상장폐지 신청('20.05.01)"),
         drow("00000016", "신청에 의한 상장폐지"), drow("00000017", "상장폐지 신청('20.05.02)"),
         drow("00000018", "감사의견 거절(감사범위 제한)"), drow("00000019", ""), drow("00000020", "해산사유 발생(파산선고)"),
         drow("00000021", "지주회사(최대주주등)의 완전자회사화 등")]
DC.load_delisted = lambda: [dict(r) for r in DROWS]
DEXPECT = {"00000011": ("merged_or_taken_over", "R1"), "00000012": ("merged_or_taken_over", "R4"),
           "00000013": ("merged_or_taken_over", "R4"), "00000014": ("failed", "R4"),
           "00000015": ("merged_or_taken_over", "R5"), "00000016": ("merged_or_taken_over", "R5"),
           "00000017": ("failed", "R5"), "00000018": ("failed", "R6"), "00000019": ("failed", "R7"),
           "00000020": ("failed", "R3"), "00000021": ("merged_or_taken_over", "R2")}


def jb(o):
    return 200, json.dumps(o, ensure_ascii=False).encode()


NODATA = jb({"status": "013", "message": "조회된 데이타가 없습니다."})
L.list_windows = lambda: [("W1", "W1e"), ("W2", "W2e")]

ok = []


def check(cond, what):
    ok.append((bool(cond), what))
    print(("PASS " if cond else "FAIL ") + what)


def counted(day):
    st = json.load(open(os.environ["BR02_COUNT"]))
    return st["days"].get(day, {}).get("total", 0), st["days"].get(day, {})


def run(clock, mock, **kw):
    c = dart1.Dart(transport=mock, now=clock.now, sleep=clock.sleep)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        why, P = pull.run(c, git=False, sleep=clock.sleep, now=clock.now, **kw)
    return why, c, buf.getvalue()


logs = []
# 0. plan rule (no calls)
idx = L.report_index(L.parse_list_items(LIST1 + LIST2))
check(L.latest_report(idx["00000003"], "2017-04-03") == "2015.12", "late FY2016 report -> FY2015 is the latest at 2017-04-03")
check(L.latest_report(idx["00000001"], "2017-04-03") == "2016.12", "on-time report is the latest")
check(idx["00000001"]["2016.12"]["first_dt"] == "20170330", "first version date kept when a correction follows")
check("2016.12" in idx["00000003"] and all(v[2] != "ext" for v in idx["00000003"]["2016.12"]["versions"]),
      "extension notices are not reports")
pl = L.plan_company("00000003", U["00000003"], idx["00000003"])
check(pl["fin_years"] == [2015, 2016, 2017] and pl["div_years"] == [2015, 2017], f"plan C {pl}")

# 1. wait guard: before 15:30 it sleeps until the window, then pulls; max-calls stops it after 5 calls
clk = Clock(dt.datetime(2026, 12, 17, 15, 0, tzinfo=KST))
m = Mock()
m.script[("fnlttSinglAcntAll.json", "00000003", "2017", "CFS")] = [(200, json.dumps({"status": "000", "list": [123]}).encode())]
m.script[("fnlttSinglAcntAll.json", "00000003", "2015", "CFS")] = [
    ConnectionError(f"HTTPSConnectionPool: Max retries exceeded with url: /api/x.json?crtfc_key={KEY}&corp_code=3"),
    (500, b"<html>Internal error</html>")]
m.script[("cmpMgDecsn.json", "00000012", None, None)] = [jb({"status": "000", "list": [
    {"rcept_no": "20200301000100", "corp_code": "00000012", "mg_mth": "흡수합병", "mgptncmp_cmpnm": "존속회사"}]})]
m.script[("dsRsOcr.json", "00000013", None, None)] = [jb({"status": "000", "list": [
    {"rcept_no": "20200302000101", "corp_code": "00000013", "ds_rs": "회사의 합병", "ds_rsd": "2020-06-01"}]})]
m.script[("dsRsOcr.json", "00000014", None, None)] = [jb({"status": "000", "list": [
    {"rcept_no": "20200102000102", "corp_code": "00000014", "ds_rs": "주주총회 해산 결의", "ds_rsd": "2020-01-01"}]})]
m.script[("list.json", "00000015", None, None)] = [jb({"status": "000", "total_page": 1, "list": [
    {"rcept_no": "20200105000103", "rcept_dt": "20200105", "report_nm": "공개매수신고서", "flr_nm": "인수회사"}]})]
m.script[("list.json", "00000016", None, None)] = [
    NODATA,
    jb({"status": "000", "total_page": 2, "list": [{"rcept_no": "1", "report_nm": "주식등의대량보유상황보고서(일반)"}]}),
    jb({"status": "000", "total_page": 2, "list": [{"rcept_no": "20200106000104", "rcept_dt": "20200106",
                                                     "report_nm": "[기재정정]공개매수신고서", "flr_nm": "대주주"}]})]
why, c, out = run(clk, m, wait=True, max_calls=5)
logs.append(out)
check(clk.t.time() >= dt.time(15, 30), f"waited for the window (clock {clk.t:%H:%M})")
check("max-calls" in why and m.n == 5, f"stopped by --max-calls after 5 requests ({why}, {m.n})")
n, day = counted("2026-12-17")
check(n == 5 == sum(day["byEp"].values()), f"5 calls counted ({n}, byEp {day['byEp']})")

# 2. resume: finishes, retries counted, CFS 013 -> OFS, events only for the company the repo doesn't cover
why, c, out = run(clk, m, probe_xbrl=1)
logs.append(out)
n, day = counted("2026-12-17")
check(why == "finished", f"second run finished ({why})")
xb = [s_ for s_ in m.seen if s_[0] == "fnlttXbrl.xml"]
check([x[1]["rcept_no"] for x in xb] == ["20170330000003", "20170501000004"] and day["byStatus"].get("000-zip") == 2
      and len(glob.glob(f"{T}/cache/raw/fnlttXbrl_xml__*.zip")) == 2, "xbrl probe: first and last version, counted, cached")
check(n == m.n, f"every request counted: counter {n} = mock requests {m.n}")
csv_rows = open(os.environ["BR02_CALLS_CSV"]).read().splitlines()
check(sum(int(r.split(",")[2]) for r in csv_rows[1:]) == m.n, "calls.csv total = requests")
check(day["byStatus"].get("EXC-ConnectionError") == 1 and day["byStatus"].get("HTTP500-nonjson") == 1,
      f"the two failed tries are counted by status {day['byStatus']}")
ofs = [s for s in m.seen if s[0] == "fnlttSinglAcntAll.json" and s[1]["fs_div"] == "OFS"]
check({s[1]["corp_code"] for s in ofs} == {"00000002"}, "OFS asked only after CFS had no data")
ev = [s for s in m.seen if s[0] in ("crDecsn.json", "fricDecsn.json", "pifricDecsn.json")]
check({s[1]["corp_code"] for s in ev} == {"00000002"} and len(ev) == 3, "event decisions only where the repo has none")
comp = open(f"{T}/out/companies.csv").read()
check(comp.count(",done,") == 3, "3 companies done")
fin = open(f"{T}/out/fin.csv").read().splitlines()
hdr = fin[0].split(",")
check(all(k in hdr for k in ("served_rcept_no", "served_dt", "served_kind", "first_dt", "period", "fy", "nio", "eqo",
                             "nci_pl", "ni", "eps")), "fin.csv keeps the served version, its date and the values")

check("parse" in out and "AttributeError" in comp, "an unreadable reply is logged loudly and kept with the company")
import csv as _csv                                                     # noqa: E402
dcl = {r["corp_code"]: r for r in _csv.DictReader(open(f"{T}/out/delisting_classes.csv", encoding="utf-8"))}
check(all((dcl[k]["class"], dcl[k]["rule"]) == v for k, v in DEXPECT.items()) and len(dcl) == len(DEXPECT),
      "delisting classes: every rule gives the expected class "
      + str({k: (dcl[k]["class"], dcl[k]["rule"]) for k in dcl if (dcl[k]["class"], dcl[k]["rule"]) != DEXPECT.get(k)}))
check("20200301000100" in dcl["00000012"]["evidence"] and "20200302000101" in dcl["00000013"]["evidence"]
      and "20200106000104" in dcl["00000016"]["evidence"] and dcl["00000014"]["source"].startswith("no known reason"),
      "delisting classes keep the DART receipt number as evidence; no merger filing -> failed (no known reason)")
dl = list(_csv.DictReader(open(f"{T}/out/delisting_dart.csv", encoding="utf-8")))
check(len(dl) == 13 and sum(1 for s_ in m.seen if s_[0] in ("cmpMgDecsn.json", "cmpDvmgDecsn.json", "dsRsOcr.json")
                            or (s_[0] == "list.json" and s_[1].get("corp_code"))) == 13,
      f"delisting lookups: 13 logged, 13 requested ({len(dl)})")
check(all(json.loads(x["params"])["bgn_de"] <= x_ for x, x_ in [(x, json.loads(x["params"])["end_de"]) for x in dl])
      and json.loads(dl[0]["params"])["end_de"] == "20200630", "lookups end on the delisting date")
md = open(f"{T}/out/delisting_classes.md", encoding="utf-8").read()
check("no reason for a payout is known: **3**" in md and "R7" in md, "delisting_classes.md counts unknown -> failed (3)")
check(len(fin) - 1 == 3 * (3 + 2 + 2), f"fin rows: 3 columns x 7 readable reports ({len(fin) - 1})")

# 3. a third start costs nothing; --reextract reads the cache again without a call
m0 = m.n
why, c, out = run(clk, m)
check(m.n == m0 and c.made == 0, "a re-run with everything done makes no call")
why, c, out = run(clk, m, max_calls=0, reextract=True)
check(m.n == m0 and c.made == 0 and why == "finished", f"--reextract makes no call ({why})")

# 4. the window closes at 23:30: a new company starting at 23:29:58 stops cleanly
U["00000004"] = {"stock": "000004", "name": "D", "dates": ["2018-04-02"], "delisted_on": None, "listed_today": "Y",
                 "repo_events": True}
LIST2.append(item("00000004", "사업보고서 (2017.12)", "20180330000011", "20180330"))
shutil.rmtree(f"{T}/cache/raw")              # the list must be read again to see D (cache cleared)
os.makedirs(f"{T}/cache/raw")
clk.t = dt.datetime(2026, 12, 17, 23, 29, 58, tzinfo=KST)
m.n0 = m.n
dart1.MIN_GAP = 1.0
why, c, out = run(clk, m)
logs.append(out)
check("outside" in why and clk.t.time() >= dt.time(23, 30), f"stopped at 23:30 ({why}, clock {clk.t:%H:%M:%S})")
check(c.made <= 3, f"no call after 23:30 ({c.made} made)")
dart1.MIN_GAP = 0.0

# 5. day cap (next day)
clk.t = dt.datetime(2026, 12, 18, 16, 0, tzinfo=KST)
dart1.DAY_CAP = 2
why, c, out = run(clk, m)
n, day = counted("2026-12-18")
check("day cap" in why and n == 2, f"day cap holds ({why}, {n})")
dart1.DAY_CAP = 8000

# 6. over-limit reply: stop for the day, no retry, and the next start the same day makes no call
clk.t = dt.datetime(2026, 12, 19, 16, 0, tzinfo=KST)
m.limit_after = m.n
why, c, out = run(clk, m)
logs.append(out)
n, day = counted("2026-12-19")
check("stop reply" in why and n == 1 and day.get("stopped"), f"first 020 stops ({why}, {n})")
m1 = m.n
why, c, out = run(clk, m)
check(m.n == m1 and "stopped for today" in why, f"same day: no call after a stop ({why})")
m.limit_after = None
clk.t = dt.datetime(2026, 12, 20, 16, 0, tzinfo=KST)
why, c, out = run(clk, m)
check(why == "finished" and "00000004" in open(f"{T}/out/companies.csv").read(), f"next day finishes ({why})")

# 7. no key anywhere
blob = "".join(logs)
for p in glob.glob(f"{T}/**/*", recursive=True):
    if os.path.isfile(p):
        blob += open(p, "rb").read().decode("utf-8", "replace")
check(KEY not in blob, "the key is in no log, counter, cache or output file")
check("crtfc_key=" + KEY[:6] not in blob, "no crtfc_key value stored")

# 7b. a delisting lookup without a final answer: logged loudly, nothing written, the pull goes on
_orig = DC.classify
DC.classify = lambda rows, get: (_ for _ in ()).throw(RuntimeError("cmpMgDecsn.json 00000012: status 100"))
P_ = pull.Puller(dart1.Dart(transport=m, now=clk.now, sleep=clk.sleep), git=False)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    r_ = P_.phase_delist()
check(r_ is False and "NOT written" in buf.getvalue(), "a failed delisting lookup is logged and does not stop the pull")
DC.classify = _orig

# 8. wait guard after 23:30 does nothing
clk.t = dt.datetime(2026, 12, 20, 23, 40, tzinfo=KST)
m2 = m.n
why, c, out = run(clk, m, wait=True)
check(why == "closed" and m.n == m2, "after 23:30 --wait makes no call")

print(f"\n{sum(1 for a, _ in ok if a)} passed, {sum(1 for a, _ in ok if not a)} failed · temp {T}")
sys.exit(0 if all(a for a, _ in ok) else 1)
