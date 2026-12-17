"""Test 02, step 1: classify every universe company that left the market as failed or merged/taken over, following
spec.md "Changes before results (2026-12-17)". Research only.

    python step1/scripts/delist_classes.py --offline     # writes the method and the KRX-only part, no DART call
    (the DART part runs inside pull.py, phase D, under the same window, day cap and stop rules)

Reads no price, no return and no outcome. Inputs: Step 0's universe.csv (who was in the universe, the KRX delisting
date and reason), and, only where the KRX reason alone does not say whether holders were paid, DART filings received
before the delisting date (a 회사합병 결정, or a 공개매수 filing).

Rules, first match wins (the KRX reason is the Reason column of KRX's delisting list, Step 0's copy
step0/src/krx_delisting_2026-12-16.csv):
  R1  KRX reason contains 피흡수합병                     -> merged          (source: KRX reason)
  R2  KRX reason contains 완전자회사                      -> taken over      (source: KRX reason; a share swap into the
                                                                              parent, holders got its shares or cash)
  R3  KRX reason contains 해산 and 파산                   -> failed          (source: KRX reason; bankruptcy)
  R4  KRX reason contains 해산, no 파산                   -> merged if the company itself filed a 회사합병 결정 (DART
      cmpMgDecsn) or a 회사분할합병 결정 (cmpDvmgDecsn) in the 3 years up to the delisting date, or its 해산사유 발생
      report (dsRsOcr) gives a merger as the reason (source: DART, that filing); otherwise failed (no known reason why
      holders would be paid)
  R5  KRX reason is a delisting on the company's own request (상장폐지 신청 / 신청에 의한 상장폐지)
                                                          -> taken over if DART lists a 공개매수 (tender offer) filing for
      the company in the 2 years up to the delisting date (list.json, pblntf_detail_ty D004; if that has none, every
      지분공시 (pblntf_ty D, up to 5 pages) searched for 공개매수 in the title) (source: DART, that filing);
      otherwise failed (no known reason)
  R6  any other KRX reason (audit opinion, KRX review, default, market value, capital erosion, missed filings)
                                                          -> failed          (source: KRX reason)
  R7  no KRX reason                                       -> failed          (no known reason; counted)
"""
import os, sys, csv, json, argparse, datetime as dt, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

STEP1 = os.path.dirname(HERE)
BRANCH = os.path.dirname(STEP1)
STEP0 = os.path.join(BRANCH, "step0")
DATES = ["2017-04-03", "2018-04-02", "2019-04-01", "2020-04-01", "2021-04-01", "2022-04-01", "2023-04-03"]
MERGER_EPS = ("cmpMgDecsn.json", "cmpDvmgDecsn.json")
D_PAGES = 5
CLASS2 = {"merged": "merged_or_taken_over", "taken over": "merged_or_taken_over", "failed": "failed"}


def load_delisted():
    """One row per universe company that is no longer listed: its KRX delisting date and reason, the start dates at
    which it was in the universe. No price column is read."""
    out = {}
    with open(os.path.join(STEP0, "universe.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["in_universe"] != "Y" or r["still_listed_today"] != "N":
                continue
            c = out.setdefault(r["stock_code"], {"stock_code": r["stock_code"], "corp_code": r["corp_code"],
                                                 "name": r["name"], "delisted_on": r["delisted_on"],
                                                 "krx_reason": r["delist_reason"], "step0_group": r["delist_group"],
                                                 "market_basis": r["market_basis"], "dates": []})
            c["dates"].append(r["start_date"])
    return [out[k] for k in sorted(out)]


def rule_of(reason):
    r = (reason or "").replace(" ", "")
    if not r:
        return "R7"
    if "피흡수합병" in r:
        return "R1"
    if "완전자회사" in r:
        return "R2"
    if "해산" in r and "파산" in r:
        return "R3"
    if "해산" in r:
        return "R4"
    if "상장폐지신청" in r or "신청에의한상장폐지" in r:
        return "R5"
    return "R6"


def _minus_years(d, n):
    y, m, dd = map(int, d.split("-"))
    try:
        return dt.date(y - n, m, dd)
    except ValueError:                       # 29 Feb
        return dt.date(y - n, m, 28)


def lookups(row):
    """The DART lookups a row needs, in order: [(name, endpoint, params)] (pages of the D fallback added while
    running)."""
    rule = rule_of(row["krx_reason"])
    end = row["delisted_on"].replace("-", "")
    if rule == "R4":
        bgn = _minus_years(row["delisted_on"], 3).strftime("%Y%m%d")
        return [(ep, ep, {"corp_code": row["corp_code"], "bgn_de": bgn, "end_de": end})
                for ep in MERGER_EPS + ("dsRsOcr.json",)]
    if rule == "R5":
        bgn = _minus_years(row["delisted_on"], 2).strftime("%Y%m%d")
        return [("D004", "list.json", {"corp_code": row["corp_code"], "bgn_de": bgn, "end_de": end,
                                       "pblntf_detail_ty": "D004", "page_count": "100", "page_no": "1"})]
    return []


def _d_params(row, page):
    bgn = _minus_years(row["delisted_on"], 2).strftime("%Y%m%d")
    return {"corp_code": row["corp_code"], "bgn_de": bgn, "end_de": row["delisted_on"].replace("-", ""),
            "pblntf_ty": "D", "page_count": "100", "page_no": str(page)}


def _short(v, n=80):
    s = " ".join(str(v or "").split())
    return s[:n]


def merger_evidence(items, corp):
    out = []
    for x in items or []:
        if x.get("corp_code") not in (None, "", corp):
            continue
        parts = [x.get("rcept_no", "")]
        for k in ("mg_mth", "mg_stn", "dvmg_mth", "mgptncmp_cmpnm", "atdv_mgptncmp_cmpnm", "mgsc_mgdt", "dvmgsc_mgdt",
                  "mg_rt", "dvmg_rt"):
            if x.get(k) not in (None, "", "-"):
                parts.append(f"{k}={_short(x[k], 60)}")
        out.append(" ".join(parts))
    return out


def dissolution_evidence(items, corp):
    """dsRsOcr (해산사유 발생): counts as merger evidence only when the stated reason is a merger."""
    out = []
    for x in items or []:
        if x.get("corp_code") not in (None, "", corp):
            continue
        why = _short(x.get("ds_rs"), 80)
        if "합병" in why.replace(" ", ""):
            out.append(f"{x.get('rcept_no', '')} ds_rs={why} ds_rsd={_short(x.get('ds_rsd'), 20)}")
    return out


def tender_evidence(items):
    return [f"{x.get('rcept_no', '')} {x.get('rcept_dt', '')} {_short(x.get('report_nm'))} / {_short(x.get('flr_nm'), 40)}"
            for x in items or [] if "공개매수" in (x.get("report_nm") or "").replace(" ", "")]


def classify(rows, get):
    """get(endpoint, params) -> (reply, status, how). Returns (classified rows, lookup log). Raises whatever get
    raises (Stop): the caller writes nothing until every lookup has a final answer."""
    out, log = [], []
    for row in rows:
        rule = rule_of(row["krx_reason"])
        cls, source, evidence = None, "", ""
        if rule == "R1":
            cls, source = "merged", "KRX reason"
        elif rule == "R2":
            cls, source = "taken over", "KRX reason"
        elif rule in ("R3", "R6"):
            cls, source = "failed", "KRX reason"
        elif rule == "R7":
            cls, source = "failed", "no known reason (no KRX reason)"
        elif rule == "R4":
            found = []
            for name, ep, params in lookups(row):
                j, st, how = get(ep, params)
                ev = [] if st != "000" else (dissolution_evidence((j or {}).get("list"), row["corp_code"])
                                             if ep == "dsRsOcr.json" else
                                             merger_evidence((j or {}).get("list"), row["corp_code"]))
                if st == "000" and ep == "dsRsOcr.json" and not ev:      # keep what the filing said, for the record
                    ev_note = "; ".join(_short(x.get("ds_rs"), 60) for x in (j or {}).get("list") or [])
                else:
                    ev_note = ""
                log.append({"stock_code": row["stock_code"], "corp_code": row["corp_code"], "name": row["name"],
                            "rule": rule, "endpoint": ep, "params": json.dumps(params, ensure_ascii=False),
                            "status": st, "how": how, "found": len(ev),
                            "evidence": " | ".join(ev) or (f"(not a merger: {ev_note})" if ev_note else "")})
                if st not in ("000", "013"):
                    raise RuntimeError(f"{ep} {row['corp_code']}: status {st} - no final answer, classification not written")
                if ev:
                    found = [f"DART {ep.split('.')[0]} {e}" for e in ev]
                    break
            if found:
                cls, evidence = "merged", " | ".join(found)
                source = ("DART dissolution report giving a merger as the reason" if found[0].startswith("DART dsRsOcr")
                          else "DART merger decision filed by the company")
            else:
                cls, source = "failed", "no known reason (dissolution with no merger filing found in DART)"
        elif rule == "R5":
            found = []
            (name, ep, params), = lookups(row)
            j, st, how = get(ep, params)
            ev = tender_evidence((j or {}).get("list")) if st == "000" else []
            log.append({"stock_code": row["stock_code"], "corp_code": row["corp_code"], "name": row["name"],
                        "rule": rule, "endpoint": ep, "params": json.dumps(params, ensure_ascii=False), "status": st,
                        "how": how, "found": len(ev), "evidence": " | ".join(ev)})
            if st not in ("000", "013"):
                raise RuntimeError(f"{ep} {row['corp_code']}: status {st} - no final answer, classification not written")
            found += ev
            page, tp = 1, 1
            while not found and page <= min(tp, D_PAGES):
                params = _d_params(row, page)
                j, st, how = get("list.json", params)
                ev = tender_evidence((j or {}).get("list")) if st == "000" else []
                log.append({"stock_code": row["stock_code"], "corp_code": row["corp_code"], "name": row["name"],
                            "rule": rule, "endpoint": "list.json", "params": json.dumps(params, ensure_ascii=False),
                            "status": st, "how": how, "found": len(ev), "evidence": " | ".join(ev)})
                if st == "013":
                    break
                if st != "000":
                    raise RuntimeError(f"list.json D {row['corp_code']}: status {st} - no final answer")
                tp = int((j or {}).get("total_page") or 1)
                found += ev
                page += 1
            if found:
                cls, source, evidence = "taken over", "DART tender-offer (공개매수) filing", " | ".join(found[:3])
            else:
                cls, source = "failed", "no known reason (own-request delisting, no tender-offer filing found in DART)"
        out.append({"stock_code": row["stock_code"], "corp_code": row["corp_code"], "name": row["name"],
                    "delisted_on": row["delisted_on"], "start_dates": " ".join(d[:4] for d in row["dates"]),
                    "krx_reason": row["krx_reason"], "step0_group": row["step0_group"], "rule": rule,
                    "class": CLASS2[cls], "detail": cls, "source": source, "evidence": evidence})
    return out, log


def counts(out):
    by = collections.Counter((r["class"], r["detail"], r["rule"], r["source"]) for r in out)
    per_date = {D: collections.Counter() for D in DATES}
    for r in out:
        for y in r["start_dates"].split():
            D = next(d for d in DATES if d.startswith(y))
            per_date[D][r["class"]] += 1
    return by, per_date


METHOD = """# Test 02 · how each company that left the market is classified

Written 2026-12-17, before any outcome was computed or read, as spec.md "Changes before results (2026-12-17)" asks:
companies that left the market are either **failed** (counted at −100%) or **merged / taken over** (counted at the
last traded price); C5 runs on failed companies only; a delisting with no known reason counts as failed; the original
rule (every company that left at −100%, C5 on all of them) stays as one robustness table.

What was read: Step 0's `universe.csv` (who was in the universe at each start date, still listed today or not, and
KRX's delisting date and reason, taken from KRX's delisting list, Step 0's copy `step0/src/krx_delisting_2026-12-16.csv`),
and, only where the KRX reason alone does not say whether holders were paid, DART filings received before the
delisting date. **No price, return or outcome was read.** (The delisting date and reason are themselves after the
start dates; they are the thing being classified, and Step 0 published them already.)

## Rules (first match wins)

| Rule | KRX delisting reason | Class | Source |
|---|---|---|---|
| R1 | contains 피흡수합병 (absorbed by another company) | merged | KRX reason |
| R2 | contains 완전자회사 (became a wholly owned subsidiary: a share swap into the parent, or a buy-out) | taken over | KRX reason |
| R3 | contains 해산 and 파산 (dissolved by bankruptcy) | failed | KRX reason |
| R4 | contains 해산 without 파산 (dissolved) | merged if the company itself filed a 회사합병 결정 (DART `cmpMgDecsn`) or a 회사분할합병 결정 (`cmpDvmgDecsn`) received in the 3 years up to the delisting date, or its 해산사유 발생 report (`dsRsOcr`) gives a merger as the reason; otherwise failed | DART: that filing (its receipt number) |
| R5 | delisted on the company's own request (상장폐지 신청, 신청에 의한 상장폐지) | taken over if DART lists a 공개매수 (tender offer) filing for the company received in the 2 years up to the delisting date (`list.json`, type D004; if none, every 지분공시 searched for 공개매수 in the title, up to 5 pages); otherwise failed | DART: that filing |
| R6 | any other KRX reason: audit opinion, KRX's going-concern and transparency review, default, market value or capital below the minimum, missed filings | failed | KRX reason |
| R7 | no KRX reason | failed (no known reason) | none |

Why R4 and R5 need DART: "해산 사유 발생" is how KRX words both a company dissolved by a merger and one being wound up,
and a delisting on request says nothing by itself about what holders received. A 회사합병 결정 filed by the dissolved
company, or a tender offer for its shares, is the documented reason that holders were paid; without one, the spec's
"no known reason counts as failed" applies.

Merged and taken over are one class for the tables ("merged / taken over"); the detail column keeps which.
"""


def write_md(path, out, log, pending=False):
    by, per_date = counts(out)
    lines = [METHOD]
    if pending:
        lines.append("## Counts\n\n**Pending:** the DART part (R4 and R5) runs in the 15:30–23:30 KST window. The KRX-only part:\n")
    else:
        sts = collections.Counter(x["status"] for x in log)
        lines.append(f"## Counts ({len(out)} companies that left the market; DART lookups: {len(log)}, answers "
                     + ", ".join(f"{k} {v}" for k, v in sorted(sts.items())) + ")\n")
    lines.append("| Class | Detail | Rule | Source | Companies |\n|---|---|---|---|---:|")
    for (c, d, r, s), n in sorted(by.items(), key=lambda x: (x[0][0], x[0][2], x[0][3])):
        lines.append(f"| {c} | {d} | {r} | {s} | {n} |")
    tot = collections.Counter(r["class"] for r in out)
    lines.append(f"| **total** | | | | **{len(out)}** (failed {tot['failed']}, merged / taken over "
                 f"{tot['merged_or_taken_over']}" + (f", pending {tot['pending']}" if tot["pending"] else "") + ") |")
    unknown = sum(1 for r in out if r["source"].startswith("no known reason"))
    lines.append(f"\nCounted as failed because no reason for a payout is known: **{unknown}**.\n")
    moved = [r for r in out if r["class"] != "pending"
             and (r["step0_group"] == "merger_or_takeover") != (r["class"] == "merged_or_taken_over")]
    lines.append(f"Different from Step 0's grouping (merger_or_takeover vs failure_or_forced / voluntary): {len(moved)}"
                 + ("" if not moved else " — " + "; ".join(f"{r['name']} ({r['stock_code']}) {r['step0_group']} -> "
                                                           f"{r['class']}" for r in moved)) + "\n")
    lines.append("Per start date (companies in that date's universe that have since left the market):\n")
    lines.append("| Start date | Failed | Merged / taken over |" + (" Pending |\n|---|---:|---:|---:|" if pending
                                                                     else "\n|---|---:|---:|"))
    for D in DATES:
        lines.append(f"| {D} | {per_date[D]['failed']} | {per_date[D]['merged_or_taken_over']} |"
                     + (f" {per_date[D]['pending']} |" if pending else ""))
    lines.append("\nFiles: `step1/delisting_classes.csv` (one row per company: rule, class, source, evidence), "
                 "`step1/delisting_dart.csv` (every DART lookup, its status and what it found).\n")
    if pending:
        lines.append("R4 and R5 rows are pending until the DART lookups have run; this file is rewritten then.\n")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    os.replace(path + ".tmp", path)


def write_all(out_dir, out, log, write_csv, pending=False):
    write_csv(os.path.join(out_dir, "delisting_classes.csv"), out)
    write_csv(os.path.join(out_dir, "delisting_dart.csv"),          # "how" (call / cache) changes run to run: not kept
              [{k: v for k, v in x.items() if k != "how"} for x in log])
    write_md(os.path.join(out_dir, "delisting_classes.md"), out, log, pending=pending)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", required=True)
    ap.parse_args()
    rows = load_delisted()

    def no_call(ep, params):
        return None, "013", "offline"
    out, log = classify(rows, no_call)
    for r in out:
        if r["rule"] in ("R4", "R5"):
            r.update({"class": "pending", "detail": "pending", "source": "DART lookup pending", "evidence": ""})
    write_md(os.path.join(STEP1, "delisting_classes.md"), out, [], pending=True)
    print(f"offline: {len(rows)} delisted companies, rules {dict(collections.Counter(r['rule'] for r in out))}")


if __name__ == "__main__":
    main()
