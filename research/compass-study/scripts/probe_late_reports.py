"""Extra fin reads after the main pass (res_y/fin2023.json, read by part_b.py):
1. the FY2023 annual report for companies whose 2015-2022 reports all came back 013 (financial companies and a few others);
2. the first annual report (FY2023 or FY2024) of companies listed since 2023, for its comparative years.
CFS first, OFS on anything but 000. Run with its own counter: DARTC_COUNT=calls_y.json python probe_late_reports.py"""
import os, sys, json, csv
sys.argv = ["collect.py"]
import collect as c
from dartc import Stop

p = os.path.join(c.S, "res_y", "fin2023.json")
os.makedirs(os.path.dirname(p), exist_ok=True)
out = json.load(open(p)) if os.path.exists(p) else {}
rows = {r["t"]: r for r in csv.DictReader(open(os.path.join(c.S, "out", "b.csv")))}


def fin_of(t):
    for folder in ("res", "res_f"):
        q = os.path.join(c.S, folder, t + ".json")
        if os.path.exists(q):
            x = json.load(open(q))
            if x.get("fin"):
                return x["fin"]
    return {}


try:
    for co in c.sample:
        t = co["t"]
        if t in out:
            continue
        f = fin_of(t)
        fy0 = rows[t]["first_annual_report_on_dart"]
        if f and all(o.get("st") != "000" for o in f.values()):
            year = 2023
        elif fy0 and int(fy0) in (2023, 2024):
            year = int(fy0)
        else:
            continue
        o = {"year": year}
        for fs in ("CFS", "OFS"):
            j = c.d.get("fnlttSinglAcntAll.json", {"corp_code": co["corp_code"], "bsns_year": str(year), "reprt_code": "11011", "fs_div": fs})
            st = (j or {}).get("status")
            o["st_" + fs] = st
            if st == "000":
                o.update(c.parse_fin(j.get("list") or [], fs), st="000", fs=fs)
                break
        out[t] = o
        print(t, co["nk"], year, o.get("st_CFS"), o.get("st_OFS"), o.get("fs"), flush=True)
except Stop as e:
    print("STOPPED", e)
json.dump(out, open(p, "w"), ensure_ascii=False, indent=1)
print("calls", c.d.st["total"])
