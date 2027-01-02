"""Test 02 step 2, stage A: checks of the price on each start date (P_D). Reads step2/inputs.csv and step2/px_d.csv;
reads no price after any start date (the fallback reads the Naver bars up to D only).

    python step2/scripts/px_check.py        -> step2/px_check.csv

1. The tick-grid fallback tried on every company-date that has the real close from the API, as if it had none (prior
   = the old factor B(D)): how often it pins a factor, and how often its close equals the API's. This is how far the
   fallback can be trusted where it is used.
2. The API closes on the KRX tick grid, and whether the API's open / high / low / close scale with the Naver bar by
   one factor (the row is the same stock and day).
"""
import os, sys, csv, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import a_lib as A                                    # noqa: E402


def main():
    rows = A.rows(os.path.join(A.STEP2, "inputs.csv"))
    T = collections.OrderedDict()

    def add(table, key, D, v=1):
        T.setdefault((table, key), collections.Counter())[D] += v
    for o in rows:
        D, src = o["start_date"], o.get("px_d_src")
        if src != "API":
            continue
        pa = float(o["px_d"])
        B = float(o["basis_after_d"] or 1)
        F, pf, info = A.tick_factor(o["stock_code"], D, o["market"], B)
        t = "1 fallback tried on company-dates with the API close (as if it had none)"
        add(t, "tried", D)
        if pf is None:
            add(t, "not pinned", D)
            continue
        add(t, "pinned", D)
        x = abs(pf / pa - 1)
        b = ("same close as the API" if x < 1e-9 else "within 1% of the API" if x <= 0.01 else
             "1% to 10% off" if x <= 0.10 else "10% to 50% off" if x <= 0.5 else "50% or more off")
        add(t, "  pinned, " + b, D)
        if o["status"] == "in":
            add(t, "  in: pinned, " + b, D)
    for o in rows:
        D = o["start_date"]
        if o.get("px_d_src") == "API":
            add("2 API closes", "company-dates", D)
            add("2 API closes", "off the KRX tick grid", D, 0)
            add("2 API closes", "open / high / low / close do not scale with the Naver bar by one factor", D, 0)
            if o.get("px_on_tick") != "1":
                add("2 API closes", "off the KRX tick grid", D)
            if o.get("api_factor_loose") == "1":
                add("2 API closes", "open / high / low / close do not scale with the Naver bar by one factor", D)
    out = []
    for (t, k), c in T.items():
        r = {"table": t, "key": k}
        for D in A.DATES:
            r[D] = c.get(D, 0)
        out.append(r)
    p = os.path.join(A.STEP2, "px_check.csv")
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["table", "key"] + list(A.DATES))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(r["table"][:40], "|", r["key"][:60], "|", " ".join(str(r[D]) for D in A.DATES))


if __name__ == "__main__":
    main()
