"""Small OpenDART client for the compass study: counts every call, paces them, caches raw replies on disk,
stops at the first over-limit / key / rate-limit answer. The key is read from the environment and never printed,
logged or written (cache file names and logs use the endpoint and the other parameters only)."""
import os, json, time, hashlib, threading, collections, io, zipfile

import requests

BASE = "https://opendart.fss.or.kr/api/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
COUNT_PATH = os.path.join(ROOT, os.environ.get("DARTC_COUNT", "calls.json"))
LOG_PATH = os.path.join(ROOT, "calls.log")
HARD_CAP = int(os.environ.get("DARTC_CAP", "4400"))   # brief: stay under 4,500 in total (sum of all counter files)
MIN_GAP = float(os.environ.get("DARTC_GAP", "0.26"))   # seconds between calls (< 4 a second, one at a time)
STOP_STATUS = {"020": "over the daily limit", "010": "unregistered key", "011": "key not usable", "012": "IP not allowed",
               "901": "key expired", "101": "improper access", "800": "maintenance"}


class Stop(Exception):
    pass


class Dart:
    def __init__(self):
        self.key = os.environ.get("DART_API_KEY", "").strip()
        if not self.key:
            raise SystemExit("DART_API_KEY missing")
        self.lock = threading.Lock()
        self.last = 0.0
        st = {"total": 0, "byEp": {}, "byStatus": {}, "stopped": None}
        if os.path.exists(COUNT_PATH):
            st = json.load(open(COUNT_PATH))
        self.st = st
        self.session = requests.Session()

    def _save(self):
        json.dump(self.st, open(COUNT_PATH, "w"), ensure_ascii=False, indent=1)

    @staticmethod
    def cache_name(ep, params):
        p = "&".join(f"{k}={params[k]}" for k in sorted(params))
        h = hashlib.sha1(f"{ep}?{p}".encode()).hexdigest()[:16]
        return os.path.join(RAW, f"{ep.replace('.', '_')}__{h}.json"), f"{ep}?{p}"

    def get(self, ep, params, cached_only=False):
        """JSON reply (dict) from the cache, else one counted call. Raises Stop on a stop status."""
        path, desc = self.cache_name(ep, params)
        if os.path.exists(path):
            return json.load(open(path))["reply"]
        if cached_only:
            return None
        if self.st.get("stopped"):
            raise Stop(self.st["stopped"])
        if self.st["total"] >= HARD_CAP:
            raise Stop(f"hard cap {HARD_CAP} reached")
        gap = time.time() - self.last
        if gap < MIN_GAP:
            time.sleep(MIN_GAP - gap)
        self.last = time.time()
        self.st["total"] += 1
        self.st["byEp"][ep] = self.st["byEp"].get(ep, 0) + 1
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
        self.st["byStatus"][status] = self.st["byStatus"].get(status, 0) + 1
        with open(LOG_PATH, "a") as f:
            f.write(f"{time.strftime('%H:%M:%S')}\t{status}\t{desc}\n")
        msg = (reply or {}).get("message", "") if isinstance(reply, dict) else ""
        if status in STOP_STATUS or status == "HTTP429" or ("한도" in str(msg) and status != "000"):
            self.st["stopped"] = f"{status} {STOP_STATUS.get(status, '')} {msg}".strip()
            self._save()
            raise Stop(self.st["stopped"])
        self._save()
        if reply is not None and status in ("000", "013"):
            json.dump({"q": desc, "reply": reply}, open(path, "w"), ensure_ascii=False)
        return reply

    def get_zip(self, ep, params):
        """document.xml style zip reply -> {name: bytes} (cached as files). Counted like get."""
        path, desc = self.cache_name(ep, params)
        zpath = path[:-5] + ".zip"
        if os.path.exists(zpath):
            return {n: zipfile.ZipFile(zpath).read(n) for n in zipfile.ZipFile(zpath).namelist()}
        if self.st.get("stopped"):
            raise Stop(self.st["stopped"])
        if self.st["total"] >= HARD_CAP:
            raise Stop(f"hard cap {HARD_CAP} reached")
        gap = time.time() - self.last
        if gap < MIN_GAP:
            time.sleep(MIN_GAP - gap)
        self.last = time.time()
        self.st["total"] += 1
        self.st["byEp"][ep] = self.st["byEp"].get(ep, 0) + 1
        r = self.session.get(BASE + ep, params={"crtfc_key": self.key, **params}, timeout=60)
        data = r.content or b""
        if data[:2] == b"PK":
            status = "000-zip"
            open(zpath, "wb").write(data)
        else:
            try:
                status = str(r.json().get("status"))
            except Exception:
                status = f"HTTP{r.status_code}-other"
        self.st["byStatus"][status] = self.st["byStatus"].get(status, 0) + 1
        with open(LOG_PATH, "a") as f:
            f.write(f"{time.strftime('%H:%M:%S')}\t{status}\t{desc}\n")
        if status in STOP_STATUS:
            self.st["stopped"] = f"{status} {STOP_STATUS[status]}"
            self._save()
            raise Stop(self.st["stopped"])
        self._save()
        if status == "000-zip":
            return {n: zipfile.ZipFile(zpath).read(n) for n in zipfile.ZipFile(zpath).namelist()}
        return None
