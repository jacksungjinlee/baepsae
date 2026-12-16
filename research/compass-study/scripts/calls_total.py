"""Sum every DART counter file (one per worker) plus the manual attempt noted in calls_manual.txt."""
import json, glob, os, collections
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ep, st, tot = collections.Counter(), collections.Counter(), 0
for p in sorted(glob.glob(os.path.join(S, "calls*.json"))):
    j = json.load(open(p))
    tot += j["total"]
    ep.update(j["byEp"]); st.update(j["byStatus"])
    if j.get("stopped"):
        print("STOPPED in", os.path.basename(p), j["stopped"])
manual = 1   # one document.xml attempt reset by the proxy before it was counted (calls_manual.txt)
ep["document.xml"] += manual; st["EXC-proxy-reset"] += manual
out = {"total": tot + manual, "byEndpoint": dict(ep.most_common()), "byStatus": dict(st.most_common())}
json.dump(out, open(os.path.join(S, "out", "dart_calls.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
