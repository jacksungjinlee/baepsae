# Test 02 · Step 2, stage A: the inputs as known on each start date

Stage A is done (2027-01-02 KST). Stage B (outcomes, results.md, the test 01 cross-check) has not started. No outcome
was read or computed, and no price after any start date was read. DART calls made in stage A: **0**.

## Stop check (12-21 item 3): not triggered

Share-count gate, company-dates unmatched, as a share of the start date's universe:

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|---|---|
| company-dates (universe) | 1,831 | 1,908 | 1,973 | 2,046 | 2,131 | 2,200 | 2,260 |
| touched by the gate | 151 | 221 | 315 | 379 | 403 | 418 | 432 |
| unmatched | 4 | 8 | 11 | 9 | 11 | 12 | 15 |
| unmatched, % | 0.22 | 0.42 | 0.56 | 0.44 | 0.52 | 0.55 | 0.66 |

Highest 0.66%, far under 5%.

## Counts per start date

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|---|---|
| universe | 1,831 | 1,908 | 1,973 | 2,046 | 2,131 | 2,200 | 2,260 |
| **in** (every measure computed) | **1,468** | **1,503** | **1,610** | **1,806** | **1,873** | **1,939** | **2,005** |
| left out | 363 | 405 | 363 | 240 | 258 | 261 | 255 |
| · fewer than 3 good years | 120 | 155 | 154 | 72 | 64 | 75 | 87 |
| · latest year dropped by a data check | 91 | 62 | 46 | 65 | 72 | 74 | 71 |
| · latest year has no 지배주주 순이익 or 소유주지분 | 82 | 57 | 42 | 45 | 49 | 48 | 42 |
| · no 사업보고서 received before the date | 2 | 50 | 49 | 1 | 2 | 0 | 2 |
| · latest 사업보고서 has no structured statements (013) | 16 | 21 | 20 | 2 | 7 | 10 | 3 |
| · latest report unreadable in the version known at the date | 5 | 1 | 0 | 4 | 2 | 1 | 0 |
| · latest 소유주지분 at or below zero | 2 | 3 | 0 | 5 | 11 | 9 | 5 |
| · no 주당 배당금 figure for the latest year | 8 | 7 | 8 | 11 | 10 | 11 | 10 |
| · statements not in 원 (아남전자, USD) | 0 | 0 | 0 | 1 | 1 | 1 | 1 |
| · no share count in the window (book value per share) | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| · price basis: unconfirmed share-count day after the date | 32 | 34 | 35 | 31 | 33 | 31 | 28 |
| · price basis: a share-basis event on the date | 3 | 1 | 1 | 1 | 3 | 0 | 2 |
| · 인적분할 / restructure between the latest year-end and the date | 1 | 14 | 7 | 1 | 4 | 0 | 3 |
| · unconfirmed share-count day between the latest year-end and the date | 1 | 0 | 1 | 1 | 0 | 0 | 1 |
| company-years dropped, sum check (in the 5-year windows) | 265 | 274 | 285 | 253 | 238 | 235 | 258 |
| company-years dropped, EPS check | 212 | 228 | 235 | 204 | 186 | 180 | 193 |
| · of which the EPS is ×1,000 or ×1,000,000 off (a DART unit slip) | 19 | 20 | 23 | 27 | 18 | 8 | 4 |
| under-12-month company-years in the windows (12-30) | 8 | 13 | 15 | 19 | 17 | 16 | 13 |
| · company-dates whose latest report is under 12 months (year before used) | 2 | 6 | 1 | 3 | 4 | 1 | 4 |
| first reports in the windows (kept, length not checkable) | 1,771 | 1,799 | 1,852 | 1,438 | 364 | 383 | 375 |
| in with under-12 years kept (robustness), before the price checks | 1,506 | 1,551 | 1,654 | 1,839 | 1,910 | 1,970 | 2,038 |
| "no share count" (n = 0), all reasons, company-dates | 143 | 121 | 136 | 93 | 122 | 134 | 118 |
| · of which in | 93 | 69 | 82 | 61 | 70 | 82 | 69 |
| · unmatched large change (12-20 item 1) | 4 | 7 | 10 | 8 | 10 | 12 | 13 |
| · merger / 인적분할 leaves < 2 year-ends (12-20 item 2) | 37 | 46 | 50 | 27 | 36 | 50 | 34 |
| · fewer than two year-end counts in the window | 97 | 63 | 68 | 56 | 73 | 66 | 66 |
| · DART count ×1,000 not confirmed (12-23 item 6) | 3 | 3 | 4 | 0 | 2 | 3 | 3 |
| · 무상증자 / 주식배당 or 감자 with no ratio leaves < 2 year-ends | 1 | 2 | 4 | 2 | 1 | 1 | 2 |
| · no year-end count at all | 1 | 0 | 0 | 0 | 0 | 2 | 0 |
| in: bar on the date has zero volume (halted; last traded close) | 15 | 21 | 45 | 66 | 73 | 75 | 43 |
| in: normal ROE at or below zero | 445 | 454 | 502 | 598 | 649 | 657 | 686 |
| in: no EPS for the latest year (y1, GAS1 missing) | 55 | 47 | 47 | 42 | 47 | 49 | 47 |

Every count, by reason, is in `counts_a.csv` (tables 1–9). The dropped-year rows above add the "sum check; EPS check"
rows (20–26 a date) to each side.

Report-only inputs (no outcome): one-off years 369 / 426 / 501 / 597 / 639 / 697 / 758 (of which with a median ROE above
zero 155 / 191 / 236 / 271 / 268 / 304 / 336); BR sign differs between mean and median normal ROE 78 / 95 / 109 / 168 /
115 / 131 / 140; BR sign changes with normal ROE ±1 point 142 / 136 / 143 / 190 / 137 / 141 / 161; PIPE computable 0 / 0 /
241 / 719 / 739 / 891 / 891; RPM from history computable (8+ years) 0 / 0 / 0 / 0 / 914 / 955 / 996.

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

The Naver bars are **adjusted (수정주가), restated to the basis of the pull date (2026-12-16)**: every bar before a split,
병합, 무상증자, 주식배당, 감자, 인적분할 재상장 or rights issue is put on the new basis. 삼성전자's bar on 2017-04-03 reads
41,440, the real close ÷ 50 (the 2018 split). Book value, EPS and 주당 배당금 at the date are on the date's basis, so the
close must be too. Stage A computes **P_D = Naver close on D × B(D)**, where B(D) is the product of the share-basis events
dated after D: the ratio of each confirmed event, and for 인적분할 / restructure days and the pipeline's KR_HOLD_MANUAL
days the day's previous close ÷ 기준가 (from the repo's seed notes), for held-back 무상증자 the receipt's price ratio.

This uses **share-basis events after the date** (their dates and ratios, not prices) as a units conversion. It is a
deviation (below, D1). It changes the close of 756 / 695 / 671 / 680 / 651 / 580 / 520 company-dates (of those that
reached the price step). A company-date is left out, and counted, when an unconfirmed share-count day (no ratio, no 기준가,
and no confirmed event within 45 days) lies after the date (33–44 company-dates a date; the spec already leaves a stock
with an unresolved share-count day inside its outcome window out of the main tables, and 8–13 of these are inside the
3-year window), or when an event straddles the date (1–6). Rights issues (주주배정 권리락) after the date are not in the
event tables, so P_D is a few percent low there (limit, L3).

## Look-ahead: what stage A read, and how it was kept out

- **Prices.** `a_lib.naver_close` opens `$S/br02/naver/<code>.xml` and reads it line by line. Of each line it reads
  only the 8-digit date first. It parses the numbers only of the bar dated D, and stops at the first date after D
  without parsing that line. Run log: 18,150,189 earlier lines skipped by date, 14,151 bars dated D parsed, 14,151 stops,
  one per company-date that reached the price step (14,151 of 14,349; the other 198 were left out before it). The closes
  match step 0's `naver_trading.csv` close on each date for all 14,151. No other price file is opened:
  `step0/naver_trading.csv`, `step1/delisting_classes.csv` and the universe's `naver_first`, `naver_last`,
  `delisted_on` and `still_listed_today` columns are not read by stage A's code (`s1lib.load_universe`, called by step
  1's `reread.load_inputs`, loads the last two into memory; only each company's start dates are used from it).
- **Statements.** Only reports whose first version was received before D and whose period is at or before L(D)
  (`plan.csv`), each in the version known at D (`reread.plan_job1`, the rule the re-read used: served if received
  before D, else `fin_asof.csv`'s version known at D). 13 reports had no readable version before the date: that year is
  missing, or the company left out when it is the latest.
- **Share counts and dividends** come from the served (latest) version of each report received before D; DART cannot
  serve earlier versions of these tables (spec 12-23 item 3: a known weakness). Count of in company-dates that use a
  count or a 주당 배당금 from a version received after the date: `counts_a.csv` table 8 (165–455 a date).
- **Events.** The event tables are today's copies (repo tables at data commit 10a3c44464ad, refreshed from 18007ffd173a,
  and the DART decisions). At D, only events dated on or before D enter the share basis of D's figures; events after D
  enter only B(D) and the leave-outs above.
- **Derived events** (증자(감자) 현황 ratios, par-value splits, statement ratios) are derived once per company on the
  year-ends known at its last start date, then used at each date only by their own dates (D2).

## Choices and deviations

- **D1. P_D from the adjusted close and the share-basis events after D** (above). Alternative: an unadjusted close from
  another source; none is held.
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
- **D6. Fiscal years are keyed by their period end**, placed by the company's own list of 사업보고서 periods, so a short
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
- **L2. The gate's matching evidence** (자본변동표, balance sheet lines, par value) is read from the served versions.
- **L3. Rights issues** after the date are not in B(D).

## Files

| File | What it is |
|---|---|
| `step2/inputs.csv` | one row per start date and universe company (14,349): status and reason, the inputs as known on the date, every measure of the spec's table, the variants (r = 6% / 10%, normal ROE median / 3 years / every year, ±1 point, n capped, under-12 kept `_ks`), the report-only inputs, the share-basis columns and flags. No outcome |
| `step2/company_years.csv` | the extracted company-year table: each fiscal year held at each start date, with its source report, column and version, the values, both data checks and the 12-30 flags (92,047 rows) |
| `step2/gate_pairs.csv` | every pair the gate touches at each start date, the layer on the event tables alone, the same pair with derived events, and the verdict (2,797) |
| `step2/derived_events.csv` | the basis events stage A derived, with how (110) |
| `step2/counts_a.csv` | every count table of this README |
| `step1/share_table.csv` | 12-20 item 4: the year-end share table (columns in `step1/README.md`) |
| `step2/scripts/a_lib.py` | loaders, statements as known at D, data checks, gate at D, derived events, basis factors, Naver reader |
| `step2/scripts/stage_a.py` | the run: `python step2/scripts/stage_a.py` (about a minute, no call) |
| `step2/scripts/div_estimate.py` | stage B's dividend-call estimate (no call) |

## Stage B's outcome dividends: calls needed (estimate, no call)

`python step2/scripts/div_estimate.py`: none of the FY2023–FY2025 alotMatter replies is cached. Plan: one FY2025 call
per universe company (its three columns hold FY2025, FY2024 and FY2023), falling back to FY2024 and then FY2023 for a
company with no FY2025 report. **2,377 calls at least; at most 2,377 + 2 × 235 (the companies delisted since, step 0) =
2,847.** Under 3,000, but not started: the brief allows the pull only after this estimate is handed back.
