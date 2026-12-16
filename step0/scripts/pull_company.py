"""company.json for every common-stock candidate (KSIC induty_code, est_dt, corp_cls now). Resumable: replies are cached;
extracted fields go to step0/dart_company.csv after every 100 companies."""
import os, csv, sys
import pandas as pd
from dartc import Dart, Stop, STEP0

cand = pd.read_csv(os.path.join(STEP0, "work_candidates.csv"), dtype=str)
cand = cand[cand.corp_code.notna() & ~cand.kind.fillna("").str.contains("우선|종류")]
codes = sorted(set(cand.corp_code))
OUT = os.path.join(STEP0, "dart_company.csv")
FIELDS = ["corp_code", "status", "corp_name", "stock_code", "stock_name", "corp_cls", "induty_code", "est_dt", "acc_mt",
          "jurir_no"]
d = Dart()
rows, stopped = [], None


def flush():
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(sorted(rows))


for i, cc in enumerate(codes):
    try:
        j = d.get("company.json", {"corp_code": cc})
    except Stop as e:
        stopped = str(e)
        break
    j = j or {}
    rows.append([cc, j.get("status", "none")] + [str(j.get(k, "") or "") for k in FIELDS[2:]])
    if i % 100 == 0:
        flush()
        print(i, len(codes), flush=True)
flush()
print("done", len(rows), "of", len(codes), "stopped:", stopped)
