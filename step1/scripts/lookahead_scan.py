"""Test 02, step 1: how often DART served a correction received on or after the start date that uses the report
(no DART call). DART's statement, dividend and share endpoints serve a report's latest version. A report whose first
version came before start date D counts at D, but if it was corrected on or after D, the served values are not
necessarily what was known at D. Counts, per start date, the latest report L(D) of every done company.
    python step1/scripts/lookahead_scan.py"""
import os, sys, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s1lib as L          # noqa: E402


def rows(name):
    return list(csv.DictReader(open(os.path.join(L.STEP1, name), encoding="utf-8")))


def main():
    need = [n for n in ("plan.csv", "companies.csv", "fin.csv", "div.csv", "shares.csv")
            if not os.path.exists(os.path.join(L.STEP1, n))]
    if need:
        sys.exit(f"not yet written by the pull: {', '.join(need)}")
    plan = {r["corp_code"]: r for r in rows("plan.csv")}
    done = {r["corp_code"] for r in rows("companies.csv") if r["status"] == "done"}
    served = {}
    for name, kind in (("fin.csv", "fin"), ("div.csv", "div"), ("shares.csv", "shr")):
        for r in rows(name):
            if kind == "fin" and r["col"] != "0":
                continue
            served[(kind, r["corp_code"], r["period"])] = (r["served_dt"], r["served_kind"])
    t = collections.defaultdict(collections.Counter)
    for corp in done:
        p = plan[corp]
        for item in p["latest_report"].split():
            y, per = item.split(":")
            D = next(d for d in L.DATES if d.startswith(y))
            if per == "-":
                t[D]["no report"] += 1
                continue
            t[D]["reports"] += 1
            d = D.replace("-", "")
            for kind in ("fin", "div", "shr"):
                s = served.get((kind, corp, per))
                if s is None:
                    t[D][f"{kind}: no value"] += 1
                elif s[0] >= d:
                    t[D][f"{kind}: served version on/after D"] += 1
    keys = ["reports", "no report", "fin: served version on/after D", "div: served version on/after D",
            "shr: served version on/after D", "fin: no value", "div: no value", "shr: no value"]
    print("| Start date | " + " | ".join(keys) + " |\n|---|" + "---:|" * len(keys))
    for D in L.DATES:
        print(f"| {D} | " + " | ".join(f"{t[D][k]:,}" for k in keys) + " |")
    print(f"\n{len(done)} done companies; the latest report at each date they are in.")


if __name__ == "__main__":
    main()
