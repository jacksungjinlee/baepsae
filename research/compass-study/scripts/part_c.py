"""Part c: CB / BW / EB decisions and stock-option filings for the 200-company sample (replies cached in raw/ by collect.py),
plus, for companies with a still-live CB or BW, the 채무증권 발행실적 table of the latest periodic report (one call each).
Usage: python part_c.py [det]   (det = make the detScritsIsuAcmslt calls; without it only cached replies are used)."""
import json, os, re, sys, csv, collections, datetime as dt
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(S, "scripts"))
sys.path.insert(0, os.path.join(os.path.dirname(S), "wt_compass"))
import fetch_data as fd
from dartc import Dart, Stop

TODAY = dt.date(2026, 12, 16)
CALL = len(sys.argv) > 1 and sys.argv[1] == "det"
d = Dart()
sample = json.load(open(os.path.join(S, "sample.json")))["sample"]
D = json.load(open(os.path.join(S, "data", "data.json")))
shr = {s["t"]: s.get("shr") for s in D["stocks"]}
num = fd._num
# share-count events after the decision (published splits + 주식배당 seed / held rows), to put at-issue counts on today's basis
ev = collections.defaultdict(list)
for t_, day, r_ in D["splits"]:
    if t_[0].isdigit():
        ev[t_].append((day, r_))
seed = os.path.join(os.path.dirname(S), "wt_compass", "data", "kr_sdiv_seed.csv")
for row in csv.DictReader(l for l in open(seed, encoding="utf-8") if not l.startswith("#")):
    ev[row["code"]].append((row["date"], 1 + float(row["x"])))
for t_, day, r_, _ in (D["splitsKr"].get("sdiv") or {}).get("held") or []:
    if (day, r_) not in ev[t_]:
        ev[t_].append((day, r_))


hold = collections.defaultdict(list)
for h in D["splitsKr"].get("hold") or []:
    hold[h[0]].append((h[1], h[2]))


def factor(t, after):
    f = 1.0
    for day, r_ in ev.get(t, []):
        if after and day > after:
            f *= r_
    return f


def ddate(s):
    m = re.search(r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})", s or "")
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


SPEC = {"cb": ("cvisstk_cnt", "cv_prc", "cvrqpd_edd", "cvisstk_tisstk_vs"),
        "bw": ("nstk_isstk_cnt", "ex_prc", "expd_edd", "nstk_isstk_tisstk_vs"),
        "eb": ("extg_stkcnt", "ex_prc", "exrqpd_edd", "extg_tisstk_vs")}


def decisions(rows, kind):
    """one row per decision: corrections (same 회차 + 이사회 결의일) keep the newest filing; withdrawn filings (all '-') drop."""
    by = {}
    for x in rows:
        if all((x.get(k) or "-").strip() in ("-", "") for k in ("bd_fta", "bddd")):
            continue
        key = ((x.get("bd_tm") or "").strip(), ddate(x.get("bddd")), (x.get("bd_fta") or "").strip() if not x.get("bd_tm") else "")
        if key not in by or (x.get("rcept_no") or "") > (by[key].get("rcept_no") or ""):
            by[key] = x
    return list(by.values())


def own_eb(x, name):
    e = re.sub(r"\s|\(주\)|주식회사", "", x.get("extg") or "")
    n = re.sub(r"\s|\(주\)|주식회사", "", name or "")
    return "자기주식" in e or "당사" in e or (n and n in e)


rows_out, tot = [], collections.Counter()
for c in sample:
    t = c["t"]
    r = json.load(open(os.path.join(S, "res_c", f"{t}.json")))
    out = {"t": t, "name": c["nk"], "grp": c["grp"], "listed_shares_today": shr.get(t)}
    live_bonds, live_all = [], []
    for kind in ("cb", "bw", "eb"):
        cnt_k, px_k, end_k, pct_k = SPEC[kind]
        x = r["c"][kind]
        out[f"{kind}_status"] = x["st"]
        dec = decisions(x["rows"], kind)
        if kind == "eb":
            dec_own = [y for y in dec if own_eb(y, y.get("corp_name") or c["corp_name"])]
            out["eb_n_all"] = len(dec)
            out["eb_n_other_company_shares"] = len(dec) - len(dec_own)
            dec = dec_own
        n_cnt = sum(1 for y in dec if num(y.get(cnt_k)))
        n_px = sum(1 for y in dec if num(y.get(px_k)))
        live = [y for y in dec if (ddate(y.get(end_k)) or ddate(y.get("bd_mtd")) or dt.date(1900, 1, 1)) >= TODAY]
        live_sh = sum((num(y.get(cnt_k)) or 0) * factor(t, str(ddate(y.get("bddd")) or "")) for y in live)
        out[f"{kind}_n"] = len(dec)
        out[f"{kind}_with_share_count"] = n_cnt
        out[f"{kind}_with_price"] = n_px
        out[f"{kind}_live_n"] = len(live)
        out[f"{kind}_live_shares_at_issue_adj"] = int(round(live_sh)) if live else 0
        out[f"{kind}_live_missing_count"] = sum(1 for y in live if not num(y.get(cnt_k)))
        out[f"{kind}_first"] = min((str(ddate(y.get("bddd"))) for y in dec if ddate(y.get("bddd"))), default="")
        out[f"{kind}_last"] = max((str(ddate(y.get("bddd"))) for y in dec if ddate(y.get("bddd"))), default="")
        live_all += [(kind, y) for y in live]
        if kind in ("cb", "bw"):
            live_bonds += [(kind, y) for y in live]
        tot[f"{kind}_companies"] += bool(dec)
        tot[f"{kind}_decisions"] += len(dec)
        tot[f"{kind}_with_share_count"] += n_cnt
        tot[f"{kind}_with_price"] += n_px
        tot[f"{kind}_live_companies"] += bool(live)
        tot[f"{kind}_live_decisions"] += len(live)
    s_ = shr.get(t)
    pot = sum(out[f"{k}_live_shares_at_issue_adj"] for k in ("cb", "bw", "eb"))
    out["live_shares_at_issue_adj_total"] = pot
    out["live_pct_of_listed"] = round(pot / s_ * 100, 2) if s_ and pot else (0 if not pot else None)
    first_live = min((str(ddate(y.get("bddd"))) for _, y in live_all if ddate(y.get("bddd"))), default="")
    un = [f"{a}:{k}" for a, k in hold.get(t, []) if first_live and a > first_live]
    out["live_basis_unresolved_events"] = ";".join(un)
    e = r["c"]["e004"]
    out["option_grant_reports_n"] = e["n"]
    out["option_grant_first"] = (e["dates"] or [""])[0]
    out["option_grant_last"] = (e["dates"] or [""])[-1]
    tot["option_companies"] += bool(e["n"])
    tot["option_reports"] += e["n"]
    tot["option_last_2y"] += bool(e["dates"] and e["dates"][-1] >= "20250101")
    # 채무증권 발행실적 (detScritsIsuAcmslt): remaining face amount per bond, matched to the live CB / BW by 발행일 + 권면총액
    out["live_bonds_matched_remaining"] = ""
    if live_bonds:
        tot["det_companies"] += 1
        det, src = None, ""
        for y, rp in (("2026", "11014"), ("2025", "11011")):
            p = {"corp_code": c["corp_code"], "bsns_year": y, "reprt_code": rp}
            j = d.get("detScritsIsuAcmslt.json", p, cached_only=not CALL)
            if j is None:
                break
            if j.get("status") == "000":
                det, src = j.get("list") or [], f"{y}/{rp}"
                break
        out["det_report"] = src
        matched = []
        for kind, y in live_bonds:
            pd_, fta = ddate(y.get("pymd")), num(y.get("bd_fta"))
            hit = next((z for z in (det or []) if ddate((z.get("isu_de") or "").replace(".", "-")) == pd_
                        and num(z.get("facvalu_totamt")) == fta), None)
            if hit:
                m = re.search(r"미상환\s*:?\s*([\d,]+)", hit.get("repy_at") or "")
                matched.append(f"{kind} {pd_} 권면 {int(fta):,} → {hit.get('repy_at','').strip()}")
        out["live_bonds"] = len(live_bonds)
        out["live_bonds_matched"] = len(matched)
        out["live_bonds_matched_remaining"] = " | ".join(matched)
        tot["det_live_bonds"] += len(live_bonds)
        tot["det_matched"] += len(matched)
        tot["det_report_found"] += bool(det is not None and src)
    rows_out.append(out)

cols = list(dict.fromkeys(k for r in rows_out for k in r))
with open(os.path.join(S, "out", "c.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows_out)
grp = collections.defaultdict(collections.Counter)
for r in rows_out:
    g = r["grp"]
    for k in ("cb", "bw", "eb"):
        grp[g][f"{k}_companies"] += bool(r[f"{k}_n"])
        grp[g][f"{k}_live_companies"] += bool(r[f"{k}_live_n"])
    grp[g]["option_companies"] += bool(r["option_grant_reports_n"])
    grp[g]["any_live_potential"] += bool(r["live_shares_at_issue_adj_total"])
    if r["live_pct_of_listed"] and r["live_pct_of_listed"] >= 5:
        grp[g]["live_potential_5pct_plus" + ("_basis_unresolved" if r["live_basis_unresolved_events"] else "")] += 1
summ = {"total": dict(tot), "by_group": {g: dict(v) for g, v in grp.items()}, "calls": d.st["total"]}
json.dump(summ, open(os.path.join(S, "out", "c_summary.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False, indent=1))
