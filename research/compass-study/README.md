# Compass data study (2026-12-16)

Research only: nothing here is served by the site or read by the pipeline. Inputs: the `data` branch as published
2026-12-16 06:33 KST (commit 480c0b3f, prices to 2026-12-15) and OpenDART reads made from a session on 2026-12-16.
Files: `a.csv` (3,273 rows, every stock), `b.csv` and `c.csv` (the 200-company sample), `d.csv` (14 rows),
`dart_calls.json`, `scripts/` (the code that made them; it needs the four data files, which are not on this branch).

**Sample (b, c):** 2,408 KR common stocks (not ETF/fund, not 우선주). The 100 largest by market cap on 2026-12-15, plus
100 drawn with `random.Random(20261216).sample(sorted(other codes), 100)` (seed **20261216**). corp_code from DART's
corp code file (no call spent).

## a. Every company on the data branch (2,471 KR, 802 US)

| Measure | Has a number | Can't be calculated, by reason |
|---|---|---|
| 이익수익률 KR (지배주주 EPS, last 4 quarters ÷ price) | 1,418 TTM; +37 annual only; +7 whole-company profit (no 지배주주 line) | 874 loss (EPS ≤ 0), 59 우선주, 26 KONEX with no statements, 23 statements not in KRW, 19 new listing or not read, 4 unit check blank, 4 ETF |
| 이익수익률 US (100 ÷ Yahoo trailing P/E) | 633; +25 from company totals | 71 loss (no P/E, ROE < 0), 21 missing, 14 statements not in USD, 4 cut by the foreign check, 34 ETF |
| 배당수익률 KR (DART 주당 배당금 on today's share basis ÷ price) | 1,182 paying; 1,142 zero | 59 우선주, 32 no dividend table, 29 share basis unknown, 19 share basis unclear, 4 foreign, 4 ETF |
| 배당수익률 US | 497 paying; 253 zero; 33 ETF | 10 not USD, 7 foreign check cut, 1 missing, 1 ETF |
| 지배주주 ÷ 연결 순이익, each year held (3 years) KR | 898 all years; 1,008 with a loss year (ratio not a share of profit); 400 separate-only (no subsidiaries, ratio 1) | 16 some years only, 14 missing, plus the exclusions above |
| same, US | none: our data holds no 지배주주 / 연결 split for US | 768 + 34 ETF |
| Share count, yearly change KR (profit ÷ EPS, dividend table, 3 years) | 1,707; +225 with a split / 무상증자 / 주식배당 day in the window | 220 missing field, 140 no EPS in the dividend table, 95 one year only, 21 not KRW, 59 우선주, 4 ETF |
| same, US | none held | 768 + 34 ETF |

Negative equity: 8 KR, 47 US (flag column, not a reason above). **Warning on the share-count row:** our data holds no
year-end share counts, so the yearly change is implied (profit ÷ EPS). It is noisy: of the 1,932 computed, only 638
agree within 2% with the share count the pipeline itself divides by today (591 within 2–10%, 688 more than 10% off,
e.g. 한화시스템 −43%). Use DART 주식의 총수 현황 (part b) for real counts.

## b. DART history for the 200 (years available per field; per company in `b.csv`)

| Field (endpoint) | Earliest year: 2013 / 2014–19 / 2020–22 / 2023+ / none | Median years | 10+ years |
|---|---|---|---|
| 연결 순이익 (fnlttSinglAcntAll CFS) | 105 / 35 / 38 / 11 / 11 | 13 | 113 |
| 순이익, 연결 or 별도 | 116 / 38 / 41 / 3 / 2 | 13 | 129 |
| 지배주주 순이익 | 105 / 35 / 38 / 10 / 12 | 12 | 111 |
| 지배주주, or 별도 where no subsidiaries | 116 / 38 / 41 / 3 / 2 | 13 | 126 |
| 주당 배당금 (alotMatter) | 137 / 46 / 4 / 13 / 0 | 13 | 158 |
| Year-end 주식 수 (stockTotqySttus), first year found | 2015: 128 · 2016–19: 36 · 2020–21: 19 · 2023–25: 17 | | |

- The structured API starts at the FY2015 report, which also carries 2014 and 2013, so **2013 is the floor**
  (FY2014 reports return 013). Filings go back further only as documents: 48 of the 200 have 사업보고서 from FY1998.
- **Financial companies** return 013 for every report before FY2023: 22 of the 200 (banks, insurers, brokers, card,
  금융지주, plus SK스퀘어, LG씨엔에스, which listed in 2025, and 아이티센코어). For 21 of them the statements start at the
  FY2023 report, so **2021 is their floor**; 아이티센코어 has no structured statements at all.
- Companies listed since 2023 have 3–5 years: nothing exists before their first report.
- Year-end 주식 수 is one year per report: 2015 is the floor; the 2015 table is blank for 7 (삼성전자 among them) and
  unreadable for 2.
  Adjusted to today with our split / 무상증자 / 병합 / 주식배당 records, the latest year-end count is within 1% of today's
  listed shares for 137 of 200 and within 5% for 169. Of the 31 further off, 9 have an unresolved share-count day in
  `splitsKr.hold` (인산가 +900%, 삼부토건, 디와이에이 ...); the rest are real 2026 issues or cancellations, not checked one by one.
  28 companies needed an adjustment and 44 have unresolved days somewhere after a year-end.

## c. Shares that CB / BW / options could still add (same 200)

| Endpoint (OpenDART) | Gives | Remaining shares? | Coverage on the 200 (since 2015) |
|---|---|---|---|
| `cvbdIsDecsn` 전환사채권 발행결정 | bd_fta 권면총액, cv_prc 전환가액, cvisstk_cnt 주식수, cvisstk_tisstk_vs %, cvrqpd_bgd/edd 기간, act_mktprcfl_cvprc_lwtrsprc 최저 조정가액 | No: at issue only | 62 companies (16 top, 46 random), 158 decisions; count in 134, price in 158; 35 companies / 61 decisions still convertible |
| `bdwtIsDecsn` 신주인수권부사채권 발행결정 | ex_prc 행사가액, nstk_isstk_cnt 주식수, expd_bgd/edd | No: at issue only | 13 companies, 17 decisions (count 14, price 17), 5 live |
| `exbdIsDecsn` 교환사채권 발행결정 | ex_prc, extg 교환대상, extg_stkcnt, exrqpd_bgd/edd | No (own-share EBs only matter) | 17 companies into own shares, 23 decisions (count 20), 8 live |
| `list.json` pblntf_detail_ty=E004 주식매수선택권 부여 신고 | filing list only (date, title) | No counts, no price | 48 companies, 1,047 filings (한독 302, 카카오 256, NAVER 76); 26 filed since 2025 |
| `detScritsIsuAcmslt` 채무증권 발행실적 (DS002) | isu_de, facvalu_totamt, repy_at (free text) | No share counts, labels CBs only as 회사채 | 35 companies read, 29 of 66 live CB/BW matched |

**Answer: no.** No OpenDART endpoint gives remaining convertible shares, the current (refixed) conversion price, or
unexercised options in structured form (all DS002 and DS005 endpoints checked). They exist only as text tables in each
사업보고서 / 분기보고서 (`document.xml`): "미상환 전환사채 발행현황" (현재 전환가액, 전환가능주식수), "미상환 신주인수권부사채
등 발행현황" (행사가능주식수), "주식매수선택권의 부여 및 행사현황" (기말미행사수량, 행사가격). Example, 엑스페릭스: CB 4회 was
40억 at 4,715원 at issue; the 2025 report shows 17.5억 left at 3,269원 = 535,331 shares. Using at-issue counts on today's
share basis, live potential shares reach 5%+ of listed shares for 3 top-100 and 18 random companies (plus 1 and 4 whose
basis has an unresolved share-count day). HMM (65%) shows the limit of at-issue counts: its bonds are perpetual, so they all count as live whether or not they
were converted since.

## d. How far back daily prices go (`d.csv`)

- **Our data:** no daily stock series is published. The numbers use 3 years (fetch_data.py YEARS = 3; 756 days KR,
  778 US) and nothing is kept between runs. macro.json: KOSPI and S&P 500 from 2023-12-18; USD/KRW (ECOS) from
  2016-01-04; share-count events from 2016-01-01.
- **Sources:** Naver fchart (KR prices via FinanceDataReader) returns at most 3,000 trading days whatever is asked:
  삼성전자 from 2014-09-26, split-adjusted. Yahoo: 005930.KS from 2000-01-04, AAPL from 1980-12-12. Daum (second
  source) read from 2016-01-01 in our seed file. KRX listing cache: earliest file not found (2016 and 2010 files are
  404; the folder listing was refused by this session's proxy and not retried another way). 7 requests to price sources in all, plus 6 OpenDART guide pages read for part c.

## DART calls: 3,149 (cap 4,500)

fnlttSinglAcntAll 863 · alotMatter 664 · stockTotqySttus 574 · list 406 · cvbd/bdwt/exbd 201 each · detScrits 37 ·
document 2. Status 000: 2,238, 013: 905, dropped connections 5 (all re-read). No 020 or rate-limit reply.
Paced at most ~5 a second; no workflow run.

## Not done or limits

- US: no per-year 지배주주 split or share counts in our data; nothing fetched from SEC for this study.
- Part b reads every third annual report (each carries 3 years); a year can be missing where a middle report differs.
  For companies listed since 2023, 주당 배당금 and 주식 수 come only from the pipeline's 2025 read.
- Part c live counts are at issue, not remaining; matching DS002 rows to decisions is by date and amount.
