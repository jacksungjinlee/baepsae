"""Part b: years available on DART for 연결 순이익, 지배주주 순이익, year-end 주식 수 (adjusted with our share-count events) and
주당 배당금, for the 200-company sample. Reads res/ (+ res_f/ res_p/ while workers run) and the published data branch files."""
import json, os, sys, csv, collections, glob
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(S), "wt_compass"))
sys.path.insert(0, os.path.join(S, "scripts"))
import fetch_data as fd
import re

D = json.load(open(os.path.join(S, "data", "data.json")))
C = json.load(open(os.path.join(S, "data", "corp.json")))
corp = {x["t"]: x for x in C["companies"]}
stk = {s["t"]: s for s in D["stocks"]}
sample = json.load(open(os.path.join(S, "sample.json")))
fin = fd._fin

# share-count events (same as part a)
ev = collections.defaultdict(list)
for t, day, r in D["splits"]:
    if t[0].isdigit():
        ev[t].append((day, r, "split"))
seed = os.path.join(os.path.dirname(S), "wt_compass", "data", "kr_sdiv_seed.csv")
for row in csv.DictReader(l for l in open(seed, encoding="utf-8") if not l.startswith("#")):
    ev[row["code"]].append((row["date"], 1 + float(row["x"]), "sdiv"))
for t, day, r, _ in (D["splitsKr"].get("sdiv") or {}).get("held") or []:
    if not any(e[0] == day and e[2] == "sdiv" for e in ev[t]):
        ev[t].append((day, r, "sdiv"))
hold = collections.defaultdict(list)
for h in D["splitsKr"].get("hold") or []:
    hold[h[0]].append((h[1], h[2]))


Y23 = json.load(open(os.path.join(S, "res_y", "fin2023.json"))) if os.path.exists(os.path.join(S, "res_y", "fin2023.json")) else {}


def merged(t):
    r = {}
    for d_ in ("res", "res_f", "res_p"):
        p = os.path.join(S, d_, f"{t}.json")
        if os.path.exists(p):
            x = json.load(open(p))
            for k, v in x.items():
                if k in ("fin", "div", "shr") and isinstance(v, dict):
                    r.setdefault(k, {})
                    for y, o in v.items():
                        r[k].setdefault(y, o)
                else:
                    r.setdefault(k, v)
    # Read afterwards (res_y/fin2023.json): the FY2023 report for the 22 companies whose 2015-2022 reports all came back
    # 013 (financial companies and a few others: on fnlttSinglAcntAll only from the FY2023 report on), and the first
    # report (FY2023 or FY2024) of the 11 companies listed since 2023, for its comparative years
    if t in Y23:
        r.setdefault("fin", {}).setdefault(str(Y23[t].get("year", 2023)), Y23[t])
    return r


def span(years):
    ys = sorted(set(years))
    if not ys:
        return ""
    out, a, b = [], ys[0], ys[0]
    for y in ys[1:]:
        if y == b + 1:
            b = y
        else:
            out.append(f"{a}-{b}" if a != b else f"{a}")
            a = b = y
    out.append(f"{a}-{b}" if a != b else f"{a}")
    return ",".join(out)


rows, issues = [], collections.Counter()
for c in sample["sample"]:
    t = c["t"]
    r = merged(t)
    s, co = stk.get(t, {}), corp.get(t, {})
    m_ = re.search(r"(KOSPI|KOSDAQ|KONEX)", s.get("dk") or "")
    fys = {int(y): v for y, v in (r.get("list") or {}).get("fys", {}).items()}
    A = sorted(y for y in fys if 2015 <= y <= 2025)
    out = {"t": t, "name": c["nk"], "grp": c["grp"], "exchange": m_.group(1) if m_ else "", "cap_jo": c["cap"],
           "spac": int("스팩" in c["nk"]), "foreign_issuer": int(fd.is_foreign_issuer(t)),
           "first_annual_report_on_dart": min(fys) if fys else "", "annual_reports_2015_2025": len(A),
           "non_dec_fy_since_2015": int(any(fys[y]["m"] != 12 for y in A))}
    cons, sep, nio, eps, how = {}, {}, {}, {}, collections.Counter()
    err = []
    for ry in sorted((r.get("fin") or {}), key=int):
        o = r["fin"][ry]
        ry = int(ry)
        if o.get("st_CFS") not in ("000", "013") or (o.get("fs") == "OFS" and o.get("st_OFS") not in ("000",)) \
                or (o.get("st") is None and o.get("st_OFS") not in ("000", "013")):
            err.append(ry)
        if o.get("st") != "000":
            continue
        for i in range(3):
            y = ry - i
            v = (o.get("ni") or [None] * 3)[i]
            if o["fs"] == "CFS":
                if v is not None:
                    cons[y] = v
                w = (o.get("nio") or [None] * 3)[i]
                if w is not None:
                    nio[y] = w
                    how[o.get("niohow")] += 1
            elif v is not None:
                sep[y] = v
            e = (o.get("eps") or [None] * 3)[i]
            if e is not None:
                eps[y] = (e, (o.get("nio") or [None] * 3)[i] if o["fs"] == "CFS" else v)
    if err:
        issues["fin_connection_error_reports"] += len(err)
        out["note_fin_errors"] = ",".join(map(str, err))
    # 2023-2025: corp.json (the pipeline's read of the latest 사업보고서)
    fy = co.get("fy")
    b = (co.get("epsIn") or {}).get("b") or (co.get("roeIn") or {}).get("b") or (co.get("bpsIn") or {}).get("b")
    if fy:
        for i in range(3):
            y = fy - i
            v = fin((co.get("ni") or [None] * 3)[i])
            if v is not None:
                (sep if b == "s" else cons)[y] = v
            w = fin((co.get("nio3") or [None] * 3)[i]) if isinstance(co.get("nio3"), list) else None
            if w is not None and b != "s":
                nio[y] = w
    out["pipeline_fy"] = fy or ""
    for key, dd in (("ni_cons", cons), ("ni_any", {**sep, **cons}), ("nio", nio), ("nio_or_separate", {**sep, **nio})):
        ys = sorted(dd)
        out[f"{key}_first"] = ys[0] if ys else ""
        out[f"{key}_n"] = len(ys)
        out[f"{key}_years"] = span(ys)
    out["separate_only_years"] = span(y for y in sep if y not in cons)
    out["nio_read_as"] = ";".join(f"{k}:{n}" for k, n in how.most_common())
    # implied weighted shares (owners' profit or 별도 profit ÷ basic EPS, same report)
    out["eps_weighted_shares_n"] = sum(1 for y, (e, n) in eps.items() if e and n and (e > 0) == (n > 0))
    # dividends
    dps = {}
    for ry in sorted((r.get("div") or {}), key=int):
        o = r["div"][ry]
        if o.get("st") == "000" and isinstance(o.get("dps3"), list):
            for i in range(3):
                v = o["dps3"][i]
                if v is not None:
                    dps[int(ry) - i] = v
        elif o.get("st") not in ("000", "013"):
            issues["div_connection_error_reports"] += 1
    if isinstance(s.get("dps3"), list) and s.get("fy"):
        for i in range(3):
            v = s["dps3"][i]
            if v is not None:
                dps[s["fy"] - i] = v
    ys = sorted(dps)
    out["dps_first"] = ys[0] if ys else ""
    out["dps_n"] = len(ys)
    out["dps_years"] = span(ys)
    out["dps_paid_years"] = span(y for y in ys if dps[y] > 0)
    # year-end shares (주식의 총수 현황) — probed years only
    probe, found, adj = [], [], []
    for y in sorted((r.get("shr") or {}), key=int):
        o = r["shr"][y]
        st = o.get("st")
        tag = ("ok" if o.get("p") else ("unparsed" if o.get("nonempty") else "blank")) if st == "000" else (st or "err")
        probe.append(f"{y}:{tag}")
        if o.get("p"):
            found.append(int(y))
            stl = o.get("stlm") or f"{y}-12-31"
            f_ = 1.0
            evs = [e for e in ev.get(t, []) if e[0] > stl]
            for e in evs:
                f_ *= e[1]
            un = [h for h in hold.get(t, []) if h[0] > stl]
            a_ = round(o["p"]["cmi"] * f_) if o["p"].get("cmi") else None
            adj.append((int(y), o["p"]["cmi"], f_, a_, len(evs), len(un)))
    out["shares_probe"] = " ".join(probe)
    out["shares_first_found"] = found[0] if found else ""
    out["shares_years_found"] = span(found)
    out["shares_issued_common_raw"] = ";".join(f"{y}:{int(c_):,}" for y, c_, *_ in adj if c_)
    out["shares_adjusted_to_today"] = ";".join(f"{y}:{a_:,}" + (f"(x{f_:g})" if f_ != 1 else "") for y, c_, f_, a_, *_ in adj if a_)
    out["shares_unresolved_events_after"] = ";".join(f"{y}:{u}" for y, *_, u in adj if u)
    today = fin(s.get("shr"))
    out["listed_common_today"] = int(today) if today else ""
    last = next((a for a in reversed(adj) if a[3]), None)
    out["latest_adjusted_vs_today_pct"] = round((last[3] / today - 1) * 100, 2) if last and today else ""
    first = next((a for a in adj if a[3]), None)
    out["adjusted_change_first_to_latest_pct"] = round((last[3] / first[3] - 1) * 100, 2) if first and last and first is not last else ""
    rows.append(out)

with open(os.path.join(S, "out", "b.csv"), "w", newline="", encoding="utf-8") as f:
    cols = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)

# distributions
summ = {"n": len(rows), "seed": sample["seed"], "issues": dict(issues)}
for key in ("ni_cons", "ni_any", "nio", "nio_or_separate", "dps"):
    for g in ("all", "top100", "random100"):
        rs = [r for r in rows if g == "all" or r["grp"] == g]
        summ[f"{key}:{g}:n_years"] = dict(sorted(collections.Counter(r[f"{key}_n"] for r in rs).items()))
        summ[f"{key}:{g}:first_year"] = dict(sorted(collections.Counter(r[f"{key}_first"] or "none" for r in rs).items(), key=lambda x: str(x[0])))
for g in ("all", "top100", "random100"):
    rs = [r for r in rows if g == "all" or r["grp"] == g]
    summ[f"shares:{g}:first_found"] = dict(sorted(collections.Counter(r["shares_first_found"] or "none" for r in rs).items(), key=lambda x: str(x[0])))
    summ[f"first_annual_report:{g}"] = dict(sorted(collections.Counter(r["first_annual_report_on_dart"] or "none" for r in rs).items(), key=lambda x: str(x[0])))
pt = collections.Counter()
for r in rows:
    for p in r["shares_probe"].split():
        y, tag = p.split(":")
        pt[(y, tag)] += 1
summ["shares_probe_by_year"] = {f"{y}:{tag}": n for (y, tag), n in sorted(pt.items())}
vs = [r["latest_adjusted_vs_today_pct"] for r in rows if r["latest_adjusted_vs_today_pct"] != ""]
summ["shares_latest_adjusted_vs_today"] = {"n": len(vs), "within_1pct": sum(1 for v in vs if abs(v) <= 1),
                                           "within_5pct": sum(1 for v in vs if abs(v) <= 5), "over_5pct": sum(1 for v in vs if abs(v) > 5)}
json.dump(summ, open(os.path.join(S, "out", "b_summary.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in summ.items() if ":all:" in k or k in ("issues", "shares_probe_by_year", "shares_latest_adjusted_vs_today")}, ensure_ascii=False, indent=1))
