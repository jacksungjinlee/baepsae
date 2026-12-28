"""OpenDART client for test 02, step 1 (research only).

Rules it enforces itself (Jack's DART limits for this test):
- a call is made only between 15:30 and 23:30 KST, checked right before every call;
- at most DAY_CAP (8,000) calls per KST day, counting every call: errors, retries and refused replies included;
- the day's count is shared with step 0 (same counter file and the same step0/calls.csv), so the cap covers both;
- the first over-limit / key / rate-limit reply stops all calls for the rest of that KST day (no retry that day);
- every reply with status 000 or 013 is cached on disk outside the repo, so a re-run or a resume costs no calls.
  Replies already cached by step 0 and by the compass study (same endpoint and the same parameters) are reused.

The key is read from the environment and never printed, logged or written. Cache names and log lines use the endpoint
and the other parameters only; every log line also goes through clean(), which strips any crtfc_key value and the key
itself. Request exceptions are logged by type only (their text can hold the full URL with the key).
"""
import os, io, json, time, hashlib, csv, re, zipfile, datetime as dt
from zoneinfo import ZoneInfo

KST = ZoneInfo("Asia/Seoul")
BASE = "https://opendart.fss.or.kr/api/"
HERE = os.path.dirname(os.path.abspath(__file__))
STEP1 = os.path.dirname(HERE)
BRANCH = os.path.dirname(STEP1)
SCRATCH = os.environ.get("BR02_SCRATCH", "/tmp/claude-0/-home-user-baepsae/1e263423-8dac-53f1-985c-907b07f88dab/scratchpad")
CACHE = os.environ.get("BR02S1_CACHE", os.path.join(SCRATCH, "br02cache"))
RAW = os.path.join(CACHE, "raw")
# read-only reuse: step 0's cache and the compass study's cache (same file naming, same parameters)
READ_DIRS = [RAW] + [d for d in os.environ.get("BR02S1_READ_DIRS", os.path.join(SCRATCH, "br02", "raw") + os.pathsep
                                                 + os.path.join(SCRATCH, "compass", "raw")).split(os.pathsep) if d]
COUNT_PATH = os.environ.get("BR02_COUNT", os.path.join(SCRATCH, "br02", "calls.json"))      # shared with step 0
CALLS_CSV = os.environ.get("BR02_CALLS_CSV", os.path.join(BRANCH, "step0", "calls.csv"))  # the one call log of test 02
LOG_PATH = os.path.join(CACHE, "calls.log")
DAY_CAP = int(os.environ.get("BR02_DAY_CAP", "8000"))
MIN_GAP = float(os.environ.get("BR02_GAP", "0.27"))
WINDOW = (dt.time(15, 30), dt.time(23, 30))
STOP_STATUS = {"020": "over the daily limit", "010": "unregistered key", "011": "key not usable",
               "012": "IP not allowed", "901": "key expired", "101": "improper access", "800": "maintenance"}
LIMIT_WORDS = ("한도", "요청 제한", "제한을 초과")


class Stop(Exception):
    """No more calls now (window closed, day cap reached, or a stop reply today)."""


def kst_now():
    return dt.datetime.now(KST)


def clean(s, key=None):
    """Text safe to log or store: no crtfc_key value, no key."""
    s = re.sub(r"crtfc_key=[^&\s'\"]*", "crtfc_key=***", str(s))
    k = key if key is not None else os.environ.get("DART_API_KEY", "").strip()
    if k and len(k) >= 8:
        s = s.replace(k, "***")
    return s


def xml_status(body):
    """A non-zip reply of a file endpoint (fnlttXbrl.xml, document.xml): DART writes the status in XML,
    <result><status>013</status><message>…</message></result>. -> {"status", "message"} or None."""
    try:
        t = body.decode("utf-8", "replace")
    except Exception:
        return None
    m = re.search(r"<status>\s*([^<\s]+)\s*</status>", t)
    if not m:
        return None
    g = re.search(r"<message>\s*([^<]*?)\s*</message>", t)
    return {"status": m.group(1), "message": g.group(1) if g else ""}


def cache_name(ep, params):
    p = "&".join(f"{k}={params[k]}" for k in sorted(params))
    h = hashlib.sha1(f"{ep}?{p}".encode()).hexdigest()[:16]
    return f"{ep.replace('.', '_')}__{h}", f"{ep}?{p}"


def _real_http(session, ep, params, key, timeout):
    """One HTTP GET. Returns (http_status, content bytes). Raises on network errors."""
    r = session.get(BASE + ep, params={"crtfc_key": key, **params}, timeout=timeout)
    return r.status_code, r.content or b""


class Dart:
    """get(ep, params) -> (reply dict | None, status str, how) with how in {"cache", "call"}.
    get_zip(ep, params) -> ({name: bytes} | None, status, how)."""

    def __init__(self, transport=None, now=None, sleep=None):
        self.key = os.environ.get("DART_API_KEY", "").strip()
        if not self.key and transport is None:
            raise SystemExit("DART_API_KEY missing")
        os.makedirs(RAW, exist_ok=True)
        os.makedirs(os.path.dirname(COUNT_PATH), exist_ok=True)
        self.now = now or kst_now
        self.sleep = sleep or time.sleep
        self.last = 0.0
        self.st = json.load(open(COUNT_PATH)) if os.path.exists(COUNT_PATH) else {"days": {}}
        self.st.setdefault("days", {})
        self.transport = transport
        self.session = None
        self.made = 0                   # calls made by this process
        self.by_status = {}             # this process: status -> calls

    # ---- counting -------------------------------------------------------------------------------------------------
    def _csv_day_total(self, d):
        """Calls already logged for KST day d in calls.csv (guards against a lost counter file)."""
        if not os.path.exists(CALLS_CSV):
            return 0
        n = 0
        with open(CALLS_CSV, newline="") as f:
            for r in csv.DictReader(f):
                if r.get("kst_date") == d:
                    n += int(r.get("calls") or 0)
        return n

    def _day(self):
        d = self.now().date().isoformat()
        if d not in self.st["days"]:
            self.st["days"][d] = {"total": 0, "byEp": {}, "byStatus": {}, "stopped": None}
        day = self.st["days"][d]
        logged = self._csv_day_total(d)
        if logged > day["total"]:
            day["total"] = logged
        return day

    def _save(self):
        tmp = COUNT_PATH + ".tmp"
        json.dump(self.st, open(tmp, "w"), ensure_ascii=False, indent=1)
        os.replace(tmp, COUNT_PATH)
        rows = []
        for d in sorted(self.st["days"]):
            for ep, n in sorted(self.st["days"][d]["byEp"].items()):
                rows.append((d, ep, n))
        tmp = CALLS_CSV + ".tmp"
        with open(tmp, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["kst_date", "endpoint", "calls"])
            w.writerows(rows)
        os.replace(tmp, CALLS_CSV)

    def day_total(self):
        return self._day()["total"]

    def stopped_today(self):
        return self._day().get("stopped")

    def _gate(self, ep):
        """Checked right before every call (after the pacing pause). Counts the call (and saves the count) before
        it is made."""
        gap = time.time() - self.last
        if gap < MIN_GAP:
            self.sleep(MIN_GAP - gap)
        now = self.now()
        if not (WINDOW[0] <= now.time() < WINDOW[1]):
            raise Stop(f"outside the 15:30-23:30 KST pull window ({now:%H:%M:%S} KST)")
        day = self._day()
        if day.get("stopped"):
            raise Stop(f"stopped for today: {day['stopped']}")
        if day["total"] >= DAY_CAP:
            raise Stop(f"day cap {DAY_CAP} reached ({day['total']} calls today)")
        self.last = time.time()
        day["total"] += 1
        day["byEp"][ep] = day["byEp"].get(ep, 0) + 1
        self.made += 1
        self._save()
        return day

    def _record(self, day, status, desc, msg=""):
        day["byStatus"][status] = day["byStatus"].get(status, 0) + 1
        self.by_status[status] = self.by_status.get(status, 0) + 1
        with open(LOG_PATH, "a") as f:
            f.write(clean(f"{self.now():%Y-%m-%d %H:%M:%S}\t{status}\t{desc}\t{msg}", self.key) + "\n")
        over = status in STOP_STATUS or status == "HTTP429" or (
            status not in ("000", "013") and any(w in str(msg) for w in LIMIT_WORDS))
        if over:
            day["stopped"] = clean(f"{status} {STOP_STATUS.get(status, '')} {msg}".strip(), self.key)
        self._save()
        if over:
            raise Stop(f"stop reply: {day['stopped']}")

    def _http(self, ep, params, timeout):
        if self.transport is not None:
            return self.transport(ep, params, timeout)
        if self.session is None:
            import requests
            self.session = requests.Session()
        return _real_http(self.session, ep, params, self.key, timeout)

    # ---- calls ----------------------------------------------------------------------------------------------------
    def cached(self, ep, params, ext=".json"):
        name, _ = cache_name(ep, params)
        for d in READ_DIRS:
            p = os.path.join(d, name + ext)
            if os.path.exists(p):
                return p
        return None

    def get(self, ep, params, timeout=40):
        p = self.cached(ep, params)
        if p:
            j = json.load(open(p))["reply"]
            return j, str(j.get("status")), "cache"
        name, desc = cache_name(ep, params)
        day = self._gate(ep)
        status, reply, msg = None, None, ""
        try:
            code, body = self._http(ep, params, timeout)
            if code == 429:
                status = "HTTP429"
            else:
                try:
                    reply = json.loads(body.decode("utf-8"))
                    status = str(reply.get("status"))
                    msg = reply.get("message", "")
                except Exception:
                    status = f"HTTP{code}-nonjson"
        except Exception as e:                      # type only: the text can carry the URL with the key
            status = "EXC-" + type(e).__name__
        self._record(day, status, desc, msg)
        if reply is not None and status in ("000", "013"):
            tmp = os.path.join(RAW, name + ".json.tmp")
            json.dump({"q": desc, "at": f"{self.now():%Y-%m-%d %H:%M:%S}", "reply": reply}, open(tmp, "w"),
                      ensure_ascii=False)
            os.replace(tmp, os.path.join(RAW, name + ".json"))
        return reply, status, "call"

    def get_zip(self, ep, params, timeout=90):
        p = self.cached(ep, params, ".zip")
        if p:
            z = zipfile.ZipFile(p)
            return {n: z.read(n) for n in z.namelist()}, "000-zip", "cache"
        pj = self.cached(ep, params)
        if pj:                                          # cached "no data" answer for a zip endpoint
            j = json.load(open(pj))["reply"]
            return None, str(j.get("status")), "cache"
        name, desc = cache_name(ep, params)
        day = self._gate(ep)
        status, msg, files = None, "", None
        try:
            code, body = self._http(ep, params, timeout)
            if body[:2] == b"PK":
                z = zipfile.ZipFile(io.BytesIO(body))      # a broken zip raises here and is not cached
                files = {n: z.read(n) for n in z.namelist()}
                status = "000-zip"
                tmp = os.path.join(RAW, name + ".zip.tmp")
                open(tmp, "wb").write(body)
                os.replace(tmp, os.path.join(RAW, name + ".zip"))
            elif code == 429:
                status = "HTTP429"
            else:
                try:
                    j = json.loads(body.decode("utf-8"))
                    status, msg = str(j.get("status")), j.get("message", "")
                except Exception:
                    j = xml_status(body)            # the file endpoints answer errors in XML: <status>020</status>
                    if j is None:
                        status = f"HTTP{code}-other"
                    else:
                        status, msg = j["status"], j.get("message", "")
                if j is not None and status == "013":
                    json.dump({"q": desc, "reply": j}, open(os.path.join(RAW, name + ".json"), "w"), ensure_ascii=False)
        except Exception as e:
            status = "EXC-" + type(e).__name__
        self._record(day, status, desc, msg)
        return files, status, "call"
