"""Pick the 200-company DART sample: the 100 largest KR companies by market cap + 100 at random from the rest."""
import json, random, sys, os
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(S), "wt_compass"))
import fetch_data as fd
SEED = 20261216
d = json.load(open(os.path.join(S, "data", "data.json")))
cm = json.load(open(os.path.join(S, "corpmap.json")))
uni, nocc = [], []
for s in d["stocks"]:
    if s.get("cls") != "kr" or s.get("etf") or s.get("fund") or fd.is_preferred(s["t"]):
        continue
    if s["t"] not in cm:
        nocc.append(s["t"])
        continue
    uni.append(s)
uni.sort(key=lambda s: (-(fd._fin(s.get("cap")) or 0), s["t"]))
top = uni[:100]
rest = sorted(x["t"] for x in uni[100:])
rnd = random.Random(SEED).sample(rest, 100)
by = {s["t"]: s for s in uni}
out = []
for grp, codes in (("top100", [s["t"] for s in top]), ("random100", rnd)):
    for t in codes:
        s = by[t]
        out.append({"t": t, "nk": s["nk"], "grp": grp, "cap": s.get("cap"), "corp_code": cm[t][0], "corp_name": cm[t][1]})
json.dump({"seed": SEED, "universe": len(uni), "noCorpCode": nocc, "rest": len(rest), "sample": out},
          open(os.path.join(S, "sample.json"), "w"), ensure_ascii=False, indent=1)
print("universe", len(uni), "no corp code", nocc, "rest", len(rest), "sample", len(out))
print("random first 10", [(x["t"], x["nk"]) for x in out[100:110]])
