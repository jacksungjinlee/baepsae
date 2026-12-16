"""Part a: from the data branch as published (no network). One row per KR and US stock on data.json."""
import json, os, sys, csv, collections, datetime as dt, re
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(S), "wt_compass"))
import fetch_data as fd

D = json.load(open(os.path.join(S, "data", "data.json")))
C = json.load(open(os.path.join(S, "data", "corp.json")))
corp = {x["t"]: x for x in C["companies"]}
fin = fd._fin

# share-count events: published splits (KR rows: 분할 · 병합 · 무상증자, DART-confirmed), 주식배당 seed (not published yet,
# KR_SDIV_ROWS_ON off) + held 주식배당 rows, and the unresolved days in splitsKr.hold (wait · odd · bwait …)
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


def events_between(t, a, b):
    """share-count events of t dated a < day <= b (ISO strings)."""
    return sorted([e for e in ev.get(t, []) if a < e[0] <= b]), sorted([h for h in hold.get(t, []) if a < h[0] <= b])


rows, cnt = [], {k: collections.Counter() for k in ("ey", "dy", "nir", "shc")}
for s in D["stocks"]:
    if s["cls"] not in ("kr", "us"):
        continue
    t, mk = s["t"], s["cls"]
    co = corp.get(t, {})
    etf = bool(s.get("etf") or s.get("fund"))
    pref = mk == "kr" and fd.is_preferred(t)
    foreign = mk == "kr" and fd.is_foreign_issuer(t)
    price = fin(s.get("price"))
    m_ = re.search(r"(KOSPI|KOSDAQ|KONEX)[^·]*상장", s.get("dk") or "") if mk == "kr" else None
    exch = m_.group(1) if m_ else ("US" if mk == "us" else "")
    r = {"t": t, "name": s.get("nk"), "market": mk, "exchange": exch, "etf_fund": int(etf), "preferred": int(pref), "foreign_issuer": int(foreign),
         "spac": int(mk == "kr" and "스팩" in (s.get("nk") or "")), "price": price, "cap_jo": s.get("cap")}
    # negative equity flag (KR: corp.json total equity, or owners' equity in the BPS receipt; US: Yahoo latest-quarter common equity)
    if mk == "kr":
        eq = fin(co.get("eq"))
        r["neg_equity"] = int(eq is not None and eq < 0)
    else:
        r["neg_equity"] = int((fin(s.get("qeq")) or 0) < 0)

    # ---- 이익수익률
    ey, why, note = None, None, ""
    if etf:
        why = "etf_fund"
    elif mk == "kr":
        ein = co.get("epsIn") or {}
        eps = fin(s.get("eps"))
        r["eps"] = eps
        r["eps_basis"] = ein.get("b")      # o 지배주주 · s 별도 · t 연결 전체 (지배주주 줄 없음)
        r["eps_period"] = ein.get("p")     # ttm 최근 4분기 · fy 사업보고서 한 해
        if pref:
            why = "preferred"
        elif eps is None:
            if foreign or co.get("stmtCur"):
                why = "non_krw_statements"
            elif s.get("unitChk"):
                why = "unit_check_blank"
            elif fin((co.get("ni") or [None])[0]) is None:
                why = "no_statements_konex" if exch == "KONEX" else "no_statements_new_or_unread"
            else:
                why = "missing_field"
        elif price:
            ey = round(eps / price * 100, 2)
            if eps <= 0:
                why = "loss"
            elif ein.get("p") == "fy":
                why = "ok_annual_not_ttm"
            elif ein.get("b") == "t":
                why = "ok_whole_company_profit"
            else:
                why = "ok"
    else:
        per = fin(s.get("per"))
        r["per"] = per
        if per is not None and per > 0:
            ey = round(100 / per, 2)
            why = "ok_company_totals" if s.get("fcurTot") else "ok"
        elif s.get("fcur"):
            why = "non_usd_statements"
        elif "per" in (s.get("fgnCut") or {}):
            why = "foreign_check_cut"
        elif s.get("fcurNi"):
            why = "profit_mismatch"
        elif (fin(s.get("roe")) or 0) < 0 and (fin(s.get("qeq")) or 1) > 0:
            why = "loss_likely"        # Yahoo gives no trailing P/E for negative EPS; ROE below zero
        else:
            why = "missing_field"      # no trailing P/E from Yahoo (loss with negative equity, P/E over 500 dropped, or not given)
    r["earnings_yield_pct"], r["ey_status"] = ey, why
    cnt["ey"][(mk, why)] += 1

    # ---- 배당수익률
    dyv, why = None, None
    if etf:
        dyv = fin(s.get("dy")) if mk == "us" else None
        why = "etf_fund" if dyv is None else "ok_etf"
    elif mk == "kr":
        r["dy_dart"] = fin(s.get("dy"))          # DART 현금배당수익률 (그해 말 주가 기준, 참고)
        r["div_basis"] = s.get("divSt")
        if pref:
            why = "preferred"
        elif fin(s.get("dyt")) is not None:
            dyv = fin(s.get("dyt"))
            why = "ok" if dyv > 0 else "ok_zero"
        elif foreign:
            why = "non_krw_or_foreign"
        elif not isinstance(s.get("dps3"), list):
            why = "no_dividend_table"
        elif s.get("divSt") == "nc":
            why = "share_basis_unclear"      # 어중간한 주식 수 변화: 오늘 1주 기준으로 맞출 수 없음
        elif s.get("divSt") == "nd":
            why = "share_basis_unknown"
        else:
            why = "missing_field"
    else:
        if fin(s.get("dy")) is not None:
            dyv = fin(s.get("dy"))
            why = "ok" if dyv > 0 else "ok_zero"
        elif s.get("fcur"):
            why = "non_usd_statements"
        elif "dy" in (s.get("fgnCut") or {}):
            why = "foreign_check_cut"
        else:
            why = "missing_field"
    r["div_yield_pct"], r["dy_status"] = dyv, why
    cnt["dy"][(mk, why)] += 1

    # ---- 지배주주 순이익 ÷ 연결 순이익 (years held: corp.json ni / nio3 = fy, fy-1, fy-2)
    fy = co.get("fy")
    r["fy"] = fy
    if etf:
        why = "etf_fund"
    elif mk == "us":
        why = "us_not_held"
    elif pref:
        why = "preferred"
    elif not co or fin((co.get("ni") or [None])[0]) is None:
        why = "non_krw_statements" if (foreign or co.get("stmtCur")) else ("unit_check_blank" if s.get("unitChk") else
              ("no_statements_konex" if exch == "KONEX" else "no_statements_new_or_unread"))
    else:
        b = (co.get("epsIn") or {}).get("b") or (co.get("roeIn") or {}).get("b") or (co.get("bpsIn") or {}).get("b")
        ni, nio = co.get("ni") or [None] * 3, co.get("nio3")
        loss = False
        for i in range(3):
            yv = (fy - i) if fy else None
            n0 = fin(ni[i])
            o0 = fin(nio[i]) if isinstance(nio, list) else None
            if b == "s":
                v = 1.0 if n0 is not None else None          # 별도만 (no subsidiaries): owners' profit = the company's profit
            elif o0 is not None and n0 not in (None, 0):
                v = round(o0 / n0, 4)
                if n0 < 0 or o0 < 0:
                    loss = True
            else:
                v = None
            r[f"nir_y{i}"] = yv
            r[f"nir_{i}"] = v
        got = sum(1 for i in range(3) if r.get(f"nir_{i}") is not None)
        if b == "s":
            why = "ok_separate_only"
        elif got == 0:
            why = "missing_field"            # consolidated without an owners' line (epsIn.b t) or no nio3
        elif got < 3:
            why = "partial_years"
        elif loss:
            why = "ok_loss_year"             # a loss year: the ratio is not a share of profit
        else:
            why = "ok"
        if co.get("nio3Hyb"):
            r["nir_note"] = "nio3 net of hybrid-capital distribution"
    r["nir_status"] = why
    cnt["nir"][(mk, why)] += 1

    # ---- 주식 수의 해마다 변화 (KR: implied weighted shares = 회사가 낸 주당순이익의 순이익 ÷ 주당순이익, dividend table, 3 years)
    if etf:
        why = "etf_fund"
    elif mk == "us":
        why = "us_not_held"
    elif pref:
        why = "preferred"
    elif not isinstance(co.get("eps3r"), list):
        why = "non_krw_statements" if foreign else "no_dividend_table_eps"
    else:
        e3, n3 = co["eps3r"], co.get("epsNi3") or [None] * 3
        sh = []
        for i in range(3):
            e, n = fin(e3[i]), fin(n3[i])
            sh.append(round(n * 1e8 / e) if (e and n and (e > 0) == (n > 0)) else None)
        r.update({"sh_y0": sh[0], "sh_y1": sh[1], "sh_y2": sh[2]})
        ch = []
        for i in (0, 1):
            ch.append(round((sh[i] / sh[i + 1] - 1) * 100, 2) if sh[i] and sh[i + 1] else None)
        r["sh_chg_y0_pct"], r["sh_chg_y1_pct"] = ch
        # check: the implied latest-year count against the share count the pipeline itself divides by today
        # (corp.json epsIn.sh: weighted shares behind the TTM EPS, common + preferred where EPS covers both)
        ref = fin((co.get("epsIn") or {}).get("sh"))
        r["sh_ref_pipeline"] = int(ref) if ref else ""
        r["sh_y0_vs_ref_pct"] = round((sh[0] / ref - 1) * 100, 2) if sh[0] and ref else ""
        if fy:
            evs, hs = events_between(t, f"{fy - 2}-01-01", f"{fy}-12-31")
            r["sh_events"] = ";".join(f"{a}x{b:g}({k})" for a, b, k in evs)
            r["sh_unresolved"] = ";".join(f"{a}:{k}" for a, k in hs)
        if ch[0] is None and ch[1] is None:
            why = "missing_field"            # EPS or its profit blank / zero / opposite signs
        elif None in ch:
            why = "partial_years"
        elif r.get("sh_events") or r.get("sh_unresolved"):
            why = "ok_event_in_window"       # a split / bonus / 주식배당 / unresolved day inside the 3 years: read with care
        else:
            why = "ok"
    r["shc_status"] = why
    cnt["shc"][(mk, why)] += 1
    rows.append(r)

cols = ["t", "name", "market", "exchange", "etf_fund", "preferred", "foreign_issuer", "spac", "neg_equity", "price", "cap_jo",
        "earnings_yield_pct", "ey_status", "eps", "eps_basis", "eps_period", "per",
        "div_yield_pct", "dy_status", "dy_dart", "div_basis",
        "fy", "nir_y0", "nir_0", "nir_y1", "nir_1", "nir_y2", "nir_2", "nir_status", "nir_note",
        "sh_y0", "sh_y1", "sh_y2", "sh_chg_y0_pct", "sh_chg_y1_pct", "sh_events", "sh_unresolved", "shc_status",
        "sh_ref_pipeline", "sh_y0_vs_ref_pct"]
out = os.path.join(S, "out", "a.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow(r)
summ = {k: {f"{m}:{w_}": n for (m, w_), n in sorted(v.items())} for k, v in cnt.items()}
summ["n"] = collections.Counter(r["market"] for r in rows)
summ["neg_equity"] = collections.Counter(r["market"] for r in rows if r["neg_equity"])
band = collections.Counter()
for r in rows:
    if r["market"] == "kr" and r.get("shc_status") in ("ok", "ok_event_in_window"):
        v = r.get("sh_y0_vs_ref_pct")
        band["no_ref" if v in ("", None) else "within_2pct" if abs(v) <= 2 else "2_to_10pct" if abs(v) <= 10 else "over_10pct"] += 1
summ["shc_kr_implied_y0_vs_pipeline_shares"] = dict(band)
summ["pxDate"], summ["usPxDate"], summ["publishedAt"] = D["pxDate"], D["usPxDate"], D["publishedAt"]
json.dump(summ, open(os.path.join(S, "out", "a_summary.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False, indent=1))
