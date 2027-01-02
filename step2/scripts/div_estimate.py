"""Stage B's outcome dividends: how many DART calls they need (the --estimate of step 1's clients). Makes no call and
opens no reply: it only looks up whether a cached file exists under the client's cache name.

    python step2/scripts/div_estimate.py

Plan: one alotMatter call per universe company for FY2025 (its thstrm / frmtrm / lwfr columns hold FY2025, FY2024 and
FY2023); a company with no FY2025 report falls back to FY2024, then FY2023 (up to two more calls each). The FY2023-2025
replies are not read here; stage B reads them.
"""
import os, sys, csv, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "step1", "scripts"))
os.environ.setdefault("DART_API_KEY", "")
import dart1                                        # noqa: E402

STEP0 = os.path.join(os.path.dirname(os.path.dirname(HERE)), "step0")


def cached(ep, params):
    name, _ = dart1.cache_name(ep, params)
    return any(os.path.exists(os.path.join(d, name + ".json")) for d in dart1.READ_DIRS)


def main():
    corps = sorted({r["corp_code"] for r in csv.DictReader(open(os.path.join(STEP0, "universe.csv"), encoding="utf-8"))
                    if r["in_universe"] == "Y"})
    c = {"companies": len(corps)}
    for y in (2025, 2024, 2023):
        c[f"FY{y} cached"] = sum(1 for k in corps if cached("alotMatter.json", {"corp_code": k, "bsns_year": str(y),
                                                                              "reprt_code": "11011"}))
    c["FY2025 calls (one per company not cached)"] = c["companies"] - c["FY2025 cached"]
    print(json.dumps(c, ensure_ascii=False))
    return c


if __name__ == "__main__":
    main()
