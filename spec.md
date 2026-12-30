# To Code: 뱁새 비율 test 02 (multi-year). Research only. (Jack, 12-16, via the design chat)

Jack approved this test today. It decides whether 뱁새 비율 may be described as tested, or only as a description.
**Everything below is fixed before any result exists. Do not change a formula, a threshold or a claim after seeing numbers.**
If something can't be done as written, do the closest thing, and list it under "Deviations" in the report.

## Rules

- Read-only research. Nothing here touches the site, the pipeline, `validate_data.py`, tests or `main`.
- Branch `research/br-test-02`, pushed, no PR, nothing merged, none of the four data files on it.
- **Commit this text (Part B) to the branch as `spec.md` first, before any data is pulled.** That commit is the record that the rules came first.
- Model: Opus 5.5 Extra high. Up to 4 helpers. This ranks below emergencies and the open PRs.
- DART: session calls only, no workflow run. Pull only between 15:30 and 23:30 KST, at most 40% of the key's daily allowance per day, count every call, stop at the first over-limit reply. Save extracted values to the branch as you go so the pull can resume the next day. You may start tonight.
- Before reporting results, one fresh helper checks the code for look-ahead: every statement used at a start date must come from a report whose DART receipt date is before that date.

## Step 0. Can the past be rebuilt? (report this before pulling everything)

The test needs the companies that were listed **at each start date**, including those delisted since.
- Find a way to list them (for example DART `list.json` annual-report filers by year and market, or any KRX listing history you can reach).
- Say how many companies each start date has, and how many of them are no longer listed.
- If delisted companies can't be recovered, say so, run on today's survivors, and label every table "survivors only".

## Start dates and outcomes

- **Start dates:** the first trading day of April in 2017, 2018, 2019, 2020, 2021, 2022 and 2023.
- **Universe at each date:** KOSPI and KOSDAQ common stocks listed that day. Leave out 우선주, SPAC, ETF and funds, REIT and infrastructure funds, foreign issuers, KONEX, and financial companies (DART has no structured statements for them before FY2023).
- **Main outcome:** total return over the next 3 years = adjusted price change plus dividends paid in the window (no reinvestment). Also report 1 year, and 5 years where the data reaches.
- **Prices:** the pipeline's cleaned Naver adjusted series. Stocks with a `pxBad` or unresolved share-count day inside a window are left out of the main tables and counted.
- **Gone:** no price on the outcome date. It is its own outcome. Report its rate in every table, and repeat the main tables with gone stocks counted as −100%.

## Inputs, as known on the start date

From annual reports received by DART before the date (if last year's report was late, use the year before):
- 지배주주 순이익 and 지배기업 소유주지분 for up to the 5 latest fiscal years, at least 3 (where a company has no subsidiaries: 순이익 and 자본총계);
- 주당 배당금 for the latest year;
- year-end 유통주식수 (issued minus treasury; issued if that is all there is) for the latest year and up to 3 years before;
- all per-share figures on one share basis, using the confirmed split, 병합, 무상증자 and 감자 events.

If a year-end share count is missing (your study found the 2015 table blank for 삼성전자 and six others), use the nearest year inside the 3-year window. If none exists, set n to 0 and count the company under "no share count".

## Data checks (before any measure is calculated)

Your sweep found filings whose 지배주주 순이익 doesn't add up (아크릴 2023 is ten times too large). The test must not run on such figures.
- Drop a company-year when 지배주주 순이익 plus 비지배지분 순이익 differs from 연결 순이익 by more than 1% of it (and by more than 1억원), or when 지배주주 EPS × shares differs from 지배주주 순이익 by more than a factor of 3. Reuse #262's check and the sweep's where they already do this.
- A company is left out at a start date when its latest year is dropped, or when fewer than 3 good years remain.
- Report the dropped company-years and the left-out companies per start date, by reason.

## Measures (r = 8%)

| Name | Formula |
|---|---|
| ROE of year k | 지배주주 순이익 ÷ year-end 지배기업 소유주지분 |
| Normal ROE | mean of the yearly ROEs held (3 to 5 years) |
| y (normal profit yield) | normal ROE × latest book value per share ÷ price |
| y1 (one-year profit yield) | latest-year 지배주주 EPS ÷ price |
| d | latest 주당 배당금 ÷ price |
| n (net new shares per year) | average yearly growth of 유통주식수 over up to 3 years, same share basis |
| s (cash that reached the share) | d − n |
| RPM, 유보 환산율 | normal ROE ÷ r, kept between 0 and 1 |
| yc (counted yield) | s + RPM × (y − s), and never more than y |
| GAS, 성장 가정 비중 | 1 − y ÷ r |
| GAS1 | 1 − y1 ÷ r |
| BR, 뱁새 비율 | 1 − yc ÷ r |
| GAP | BR − GAS |
| Comparators | PBR, dividend yield, normal ROE |

## Statistics

- For each start date separately: Spearman rank correlation of each measure with the outcome, and fifths (count, median outcome, share above zero, gone rate).
- "Holding X fixed" means: rank everything, take the residual of the measure's rank and of the outcome's rank on X's rank, and correlate the residuals.
- Across the 7 dates: the mean of the yearly values, the number of dates with the expected sign, and t = mean ÷ (standard deviation ÷ √7). The windows overlap, so report t as a rough guide only.

## Claims (pass or fail exactly as written)

| # | Claim | Passes if |
|---|---|---|
| C1 | Normal profit is a better basis than one year's profit | GAS has a stronger link with the outcome than GAS1 in at least 5 of 7 dates and on average |
| C2 | 뱁새 비율 adds to 성장 가정 비중 | BR's link with the outcome, holding GAS fixed, has the right sign (lower BR, better outcome) in at least 5 of 7 dates, and \|t\| ≥ 2 |
| C3 | Among weak earners, cash to the share matters | For companies with normal ROE between 0 and r: the third with the lowest s ÷ y has a lower median outcome than the rest in at least 5 of 7 dates |
| C4 | 뱁새 비율 adds to the simple measures | As C2, holding PBR fixed, and again holding dividend yield fixed |
| C5 | High 뱁새 비율 marks stocks that disappear | The top fifth by BR has at least 3 times the gone rate of the bottom fifth, on average |

**No claim, report only:**
- GAP inside the cheapest fifth by GAS: its link with the outcome at each date, with the sign. Show the dates whose window ends before 2024 next to the ones that run into 2024–2026.
- 주당 귀속률 (PIPE) over 5 years at each date (per-share 지배주주 profit growth against whole-company profit growth): its distribution only.
- RPM measured from history where 8 or more years exist (2021 start dates onward): (mean profit of the last 3 years − mean of the first 3) ÷ (profit kept plus net new share money in between). How many companies it can be calculated for, its spread, and BR's link with the outcome using it.

## Robustness (same tables, no new claims)

- The 500 largest companies by market value at each date.
- Leaving out companies with normal ROE at or below zero.
- r = 6% and r = 10%.
- Normal ROE on 3 years only, and on every year available.
- Price change only (no dividends).

## Cross-check of test 01

Repeat the design chat's first test with your data: start date 2021-11-03, universe and statements from the public repo `hyunyulhenry/quant_cookbook` at commit `2caa97b` (folder `data/`, files in CP949), outcome on 2026-12-15 from the cleaned adjusted prices. The design chat got, for 1,420 stocks: GAS1 0.20, GAS 0.24, BR 0.23, PBR 0.29, dividend yield 0.27 (rank link, sign set so higher is better). Report your numbers next to these.

## Report (`results.md` on the branch)

1. Step 0 answer and the counts per date.
2. One table per claim with the 7 yearly values, the mean, and **PASS or FAIL**.
3. The report-only and robustness tables.
4. Deviations from this file, each with its reason.
5. DART calls used per day.
6. The scripts and the extracted company-year table.

In each evening update until it's done: calls used, companies finished, and the expected finish date.

## Changes before results (2026-12-17, Jack's yes via the design chat, before any outcome was read)

- Companies that left the market are classified as either failed or merged/taken over.
- Failed = −100%.
- Merged or taken over = the last traded price.
- Check C5 (the 5th check) runs on failed companies only.
- Before reading outcomes, write down how each delisting is classified and from which source. A delisting with no known reason counts as failed, and the counts are reported.
- The original rule (every company that left at −100%, C5 on all of them) is kept as one robustness table.

## Changes before results (2026-12-20, Jack's yes via the design chat, before any outcome was read)

Written by the design chat on 12-17 midday and relayed by Jack on 12-20. No outcome had been read when this was committed,
and no data has been pulled since 12-18 18:27 KST. Nothing here changes a claim or a pass line.

Why: a stress test of the formula on the data already in hand. Its guarantees hold on every company. Two inputs do not:
the share counts and one-off profit years.

1. **Share-count sanity gate (data rule).** A year-end 유통주식수 that moves by more than +30% or −20% from the year
   before, on the same share basis, must be matched to a filed event: 유상증자, 합병, 전환, 감자, 자사주 소각, or a split,
   병합, 무상증자 or 주식배당 adjustment. If it can't be matched, the company has "no share count" at that start date
   (n = 0, counted and listed), as for missing counts above.
   - Evidence, from the compass-study tables on `research/compass-study`: `a.csv`, rows with `shc_status = ok`, 2023 to
     2025: 포스코퓨처엠 +204% a year, 삼천당제약 +148%, 코스맥스 +27%. `b.csv`, `shares_adjusted_to_today`, 2020 to 2025:
     크래프톤 +41% a year, 에코프로비엠 +36%, SK텔레콤 +22% (these look like a split, a bonus issue, and a split with a
     spin-off that were not adjusted).
   - Each of these six is checked and its cause reported. If the cause is one shared bug, the other companies it touches
     are named.
2. **인적분할 and mergers inside the share-count window (data rule).** Share counts on the two sides of an 인적분할 or a
   merger are not comparable. Only the year-ends after the event are used to work out n. If no two year-ends remain,
   n = 0 under "no share count".
3. **Report only, no claim.**
   - Middle year instead of the average: the main tables are repeated with normal ROE = the median of the yearly ROEs
     held, next to the mean. (On today's data, switching from the mean to the middle year moves 뱁새 비율 by more than
     20 points for 46% of companies.)
   - Stability counts, per start date: the share of companies whose BR changes sign (a) between mean and median, and
     (b) when normal ROE is moved 1 point up or down.
   - One-off years, per start date: how many companies have one year's ROE more than 10 points above the median year
     and more than double it. The main tables are reported with and without them.
4. **Keep the share table reusable.** The year-end 유통주식수 table (every company, every year, one share basis, with the
   event that explains each large change) is saved in a form the product can use later: `step1/share_table.csv`, with
   its columns described in `step1/README.md`.

## Changes before results (2026-12-21, Jack's yes via the design chat, before any outcome was read)

Relayed by Jack on 12-21, after the pull was found to hold no 유상증자, merger, conversion, 자사주 소각 or 인적분할 events.
No outcome had been read and no data had been pulled since 12-18 18:27 KST. Why: as written on 12-20, a large change
with no matching event becomes "no share count", so without 유상증자 events the gate would zero out the biggest real
dilutions, which is the effect C2 and C3 try to measure. Unmatched is not the same as wrong.

1. **Main tables keep the 12-20 rule:** an unmatched large change (more than +30% or −20% a year, same share basis) →
   n = 0 under "no share count".
2. **One robustness table:** an unmatched large change is kept as measured, capped at +100% a year.
3. **Gate counts, and a stop:** per start date, report how many company-dates the gate touches and how many of them are
   unmatched. If more than 5% of company-dates are unmatched at any start date, stop and tell Jack before reading any
   outcome. He then decides whether to spend extra DART calls on matching.
4. **Evidence already held counts as a match, before any extra call:** the same year's statements. A rise in 자본금
   plus 주식발행초과금, or a 유상증자 line in the cash-flow statement, explains a share increase; a fall in 자본금 explains
   a 감자.
5. Extra DART calls for matching (for example the periodic report's 증자(감자) 현황 table, one call per report) are
   spent only after Jack's yes, with their cost stated first.

## Changes before results (2026-12-23, Jack's yes via the design chat, before any outcome was read)

Relayed by Jack on 12-23. No outcome has been read: the pull so far holds only inputs (DART statements, dividends, share
counts and events) for 1,409 of 2,377 companies, and no price after any start date has been read or computed. Nothing
here changes a claim or a pass line.

1. **주식배당 is a share-basis event (a deviation from the plan).** The plan's share basis lists splits, 병합, 무상증자
   and 감자. 주식배당 is added: per-share figures on the two sides of a 주식배당 are put on one basis with its ratio, the
   same way as 무상증자. (It was already a matching event for the 12-20 share-count gate.)
2. **A stock halted but still listed on the outcome date** counts as −100% in the main tables, as the plan's rule says.
   The 12-17 change (merged or taken over = last traded price) covers only companies that left the market, so it does
   not apply to these. **One report-only row** repeats the main result with the last traded price for these stocks
   instead, so the size of this choice can be seen. Their count is reported per start date.
3. **Statements as they were known on the start date.** DART serves the latest version of each filing, and 8–23% of
   the statements read at each start date were corrected later. Each statement is re-read in the version DART had
   received before the start date (the original, or a correction filed before that date). Report, per start date, how
   many company-dates changed by more than 1% between that version and the latest one. Dividends and share counts
   cannot be re-read this way: the report lists that as a known weakness.
4. **The 증자(감자) 현황 table (about 220 DART calls).** Read from the periodic reports to match share changes the gate
   still finds unmatched, and for exact 무상증자 ratios. The calls count in the day's tally, inside the 15:30–23:30 KST
   window and the 8,000-a-day cap.
5. **The 자본변동표 (statement of changes in equity) counts as "the same year's statements"** under the 12-21 rule 4,
   but a line in it counts as a match only if it points the same way as the share change (an issue for an increase, a
   cancellation or 감자 for a decrease).
6. **Three companies whose DART share count is ×1,000 or ×1,000,000 too big:** the pull's own figure is rescaled by
   1,000 or 1,000,000. 자본금 ÷ 액면가 is used only as the check: the rescaled count must be within 5% of it, else that
   company-date has "no share count".
7. Proposed in the 12-23 update as "unless you say no", with no objection in Jack's reply: a share change explained only
   by the company buying or selling its own shares counts as matched, and the event table is refreshed from the data of
   the day the gate runs.

## Changes before results (2026-12-30, Jack's yes via the design chat, before any outcome was read)

Relayed by Jack on 12-30: "Companies whose reports cover 3 or 6 months have one period's profit counted as a year (wrong
number 1). Does test 02 use those same figures? If so, leave out company-years whose fiscal period is under 12 months,
report how many, and show the result with and without them. Write the rule into the spec before anyone reads a result."
No outcome has been read: `results.md` does not exist, and no price after any start date has been read or computed.
Nothing here changes a claim or a pass line.

1. **Yes, test 02 can hit the same problem.** It reads each year's figures from that year's 사업보고서, and treats each one
   as a full year. A company that changed its year-end files one 사업보고서 covering fewer than 12 months.
2. **The rule.** A company-year is "under 12 months" when its 사업보고서 period ends less than 12 months after the period
   end of the company's previous 사업보고서 (`step1/reports.csv`, the `period` column). Its figures (profit, owners'
   profit, EPS, dividends, ROE and anything built on them) are left out of every measure, as a missing year, and the
   measures that need that year follow the plan's existing rules for a missing year. A company's first 사업보고서 in the
   pull has no earlier one to compare with: it is kept, and the report counts such first years separately.
3. **Counted on the inputs already pulled (12-30, before any result):** 29 company-years in 26 companies, none of them a
   REIT (REITs are not in test 02's list). By year: 2014 1, 2015 6, 2016 2, 2017 7, 2018 1, 2019 3, 2020 4, 2021 1,
   2022 4. Examples: 티엔엔터테인먼트, 이큐셀 and 엔투텍 (2 each), 아시아종묘, 일양약품, 펄어비스.
4. **Report.** `results.md` gives the count per start date, and the main tables twice: with these company-years left out
   (the main result) and with them kept (one robustness table), so the size of the choice can be seen.
