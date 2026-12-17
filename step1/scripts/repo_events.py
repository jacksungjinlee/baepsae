"""Test 02, step 1: the share-count events the repo already has, for the universe companies (no DART call).
Sources (read-only): the data branch's data.json (splitsKr: confirmed rows with their DART rcept_no, and the
unresolved 'hold' days) and the seed files on the branch (data/kr_sdiv_seed.csv 주식배당, data/kr_hold_seed.csv
hand-judged odd days). The data branch file is copied to a folder outside the branch first:
    git -C <repo> show origin/data:data.json > <outside>/data.json
    python step1/scripts/repo_events.py <outside>/data.json <data branch commit>
Output: step1/events_repo.csv. Coverage: companies in the 2026-12 publication (listed today), events from 2016-01-01."""
import os, sys, json, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s1lib as L
from pull import write_csv

src, commit = sys.argv[1], sys.argv[2]
U = L.load_universe()
codes = {c["stock"] for c in U.values()}
rows = L.repo_events(src, os.path.join(L.BRANCH, "data"), codes)
for r in rows:
    r["data_commit"] = commit[:12]
D = json.load(open(src))
pub = {s.get("t") for s in D.get("stocks", [])}
write_csv(os.path.join(L.STEP1, "events_repo.csv"), rows)
kr = sorted(t for t in pub if t and t[0].isdigit())
open(os.path.join(L.STEP1, "repo_codes.txt"), "w").write("\n".join(kr) + "\n")
listed = {c["stock"] for c in U.values() if c["listed_today"] == "Y"}
print("rows", len(rows), "codes with rows", len({r["stock_code"] for r in rows}),
      "| universe listed today", len(listed), "of them in the publication", len(listed & pub),
      "| not in the publication:", sorted(listed - pub)[:20], "| splitsFrom", D.get("splitsFrom"))
