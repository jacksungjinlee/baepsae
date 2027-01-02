# Test 02 · Step 2, stage A: the inputs as known on each start date

Stage A is done and was re-run on 2027-01-02 KST after the look-ahead review (fixes below). Stage B (outcomes,
results.md, the test 01 cross-check) has not started. No outcome was read or computed, and no price after any start
date was read. DART calls made in stage A: **0**. Naver price API requests: **14,595**, all on 2027-01-02 KST.

## Stop check (12-21 item 3): not triggered

Share-count gate, company-dates unmatched, as a share of the start date's universe (unchanged by the fixes):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|---|---|
| company-dates (universe) | 1,831 | 1,908 | 1,973 | 2,046 | 2,131 | 2,200 | 2,260 |
| touched by the gate | 151 | 221 | 315 | 379 | 403 | 418 | 432 |
| unmatched | 4 | 8 | 11 | 9 | 11 | 12 | 15 |
| unmatched, % | 0.22 | 0.42 | 0.56 | 0.44 | 0.52 | 0.55 | 0.66 |

Highest 0.66%, far under 5%.

## Fixes after the look-ahead review (2027-01-02)

A fresh reviewer checked stage A for look-ahead (`$S/rev_la`). The lead's fixes, before → after:

| Fix | Before | After |
|---|---|---|
| 1. P_D = the real close on D (API), not Naver's adjusted close × B(D) | P_D from the adjusted close for every company-date | API 1,604 / 1,636 / 1,713 / 1,855 / 1,953 / 2,050 / 2,137; tick-grid factor 103 / 115 / 96 / 86 / 79 / 73 / 52; none, left out 101 / 85 / 95 / 98 / 88 / 66 / 66. P_D moved by 0.05% or more for 631 / 587 / 576 / 590 / 555 / 496 / 431 |
| 2. An unconfirmed share-count day after D: flag, not leave-out | 32 / 34 / 35 / 31 / 33 / 31 / 28 left out | 26 / 27 / 25 / 25 / 28 / 28 / 24 now in (flagged), 6 / 7 / 9 / 6 / 5 / 3 / 4 out for no real close, 1 in 2019 for an unconfirmed day before D |
| 3. Fiscal-year keys, window, short-year and first-report flags from report entries received before D | whole report list | year keys change for 14 company-dates (7 / 3 / 1 / 1 / 1 / 1 / 0), 9 of them in; window changes 11 (6 in); no normal ROE changes; the first-report flag changes for 58 (48 in) |
| 4. Gate evidence as known at D | cash-flow 주식의 발행 line from the served version | read in the version known at D for 63 / 34 / 24 / 67 / 96 / 78 / 54 touched pairs; no verdict and no n changes. What is left is counted (L2, L5) |
| 5. Financial companies by today's KSIC code | not documented | 66 / 66 / 69 / 71 / 72 / 76 / 76 company-dates a date (L4) |
| 6. What the reviewer saw | not recorded | recorded under Look-ahead |

In: 1,468 / 1,503 / 1,610 / 1,806 / 1,873 / 1,939 / 2,005 → **1,428 / 1,470 / 1,563 / 1,758 / 1,835 / 1,914 / 1,979**.

## Counts per start date

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|---|---|
| universe | 1,831 | 1,908 | 1,973 | 2,046 | 2,131 | 2,200 | 2,260 |
| **in** (every measure computed) | **1,428** | **1,470** | **1,563** | **1,758** | **1,835** | **1,914** | **1,979** |
| left out | 403 | 438 | 410 | 288 | 296 | 286 | 281 |
| · fewer than 3 good years | 120 | 155 | 154 | 72 | 64 | 75 | 87 |
| · latest year dropped by a data check | 91 | 62 | 46 | 65 | 72 | 74 | 71 |
| · latest year has no 지배주주 순이익 or 소유주지분 | 82 | 57 | 42 | 45 | 49 | 48 | 42 |
| · **no real close on the date: no API row, and the tick grid does not pin a factor** | 74 | 67 | 82 | 79 | 73 | 56 | 55 |
| · no 사업보고서 received before the date | 2 | 50 | 49 | 1 | 2 | 0 | 2 |
| · latest 사업보고서 has no structured statements (013) | 16 | 21 | 20 | 2 | 7 | 10 | 3 |
| · latest report unreadable in the version known at the date | 5 | 1 | 0 | 4 | 2 | 1 | 0 |
| · latest 소유주지분 at or below zero | 2 | 3 | 0 | 5 | 11 | 9 | 5 |
| · no 주당 배당금 figure for the latest year | 8 | 7 | 8 | 11 | 10 | 11 | 10 |
| · statements not in 원 (아남전자, USD) | 0 | 0 | 0 | 1 | 1 | 1 | 1 |
| · no share count in the window (book value per share) | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| · share basis: a share-basis event on the date | 1 | 1 | 0 | 1 | 1 | 0 | 1 |
| · 인적분할 / restructure between the latest year-end and the date | 1 | 14 | 7 | 1 | 4 | 0 | 3 |
| · unconfirmed share-count day between the latest year-end and the date | 1 | 0 | 2 | 1 | 0 | 0 | 1 |
| company-years dropped, sum check (in the 5-year windows) | 265 | 274 | 285 | 253 | 238 | 235 | 258 |
| company-years dropped, EPS check | 213 | 228 | 235 | 204 | 186 | 180 | 193 |
| · of which the EPS is ×1,000 or ×1,000,000 off (a DART unit slip) | 19 | 20 | 23 | 27 | 18 | 8 | 4 |
| under-12-month company-years in the windows (12-30) | 8 | 13 | 15 | 19 | 17 | 16 | 13 |
| · company-dates whose latest report is under 12 months (year before used) | 2 | 6 | 1 | 3 | 4 | 1 | 4 |
| first reports in the windows (kept, length not checkable) | 1,797 | 1,813 | 1,858 | 1,450 | 364 | 383 | 375 |
| in with under-12 years kept (robustness), before the price checks | 1,506 | 1,551 | 1,654 | 1,839 | 1,910 | 1,970 | 2,038 |
| "no share count" (n = 0), all reasons, company-dates | 143 | 121 | 136 | 93 | 122 | 134 | 118 |
| · of which in | 89 | 70 | 77 | 64 | 73 | 82 | 68 |
| · unmatched large change (12-20 item 1) | 4 | 7 | 10 | 8 | 10 | 12 | 13 |
| · merger / 인적분할 leaves < 2 year-ends (12-20 item 2) | 37 | 46 | 50 | 27 | 36 | 50 | 34 |
| · fewer than two year-end counts in the window | 97 | 63 | 68 | 56 | 73 | 66 | 66 |
| · DART count ×1,000 not confirmed (12-23 item 6) | 3 | 3 | 4 | 0 | 2 | 3 | 3 |
| · 무상증자 / 주식배당 or 감자 with no ratio leaves < 2 year-ends | 1 | 2 | 4 | 2 | 1 | 1 | 2 |
| · no year-end count at all | 1 | 0 | 0 | 0 | 0 | 2 | 0 |
| in: bar on the date has zero volume (halted; last traded close) | 13 | 11 | 31 | 43 | 48 | 51 | 22 |
| in: normal ROE at or below zero | 418 | 429 | 470 | 553 | 607 | 624 | 653 |
| in: no EPS for the latest year (y1, GAS1 missing) | 51 | 47 | 44 | 40 | 45 | 47 | 44 |

Every count, by reason, is in `counts_a.csv` (tables 1–9). The dropped-year rows above add the "sum check; EPS check"
rows (20–26 a date) to each side.

Report-only inputs (no outcome): one-off years 342 / 400 / 468 / 561 / 599 / 671 / 735 (of which with a median ROE above
zero 150 / 185 / 230 / 263 / 262 / 301 / 337); BR sign differs between mean and median normal ROE 77 / 99 / 106 / 171 / 112 / 125 / 137; BR sign changes with normal ROE ±1 point
141 / 131 / 138 / 189 / 136 / 140 / 161; PIPE computable 0 / 0 / 236 / 724 / 745 / 897 / 896; RPM from history computable (8+ years) 0 / 0 / 0 / 0 / 914 / 958 / 998.

## The gate: how the touched pairs were matched

A pair = two consecutive year-end counts of one company inside the window (the latest year-end and up to 3 before) that
move beyond +30% / −20% on one share basis. Per pair (`gate_pairs.csv`, `counts_a.csv` table 5b):

- held event tables (repo rows refreshed from data commit 18007ffd173a, DART decisions, 인적분할 days): 7–29 a date;
- the same year's statements (12-21 item 4, 12-23 item 5): real issue 95–361, merger 14–61, 무상증자 / 주식배당 5–19,
  balance sheet only 4–9;
- ratios stage A derived from evidence already held: the 증자(감자) 현황 table 5–26, the par value (액면분할 / 병합)
  7–24, the 자본변동표's 무상증자 amount 0–3;
- 증자(감자) 현황 real issues covering at least half of the new shares: 2–5;
- own-share trades and other report evidence (12-23 item 7): 1–10;
- a 감자 / 병합 or 무상증자 the statements show but no ratio is held ("no-ratio", 1–7): only the year-ends after it are
  used for n, as rule 2 does for mergers;
- unmatched: 4–15 company-dates (n = 0, "no share count"; 12-21's robustness column keeps them capped at +100% a year).

## The six companies of 12-20 item 1 (from the gate study, `$S/br02gate/report.md` § A)

- **a.csv, one shared bug in the compass study: 포스코퓨처엠, 삼천당제약, 코스맥스.** The study's implied share count was
  total dividend-table profit ÷ 지배주주 EPS, which mixes in 비지배지분 (and, for 포스코퓨처엠, hybrid payouts). No real
  share change of that size: 포스코퓨처엠 about +4.8% a year (one 유상증자), 삼천당제약 about +1%, 코스맥스 none.
  324 a.csv rows carry the flag, 200 of them with this profit-basis mismatch (list: `a_csv_implied_flags.csv` in the gate
  study). Test 02 does not use implied counts: `shares.csv` holds DART's own year-end counts. In stage A at 2023:
  포스코퓨처엠 n = +8.3% a year, 삼천당제약 +1.0%, 코스맥스 +4.1%, none of them touched by the gate.
- **b.csv, one shared mechanism: 크래프톤, 에코프로비엠, SK텔레콤.** The study adjusted only for confirmed event rows, so
  hold days without a ratio and pre-listing events were left unadjusted: 크래프톤's 1:5 split in 2021 before its IPO (par
  500 → 100원), 에코프로비엠's ×4 무상증자 on 2022-06-27 (then a `hold: bwait`, confirmed in test 02's copy), SK텔레콤's
  2021 인적분할 with a 1:5 split (`hold: manual` 2021-11-29). 17 of the study's 46 flagged companies are unadjusted this
  way (디모아, 에코프로비엠, 씨앤투스, SK텔레콤, 마니커, 디케이티, 네오리진, RF머트리얼즈, 메디아나, 디와이에이, 신도기연,
  위즈코프, 알테오젠, 링네트, 삼성바이오로직스, 효성, 크래프톤; `b_csv_adjusted_flags.csv`). In stage A: 크래프톤's
  2020→21 pair is matched by the par value (×5 derived), 에코프로비엠's bonus is a held ratio, SK텔레콤's 2021-11-29 is read
  as an 인적분할 day from the pipeline's KR_HOLD_MANUAL note, so rule 2 uses only the year-ends after it.

## The price on the date (read this first if you check for look-ahead)

**P_D is the real traded close on D** (unadjusted), from Naver's daily price API
`https://m.stock.naver.com/api/stock/{code}/price?pageSize=1&page={k}` (newest row first; `localTradedAt`, `closePrice`;
unadjusted: 삼성전자 on 2017-04-03 reads 2,072,000). `step2/scripts/px_api.py` finds the row for D without reading any
price dated after D:

1. the row index k of D is counted from the **date fields only** of the pull's fchart file (`$S/br02/naver/<code>.xml`:
   the trading days after D up to 2026-12-16) plus the 9 KRX trading days from 2026-12-17 to 2026-12-30; once one row of
   a stock is found, that stock's own offset is used for its other dates;
2. each request asks for one row (`pageSize=1`). Of each reply only the date is read first (a regex on the raw bytes).
   A row not dated D is thrown away without its price being parsed; its date alone moves k (by the fchart dates between
   the two days), and the reply is not stored;
3. only the row dated D is parsed (after a second date check) and cached (`$S/br02s2/naver_api/<code>.json`: the pages'
   dates and the rows dated D). Generic User-Agent, one request per 0.3 s.

Naver requests: 14,595 in all (14,565 in the full run, 21 in tests, 9 hand probes before the log
started), all on 2027-01-02 KST. Rows dated D found for 13,117 of the 14,349 company-dates asked; 1,232 had no API row
(an empty list: companies no longer listed, and none whose API history starts after D).

**Where the API has no row** (companies no longer listed), `a_lib.tick_factor` looks for the factor F that puts the
Naver bars of the 40 days up to D (read only up to D) back on the KRX tick grid (호가가격단위; the unified table from
2023-01-25): real price = bar × F. The grid repeats itself at ×10 (ticks of 5, 50 and 500 under 5,000, 50,000 and
500,000) and often fits ×2 or ×5 too, so F is looked for only within ×1.1 of the old factor B(D) (1 when no share-basis
event is known after D). It is used when the best candidate puts at least 95% of the bars' open / high / low / close
values on the grid, the chance of that by luck is at most 10⁻⁶, and every candidate that fits gives a close within 1%.
Otherwise the company-date is left out and counted. The settings were chosen on the company-dates that have the API
close, the fallback run as if they had none (`px_check.csv` table 1): of 12,948, **9,905 pinned: 9,620 exactly the API
close, 99 within 1%, 186 more than 1% off (141 by half or more)**; 3,043 not pinned. The misses are share-basis events
after D that the event tables lack, where the grid cannot tell F from 2F or 4F (신라섬유, SG글로벌: 병합 not held).
With a ×1.4 limit, the 379 closes pinned with F 10% to 40% away from B(D) were 27% wrong; so the limit is ×1.1.

**The fallback's gap is not random.** The company-dates with no API row are the companies delisted since (236 stocks,
1,232 company-dates). 66–101 a date get no close and are left out, 55–82 a date of which would otherwise be in (table
7d). Halted stocks are over-represented among them (in: halted on D 15 / 21 / 45 / 66 / 73 / 75 / 43 before,
13 / 11 / 31 / 43 / 48 / 51 / 22 now). Stage B should show the robustness row with them kept at `px_d_old`.

P_D source, company-dates with a Naver bar on D (`counts_a.csv` table 7a):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|---|---|
| real close from the API | 1,604 | 1,636 | 1,713 | 1,855 | 1,953 | 2,050 | 2,137 |
| no API row: factor pinned by the tick grid | 103 | 115 | 96 | 86 | 79 | 73 | 52 |
| no API row, factor not pinned: **left out** | 101 | 85 | 95 | 98 | 88 | 66 | 66 |
| · not pinned: no factor within ×1.1 of B(D) puts 95% of the bar values on the grid | 81 | 69 | 70 | 59 | 48 | 31 | 23 |
| · not pinned: closes more than 1% apart fit | 9 | 6 | 12 | 14 | 24 | 26 | 21 |
| · not pinned: the fit could be luck (chance above 10⁻⁶) | 6 | 7 | 11 | 22 | 12 | 8 | 20 |
| · not pinned: no grid price in range | 5 | 3 | 2 | 3 | 4 | 1 | 2 |
| in, P_D from the API | 1,344 | 1,379 | 1,482 | 1,679 | 1,763 | 1,851 | 1,935 |
| in, P_D from a tick-grid factor | 84 | 91 | 81 | 79 | 72 | 63 | 44 |

Every P_D was checked against the tick grid: none of the 12,948 API closes is off it (the fallback's closes are on it by
construction). For every API row, its open / high / low / close scale with the Naver bar of D by one factor (same stock,
same day). Every row was found with one request: no reply had to be re-aimed.

**Old P_D (Naver close × B(D), stage A before the review) against the new P_D** (`counts_a.csv` table 7b; all
company-dates with both, then the in ones):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|---|---|
| same (under 0.05%) | 1,076 | 1,164 | 1,233 | 1,351 | 1,477 | 1,627 | 1,758 |
| 0.05% to 1% | 125 | 118 | 110 | 117 | 115 | 104 | 77 |
| 1% to 5% | 127 | 116 | 117 | 117 | 110 | 94 | 85 |
| 5% to 10% | 101 | 93 | 91 | 90 | 76 | 69 | 59 |
| 10% to 50% | 165 | 154 | 150 | 150 | 143 | 120 | 105 |
| 50% or more | 113 | 106 | 108 | 116 | 111 | 109 | 105 |
| in: same (under 0.05%) | 920 | 988 | 1,081 | 1,238 | 1,344 | 1,472 | 1,604 |
| in: 0.05% to 1% | 104 | 99 | 91 | 107 | 104 | 93 | 70 |
| in: 1% to 5% | 104 | 96 | 98 | 102 | 99 | 90 | 76 |
| in: 5% to 10% | 83 | 75 | 72 | 81 | 67 | 61 | 52 |
| in: 10% to 50% | 130 | 124 | 131 | 133 | 127 | 103 | 90 |
| in: 50% or more | 87 | 88 | 90 | 97 | 94 | 95 | 87 |

Book value, EPS and 주당 배당금 are put on D's share basis with the events dated on or before D only. B(D) is still
computed, as a check and for `px_d_old`, and no longer enters any measure. A share-basis event straddling D still leaves
the company-date out (0–1 a date). Outcome returns (stage B) keep the adjusted series (spec line 28).

**An unconfirmed share-count day after D** (no ratio, no 기준가, no confirmed event within 45 days) no longer leaves the
company-date out: spec line 28 drops a stock only from the outcome windows that contain the day. Flags
`unresolved_within_1y` / `_3y` / `_5y` say which windows (table 7c); `unresolved_after_d` marks the company-date for the
robustness row without these companies.

Robustness (table 7d):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|---|---|
| in | 1,428 | 1,470 | 1,563 | 1,758 | 1,835 | 1,914 | 1,979 |
| in, P_D from the API only (tick-grid factors out) | 1,344 | 1,379 | 1,482 | 1,679 | 1,763 | 1,851 | 1,935 |
| in, no unconfirmed share-count day after the date | 1,402 | 1,443 | 1,538 | 1,733 | 1,807 | 1,886 | 1,955 |
| in, no derived ratio from a report received after the date (L5) | 1,427 | 1,458 | 1,558 | 1,756 | 1,825 | 1,910 | 1,979 |
| would be in, but no real close (left out; Naver × B(D) kept in `px_d_old`) | 74 | 67 | 82 | 79 | 73 | 56 | 55 |

## Look-ahead: what stage A read, and how it was kept out

- **Prices.** The real close on D comes from the API as above (no row after D is parsed or kept). The Naver fchart file
  is read by `a_lib.naver_bar` / `bars_upto` line by line: of each line only the 8-digit date is read first, the numbers
  are parsed only for bars dated on or before D, and reading stops at the first date after D without parsing that line.
  `px_api.py` reads the date field of every fchart line (dates only, to count trading days). No other price file is
  opened: `step0/naver_trading.csv`, `step1/delisting_classes.csv` and the universe's `naver_first`, `naver_last`,
  `delisted_on` and `still_listed_today` columns are not read by stage A's code (`s1lib.load_universe`, called by step
  1's `reread.load_inputs`, loads the last two into memory; only each company's start dates are used from it).
- **Statements.** Only reports whose first version was received before D and whose period is at or before L(D)
  (`plan.csv`), each in the version known at D (`reread.plan_job1`, the rule the re-read used: served if received
  before D, else `fin_asof.csv`'s version known at D). 13 reports had no readable version before the date: that year is
  missing, or the company left out when it is the latest. **Fiscal-year keys, the 5-year window, the every-year chain and
  the 12-30 short-year and first-report flags** are built from the report list cut to entries first received before D
  (`a_lib.periods_at`; before the review they used the whole list: 14 company-dates had other year keys, 9 of them in; no normal ROE changes).
- **Share counts and dividends** come from the served (latest) version of each report received before D; DART cannot
  serve earlier versions of these tables (spec 12-23 item 3: a known weakness). Count of in company-dates that use a
  count or a 주당 배당금 from a version received after the date: `counts_a.csv` table 8 (160–435 a date).
- **The gate's evidence.** The cash flow's 주식의 발행 line is read in the version known at D where the served version
  came later (`fin_asof.csv`; 24–96 touched pairs a date). The balance-sheet (자본금, 주식발행초과금) and 자본변동표 lines
  have no re-read version in step 1, so they stay the served ones: a known weakness, counted in table 5c (L2).
- **Events.** The event tables are today's copies (repo tables at data commit 10a3c44464ad, refreshed from 18007ffd173a,
  and the DART decisions). At D, only events dated on or before D enter the share basis of D's figures; events after D
  enter only the check B(D) and the flags of the unconfirmed days after D.
- **Derived events** (증자(감자) 현황 ratios, par-value splits, statement ratios) are derived once per company on the
  year-ends known at its last start date, then used at each date only by their own dates (D2). Where one dated on or
  before D takes its ratio from a report first received on or after D, the company-date carries
  `derived_from_later_report` (L5); `derived_events.csv` now gives each source report's receipt date.
- **Universe.** Financial companies are left out by today's KSIC code (step 0), not the code at D (L4).
- **What the reviewer saw (2027-01-02).** While checking stage A for look-ahead, the reviewer printed the header and
  first two rows of `universe.csv` and `plan.csv`. That showed `still_listed_today`, `delisted_on` and `naver_last` for
  4 companies (에스마크, 강원에너지, 동화약품, 000010). Nothing was computed from them, and the builder of stage A never
  saw them.

## Choices and deviations

- **D1. P_D is the real close on D from Naver's unadjusted daily price API, not from the pull's price file** (spec
  line 5: the closest thing to the spec's close on D). Before the review stage A used the pull's adjusted close × B(D),
  the share-basis events after D; checked against the KRX tick grid with bars up to D only, 13–28% of in company-dates
  were off the grid (rights issues after D are in Naver's adjustment but not in the event tables, 대한항공 2017 35% low;
  and 2× errors at 효성화학 2023, 유아이디 2017, SG글로벌 2017), bunched in the top BR fifth. Where the API has no row, a
  factor pinned by the tick grid on the bars up to D (validated against the API closes: 9,620 of 9,905 exact), else
  left out (66–101 company-dates a date, all companies delisted since: a survivorship gap for stage B to show with
  `px_d_old`). Outcome returns keep the adjusted series (spec line 28). Table 7d gives the in count with the API closes
  only.
- **D13. An unconfirmed share-count day after D no longer leaves the company-date out** (spec line 28 drops the stock
  only from the 1-, 3- or 5-year windows that contain the day). Flags per window; a robustness row without these
  companies (table 7d).
- **D2. Basis events derived from evidence already held**, where the event tables hold none: (a) 무상증자 / 주식배당
  from the 증자(감자) 현황 table (ratio = new shares ÷ shares before; a clean allotment such as 0.5 or 1.0 when one fits
  within 1.5%); (b) 액면분할 / 병합 from the par value when the count moved by the same factor; (c) from the 자본변동표's
  무상증자 amount ÷ 자본금 before (geometric middle of the range, since the order of events within the year is unknown;
  0–3 pairs a date). Without them the gate would count a split or bonus as dilution in n. Listed in
  `derived_events.csv` (110).
- **D3. A 감자 / 병합 or 무상증자 that the statements show but whose ratio is not held** (1–7 pairs a date) is treated
  like rule 2: only the year-ends after it are used for n. gate1 counted these as matched, which would put a basis
  change into n.
- **D4. The gate runs per start date on what is known then** (year-ends up to L(D), counts from reports received before
  D). gate1 ran once on all years; its counts differ by a few (touched 153 / 222 / 318 / 381 / 406 / 421 / 433 in gate1).
- **D5. Rule 2** cuts at every 인적분할 / merger in the window: the repo's 인적분할 / restructure / merger days, the
  pipeline's KR_HOLD_MANUAL 인적분할 days, and any 합병 / 사업결합 or 분할 line in the same year's 자본변동표 that moved
  자본금 (37–116 company-dates a date). Merger lines that issue few shares also cut, as the rule is written.
- **D6. Fiscal years are keyed by their period end**, placed by the company's own list of 사업보고서 periods as known at
  D (entries first received before D), so a short
  year after a year-end change lines up; checked against the 제N기 label (2 companies renumbered after a merger remain,
  0–2 company-years a date). Each year comes from its own report when usable, else the next report's comparative.
- **D7. Latest year under 12 months (12-30)**: the year before is the latest year, as for a late report (1–6 a date).
  Book value, EPS and 주당 배당금 all come from that year.
- **D8. Per-share figures are per common share** (step 1's count: issued minus treasury common, else the total). 지배기업
  소유주지분 includes any 우선주 holders' part, so book value per share is a little high for companies with other share
  classes (83–137 in a date).
- **D9. Data checks**: the sum check counts a missing 비지배지분 순이익 as zero (the sweep's finding); the EPS check
  allows EPS rounding to 1원 and uses the same year's count (else the nearest year-end within 3 years, on one basis).
  The EPS check drops 4–27 company-years a date whose EPS DART serves ×1,000 or ×1,000,000 too big (SK텔레콤 2013–16:
  23,497,000,000); their profit figures are right, but the rule drops them as written. 1–13 company-dates a date are
  left out by it (12 / 13 / 11 / 4 / 3 / 3 / 1: latest year dropped, or fewer than 3 good years). For Jack to decide if wanted; not changed.
- **D10. A latest 소유주지분 at or below zero** leaves the company out (ROE and book value mean nothing there); a past year
  at or below zero is a missing ROE.
- **D11. Market value at D** (for the "500 largest" robustness) = P_D × the latest year-end common count on D's basis.
- **D12. RPM from history** (report only): kept = 지배주주 순이익 − 배당금 지급 + 주식의 발행 (cash flow), over years 3 to
  N−2 of the run of good full years ending at the latest (the two 3-year windows' middle years are 2 and N−1); buy-backs
  are not held. PIPE is reported twice: against 연결 순이익 (`pipe`) and against 지배주주 순이익 (`pipe_nio`).
- **L1. The 405 companies outside the repo's tables** have only DART's 감자 / 무상증자 decisions as events: their splits and
  병합 after the last pulled report are not seen (228–263 of the in company-dates a date are such companies).
- **L2. The gate's matching evidence from versions served after D.** The cash flow's 주식의 발행 line is now read in
  the version known at D (table 5c). The balance-sheet lines (자본금, 주식발행초과금) and the 자본변동표 are not in
  step 1's re-read (`fin_asof.csv` holds the statement figures only), so they stay the served versions: 26–105 touched
  pairs a date (24–88 company-dates, 25–66 in), and 5–18 rule-2 cuts a date from a 자본변동표 served after D.
  The par value and share counts come from served dividend and share tables, which the spec allows (12-23 item 3).
- **L3. Rights issues after D** no longer matter for P_D (D1); they stay in the adjusted series used for outcomes.
- **L4. Financial companies are left out by today's KSIC code** (step 0's universe), not the code at D: 66 / 66 / 69 /
  71 / 72 / 76 / 76 company-dates a date. A company whose industry changed in or out of finance is misplaced at the
  earlier dates; the code at each date is not held.
- **L5. Derived ratios from a report received after D.** Derived events are placed once per company (D2); 0–16
  company-dates a date (34 in all, 0–12 a date in) use one dated on or before D whose ratio comes from a report first received on or
  after D (`derived_from_later_report`; robustness row in table 7d).

## Files

| File | What it is |
|---|---|
| `step2/inputs.csv` | one row per start date and universe company (14,349): status and reason, the inputs as known on the date, every measure of the spec's table, the variants (r = 6% / 10%, normal ROE median / 3 years / every year, ±1 point, n capped, under-12 kept `_ks`), the report-only inputs, the share-basis columns and flags, P_D with its source (`px_d_src`) and the old P_D (`px_d_old`). No outcome |
| `step2/company_years.csv` | the extracted company-year table: each fiscal year held at each start date, with its source report, column and version, the values, both data checks and the 12-30 flags (92,047 rows) |
| `step2/gate_pairs.csv` | every pair the gate touches at each start date, the layer on the event tables alone, the same pair with derived events, the verdict, and the served-after-D flags and cash-flow source of the evidence (2,797) |
| `step2/derived_events.csv` | the basis events stage A derived, with how and the source report's receipt date (110) |
| `step2/counts_a.csv` | every count table of this README |
| `step1/share_table.csv` | 12-20 item 4: the year-end share table (columns in `step1/README.md`) |
| `step2/scripts/a_lib.py` | loaders, statements as known at D, data checks, gate at D, derived events, basis factors, Naver reader, tick grid and the fallback factor |
| `step2/scripts/stage_a.py` | the run: `python step2/scripts/stage_a.py` (about 90 seconds, no call; needs `px_d.csv`) |
| `step2/scripts/div_estimate.py` | stage B's dividend-call estimate (no call) |
| `step2/px_d.csv` | the real close on each start date from the API (one row per in-universe company-date with a Naver bar on D): close, open, high, low, volume of D, the adjusted Naver close, why no row |
| `step2/px_check.csv` | the P_D checks: the tick-grid fallback tried where the API close is known, and the API closes on the grid |
| `step2/scripts/px_api.py` | the API pass: `python step2/scripts/px_api.py` (73 minutes at one request per 0.3 s; cached, a re-run asks nothing already held) |
| `step2/scripts/px_check.py` | the P_D checks: `python step2/scripts/px_check.py` (after stage_a.py) |

## Stage B's outcome dividends: calls needed (estimate, no call)

`python step2/scripts/div_estimate.py`: none of the FY2023–FY2025 alotMatter replies is cached. Plan: one FY2025 call
per universe company (its three columns hold FY2025, FY2024 and FY2023), falling back to FY2024 and then FY2023 for a
company with no FY2025 report. **2,377 calls at least; at most 2,377 + 2 × 235 (the companies delisted since, step 0) =
2,847.** Under 3,000. The pull is the lead's (`step2/scripts/div_pull.py`, commit 34932769); stage A does not touch it.
