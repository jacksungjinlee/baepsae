"""Test 02, step 1: where the pull stands (no DART call). Prints markdown for step1/README.md:
calls per KST day and endpoint, companies done, start dates complete, what failed, and the calls still to make.
    python step1/scripts/status.py"""
import os, sys, csv, json, math, collections, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DART_API_KEY", "")
import dart1, s1lib as L          # noqa: E402

OUT = L.STEP1


def rows(name):
    p = os.path.join(OUT, name)
    return list(csv.DictReader(open(p, encoding="utf-8"))) if os.path.exists(p) else []


def main():
    st = json.load(open(dart1.COUNT_PATH))["days"]
    print("### DART calls per KST day (test 02, all steps)\n")
    print("| KST day | " + " | ".join(["list", "company", "corpCode", "fnlttSinglAcntAll", "alotMatter", "stockTotqySttus",
                                       "decisions", "fnlttXbrl", "total", "not 000/013"]) + " |")
    print("|---|" + "---:|" * 10)
    for d in sorted(st):
        e = st[d]["byEp"]
        dec = sum(v for k, v in e.items() if k in ("crDecsn.json", "fricDecsn.json", "pifricDecsn.json"))
        bad = sum(v for k, v in st[d]["byStatus"].items() if k not in ("000", "013", "000-zip"))
        print(f"| {d} | {e.get('list.json', 0):,} | {e.get('company.json', 0):,} | {e.get('corpCode.xml', 0):,} | "
              f"{e.get('fnlttSinglAcntAll.json', 0):,} | {e.get('alotMatter.json', 0):,} | {e.get('stockTotqySttus.json', 0):,} | "
              f"{dec:,} | {e.get('fnlttXbrl.xml', 0):,} | **{st[d]['total']:,}** | {bad:,} |")
        if st[d].get("stopped"):
            print(f"\nStopped on {d}: {st[d]['stopped']}\n")
    print("\nStatus of every reply, per day: " + "; ".join(
        f"{d} " + ", ".join(f"{k} {v:,}" for k, v in sorted(st[d]['byStatus'].items())) for d in sorted(st)))

    comp = rows("companies.csv")
    plan = {r["corp_code"]: r for r in rows("plan.csv")}
    n = collections.Counter(r["status"] for r in comp)
    print(f"\n### Companies\n\n{n.get('done', 0):,} of {len(comp):,} done, {n.get('partial', 0):,} partial, "
          f"{n.get('not started', 0):,} not started.")
    U = L.load_universe()
    done = {r["corp_code"] for r in comp if r["status"] == "done"}
    print("\n| Start date | Companies | Done | Complete |\n|---|---:|---:|---|")
    for D in L.DATES:
        cs = [c for c, i in U.items() if D in i["dates"]]
        k = sum(1 for c in cs if c in done)
        print(f"| {D} | {len(cs):,} | {k:,} | {'yes' if k == len(cs) else 'no'} |")
    errs = [r for r in comp if r.get("parse_errors")]
    if errs:
        print(f"\nReplies that could not be read: {len(errs)} companies — " +
              "; ".join(f"{r['stock_code']} {r['parse_errors'][:120]}" for r in errs[:10]))

    tasks = rows("tasks.csv")
    tc = collections.Counter((t["endpoint"], t["status"]) for t in tasks)
    print("\n### Answers per endpoint (done companies)\n\n| Endpoint | Status | Tasks |\n|---|---|---:|")
    for (ep, s), v in sorted(tc.items()):
        print(f"| {ep} | {s} | {v:,} |")
    cfs = [t for t in tasks if t["endpoint"] == "fnlttSinglAcntAll.json"]
    p_ofs = (sum(1 for t in cfs if t["cfs_status"] == "013") / len(cfs)) if cfs else 0.25

    # calls still to make (cache only)
    client = dart1.Dart(transport=lambda *a: (_ for _ in ()).throw(RuntimeError("no call")))
    left = collections.Counter()
    for corp, info in U.items():
        if corp in done or corp not in plan:
            continue
        pl = {"fin_years": [int(x) for x in plan[corp]["fin_years"].split()],
              "div_years": [int(x) for x in plan[corp]["div_years"].split()]}
        for kind, ep, params in L.tasks_for(corp, info, pl):
            p = client.cached(ep, params)
            if p is None:
                left[kind] += 1
            elif kind == "fin" and str(json.load(open(p))["reply"].get("status")) == "013" \
                    and client.cached(ep, {**params, "fs_div": "OFS"}) is None:
                left["fin_ofs"] += 1
    est = left["div"] + left["shr"] + left["evt"] + left["fin_ofs"] + left["fin"] * (1 + p_ofs)
    cap = dart1.DAY_CAP
    today = dart1.kst_now().date()
    used_today = st.get(today.isoformat(), {}).get("total", 0)
    days = math.ceil(est / cap) if est else 0
    first = today + dt.timedelta(days=1) if used_today >= cap or dart1.kst_now().time() >= dart1.WINDOW[1] else today
    finish = first + dt.timedelta(days=max(days - 1, 0)) if est else today
    print(f"\n### Still to pull\n\nTasks without a cached answer: statements {left['fin']:,} (plus about "
          f"{left['fin'] * p_ofs:,.0f} OFS calls, {p_ofs:.0%} of CFS answers so far had no data), OFS still owed "
          f"{left['fin_ofs']:,}, dividends {left['div']:,}, share counts {left['shr']:,}, decisions {left['evt']:,}. "
          f"About **{est:,.0f} calls**, {days} pull day(s) at {cap:,} a day; if every window from {first} is used, "
          f"the main pull ends on **{finish}**.")


if __name__ == "__main__":
    main()
