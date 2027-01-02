"""Test 02, step 2, stage A: the inputs and measures as known on each start date. No outcome, no DART call.

    python step2/scripts/stage_a.py [--only CORP,CORP] [--no-write]

Writes (step2/):
  inputs.csv          one row per start date and universe company: status (in, or left out with the reason), the inputs
                      as known on the date, every measure of the spec's table and the variants the "Changes before
                      results" ask for (no outcome);
  company_years.csv   the extracted company-year table: every fiscal year held at each start date, its source report and
                      version, the values, the data checks and the 12-30 rule;
  gate_pairs.csv      every pair of year-end counts the share-count gate touches at each start date, with its layer;
  derived_events.csv  the basis events stage A derived from evidence already held (증자(감자) 현황, par value,
                      statements);
  counts_a.csv        the per-date count tables of the hand-back.
and step1/share_table.csv (12-20 item 4). Needs step2/px_d.csv (px_api.py: the real close on each start date).
"""
import os, sys, re, csv, json, math, statistics, argparse, collections, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import a_lib as A                                    # noqa: E402
from a_lib import gate1, fnum, months, per_end       # noqa: E402

R = A.R


def write_csv(path, rows_):
    keys = []
    for r in rows_:
        for k in r:
            if k not in keys:
                keys.append(k)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["empty"])
        w.writeheader()
        for r in rows_:
            w.writerow({k: fmt(r.get(k)) for k in keys})
    os.replace(tmp, path)


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError("non-finite value in output")
        return f"{v:.10g}"
    if isinstance(v, (list, tuple)):
        return " ".join(str(x) for x in v)
    return v


def chain(I, corp, L, D, k=5):
    """the k latest fiscal periods ending at L, in the company's report list as known at D (short periods included)"""
    P = sorted(set(A.periods_at(I, corp, D)) | {L})
    i = P.index(L)
    out = []
    for j in range(k):
        out.append(P[i - j] if i - j >= 0 else A.shift(P[0], -12 * (j - i)))
    return out


def all_chain(I, corp, L, years, D):
    """every fiscal period from L back to the earliest one held (report list as known at D)"""
    lo = min(years) if years else L
    out, p, P = [], L, sorted(set(A.periods_at(I, corp, D)) | {L})
    while p >= lo:
        out.append(p)
        i = P.index(p) if p in P else None
        p = P[i - 1] if (i is not None and i - 1 >= 0) else A.shift(p, -12)
    return out


def measures(normroe, bvps, eps, dps, n, px, r=R):
    """the spec's table. -> dict (None where an input is missing)"""
    o = {}
    if px is None or px <= 0 or normroe is None or bvps is None:
        return o
    y = normroe * bvps / px
    y1 = (eps / px) if eps is not None else None
    d = (dps / px) if dps is not None else None
    o.update(y=y, y1=y1, d=d)
    o["GAS"] = 1 - y / r
    o["GAS1"] = (1 - y1 / r) if y1 is not None else None
    o["RPM"] = min(1.0, max(0.0, normroe / r))
    if d is not None and n is not None:
        s = d - n
        yc = min(s + o["RPM"] * (y - s), y)
        o.update(s=s, yc=yc, BR=1 - yc / r)
        o["GAP"] = o["BR"] - o["GAS"]
    o["PBR"] = px / bvps if bvps > 0 else None
    o["dy"] = d
    return o


def company_date(I, corp, D, urow, extra, stats):
    """Everything stage A knows about one company at one start date. -> (row, company-year rows, gate rows)"""
    stock = urow["stock_code"]
    out = {"start_date": D, "corp_code": corp, "stock_code": stock, "name": urow["name"], "market": urow["market_then"],
           "status": "in", "why": ""}
    Ld = I.Lr.get(corp, {}).get(D[:4])
    out["latest_report"] = Ld or ""
    years_rows, gp = [], []
    if not Ld or Ld == "-":
        out.update(status="left out", why="no 사업보고서 received before the date")
        return out, years_rows, gp
    if (corp, Ld) not in I.fin:
        out.update(status="left out", why="latest 사업보고서 has no structured statements (013)")
        return out, years_rows, gp
    yrs, bad = A.years_at(I, corp, D)
    short, first = A.short_periods(I, corp, D)
    Dd = dt.date.fromisoformat(D)

    # share counts and the gate, on the year-ends known at D
    g0 = A.gate_at(I, corp, D, {}) if corp in I.G["ext"] else None
    g = (A.gate_at(I, corp, D, extra) if corp in extra else g0) if g0 else None
    rws = g["rows"] if g else {}
    effs = g["effs"] if g else []
    nby = {}                                          # period of the count's year-end -> (count, year-end date)
    for y, r in rws.items():
        nby[f"{r['stlm'].year}.{r['stlm'].month:02d}"] = (r["out"], r["stlm"])

    def f_to(t1, t2):
        """share-basis factor from date t1 to date t2 (a count at t1 times this is on the basis at t2)"""
        if t1 == t2 or not effs:
            return 1.0
        return A.factor(effs, t1, t2) if t1 < t2 else 1 / A.factor(effs, t2, t1)

    def count_for(per, basis_date, span=36):
        """(count on the basis at basis_date, how): the year's own count, else the nearest year-end within span months"""
        if per in nby:
            nv, t = nby[per]
            return nv * f_to(t, basis_date), "own year"
        near = [q for q in nby if abs(months(q) - months(per)) <= span]
        if not near:
            return None, "no count"
        k = min(near, key=lambda q: (abs(months(q) - months(per)), q))
        nv, t = nby[k]
        return nv * f_to(t, basis_date), f"nearest year-end {k}"

    # data checks, per fiscal year held
    chk = {}
    for k, v in sorted(yrs.items()):
        s = A.sum_check(v)
        src_end = per_end(v["src_report"])
        nv, nhow = count_for(k, src_end)
        e = A.eps_check(v["eps"], nv, v["nio"], v["cur"])
        roe = (v["nio"] / v["eqo"]) if (v["nio"] is not None and v["eqo"] is not None and v["eqo"] > 0) else None
        why = []
        if s == "fail":
            why.append("sum check")
        if e == "fail":
            why.append("EPS check")
        chk[k] = {"sum": s, "eps": e, "eps_count": nhow, "roe": roe, "drop": "; ".join(why),
                  "short": k in short, "first": (first is not None and k <= first)}
        years_rows.append({"start_date": D, "corp_code": corp, "stock_code": stock, "period": k,
                           "src_report": v["src_report"], "src_col": v["src_col"], "fs": v["fs"], "version": v["version"],
                           "version_how": v["how"], "col_nm": v["col_nm"], "ki_conflict": v["ki_conflict"],
                           "cur": v["cur"], "ni": v["ni"], "nio": v["nio"], "nio_how": v["nio_how"], "nci_pl": v["nci_pl"],
                           "eqo": v["eqo"], "eqo_how": v["eqo_how"], "eq": v["eq"], "eps": v["eps"],
                           "div_paid": v["div_paid"], "share_issue": v["share_issue"],
                           "sum_check": s, "eps_check": e, "eps_check_count": nhow if v["eps"] is not None else "",
                           "roe": roe, "roe_missing_why": ("" if roe is not None else
                                                           ("no figure" if v["nio"] is None or v["eqo"] is None
                                                            else "지배기업 소유주지분 at or below zero")),
                           "dropped": chk[k]["drop"], "under_12_months": int(k in short),
                           "first_report_kept": int(k == first),
                           "share_count": nby.get(k, (None,))[0]})
    for per, why in bad.items():
        years_rows.append({"start_date": D, "corp_code": corp, "stock_code": stock, "period": per, "src_report": per,
                           "dropped": "unreadable at the date: " + why})
    if Ld in bad and Ld not in yrs:
        out.update(status="left out", why="latest report unreadable at the date (" + bad[Ld] + ")")
        return out, years_rows, gp

    win = chain(I, corp, Ld, D, 5)
    out["years_window"] = " ".join(win)
    Ly = int(Ld[:4])

    def good(k, keep_short):
        c = chk.get(k)
        if c is None or c["drop"] or c["roe"] is None:
            return False
        return keep_short or not c["short"]

    def build(keep_short):
        o = {}
        cand_latest = [k for k in win if k in chk and (keep_short or not chk[k]["short"])]
        if not cand_latest:
            return {"status": "left out", "why": "latest year: no figures"}
        lt = cand_latest[0]
        if lt != Ld:
            o["latest_fallback"] = f"{Ld} " + ("under 12 months" if Ld in short and not keep_short else "not held") \
                + f": latest year {lt}"
        v, c = yrs[lt], chk[lt]
        o["latest_year"] = lt
        if c["drop"]:
            return {**o, "status": "left out", "why": f"latest year dropped ({c['drop']})"}
        if v["nio"] is None or v["eqo"] is None:
            return {**o, "status": "left out", "why": "latest year: no 지배주주 순이익 or 지배기업 소유주지분"}
        if v["eqo"] <= 0:
            return {**o, "status": "left out", "why": "latest 지배기업 소유주지분 at or below zero"}
        if (v["cur"] or "") not in ("", "KRW"):
            return {**o, "status": "left out", "why": f"statements not in 원 ({v['cur']})"}
        gy = [k for k in win if good(k, keep_short)]
        o["good_years"] = len(gy)
        if len(gy) < 3:
            return {**o, "status": "left out", "why": "fewer than 3 good years"}
        roes = [chk[k]["roe"] for k in gy]
        o.update(years_used=" ".join(gy), normroe=sum(roes) / len(roes), normroe_med=statistics.median(roes),
                 normroe_3=sum(roes[:3]) / 3, roe_list=" ".join(f"{x:.6g}" for x in roes))
        allg = [k for k in all_chain(I, corp, Ld, list(yrs), D) if good(k, keep_short)]
        o["normroe_all"] = sum(chk[k]["roe"] for k in allg) / len(allg)
        o["years_all"] = len(allg)
        med = o["normroe_med"]
        o["one_off"] = int(any(x > med + 0.10 and x > 2 * med for x in roes))
        ye_l = per_end(lt)
        nl, nlhow = count_for(lt, ye_l)
        o["n_latest"], o["n_latest_how"] = nl, nlhow
        if nl is None or nl <= 0:
            return {**o, "status": "left out", "why": "no share count in the window (book value per share)"}
        o["bvps_l"] = v["eqo"] / nl
        o["eps_l"] = v["eps"]
        o["eps_basis"] = per_end(v["src_report"]).isoformat()
        # 주당 배당금 of the latest year: that year's own dividend table, else the next report's prior-year column
        dps, dhow = None, ""
        drow = I.div.get((corp, lt))
        dcut = D.replace("-", "")
        if drow is not None and (drow.get("first_dt") or "9") < dcut and fnum(drow["dps0"]) is not None:
            dps, dhow, dbas = fnum(drow["dps0"]), f"alotMatter {drow['bsns_year']} 당기", per_end(lt)
        else:
            nxt = [p for p in A.periods_at(I, corp, D) if lt < p <= Ld]
            d2 = I.div.get((corp, nxt[0])) if nxt else None
            if d2 is not None and (d2.get("first_dt") or "9") < dcut and fnum(d2["dps1"]) is not None:
                dps, dhow, dbas = fnum(d2["dps1"]), f"alotMatter {d2['bsns_year']} 전기", per_end(nxt[0])
        o["dps_l"], o["dps_how"] = dps, dhow
        src = drow if dhow.endswith("당기") else (d2 if dps is not None else None)
        o["dps_served_after_d"] = int(bool(src) and (src.get("served_dt") or "") >= dcut)
        if dps is None:
            return {**o, "status": "left out", "why": "no 주당 배당금 figure for the latest year"}
        o["dps_basis"] = dbas.isoformat()
        return o

    base = build(False)
    ks = build(True)
    if base.get("status") == "left out":
        out.update(status="left out", why=base["why"])
    out.update({k: v for k, v in base.items() if k not in ("status", "why")})
    out["status_keep_short"] = ks.get("status", "in")
    out["why_keep_short"] = ks.get("why", "")
    out["under_12_in_window"] = int(any(k in short for k in win if k in yrs))
    out["latest_is_under_12"] = int(Ld in short)
    out["first_report_in_window"] = int(first in win and first in yrs)
    out["years_dropped"] = "; ".join(f"{k} {chk[k]['drop']}" for k in win if k in chk and chk[k]["drop"])
    out["years_reread"] = sum(1 for k in win if k in yrs and yrs[k]["how"].startswith("re-read"))
    out["ki_conflict"] = sum(yrs[k]["ki_conflict"] for k in win if k in yrs)

    dc = D.replace("-", "")
    out["share_rows_served_after_d"] = sum(1 for r in (I.G["ext"].get(corp) or {}).get("shr", [])
                                           if Ly - 3 <= int(r["bsns_year"]) <= Ly and (r.get("first_dt") or "9") < dc
                                           and (r.get("served_dt") or "") >= dc)
    lt_ = base.get("latest_year")
    srow = next((r for r in (I.G["ext"].get(corp) or {}).get("shr", []) if r.get("period") == lt_), None)
    out["other_share_classes"] = int(bool(srow) and bool(srow.get("common_out") or srow.get("common_out_raw"))
                                     and (srow.get("total_out_raw") or 0)
                                     > 1.01 * (srow.get("common_out") or srow.get("common_out_raw")))
    # n: the share-count window (year-ends of L-3 .. L), rule 2, the gate
    out.update(n_block(I, corp, D, g0, g, Ly, gp, stats))
    # derived basis events dated on or before D whose ratio comes from a report first received on or after D
    late = [e for e in extra.get(corp, []) if e["date"] <= Dd and (e.get("src_first_dt") or "0") >= dc]
    out["derived_from_later_report"] = "; ".join(f"{e['date']} {e['kind']} x{e['ratio']:.4g} ({e['src']}, received "
                                                 f"{e['src_first_dt']})" for e in late)

    # the price on D: the real close (Naver's unadjusted daily price API, px_api.py), else a factor pinned by the KRX
    # tick grid on the Naver bars up to D, else none (left out). The adjusted Naver bar on D is kept for the checks.
    bar5 = A.naver_bar(stock, D)
    bar = (bar5[3], bar5[4]) if bar5 else None
    out["px_naver"] = bar[0] if bar else None
    out["vol_on_date"] = bar[1] if bar else None
    evs = g["evs"] if g else A.events(I, corp, stock, extra)
    B, used, unres, at = A.after_d(evs, D)
    out["basis_after_d"] = B                         # the old P_D factor (Naver close x B); a check only
    out["px_d_old"] = bar[0] * B if bar else None
    api = I.px.get((D, stock)) or {}
    pa = fnum(api.get("px_api"))
    px, src = None, ""
    if bar is not None and pa:
        px, src = pa, "API"
        out["px_on_tick"] = int(A.on_tick(pa, out["market"], D))
        fx = [fnum(api.get(k)) / x for k, x in (("open_api", bar5[0]), ("high_api", bar5[1]), ("low_api", bar5[2]),
                                                ("px_api", bar5[3])) if fnum(api.get(k)) and x]
        out["api_factor"] = pa / bar[0]
        out["api_factor_spread"] = (max(fx) / min(fx) - 1) if fx else None
        out["api_factor_loose"] = int(bool(fx) and max(fx) / min(fx) - 1 > max(0.01, 3 / min(x for x in bar5[:4] if x)))
    elif bar is not None:
        F, pf, info = A.tick_factor(stock, D, out["market"], B)
        out.update(px_factor=F, px_factor_hit=info.get("hit"), px_factor_chance=info.get("log10_chance"),
                   px_factor_why=info.get("why", ""), px_api_none=api.get("why_none", "") or "not asked")
        if pf:
            px, src = pf, "tick-grid factor"
            out["px_on_tick"] = 1
        else:
            src = "none"
    out["px_d_src"] = src
    out["px_old_vs_new"] = (out["px_d_old"] / px - 1) if (px and out["px_d_old"]) else None
    out["basis_after_d_events"] = "; ".join(f"{e['date']} {e['kind']} x{(e.get('ratio') or e.get('pxf')):.4g}"
                                            for e in used)
    out["basis_unresolved_after_d"] = "; ".join(f"{e['date']} {e['kind']}" for e in unres)
    out["unresolved_after_d"] = int(bool(unres))    # spec line 28: out only of the 1-, 3-, 5-year windows with the day
    out["basis_event_at_d"] = "; ".join(f"{e['date']} {e['kind']}" for e in at)
    for yrs_, tag in ((1, "1y"), (3, "3y"), (5, "5y")):      # event dates only (the spec leaves these out of a window)
        end = dt.date(Dd.year + yrs_, Dd.month, Dd.day)
        out[f"unresolved_within_{tag}"] = int(any(e["date"] <= end for e in unres))
    out["px_d"] = px
    ye_l = per_end(out["latest_year"]) if out.get("latest_year") else None
    conf = [e["date"] for e in evs if (e["cls"] == "basis" and e.get("ratio")) or e.get("pxf")]
    if ye_l:
        spin = [e for e in evs if e["cls"] == "struct" and ye_l < e["date"] <= Dd]
        hold = [e for e in evs if e["cls"] == "hold" and ye_l < e["date"] <= Dd and not e.get("pxf")
                and not any(abs((c - e["date"]).days) <= 45 for c in conf)]
        out["spin_between_ye_and_d"] = "; ".join(f"{e['date']} {e['kind']}" for e in spin)
        out["hold_between_ye_and_d"] = "; ".join(f"{e['date']} {e['kind']}" for e in hold)
        out["basis_ye_to_d"] = f_to(ye_l, Dd)
    else:
        spin = hold = []
    halted = bar is not None and (bar[1] or 0) == 0
    out["halted_on_date"] = int(halted)

    def price_ok(status_why):
        if bar is None:
            return "no Naver bar on the date"
        if px is None:
            return "no real close on the date: no API row and the tick grid does not pin a factor"
        if at:
            return "price basis unresolved: a share-basis event at the date"
        if spin:
            return "인적분할 / restructure between the latest year-end and the date"
        if hold:
            return "share basis unresolved: an unconfirmed share-count day between the latest year-end and the date"
        return ""

    pwhy = price_ok(None)
    out["price_issue"] = pwhy
    out["in_but_no_real_close"] = int(out["status"] == "in" and pwhy.startswith("no real close"))
    if out["status"] == "in" and pwhy:
        out.update(status="left out", why=pwhy)
    if out["status"] == "in":
        fb = f_to(ye_l, Dd)
        bv = out["bvps_l"] / fb
        ep = (out["eps_l"] / f_to(dt.date.fromisoformat(out["eps_basis"]), Dd)) if out.get("eps_l") is not None else None
        dp = out["dps_l"] / f_to(dt.date.fromisoformat(out["dps_basis"]), Dd)
        out.update(bvps_d=bv, eps_d=ep, dps_d=dp, y1_missing=int(ep is None))
        nsh_d = out["n_latest"] * fb
        out["shares_d"] = nsh_d
        out["mcap_d"] = px * nsh_d
        n = out["n"]
        out.update(measures(out["normroe"], bv, ep, dp, n, px))
        for rr, tag in ((0.06, "r6"), (0.10, "r10")):
            mm = measures(out["normroe"], bv, ep, dp, n, px, rr)
            for k in ("RPM", "yc", "GAS", "GAS1", "BR", "GAP"):
                out[f"{k}_{tag}"] = mm.get(k)
        for nr, tag in (("normroe_med", "med"), ("normroe_3", "3y"), ("normroe_all", "all")):
            mm = measures(out[nr], bv, ep, dp, n, px)
            for k in ("y", "RPM", "yc", "GAS", "BR", "GAP"):
                out[f"{k}_{tag}"] = mm.get(k)
        for dlt, tag in ((0.01, "up1"), (-0.01, "dn1")):
            out[f"BR_{tag}"] = measures(out["normroe"] + dlt, bv, ep, dp, n, px).get("BR")
        mm = measures(out["normroe"], bv, ep, dp, out["n_cap"], px)
        for k in ("s", "yc", "BR", "GAP"):
            out[f"{k}_ncap"] = mm.get(k)
    # 12-30 robustness: company-years under 12 months kept as if they were full years
    if ks.get("status", "in") == "in" and not pwhy and ks.get("latest_year"):
        yk = per_end(ks["latest_year"])
        bv = ks["bvps_l"] / f_to(yk, Dd)
        ep = (ks["eps_l"] / f_to(dt.date.fromisoformat(ks["eps_basis"]), Dd)) if ks.get("eps_l") is not None else None
        dp = ks["dps_l"] / f_to(dt.date.fromisoformat(ks["dps_basis"]), Dd)
        mm = measures(ks["normroe"], bv, ep, dp, out.get("n"), px)
        for k in ("y", "y1", "d", "s", "yc", "GAS", "GAS1", "BR", "GAP", "PBR"):
            out[f"{k}_ks"] = mm.get(k)
        out["normroe_ks"] = ks["normroe"]
        out["latest_year_ks"] = ks["latest_year"]
    # report-only inputs
    out.update(pipe(yrs, chk, Ld, f_to, Dd))
    out.update(rpm_hist(I, corp, yrs, chk, Ld, D))
    return out, years_rows, gp


def pipe(yrs, chk, Ld, f_to, Dd):
    """주당 귀속률 over 5 years (report only): (EPS growth) / (연결 순이익 growth), EPS on one basis; pipe_nio uses
    지배주주 순이익 as the whole-company profit instead."""
    k0 = A.shift(Ld, -60)
    o = {"pipe": None, "pipe_nio": None, "pipe_years": f"{k0}-{Ld}"}
    if Ld not in yrs or k0 not in yrs:
        o["pipe_why"] = "no year 5 years before the latest"
        return o
    a, b = yrs[k0], yrs[Ld]
    if chk[Ld]["drop"] or chk[k0]["drop"] or chk[Ld]["short"] or chk[k0]["short"]:
        o["pipe_why"] = "a year dropped or under 12 months"
        return o
    if None in (a["eps"], b["eps"], a["ni"], b["ni"], a["nio"], b["nio"]) or min(a["eps"], b["eps"]) <= 0:
        o["pipe_why"] = "EPS or profit missing, or EPS not positive"
        return o
    ea = a["eps"] / f_to(per_end(a["src_report"]), Dd)
    eb = b["eps"] / f_to(per_end(b["src_report"]), Dd)
    o["pipe_why"] = ""
    o["pipe"] = (eb / ea) / (b["ni"] / a["ni"]) if (a["ni"] > 0 and b["ni"] > 0) else None
    o["pipe_nio"] = (eb / ea) / (b["nio"] / a["nio"]) if (a["nio"] > 0 and b["nio"] > 0) else None
    if o["pipe"] is None and o["pipe_nio"] is None:
        o["pipe_why"] = "profit not positive"
    return o


def rpm_hist(I, corp, yrs, chk, Ld, D):
    """RPM from history (report only), 8 or more good full years in a row ending at the latest: (mean 지배주주 순이익 of
    the last 3 years - mean of the first 3) / (profit kept plus new share money in between). In between = years 3 to
    N-2 (the two windows' middle years are 2 and N-1, and money kept in year k earns from year k+1). Kept = 지배주주
    순이익 - 배당금 지급 (cash flow); new share money = the cash flow's 주식의 발행 line (buy-backs are not held)."""
    ks = []
    for k in all_chain(I, corp, Ld, list(yrs), D):
        if k in chk and not chk[k]["drop"] and not chk[k]["short"] and yrs[k]["nio"] is not None:
            ks.append(k)
        else:
            break
    ks = sorted(ks)
    o = {"rpm_hist": None, "rpm_hist_years": len(ks)}
    if len(ks) < 8:
        return o
    f3 = sum(yrs[k]["nio"] for k in ks[:3]) / 3
    l3 = sum(yrs[k]["nio"] for k in ks[-3:]) / 3
    mid = ks[2:len(ks) - 2]
    nodiv = sum(1 for k in mid if yrs[k]["div_paid"] is None)
    kept = sum(yrs[k]["nio"] - (yrs[k]["div_paid"] or 0.0) + max(yrs[k]["share_issue"] or 0.0, 0.0) for k in mid)
    o.update(rpm_hist=((l3 - f3) / kept) if kept > 0 else None, rpm_hist_kept=kept, rpm_hist_gain=l3 - f3,
             rpm_hist_no_div_line=nodiv, rpm_hist_why="" if kept > 0 else "nothing kept")
    return o


def classify(I, p0, p1):
    """The gate's verdict on one pair the gate touches at D (p0: on the event tables alone; p1: with the basis events
    stage A derived). -> (verdict, how) with verdict in matched / unmatched / no-ratio"""
    f0 = p0.get("final", "")
    derived = [k for k in (p1 or {}).get("basis_kinds", []) if k.split(":")[0] in ("irds", "par", "stmt")]
    if p1 is not None and not p1["adj_flag"]:
        if derived:
            src = {"irds": "ratio from the 증자(감자) 현황 table", "par": "ratio from the par value (액면가)",
                   "stmt": "ratio estimated from the 자본변동표"}[derived[0].split(":")[0]]
            return "matched", src
        return "matched", f0 if not f0.startswith("3") else "within the band once derived events are placed"
    f1 = (p1 or p0).get("final", f0)
    if f1.startswith("3") and "count error" not in f1:
        ok, why = A.irds_match(I, p1 or p0)
        return ("matched", "증자(감자) 현황: " + why) if ok else ("unmatched", f1 + " / 증자(감자) 현황: " + why)
    if f1.startswith("3"):
        return "unmatched", f1
    q = p1 or p0
    if f1.startswith("2 statements: 감자") and str(q.get("sce", "")).startswith("decrease: 감자 / 병합") and q["basis_factor"] > 0.95:
        return "no-ratio", f1 + " (a 감자 / 병합 is a share-basis event; no ratio held)"
    if A.gate1.needs_ratio(f1):
        if derived:
            return "matched", f1 + " · with a derived ratio, residual " + f"{p1['adj_chg']:+.1%}"
        if any(k in A.BONUS_KINDS for k in (p1 or p0)["basis_kinds"]):
            return "matched", f1 + " · ratio held, residual " + f"{(p1 or p0)['adj_chg']:+.1%}"
        return "no-ratio", f1
    return "matched", f1


def n_block(I, corp, D, g0, g, Ly, gp, stats):
    """n on the year-ends of L-3 .. L (spec "Inputs"; 12-20 items 1 and 2; 12-21 items 1 and 2; 12-23 item 6)."""
    o = {"n": 0.0, "n_cap": 0.0, "no_share_count": "", "n_years": "", "gate_touched": 0, "gate_unmatched": 0,
         "gate_how": "", "rule2": "", "bonus_no_ratio_cut": "", "gate_pairs_stmt_served_after_d": 0,
         "gate_pairs_cf_known_at_d": 0, "rule2_sce_served_after_d": 0}
    if not g or not g["rows"]:
        o["no_share_count"] = "no year-end count"
        return o
    rws = g["rows"]
    ys = [y for y in g["ys"] if Ly - 3 <= y <= Ly]
    drop_in = [u for u in g["unit"] if u["check"] != "ok" and Ly - 3 <= u["year"] <= Ly]
    p1 = {(p["y0"], p["y1"]): p for p in g["pairs"]}
    verdict = {}
    for p in g0["pairs"]:
        if not (p["adj_flag"] and Ly - 3 <= p["y0"] and p["y1"] <= Ly):
            continue
        q = p1.get((p["y0"], p["y1"]))
        v, how = classify(I, p, q)
        verdict[(p["y0"], p["y1"])] = (v, how)
        gp.append({"start_date": D, "corp_code": corp, "stock_code": p["stock_code"], "name": p["name"], "y0": p["y0"],
                   "y1": p["y1"], "out0": p["out0"], "out1": p["out1"], "rescaled": p["rescaled"], "raw_chg": p["raw_chg"],
                   "basis_factor": p["basis_factor"], "basis_events": p["basis_events"], "adj_chg": p["adj_chg"],
                   "layer_tables_only": p.get("final", ""), "tier": p.get("tier", ""), "sce": p.get("sce", ""),
                   "stmt_match": p.get("stmt_match", ""), "other_evidence": p.get("other_evidence", ""),
                   "basis_factor_with_derived": q["basis_factor"] if q else "",
                   "basis_events_with_derived": q["basis_events"] if q else "",
                   "adj_chg_with_derived": q["adj_chg"] if q else "", "verdict": v, "how": how,
                   "real_events": p["real_events"], "struct_events": p["struct_events"], "hold_days": p["hold_days"],
                   "par0": p["par0"], "par1": p["par1"], "cf_share_issue_won": (q or p)["cf_share_issue_won"],
                   "cf_src": (q or p)["cf_src"], "cf_served": (q or p)["cf_served"],
                   "stmt_served_after_d_y1": p["stmt_served_after_d_y1"],
                   "stmt_served_after_d_y0": p["stmt_served_after_d_y0"]})
    # a pair that only became large once derived events were placed (none expected): listed, treated as unmatched
    for (a, b), q in p1.items():
        if q["adj_flag"] and Ly - 3 <= a and b <= Ly and (a, b) not in verdict:
            fin_, det = A.gate1.layer(q)
            q.update(det)
            q["final"] = fin_
            v, how = classify(I, q, q)
            verdict[(a, b)] = (v, "after derived events: " + how)
            gp.append({"start_date": D, "corp_code": corp, "stock_code": q["stock_code"], "name": q["name"], "y0": a,
                       "y1": b, "adj_chg_with_derived": q["adj_chg"], "verdict": v, "how": "after derived events: " + how})
    o["gate_pairs_stmt_served_after_d"] = sum(1 for (a, b) in verdict if (p1.get((a, b)) or {}).get(
        "stmt_served_after_d_y1") or (p1.get((a, b)) or {}).get("stmt_served_after_d_y0"))
    o["gate_pairs_cf_known_at_d"] = sum(1 for (a, b) in verdict if (p1.get((a, b)) or {}).get("cf_src")
                                        == "version known at D")
    o["gate_touched"] = int(bool(verdict))
    o["gate_unmatched"] = int(any(v == "unmatched" for v, _ in verdict.values()))
    o["gate_how"] = "; ".join(f"{a}-{b} {v}: {h[:80]}" for (a, b), (v, h) in sorted(verdict.items()))
    # rule 2 (merger / 인적분할) and 무상증자 / 주식배당 with no ratio: only the year-ends after it
    cut = 0
    r2 = A.rule2_events(I, g, corp, ys) if len(ys) > 1 else []
    for j, why in r2:
        cut = max(cut, j)
    o["rule2"] = "; ".join(w for _, w in r2)
    o["rule2_sce_served_after_d"] = sum(1 for j, w in r2 if w.startswith("자본변동표")
                                        and (p1.get((ys[j - 1], ys[j])) or {}).get("stmt_served_after_d_y1"))
    nr = [(j, f"{ys[j - 1]}-{ys[j]}") for j in range(1, len(ys)) if verdict.get((ys[j - 1], ys[j]), ("",))[0] == "no-ratio"]
    for j, why in nr:
        cut = max(cut, j)
    o["bonus_no_ratio_cut"] = " ".join(w for _, w in nr)
    use = ys[cut:]
    o["n_years"] = " ".join(str(y) for y in use)
    if drop_in:
        o["no_share_count"] = "DART count x1,000 / x1,000,000 not confirmed by 자본금 / 액면가 (12-23 item 6)"
        return o
    if len(use) < 2:
        if r2 and len(ys) >= 2:
            o["no_share_count"] = "merger / 인적분할 leaves fewer than two year-ends (12-20 item 2)"
        elif nr and len(ys) >= 2:
            o["no_share_count"] = "무상증자 / 주식배당 with no ratio leaves fewer than two year-ends"
        else:
            o["no_share_count"] = "fewer than two year-end counts in the window"
        return o
    ym = lambda y: months(f"{rws[y]['stlm'].year}.{rws[y]['stlm'].month:02d}")   # noqa: E731
    t = (ym(use[-1]) - ym(use[0])) / 12
    if t <= 0:
        o["no_share_count"] = "year-ends not apart"
        return o
    growth = gcap = 1.0
    unm = False
    for a, b in zip(use, use[1:]):
        q = p1[(a, b)]
        ch = 1 + q["adj_chg"]
        growth *= ch
        if verdict.get((a, b), ("",))[0] == "unmatched":
            unm = True
            gcap *= min(ch, 2.0 ** ((ym(b) - ym(a)) / 12))          # +100% a year at most
        else:
            gcap *= ch
    o["n_cap"] = gcap ** (1 / t) - 1
    if unm:
        o["no_share_count"] = "unmatched large change (12-20 item 1)"
        return o
    o["n"] = growth ** (1 / t) - 1
    return o


def unit_ratio(y):
    """EPS check failures that are a DART unit slip: EPS x shares / 지배주주 순이익 near 1,000 or 1,000,000 (or 1/x)"""
    try:
        r = abs(y["eps"] * y["share_count"] / y["nio"])
    except (TypeError, ZeroDivisionError):
        return ""
    for f in (1e3, 1e6):
        if 0.5 < r / f < 2 or 0.5 < r * f < 2:
            return f"x{r:.3g}"
    return ""


def counts(I, out, yrows, gps):
    """The per-date count tables. -> list of {table, key, D: value}"""
    T = collections.OrderedDict()

    def add(table, key, D, v=1):
        T.setdefault((table, key), collections.Counter())[D] += v
    ydx = {(y["start_date"], y["corp_code"], y["period"]): y for y in yrows}
    for o in out:
        D = o["start_date"]
        add("1 universe", "company-dates", D)
        add("1 universe", "in" if o["status"] == "in" else "left out", D)
        if o["status"] != "in":
            add("2 left out, by reason", o["why"].split(" (")[0], D)
        # company-years of the 5-year window
        for k in (o.get("years_window") or "").split():
            y = ydx.get((D, o["corp_code"], k))
            if y is None:
                add("3 company-years in the windows", "not held (no report, or not pulled)", D)
                continue
            add("3 company-years in the windows", "held", D)
            if y.get("dropped"):
                add("3 company-years in the windows", "dropped: " + y["dropped"].split(":")[0], D)
                if "EPS check" in y["dropped"] and unit_ratio(y):
                    add("3 company-years in the windows", "  of which EPS check fails by x1,000 / x1,000,000 (unit slip)", D)
            if y.get("sum_check") == "n/a":
                add("3 company-years in the windows", "sum check not possible (a figure missing)", D)
            if y.get("eps_check") == "n/a":
                add("3 company-years in the windows", "EPS check not possible (EPS or count missing)", D)
            if y.get("roe_missing_why"):
                add("3 company-years in the windows", "ROE missing: " + y["roe_missing_why"], D)
            if y.get("under_12_months") == 1:
                add("4 under 12 months (12-30)", "company-years under 12 months in the windows", D)
            if y.get("first_report_kept") == 1:
                add("4 under 12 months (12-30)", "first reports in the windows (kept, length not checkable)", D)
            if str(y.get("version_how", "")).startswith("re-read"):
                add("3 company-years in the windows", "read in the version known at the date (re-read)", D)
            if y.get("ki_conflict") == 1:
                add("3 company-years in the windows", "fiscal-period number (제N기) differs between sources", D)
        if o.get("latest_is_under_12"):
            add("4 under 12 months (12-30)", "company-dates whose latest report is under 12 months (year before used)", D)
        if o.get("under_12_in_window"):
            add("4 under 12 months (12-30)", "company-dates with an under-12 year in the window", D)
        if o.get("status_keep_short") == "in":
            add("4 under 12 months (12-30)", "company-dates in with under-12 years kept (robustness), before price checks", D)
        if o.get("gate_touched"):
            add("5 share-count gate", "company-dates touched", D)
        if o.get("gate_unmatched"):
            add("5 share-count gate", "company-dates unmatched", D)
        if o.get("no_share_count"):
            add("6 no share count (n = 0)", o["no_share_count"], D)
            if o["status"] == "in":
                add("6 no share count (n = 0)", "  of which in", D)
        if o.get("rule2"):
            add("5 share-count gate", "company-dates with a merger / 인적분할 in the window (rule 2)", D)
        if o.get("bonus_no_ratio_cut"):
            add("5 share-count gate", "company-dates cut at a basis event with no ratio", D)
        if o.get("price_issue"):
            add("7 price on the date", o["price_issue"], D)
        if o.get("halted_on_date"):
            add("7 price on the date", "bar on the date has zero volume (halted)", D)
        if o.get("px_d_src"):
            add("7a P_D source (company-dates with a Naver bar on the date)", {
                "API": "real close from the API", "tick-grid factor": "no API row: factor pinned by the tick grid",
                "none": "no API row, factor not pinned: left out"}[o["px_d_src"]], D)
            if o["px_d_src"] != "API":
                add("7a P_D source (company-dates with a Naver bar on the date)",
                    "  why no API row: " + (o.get("px_api_none") or ""), D)
            if o["px_d_src"] == "none":
                add("7a P_D source (company-dates with a Naver bar on the date)",
                    "  why not pinned: " + re.sub(r"\(chance .*\)|^\d+ ", "", o.get("px_factor_why") or "").strip(), D)
            if o["status"] == "in":
                add("7a P_D source (company-dates with a Naver bar on the date)", "in, P_D from " + o["px_d_src"], D)
            if o["px_d_src"] == "API":
                add("7a P_D source (company-dates with a Naver bar on the date)", "API close off the KRX tick grid", D, 0)
                add("7a P_D source (company-dates with a Naver bar on the date)",
                    "API open / high / low / close do not scale with the Naver bar by one factor", D, 0)
            if o["px_d_src"] == "API" and not o.get("px_on_tick"):
                add("7a P_D source (company-dates with a Naver bar on the date)", "API close off the KRX tick grid", D)
            if o["px_d_src"] == "API" and o.get("api_factor_loose"):
                add("7a P_D source (company-dates with a Naver bar on the date)",
                    "API open / high / low / close do not scale with the Naver bar by one factor", D)
        if o.get("px_old_vs_new") is not None:
            x = abs(o["px_old_vs_new"])
            b = ("same (under 0.05%)" if x < 0.0005 else "0.05% to 1%" if x < 0.01 else "1% to 5%" if x < 0.05 else
                 "5% to 10%" if x < 0.10 else "10% to 50%" if x < 0.50 else "50% or more")
            add("7b old P_D (Naver close x B(D)) vs new P_D, company-dates with both", b, D)
            if o["status"] == "in":
                add("7b old P_D (Naver close x B(D)) vs new P_D, company-dates with both", "  in: " + b, D)
        if o.get("unresolved_after_d") and o.get("px_d") is not None:
            add("7c unconfirmed share-count day after the date (kept, flagged)", "company-dates with a price", D)
            if o["status"] == "in":
                add("7c unconfirmed share-count day after the date (kept, flagged)", "in", D)
                for tag in ("1y", "3y", "5y"):
                    if o.get(f"unresolved_within_{tag}"):
                        add("7c unconfirmed share-count day after the date (kept, flagged)",
                            f"  in, the day within {tag[0]} year(s): out of the windows of {tag[0]}+ years", D)
        if o.get("gate_pairs_stmt_served_after_d"):
            add("5c gate evidence served after the date", "pairs touched whose 재무상태표 / 자본변동표 lines come "
                "from a version served after the date", D, o["gate_pairs_stmt_served_after_d"])
            add("5c gate evidence served after the date", "  company-dates with such a pair", D)
            if o["status"] == "in":
                add("5c gate evidence served after the date", "  of which in", D)
        if o.get("gate_pairs_cf_known_at_d"):
            add("5c gate evidence served after the date", "pairs touched whose cash-flow 주식의 발행 line is read in the "
                "version known at the date", D, o["gate_pairs_cf_known_at_d"])
        if o.get("rule2_sce_served_after_d"):
            add("5c gate evidence served after the date", "rule-2 cuts from a 자본변동표 served after the date", D,
                o["rule2_sce_served_after_d"])
            add("5c gate evidence served after the date", "  company-dates with such a cut", D)
        if o.get("derived_from_later_report"):
            add("5c gate evidence served after the date", "company-dates using a derived ratio from a report "
                "received after the date", D)
            if o["status"] == "in":
                add("5c gate evidence served after the date", "  of which in", D)
        if o.get("in_but_no_real_close"):
            add("7d robustness: the price on the date", "would be in, but no real close (left out; Naver x B(D) "
                "kept in px_d_old)", D)
        if o["status"] == "in":
            add("7d robustness: the price on the date", "in", D)
            if o.get("px_d_src") == "API":
                add("7d robustness: the price on the date", "in, P_D from the API only (tick-grid factors out)", D)
            if not o.get("unresolved_after_d"):
                add("7d robustness: the price on the date", "in, no unconfirmed share-count day after the date", D)
            if not o.get("derived_from_later_report"):
                add("7d robustness: the price on the date", "in, no derived ratio from a report received after the "
                    "date", D)
            add("8 in: inputs", "in", D)
            if o.get("latest_fallback"):
                add("8 in: inputs", "latest year is the year before the latest report", D)
            add("8 in: inputs", f"good years {o['good_years']}", D)
            if o.get("y1_missing"):
                add("8 in: inputs", "no EPS for the latest year (y1, GAS1 missing)", D)
            if o.get("one_off"):
                add("9 report only", "one-off year (ROE > median + 10 points and > 2 x median)", D)
                if (o.get("normroe_med") or 0) > 0:
                    add("9 report only", "  of which median ROE above zero", D)
            if o.get("other_share_classes"):
                add("8 in: inputs", "company has other share classes (per-share figures per common share)", D)
            if o.get("halted_on_date"):
                add("8 in: inputs", "bar on the date has zero volume (halted; last traded close)", D)
            if o.get("BR") is not None and o.get("BR_med") is not None and (o["BR"] > 0) != (o["BR_med"] > 0):
                add("9 report only", "BR sign differs, mean vs median normal ROE", D)
            if o.get("BR") is not None and ((o.get("BR_up1") is not None and (o["BR"] > 0) != (o["BR_up1"] > 0)) or
                                            (o.get("BR_dn1") is not None and (o["BR"] > 0) != (o["BR_dn1"] > 0))):
                add("9 report only", "BR sign changes with normal ROE +-1 point", D)
            if o.get("pipe") is not None:
                add("9 report only", "PIPE computable", D)
            if o.get("rpm_hist") is not None:
                add("9 report only", "RPM from history computable (8+ years)", D)
            if o.get("dps_served_after_d"):
                add("8 in: inputs", "주당 배당금 from a version received after the date (cannot be re-read)", D)
            if o.get("share_rows_served_after_d"):
                add("8 in: inputs", "a share count in the window from a version received after the date", D)
            if o.get("years_reread"):
                add("8 in: inputs", "uses a statement read in the version known at the date", D)
            if (o.get("normroe") or 0) <= 0:
                add("8 in: inputs", "normal ROE at or below zero", D)
    for r in A.rows(os.path.join(A.STEP0, "universe.csv")):   # only start_date and excluded are read here
        if r["excluded"] == "financial":
            add("1 universe", "not in the universe: financial by today's KSIC code (known weakness)", r["start_date"])
    for g in gps:
        key = re.sub(r"[\d,]+ of [\d,]+ new shares", "N of M new shares", re.split(r" · | \(| / 증자\(", g["how"])[0])[:90]
        add("5b gate: pairs touched, by verdict and how", f"{g['verdict']}: {key}", g["start_date"])
    rows_ = []
    for (t, k), c in T.items():
        r = {"table": t, "key": k}
        for D in A.DATES:
            r[D] = c.get(D, 0)
        rows_.append(r)
    # the 5% check
    uni = T[("1 universe", "company-dates")]
    un = T.get(("5 share-count gate", "company-dates unmatched"), collections.Counter())
    r = {"table": "5 share-count gate", "key": "unmatched, % of company-dates (stop above 5%)"}
    for D in A.DATES:
        r[D] = round(100 * un.get(D, 0) / uni[D], 2) if uni.get(D) else 0
    rows_.append(r)
    rows_.sort(key=lambda x: (x["table"], 0 if not x["key"].startswith("  ") else 1))
    return rows_


def share_table(I, extra):
    """step1/share_table.csv (12-20 item 4): every company, every year-end held, one share basis."""
    outr = []
    for corp in sorted(I.G["ext"]):
        g = A.gate_at(I, corp, None, extra)
        if not g or not g["rows"]:
            continue
        rws, ys, effs = g["rows"], g["ys"], g["effs"]
        last = rws[ys[-1]]["stlm"]
        today = dt.date(2026, 12, 31)
        pv = {(p["y0"], p["y1"]): p for p in g["pairs"]}
        for i, y in enumerate(ys):
            r = rws[y]
            f_last = A.factor(effs, r["stlm"], last) if r["stlm"] < last else 1.0
            f_today = A.factor(effs, r["stlm"], today)
            row = {"corp_code": corp, "stock_code": I.G["plan"][corp]["stock_code"], "name": I.G["plan"][corp]["name"],
                   "bsns_year": y, "stlm_dt": r["stlm"].isoformat(), "count_reported": r["out"], "count_how": r["how"],
                   "rescaled": r["rescaled"], "issued": r["iss"], "treasury": r["tes"],
                   "factor_to_last_year_end": f_last, "count_on_last_year_end_basis": r["out"] * f_last,
                   "factor_to_today": f_today, "count_on_today_basis": r["out"] * f_today}
            if i:
                p = pv[(ys[i - 1], y)]
                row.update(chg_same_basis=p["adj_chg"], basis_factor_from_prev=p["basis_factor"],
                           basis_events_from_prev=p["basis_events"], large_change=p["adj_flag"])
                if p["adj_flag"]:
                    if "final" not in p:
                        fin_, det = A.gate1.layer(p)
                        p.update(det)
                        p["final"] = fin_
                    v, how = classify(I, p, p)
                    row.update(verdict=v, explained_by=how, real_events=p["real_events"],
                               struct_events=p["struct_events"], hold_days=p["hold_days"])
            row["event_table_commit"] = A.DATA_COMMIT
            outr.append(row)
    return outr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    I = A.Inputs()
    only = set(a.only.split(",")) if a.only else None
    # pass 1: derived basis events, once per company, on the year-ends known at its last start date
    corps = collections.OrderedDict()
    for D in A.DATES:
        for r in I.univ[D]:
            corps.setdefault(r["corp_code"], []).append(D)
    extra, dnotes = {}, []
    for corp, ds in corps.items():
        if only and corp not in only:
            continue
        if corp not in I.G["ext"]:
            continue
        last = max(D for D in ds if (I.Lr.get(corp, {}).get(D[:4]) or "-") != "-") if any(
            (I.Lr.get(corp, {}).get(D[:4]) or "-") != "-" for D in ds) else None
        if not last:
            continue
        ev, nt = A.derive_extra(I, corp, last)
        if ev:
            extra[corp] = ev
        dnotes += nt
    # pass 2: every company at every start date
    out, yrows, gps, stats = [], [], [], collections.Counter()
    for D in A.DATES:
        for r in I.univ[D]:
            corp = r["corp_code"]
            if only and corp not in only:
                continue
            o, yr, gp = company_date(I, corp, D, r, extra, stats)
            out.append(o)
            yrows += yr
            gps += gp
    if a.no_write:
        return out, yrows, gps, dnotes
    write_csv(os.path.join(A.STEP2, "inputs.csv"), out)
    write_csv(os.path.join(A.STEP2, "company_years.csv"), yrows)
    write_csv(os.path.join(A.STEP2, "gate_pairs.csv"), gps)
    write_csv(os.path.join(A.STEP2, "derived_events.csv"), dnotes)
    write_csv(os.path.join(A.STEP2, "counts_a.csv"), counts(I, out, yrows, gps))
    if not only:
        write_csv(os.path.join(A.STEP1, "share_table.csv"), share_table(I, extra))
    return out, yrows, gps, dnotes


if __name__ == "__main__":
    main()
