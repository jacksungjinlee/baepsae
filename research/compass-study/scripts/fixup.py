"""Fix-up pass: re-read the fin / div / shr replies that failed on a dropped connection (not cached), in every result
folder. Counted on its own counter file (DARTC_COUNT). Prints what it changed."""
import os, sys, json
sys.argv = ["collect.py"]
import collect as c
from dartc import Stop

OKS = ("000", "013")
changed = []
try:
    for folder in ("res", "res_f", "res_p"):
        c.RES = os.path.join(c.S, folder)
        for co in c.sample:
            p = os.path.join(c.RES, co["t"] + ".json")
            if not os.path.exists(p):
                continue
            r = json.load(open(p))
            if "list" not in r:
                mr = json.load(open(os.path.join(c.S, "res", co["t"] + ".json")))
                r["list"] = mr["list"]
            todo = []
            for y, o in list((r.get("fin") or {}).items()):
                bad = o.get("st_CFS") not in OKS or (o.get("st") != "000" and o.get("st_OFS") not in OKS)
                if bad:
                    del r["fin"][y]; todo.append(("fin", y))
            for y, o in list((r.get("div") or {}).items()):
                if o.get("st") not in OKS:
                    del r["div"][y]; todo.append(("div", y))
            for y, o in list((r.get("shr") or {}).items()):
                if o.get("st") not in OKS:
                    del r["shr"][y]; todo.append(("shr", y))
            if not todo:
                continue
            for ph in sorted({k for k, _ in todo}):
                c.PHASES[ph](co, r)
            c.save(co["t"], r)
            after = {f"{k}{y}": (r[k].get(y) or {}).get("st") for k, y in todo}
            changed.append((folder, co["t"], todo, after))
            print(folder, co["t"], todo, after, flush=True)
except Stop as e:
    print("STOPPED", e, flush=True)
print("changed", len(changed), "calls", c.d.st["total"], flush=True)
