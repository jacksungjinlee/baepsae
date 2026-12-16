"""Shared bits for step 0: start dates and the two KRX lists (FinanceData/fdr_krx_data_cache, 2026-12-16 files)."""
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
STEP0 = os.path.dirname(HERE)
SRC = os.path.join(STEP0, "src")
DATES = ["2017-04-03", "2018-04-02", "2019-04-01", "2020-04-01", "2021-04-01", "2022-04-01", "2023-04-03"]
STOCKISH = {"주권", "외국주권", "주식예탁증권", "부동산투자회사", "투자회사", "선박투자회사", "인프라투융자회사"}


def mkt(m):
    m = str(m or "")
    return "KOSDAQ" if m.startswith("KOSDAQ") else m


def load_desc():
    c = pd.read_csv(os.path.join(SRC, "krx_desc_2026-12-16.csv"), dtype=str)
    c = c.drop(columns=[x for x in c.columns if x.startswith("Unnamed")])
    c["MarketNow"] = c["Market"].map(mkt)
    c["ListingDate"] = c["ListingDate"].str[:10]
    return c


def load_delisting():
    d = pd.read_csv(os.path.join(SRC, "krx_delisting_2026-12-16.csv"), dtype=str)
    d = d.drop(columns=[x for x in d.columns if x.startswith("Unnamed")])
    d["Market"] = d["Market"].map(mkt)
    d["ListingDate"] = d["ListingDate"].str[:10]
    d["DelistingDate"] = d["DelistingDate"].str[:10]
    return d


def intervals():
    """One row per (code, market, from, to) listing interval known from the two KRX lists.
    to = None means still listed on that market today."""
    c, d = load_desc(), load_delisting()
    rows = []
    for r in c.itertuples():
        if isinstance(r.ListingDate, str):
            rows.append(dict(code=r.Code, name=r.Name, market=r.MarketNow, frm=r.ListingDate, to=None, secu="주권",
                             kind="보통주" if r.Code.endswith("0") else "우선주", industry_krx=r.Industry,
                             src="krx_desc", reason=None))
    for r in d.itertuples():
        if r.SecuGroup in STOCKISH:
            rows.append(dict(code=r.Symbol, name=r.Name, market=r.Market, frm=r.ListingDate, to=r.DelistingDate,
                             secu=r.SecuGroup, kind=r.Kind if isinstance(r.Kind, str) else "", industry_krx=r.Industry,
                             src="krx_delisting", reason=r.Reason))
    return pd.DataFrame(rows)
