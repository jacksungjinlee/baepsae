"""corpCode.xml (one DART call) -> step0/corpcodes.csv: every DART corp that has a stock code (listed now or before)."""
import os, sys, csv
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dartc import Dart, STEP0

d = Dart()
files = d.get_zip("corpCode.xml", {})
if not files:
    raise SystemExit("corpCode.xml not received")
root = ET.fromstring(files[next(iter(files))])
rows = []
for el in root.iter("list"):
    sc = (el.findtext("stock_code") or "").strip()
    if sc:
        rows.append([sc, el.findtext("corp_code").strip(), (el.findtext("corp_name") or "").strip(),
                     (el.findtext("modify_date") or "").strip()])
rows.sort()
with open(os.path.join(STEP0, "corpcodes.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["stock_code", "corp_code", "corp_name", "modify_date"])
    w.writerows(rows)
print("corps with a stock code:", len(rows), "· all corps:", sum(1 for _ in root.iter("list")))
