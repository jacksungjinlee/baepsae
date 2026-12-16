"""OpenDART client for test 02 (research only).

- Counts every call (per KST day and endpoint) in step0/calls.csv and a JSON counter beside the raw cache.
- Refuses to call outside 15:30-23:30 KST and above 8,000 calls in one KST day for this test (40% of the
  default 20,000 daily allowance).
- Stops at the first over-limit / key / rate-limit reply and never calls again that day.
- Caches every reply on disk (outside the repo), so a re-run costs no calls.
The key is read from the environment and never printed, logged or written: cache names and logs use the endpoint and
the other parameters only.
"""
import os, json, time, hashlib, csv, io, zipfile, datetime as dt
from zoneinfo import ZoneInfo

import requests

KST = ZoneInfo("Asia/Seoul")
BASE = "https://opendart.fss.or.kr/api/"
HERE = os.path.dirname(os.path.abspath(__file__))
STEP0 = os.path.dirname(HERE)
CACHE = os.environ.get("BR02_CACHE", "/tmp/claude-0/-home-user-baepsae/1e263423-8dac-53f1-985c-907b07f88dab/scratchpad/br02")
RAW = os.path.join(CACHE, "raw")
COUNT_PATH = os.path.join(CACHE, "calls.json")
LOG_PATH = os.path.join(CACHE, "calls.log")
CALLS_CSV = os.path.join(STEP0, "calls.csv")
DAY_CAP = int(os.environ.get("BR02_DAY_CAP", "8000"))
MIN_GAP = float(os.environ.get("BR02_GAP", "0.27"))
WINDOW = (dt.time(15, 30), dt.time(23, 30))
STOP_STATUS = {"020": "over the daily limit", "010": "unregistered key", "011": "key not usable",
               "012": "IP not allowed", "901": "key expired", "101": "improper access", "800": "maintenance"}


class Stop(Exception):
    pass


def kst_now():
    return dt.datetime.now(KST)


class Dart:
    def __init__(self):
        self.key = os.environ.get("DART_API_KEY", "").strip()
        if not self.key:
            raise SystemExit("DART_API_KEY missing")
        os.makedirs(RAW, exist_ok=True)
        self.last = 0.0
        self.st = json.load(open(COUNT_PATH)) if os.path.exists(COUNT_PATH) else {"days": {}}
        self.session = requests.Session()

    def _day(self):
        d = kst_now().date().isoformat()
        return self.st["days"].setdefault(d, {"total": 0, "byEp": {}, "byStatus": {}, "stopped": None})

    def _save(self):
        json.dump(self.st, open(COUNT_PATH, "w"), ensure_ascii=False, indent=1)
        rows = []
        for d in sorted(self.st["days"]):
            for ep, n in sorted(self.st["days"][d]["byEp"].items()):
                rows.append((d, ep, n))
        with open(CALLS_CSV, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["kst_date", "endpoint", "calls"])
            w.writerows(rows)

    @staticmethod
    def cache_name(ep, params):
        p = "&".join(f"{k}={params[k]}" for k in sorted(params))
        h = hashlib.sha1(f"{ep}?{p}".encode()).hexdigest()[:16]
        return os.path.join(RAW, f"{ep.replace('.', '_')}__{h}"), f"{ep}?{p}"

    def _gate(self):
        now = kst_now()
        if not (WINDOW[0] <= now.time() < WINDOW[1]):
            raise Stop(f"outside the 15:30-23:30 KST pull window ({now:%H:%M} KST)")
        day = self._day()
        if day.get("stopped"):
            raise Stop(day["stopped"])
        if day["total"] >= DAY_CAP:
            raise Stop(f"day cap {DAY_CAP} reached")
        gap = time.time() - self.last
        if gap < MIN_GAP:
            time.sleep(MIN_GAP - gap)
        self.last = time.time()
        day["total"] += 1
        return day

    def _record(self, day, ep, status, desc, msg=""):
        day["byEp"][ep] = day["byEp"].get(ep, 0) + 1
        day["byStatus"][status] = day["byStatus"].get(status, 0) + 1
        with open(LOG_PATH, "a") as f:
            f.write(f"{kst_now():%Y-%m-%d %H:%M:%S}\t{status}\t{desc}\n")
        if status in STOP_STATUS or status == "HTTP429" or ("한도" in str(msg) and status != "000"):
            day["stopped"] = f"{status} {STOP_STATUS.get(status, '')} {msg}".strip()
            self._save()
            raise Stop(day["stopped"])
        self._save()

    def get(self, ep, params, cached_only=False):
        """JSON reply (dict) from the cache, else one counted call. Raises Stop on a stop status."""
        path, desc = self.cache_name(ep, params)
        path += ".json"
        if os.path.exists(path):
            return json.load(open(path))["reply"]
        if cached_only:
            return None
        day = self._gate()
        status, reply = None, None
        try:
            r = self.session.get(BASE + ep, params={"crtfc_key": self.key, **params}, timeout=40)
            if r.status_code == 429:
                status = "HTTP429"
            else:
                try:
                    reply = r.json()
                    status = str(reply.get("status"))
                except Exception:
                    status = f"HTTP{r.status_code}-nonjson"
        except Exception as e:
            status = "EXC-" + type(e).__name__
        msg = (reply or {}).get("message", "") if isinstance(reply, dict) else ""
        self._record(day, ep, status, desc, msg)
        if reply is not None and status in ("000", "013"):
            json.dump({"q": desc, "reply": reply}, open(path, "w"), ensure_ascii=False)
        return reply

    def get_zip(self, ep, params):
        """Zip reply (corpCode.xml) -> {name: bytes}, cached. Counted like get."""
        path, desc = self.cache_name(ep, params)
        zpath = path + ".zip"
        if not os.path.exists(zpath):
            day = self._gate()
            r = self.session.get(BASE + ep, params={"crtfc_key": self.key, **params}, timeout=90)
            data = r.content or b""
            msg = ""
            if data[:2] == b"PK":
                status = "000-zip"
                open(zpath, "wb").write(data)
            else:
                try:
                    j = r.json()
                    status, msg = str(j.get("status")), j.get("message", "")
                except Exception:
                    status = f"HTTP{r.status_code}-other"
            self._record(day, ep, status, desc, msg)
            if status != "000-zip":
                return None
        z = zipfile.ZipFile(zpath)
        return {n: z.read(n) for n in z.namelist()}
