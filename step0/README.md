# Test 02, Step 0: can the past be rebuilt?

**Answer: yes.** The companies listed at each start date can be listed, including the ones delisted since. The
tables do not need the "survivors only" label.

Status (2026-12-16, 22:2x KST): Step 0 is done. Step 1 (the financial statement pull) has not started. See
"Resume" at the end.

## Counts per start date

The universe is KOSPI and KOSDAQ common stocks listed that day, without SPACs, ETFs and funds, REITs and
infrastructure funds, foreign issuers, KONEX and financial companies. Preferred shares are left out too and are not
counted below.

| Start date | Listed on KOSPI or KOSDAQ | In the universe | KOSPI | KOSDAQ | No longer listed today | Share |
|---|---:|---:|---:|---:|---:|---:|
| 2017-04-03 | 1,993 | 1,831 | 691 | 1,140 | 210 | 11.5% |
| 2018-04-02 | 2,045 | 1,908 | 709 | 1,199 | 207 | 10.8% |
| 2019-04-01 | 2,122 | 1,973 | 722 | 1,251 | 195 | 9.9% |
| 2020-04-01 | 2,211 | 2,046 | 729 | 1,317 | 186 | 9.1% |
| 2021-04-01 | 2,299 | 2,131 | 733 | 1,398 | 170 | 8.0% |
| 2022-04-01 | 2,374 | 2,200 | 742 | 1,458 | 139 | 6.3% |
| 2023-04-03 | 2,456 | 2,260 | 748 | 1,512 | 118 | 5.2% |

Over all 7 dates, 2,377 different companies are in the universe at least once. 235 of them are no longer listed
today.

Why the delisted ones left (counted at each date):

| Start date | Merged into or taken over by another company | Failed or forced out | Left on request |
|---|---:|---:|---:|
| 2017-04-03 | 61 | 143 | 6 |
| 2018-04-02 | 61 | 140 | 6 |
| 2019-04-01 | 56 | 134 | 5 |
| 2020-04-01 | 51 | 130 | 5 |
| 2021-04-01 | 47 | 117 | 6 |
| 2022-04-01 | 36 | 97 | 6 |
| 2023-04-03 | 32 | 82 | 4 |

"Merged or taken over" covers absorption by another company, swaps into a holding company's shares, and
"해산 사유 발생" without bankruptcy, which in this list means being merged away (롯데푸드, HD현대미포, 대덕GDS…).
"Failed or forced out" covers audit opinions, KRX's going-concern and transparency review, bankruptcy, missed filings
and market value below the minimum. This matters later: the spec counts a gone stock as −100% in the repeat tables,
and about a third of the gone stocks were merged away, so their holders got paid.

Left out, per date (companies listed on KOSPI or KOSDAQ that day):

| Start date | SPAC | ETF / fund | REIT / infra | Foreign | Financial | Also listed on KONEX (not counted above) |
|---|---:|---:|---:|---:|---:|---:|
| 2017-04-03 | 46 | 25 | 5 | 20 | 66 | 134 |
| 2018-04-02 | 34 | 12 | 5 | 20 | 66 | 142 |
| 2019-04-01 | 41 | 12 | 7 | 20 | 69 | 142 |
| 2020-04-01 | 53 | 12 | 8 | 21 | 71 | 138 |
| 2021-04-01 | 51 | 7 | 14 | 24 | 72 | 129 |
| 2022-04-01 | 49 | 6 | 20 | 23 | 76 | 118 |
| 2023-04-03 | 71 | 4 | 23 | 22 | 76 | 121 |

The full table is `universe.csv` (one row per start date and stock code) and the counts are `counts.csv`.

## Method

1. **Who was listed.** I used two KRX lists from FinanceData's `fdr_krx_data_cache`, the same volunteer cache the
   daily pipeline already reads. Both are the 2026-12-16 files, saved in `src/`:
   - `krx_desc`: today's 2,879 listed stocks on KOSPI, KOSDAQ and KONEX (2,771 companies plus preferred shares), each
     with the date it joined the market it is on now.
   - `krx_delisting`: 4,240 delisted securities since 1956 (shares, funds and warrants), each with its listing date,
     delisting date, security type
     (주권, 외국주권, 투자회사, 부동산투자회사…), kind (보통주 or 우선주) and reason.

   A code counts as listed at a date when its listing date is on or before the date and its delisting date is after
   it, or it is still listed. KRX's own data site needs a login now (one try came back "LOGOUT"). KIND refused the
   request (HTTP 403, one try). I didn't try either again.
2. **Moves between markets.** The delisting list does not record moves. A company that moved keeps its code, and
   today's list shows only the date it joined its current market. Without a fix, 카카오 would be missing on
   2017-04-03, and 파라다이스 on all 7 dates. Fix: for every code that joined KOSPI or KOSDAQ after a start date, I
   checked Naver's daily prices. If it already traded on the start date, it was on another market then. That
   finds:
   - 14 KOSDAQ → KOSPI moves, each a known transfer: 카카오 2017, 셀트리온 2018, 더블유게임즈 2019, 포스코퓨처엠
     2019, 콘텐트리중앙 2019, 엠씨넥스 2021, PI첨단소재 2021, LX세미콘 2022, SK오션플랜트 2023, 비에이치 2023,
     NICE평가정보 2023, 포스코DX 2024, 엘앤에프 2024 and 파라다이스 2024. These count as KOSDAQ before their move
     (14 at 2017 down to 6 at 2023).
   - 41 KONEX → KOSDAQ moves. These were on KONEX at the start date, so they are left out.

   DART can't do this job. `list.json` and `company.json` give today's market (`corp_cls`) and today's name, even for
   old filings. I checked: 셀트리온's FY2016 report, filed while it was on KOSDAQ, comes back as `Y`. A delisted
   company comes back as `E`.
3. **SPACs that took a company's name.** 114 companies trade today under an operating company's name but listed as a
   SPAC. 75 of them were still SPACs on at least one start date. In those mergers the SPAC survived, took the target's name and kept its code and listing date. On a start
   date before the merger they were SPACs, not operating companies. I found them with three tests:
   - DART's founding date is 50 to 450 days before the listing. SPACs are founded a few months before their IPO.
     Spin-offs list within about 45 days.
   - Either the price is flat for the first 20 days (range at most 10%, median daily move at most 0.5%), or there is
     a trading halt of 20 or more days within 3 years of listing (the merger).
   - Naver records a halt as zero-volume days. The company counts as a SPAC until trading resumes after the first
     long halt.

   This removes 19, 16, 23, 29, 21, 7 and 1 companies at the 7 dates. After 2022 most SPAC mergers were the kind
   where the SPAC disappears. Examples: 나인테크 (SPAC until 2019-12), 아이비김영 (until 2020-06), 컴투스엔 (until
   2021-05).
4. **Exclusions**, in this order:
   - KONEX: the market at the date.
   - 우선주: KRX kind, or a code that doesn't end in 0.
   - Foreign: a code starting with 9, or KRX security type 외국주권 or 주식예탁증권.
   - SPAC: the name (KRX's or DART's) ends in 스팩, has 스팩 N호, or contains 기업인수목적. Also SPAC-born companies
     before their merger (item 3).
   - ETF / fund: KRX type 투자회사 or 선박투자회사 (ship funds, 유전 and 니켈 funds), plus 맵스리얼티1.
   - REIT / infra: KRX type 부동산투자회사 or 인프라투융자회사, a name ending in 리츠, a DART name ending in
     부동산투자회사, plus 맥쿼리인프라 and KB발해인프라.
   - Financial: DART's KSIC code (`company.json` `induty_code`) in section K, which is 64 finance, 65 insurance and
     66 financial services. Holding companies (64992 지주회사, and 649 기타 금융업) count as financial only when
     they are financial holding companies (KB금융, 신한지주, 하나금융지주, 우리금융지주, BNK, iM, JB, 메리츠금융지주,
     한국금융지주) or venture capital and private equity firms (by name, unless KRX describes the business as 지주).
     LG, SK, CJ, GS, 롯데지주 and the other non-financial holding companies have ordinary statements and stay in.
5. **DART** (all calls in `calls.csv`):
   - `corpCode.xml` gives stock code → corp code for 4,028 corps that have or had a stock code, delisted ones
     included (`corpcodes.csv`).
   - `company.json` for 2,709 candidate companies gives the KSIC code, founding date and today's market
     (`dart_company.csv`).
   - `list.json` lists every 사업보고서 received from 1 January to each start date, as a cross-check
     (`dart_ar_filers.csv`).
6. **Naver daily prices.** These are the fchart bars that FinanceDataReader reads. I pulled up to 3,000 days (back
   to 2014-09) for all 2,709 candidates. Kept here: first and last trading day, the bar on each start date, the
   halt runs and the flat-start numbers (`naver_trading.csv`). The raw bars stay outside the repo.

## Cross-checks

- Every company in the universe has a Naver bar on its start date.
- Every one of the 235 delisted companies has Naver prices up to within 40 days of its delisting date. The "gone"
  outcome and the prices before it can be measured.
- 971 rows (over the 7 dates) are DART annual-report filers with a stock code that the KRX lists do not place on
  KOSPI or KOSDAQ at that date. All of them are explained:
  - delisted earlier and still filing (old banks, 쌍용건설…);
  - not yet listed but already filing (크래프톤, 롯데렌탈, LG씨엔에스, 셀트리온헬스케어 in 2017…);
  - on KONEX.

  None points to a missing listing.
- 29 to 44 universe companies per date had not filed a 사업보고서 by the start date. Most have a non-December year
  end (3S closes in March) or filed a few days late. For Step 1 the spec's rule applies: use the year before.
- Every universe company maps to a DART corp code and a KSIC code.
- KRX's published company counts could not be fetched from here (see Method), so the totals are not checked against
  them.

## What can't be recovered, and how sure I am

- **Who was listed and who is gone: high confidence.** Two independent sources agree: the KRX lists and Naver's
  trading days. The DART filer cross-check leaves nothing unexplained.
- **Market at the date for the 14 KOSDAQ → KOSPI moves: inferred, high confidence.** Each is a known KOSDAQ → KOSPI
  transfer, and the move date is KRX's KOSPI listing date.
- **SPAC-born companies: a rule, medium-high confidence.** It could miss a SPAC with a lively first month whose
  merger halt was under 20 trading days, or flag a real company founded less than 15 months before its IPO that had
  a long halt soon after. I looked down the 114 and saw no obvious mistake, but I did not check each one against its
  merger filing.
- **Financial: medium. This is a definition, and the lead may want to adjust it.**
  - Borderline names now left out: the payment and insurance-agency firms in KSIC 66 (NHN KCP, 카카오페이,
    헥토파이낸셜, 글로벌텍스프리, 인카금융서비스, 에이플러스에셋), the two trust companies (한국토지신탁,
    한국자산신탁) and 에스유앤피 (64209).
  - Borderline name kept: CNH (649, a holding company).
  - The KSIC code is today's, so a company that changed business since the start date is classified by today's.
  - I did not call DART's statement endpoint to check which of these actually lack structured statements, because
    that is Step 1.
- **Names in `universe.csv` are today's names, or the last name before delisting,** not the name at the start date.
  Neither KRX nor DART gives a name history.
- **The KRX lists come from a volunteer cache,** not from KRX itself (blocked, see Method). They are the files the
  pipeline already trusts for listings.
- **Preferred shares still listed today are not listed** (today's KRX list has no listing date for them). They are
  left out of the test anyway.

## DART calls

| KST date | Endpoint | Calls |
|---|---|---:|
| 2026-12-16 | corpCode.xml | 1 |
| 2026-12-16 | company.json | 2,709 |
| 2026-12-16 | list.json | 223 |
| | **Total** | **2,933** |

All calls were made between about 21:47 and 22:16 KST, inside the 15:30–23:30 window. The test's cap is 8,000 a day (40%
of the default 20,000). There was no over-limit or refused reply, and every reply was status 000. `scripts/dartc.py`
refuses to call outside the window or above the cap, and stops for the day at the first over-limit reply.

## Files

- `universe.csv`: one row per (start date, stock code). Columns:
  - `market_then`, `market_basis` (which source placed it), `listed_then`, `listed_from`, `later_listing` (for
    moves);
  - `still_listed_today`, `delisted_on`, `delist_reason`, `delist_group`;
  - `excluded` (the reason) and `in_universe`;
  - `ksic`, `industry_krx`, `est_dt`, `spac_born_until`;
  - `traded_on_date`, `naver_first`, `naver_last`, `filed_ar_by_date` and `note`.

  Rows with `market_basis = dart_filer_only` are DART filers that no list places on a market that day.
- `counts.csv`: the counts above, with the cross-check columns.
- `src/`: the two KRX lists as read.
- `corpcodes.csv`, `dart_company.csv`, `dart_ar_filers.csv`, `naver_trading.csv`: extracted source values.
- `calls.csv`: DART calls per KST day and endpoint.
- `scripts/`:
  - `dartc.py`: the counted, windowed DART client.
  - `common.py`
  - `corpcodes.py`, `candidates.py`, `pull_company.py`, `pull_ar_filers.py`, `naver_hist.py`: the pulls.
  - `build_universe.py`: the rules above.

  Re-running costs no DART calls while the raw cache exists, which is kept outside the repo.

## Resume

Step 0 is complete. Nothing else is pulled. Step 1 (the statements for the universe companies) waits for the lead.
The next DART window opens 2026-12-17 at 15:30 KST.

For Step 1 the candidate list is the 2,377 companies with `in_universe = Y` at some date, and their corp codes are
in `universe.csv`. `dartc.py` keeps counting per KST day in the same `calls.csv`.
