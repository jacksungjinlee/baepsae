"""Candidate stock codes for the 7 start dates (KOSPI/KOSDAQ listing intervals that touch 2017-04-03..2023-04-03,
plus every KOSPI interval that starts after 2017-04-03, which may hide an earlier KOSDAQ listing) and their DART corp codes."""
import os, csv
import pandas as pd
from common import intervals, DATES, STEP0

iv = intervals()
iv = iv[iv.market.isin(["KOSPI", "KOSDAQ"])]
first, last = DATES[0], DATES[-1]
touch = iv[(iv.frm <= last) & (iv.to.isna() | (iv.to > first))]
movers = iv[(iv.market == "KOSPI") & (iv.frm > first)]
cand = pd.concat([touch, movers]).drop_duplicates("code")
cc = pd.read_csv(os.path.join(STEP0, "corpcodes.csv"), dtype=str)
m = dict(zip(cc.stock_code, cc.corp_code))
cand["corp_code"] = cand.code.map(m)
cand.to_csv(os.path.join(STEP0, "work_candidates.csv"), index=False)
print("candidates", len(cand), "with DART corp code", cand.corp_code.notna().sum())
print(cand[cand.corp_code.isna()][["code", "name", "market", "secu", "kind", "frm", "to"]].to_string())
