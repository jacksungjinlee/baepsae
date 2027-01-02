"""Stage B's outcome dividends: pull (never read) the FY2023-FY2025 alotMatter replies for every universe company.

    python step2/scripts/div_pull.py [--wait] [--max-calls N]

One alotMatter call per company for FY2025 (its columns hold FY2025, FY2024 and FY2023); a company whose FY2025 reply is
013 (no data) falls back to FY2024, then FY2023. Only the reply status is looked at, to decide the fallback: no
dividend value is opened here (this is outcome data; stage B reads it). Calls go through step 1's client (dart1.Dart),
so its rules hold: the 15:30-23:30 KST window checked before every call, the shared day cap, the first over-limit reply
stops the day, every reply cached outside the repo, the key never printed. Same lock as pull.py and reread.py, so no
two pulls run at once. --max-calls (default 3,000, the brief's limit for this pull) stops the run before it would pass.
"""
import os, sys, csv, json, time, fcntl, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
S1 = os.path.join(os.path.dirname(os.path.dirname(HERE)), "step1", "scripts")
sys.path.insert(0, S1)
import dart1, pull                                          # noqa: E402
from dart1 import Dart, Stop, clean                        # noqa: E402

STEP0 = os.path.join(os.path.dirname(os.path.dirname(HERE)), "step0")
LOG = os.path.join(dart1.CACHE, "div_pull.log")


def log(*a):
    line = clean(" ".join(str(x) for x in a))
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{dart1.kst_now():%Y-%m-%d %H:%M:%S} {line}\n")
    print(line, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--max-calls", type=int, default=3000)
    a = ap.parse_args()
    os.makedirs(dart1.CACHE, exist_ok=True)
    lock = open(os.path.join(dart1.CACHE, "pull.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log("another pull is running (lock held): not starting")
        return 2
    corps = sorted({r["corp_code"] for r in csv.DictReader(open(os.path.join(STEP0, "universe.csv"), encoding="utf-8"))
                    if r["in_universe"] == "Y"})
    if a.wait:
        log("waiting for the 15:30 KST window")
        if not pull.wait_window():
            log("past 23:30 KST: nothing to do today")
            return 0
    client = Dart()
    log(f"start: {len(corps)} companies · {client.day_total()} calls already counted today (cap {dart1.DAY_CAP}) · "
        f"this run's cap {a.max_calls}")
    got, none, why = {}, 0, "finished"
    try:
        for i, k in enumerate(corps, 1):
            for y in (2025, 2024, 2023):
                if client.made >= a.max_calls:
                    raise Stop(f"this run's cap of {a.max_calls} calls reached")
                _, st, how = client.get("alotMatter.json", {"corp_code": k, "bsns_year": str(y), "reprt_code": "11011"})
                if st == "000":
                    got[y] = got.get(y, 0) + 1
                    break
                if st != "013":           # an error that is not "no data": leave this company for a later run
                    break
            else:
                none += 1
            if i % 250 == 0:
                log(f"  … {i:,}/{len(corps):,} · calls {client.made:,} · by status {dict(client.by_status)}")
    except Stop as e:
        why = f"stopped: {e}"
    log(f"{why} · replies with data by year {got} · no reply for any of the three years {none} · calls made by this run "
        f"{client.made:,} · by status {dict(client.by_status)} · day total {client.day_total():,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
