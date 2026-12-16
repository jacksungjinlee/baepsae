"""list.json: every 사업보고서 (A001) DART received from 1 January up to each start date (two windows, because a list.json
search without corp_code may span at most 3 months). Cross-check only: it shows which stock codes filed an annual
report before the date. corp_cls in these replies is today's market, not the market then (checked: 셀트리온's
FY2016 report, filed while it was on KOSDAQ, comes back as Y). Output: step0/dart_ar_filers.csv."""
import os, csv
from dartc import Dart, Stop, STEP0
from common import DATES

d = Dart()
rows, stopped = [], None
for D in DATES:
    y = D[:4]
    for a, b in ((f"{y}0101", f"{y}0228"), (f"{y}0301", D.replace("-", ""))):
        page, tp = 1, 1
        while page <= tp:
            try:
                j = d.get("list.json", {"bgn_de": a, "end_de": b, "pblntf_detail_ty": "A001", "page_count": "100",
                                        "page_no": str(page)})
            except Stop as e:
                stopped = str(e)
                break
            j = j or {}
            if j.get("status") != "000":
                print(D, a, b, page, j.get("status"), j.get("message"))
                break
            tp = int(j.get("total_page") or 1)
            for x in j.get("list", []):
                rows.append([D, x.get("rcept_dt"), x.get("corp_code"), x.get("stock_code", "").strip(), x.get("corp_cls"),
                             x.get("corp_name"), x.get("report_nm"), x.get("rcept_no")])
            page += 1
        if stopped:
            break
    print(D, "rows so far", len(rows), flush=True)
    if stopped:
        break
with open(os.path.join(STEP0, "dart_ar_filers.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["start_date", "rcept_dt", "corp_code", "stock_code", "corp_cls_now", "corp_name_now", "report_nm", "rcept_no"])
    w.writerows(rows)
print("done rows", len(rows), "stopped:", stopped)
