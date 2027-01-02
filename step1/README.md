# Test 02 · Step 1: the DART inputs (pull in progress)

Research only. Branch `research/br-test-02`, no PR, none of the four data files on it. This step pulls the DART data
that the spec's "Inputs, as known on the start date" and "Data checks" need. **It does not calculate a measure, a
statistic or a claim.** That waits for the separate look-ahead check by a fresh helper.

**Where it stands (2026-12-17, 20:25 KST):** 383 of 2,377 companies done, in a fixed random order, so the done ones are
a fair sample across all seven start dates. No start date is complete yet. The day cap of 8,000 calls was reached at
20:25 KST and the pull stopped cleanly. About 40,900 calls remain, so the main pull ends on **2026-12-23** if every
15:30–23:30 window from 12-18 is used. The original-version re-read below would add about one more pull day
(**2026-12-24**).

## Tonight's DART calls (2026-12-17)

All calls were made by the session's own pull (`step1/scripts/pull.py`), between 15:30:05 and 20:25:24 KST, with the
key from the environment. No workflow run. Every call is counted in `step0/calls.csv`, including errors and retries.

| Endpoint | Calls | What for |
|---|---:|---|
| `list.json` | 115 | 108 pages of the all-company 사업보고서 list (receipt dates of every version; Step 0's 223 pages reused from its cache), 7 tender-offer lookups for the delisting classes |
| `cmpMgDecsn.json` | 14 | merger decisions for the delisting classes |
| `fnlttXbrl.xml` | 4 | probe: the original and the corrected version of 2 reports |
| `fnlttSinglAcntAll.json` | 3,087 | full statements, CFS, and OFS where CFS had no data |
| `alotMatter.json` | 2,014 | dividends |
| `stockTotqySttus.json` | 2,607 | share counts |
| `crDecsn` / `fricDecsn` / `pifricDecsn` | 53 each (159) | share-count decisions, only for companies the repo's tables don't cover |
| **Total** | **8,000** | the day cap (40% of the key's allowance, set in Step 0) |

Replies: 000 7,278 · 013 (no data) 715 · zip 4 · failed tries 3 (2 dropped connections, 1 proxy error), each counted
and each retried successfully. **No over-limit or key reply, no limit warning.** No reply was unreadable (0 parse
errors). Nothing was refused.

One restart: at 11:39 KST, before the window opened and before any call, I stopped the waiting pull and started it again,
to add the delisting-class phase (below). Both runs were my own processes.

## Companies and start dates

| Start date | Companies | Done | Complete |
|---|---:|---:|---|
| 2017-04-03 | 1,831 | 290 | no |
| 2018-04-02 | 1,908 | 307 | no |
| 2019-04-01 | 1,973 | 315 | no |
| 2020-04-01 | 2,046 | 334 | no |
| 2021-04-01 | 2,131 | 344 | no |
| 2022-04-01 | 2,200 | 355 | no |
| 2023-04-03 | 2,260 | 368 | no |

Done means every task of the company has a final answer (data, or 013 "no data"). 27 of the 383 are companies that
have left the market since. About 21 calls per company. At 8,000 calls a day that is about 380 companies a day.

**What remains** (counted from the cache, no call): statements 13,289 (+ about 2,600 OFS calls, since 20% of CFS
answers so far had no data), dividends 10,391, share counts 13,516, decisions 1,056, about **40,859 calls**, which is
6 pull days (12-18 to 12-23).

## Companies that left the market: failed or merged / taken over

The spec change of 2026-12-17 (commit `0fefcc05`, "Changes before results") was written before any outcome was read.
The classification method was committed at 11:39 KST (`ad1eb93e`), before any DART lookup. The lookups ran first in
tonight's pull, and the counts were committed at 15:33 KST (`55e5199c`). **No price, return or outcome was read.**
Full method and tables: [`delisting_classes.md`](delisting_classes.md). Per company: `delisting_classes.csv`. Every
lookup: `delisting_dart.csv`.

| Class | How it is known | Companies |
|---|---|---:|
| Failed (−100%) | KRX reason: audit opinion, KRX review, default, market value, capital erosion, missed filings (155); bankruptcy (3) | 158 |
| Merged | KRX reason 피흡수합병 | 27 |
| Taken over | KRX reason 완전자회사 (share swap into the parent) | 29 |
| Merged | KRX reason "해산 사유 발생", and DART has the company's own 회사합병 결정 naming it as the absorbed company | 14 |
| Taken over | KRX reason "own request", and DART has a 공개매수 (tender offer) by the buyer, with its result report | 7 |
| **Total** | | **235** |

**Failed because no reason is known: 0.** Each of the 21 that needed DART had the filing, and I read all 21 by hand.
Every merger decision names the company as the one absorbed (소멸회사). Every own-request delisting followed a
completed tender offer. Compared with Step 0's three groups, the 7 "left on request" move to taken over, and nothing
else changes.

Per start date (failed / merged or taken over): 2017 143 / 67 · 2018 140 / 67 · 2019 134 / 61 · 2020 130 / 56 ·
2021 117 / 53 · 2022 97 / 42 · 2023 82 / 36.

## What step 1 pulls, and why

Only what the spec's "Inputs, as known on the start date" and "Data checks" need. No measure, statistic or claim is
calculated here; that waits for the separate look-ahead check.

| Spec input | DART endpoint (per company) | Which reports |
|---|---|---|
| 지배주주 순이익, 비지배지분 순이익, 연결 순이익 (sum check), 지배기업 소유주지분, 지배주주 EPS; 순이익 and 자본총계 where there are no subsidiaries | `fnlttSinglAcntAll` CFS, and OFS only when CFS has no data (013) | every 사업보고서 from FY2015 up to the company's latest report at its last start date |
| year-end 유통주식수 (issued − treasury) | `stockTotqySttus` | the same reports (one year each) |
| 주당 배당금, latest year | `alotMatter` | the latest report at each start date the company is in |
| confirmed split, 병합, 무상증자, 감자 | the repo's tables (no call) for companies in the data branch publication; `crDecsn`, `fricDecsn`, `pifricDecsn` for the others | 2015-01-01 to 2026-12-16 |
| receipt dates (the "received before the date" rule) | `list.json` without a corp code, all 사업보고서 versions | received 2015-04-01 to 2023-04-03 |

**Which report is "the latest" at a start date D.** For each company, the 사업보고서 whose first version DART received
before D (`rcept_dt` < D), taking the latest fiscal period among them. When last year's report came late, the year
before is automatically the latest. `plan.csv` shows it per company and date (`latest_report`), and the dates with no
report at all (`no_report_dates`). Extension notices (사업보고서제출기한연장신고서) are not reports.

**Prior-year columns.** Every annual statement reply carries 당기, 전기 and 전전기. They are all kept (one row per column
in `fin.csv`, with `fy` = that column's fiscal year and the report it came from), so the look-ahead check and the
compute step can take each year from any report received before the date. Each report from FY2016 to FY2022 is the
latest at one start date for most companies, so the columns don't save statement calls; they reach back past the
structured data's start: the FY2015 report carries FY2014 and FY2013.

**How far back it reaches** (structured statements start with the FY2015 report; share counts are one year per report,
so they start at year-end 2015):

| Start date | Latest year (on time) | Statement years | Spec asks | Year-end share counts | n over |
|---|---|---|---|---|---|
| 2017-04-03 | FY2016 | 2013–2016 (4) | up to 5, at least 3 | 2015–2016 | 1 year (spec: up to 3) |
| 2018-04-02 | FY2017 | 2013–2017 (5) | 5 | 2015–2017 | 2 years |
| 2019-04-01 | FY2018 | 2014–2018 (5) | 5 | 2015–2018 | 3 years |
| 2020–2023 | FY2019–FY2022 | 5 | 5 | 4 year-ends | 3 years |

Report-only items: RPM from history (8+ years) reaches 2013–2020 at 2021, 2013–2021 at 2022 and 2013–2022 at 2023.
A company listed later has fewer years: nothing exists before its first 사업보고서 (which itself carries two earlier
years).

**Share-count events.** Read from the repo, no call (`events_repo.csv`, from the data branch at the commit in its
`data_commit` column, read-only, copied outside the branch first):
- `splitsKr.rows`: the pipeline's DART-confirmed 분할 (split), 병합 (merge), 감자 by 병합 (reduce), 무상증자 (bonus) and
  hand-fixed rows (fixed), with each decision's rcept_no;
- `splitsKr.hold`: days with a share-count change the pipeline could not confirm (the spec's "unresolved share-count
  day");
- `data/kr_sdiv_seed.csv` 주식배당 and `data/kr_hold_seed.csv` (hand-judged odd days: 인적분할, 회생 감자 …).
These cover the 2,483 companies in the data branch publication, from 2016-01-01. Of the universe, 1,972 companies are
in it. The other 405 (235 delisted since, 170 listed today but not in the publication) get the three DART decision
endpoints. 액면분할 has no structured DART endpoint; for those 405 a split shows as the par value (`alotMatter`
주당액면가액, kept in `div.csv`) and the year-end share count changing by the same factor, which the compute step can
check.

**Order.** The report list first (it decides the plan). Then company by company in a fixed random order
(`random.Random(20261217)`, column `order` in `plan.csv`), every task of a company before the next. So each day ends
with complete companies, a fair sample across all seven start dates, not complete start dates (almost every company is
in the 2023 universe, so no start date completes before the end).

**Look-ahead record.** Every row keeps the rcept_no DART served (`served_rcept_no`), its date (`served_dt`), whether
it is the first version or a correction (`served_kind`: orig, corr, or not_in_list for a correction received after
2023-04-03), and the date the report was first received (`first_dt`).

## Look-ahead: what DART serves, and the fix planned

DART's statement, dividend and share-count endpoints serve a report's **latest version**. If a report first arrived
before a start date but was corrected on or after it, the values served may not be what was known on that date. Each
row in `fin.csv`, `div.csv` and `shares.csv` keeps the version served and its receipt date, so this can be checked.

Of the 2,577 reports read so far, 525 were served as a correction, and 89 more as a version received after 2023-04-03
(`served_kind` not_in_list). That is 24%, close to the 22% in the compass sample. The latest report at each start
date, for the 383 done companies (`step1/scripts/lookahead_scan.py`):

| Start date | Latest reports | No report | Statements served from a version received on or after the date | Dividends | Share counts |
|---|---:|---:|---:|---:|---:|
| 2017-04-03 | 290 | 0 | 41 | 42 | 42 |
| 2018-04-02 | 298 | 9 | 44 | 45 | 45 |
| 2019-04-01 | 306 | 9 | 26 | 27 | 27 |
| 2020-04-01 | 334 | 0 | 48 | 48 | 48 |
| 2021-04-01 | 344 | 0 | 57 | 57 | 57 |
| 2022-04-01 | 355 | 0 | 82 | 82 | 82 |
| 2023-04-03 | 368 | 0 | 55 | 55 | 55 |

So 8–23% of the latest reports at a date were served as a later version. Most corrections only change attachments,
but nothing proves that for any one report.

**Probe (4 calls):** `fnlttXbrl.xml` returns the XBRL of the exact version asked for, by receipt number. For one
report, the first version and its correction had identical XBRL. For the other (FY2016, corrected 2017-08-10) they
differed. So statements can be re-read from the version received before the date.

**Proposed fix (not built; for the look-ahead check to decide):** after the main pull, fetch the XBRL of the version
received before the date (one call per affected report, about 2,000–3,000 calls) and read the same lines from it.
Dividends and share counts are not in the XBRL in a form that can be read reliably. For those, the choices are to
read the original document (`document.xml`, tables in HTML) or to count those rows as a known exposure.

## Deviations from the spec, and limits

1. **Latest versions served** (above). Every value keeps its served version and date. Values are not yet replaced by
   the version known on the date. This could change what a start date "knew", so it is left to the look-ahead check,
   not decided here.
2. **Reach at the early dates.** Structured statements start with the FY2015 report, which also carries FY2014 and
   FY2013. At 2017-04-03 that gives 4 statement years (spec: up to 5, at least 3: met). Share counts are one year per
   report, so year-end counts start at 2015. n spans 1 year at 2017 and 2 years at 2018 (spec: "up to 3 years", with
   its own missing-count rule). The EPS × shares check has no share count for FY2013–FY2014 (prior-year columns only).
3. **Share-count events for 405 companies come from DART, not the repo.** The repo's confirmed tables cover the 1,972
   universe companies in the data branch publication, since 2016-01-01 (`events_repo.csv`, from data commit
   `10a3c44464ad`, copied read-only outside the branch). The other 405 (235 delisted, 170 listed today but not in
   the publication) get the 감자, 무상증자 and 유무상증자 decisions from DART (`events_dart.csv`). 액면분할 and 주식병합 are
   not among those decision endpoints. For those 405 they show as the par value (`div.csv` `par0`) and the year-end share
   count changing by the same factor, which the compute step can check. The repo's events start 2016-01-01, so a 2015
   split is only visible the same way.
4. **Outcome dividends are not pulled.** The spec's main outcome adds dividends paid in the window. Those are outcome
   data, not inputs, so step 1 leaves them. The later reports' `alotMatter` calls (FY2023–FY2025, about one or two
   calls per company) would need a plan of their own.
5. **Order is by company, not by start date.** Almost every company is in the 2023 universe, so no start date can
   finish before the end. The random company order makes each day's done set a fair sample instead.

## Open questions and doubts

- **주식배당 (stock dividends)** also change the share basis, but are not in the spec's event list (split, 병합,
  무상증자, 감자). The repo's 270 주식배당 rows are kept in `events_repo.csv` (`kind` sdiv) for the compute step. Should they
  count?
- **"Gone" is wider than "left the market".** The spec's gone (no price on the outcome date) can include a stock that
  was halted but still listed on that date. The new rule classifies companies that left the market. I'd expect a
  halted stock to keep the original gone rule, but the compute step should say how many there are.
- **Taken over in exchange for shares.** Holders in R2 swaps and R1/R4 mergers got the buyer's shares. The spec values
  them at the last traded price, which is what this classification feeds.
- The DART lookups for R4/R5 searched 3 and 2 years back from the delisting. All 21 found their filing, so the window
  made no difference.

## Files

| File | What |
|---|---|
| `step1/reports.csv` | every 사업보고서 version received 2015-04-01 to 2023-04-03 for universe companies: rcept_no, receipt date, period, kind (orig / corr / ext) |
| `step1/plan.csv` | per company: order, start dates, latest report at each date, statement and dividend years, task count |
| `step1/fin.csv` | statements, one row per report and column (당기 / 전기 / 전전기): 지배주주 순이익 (`nio`), 연결 순이익 (`ni`), 비지배 순이익 (`nci_pl`), 지배기업 소유주지분 (`eqo`), 자본총계 (`eq`), 지배주주 EPS (`eps`), hybrid capital, CFS / OFS, how each value was found, and the served version |
| `step1/div.csv` | 주당 배당금 (common) for 3 years per report, cash total, 주식배당, par value |
| `step1/shares.csv` | year-end issued, treasury and outstanding common shares, other classes |
| `step1/events_repo.csv`, `repo_codes.txt` | the repo's share-count events and the companies they cover |
| `step1/events_dart.csv` | DART share-count decisions for the 405 companies outside the repo's tables |
| `step1/tasks.csv`, `companies.csv` | every task's final status; each company's status |
| `step1/delisting_classes.md` / `.csv`, `delisting_dart.csv` | the delisting classes (above) |
| `step0/calls.csv` | every DART call of test 02, by KST day and endpoint |
| `step1/scripts/` | `pull.py` (the pull), `dart1.py` (client: window, cap, stop rules, key stripping), `s1lib.py` (plan and readers), `delist_classes.py`, `repo_events.py`, `status.py`, `lookahead_scan.py`, `test_pull_offline.py` (36 offline checks with mock replies) |

Raw replies stay outside the repo: `scratchpad/br02cache/raw` (249 MB tonight). Per-company extracts are in
`scratchpad/br02cache/ext`. Step 0's and the compass study's caches are read-only reuse.

## How to resume

From the worktree, inside 15:30–23:30 KST:
`python3 -u step1/scripts/pull.py --wait --probe-xbrl 2 >> <scratchpad>/br02cache/pull_<date>.log 2>&1`.
It picks up from the cache and makes no call for anything already answered. Tonight's delisting lookups and probe
replies are cached, so they cost nothing again. It stops by itself at 23:30, at the 8,000 cap (counting every call that
day, including retries), or at the first over-limit reply (and then makes no call that day). It commits and pushes the
CSVs every 500 calls and when it stops. `python3 step1/scripts/status.py` prints the call and progress tables, and
`python3 step1/scripts/test_pull_offline.py <cache dir>` reruns the offline checks.

---

## 2026-12-29: the last two DART steps (spec 2026-12-23, items 3 and 4)

Built before the window, offline. No DART call was made before 15:30 KST; the run waits for the window. Nothing in
`spec.md` was changed. No measure is computed and no price is read here: the outputs are inputs for the compute step,
which has its own look-ahead check.

**Entry point:** `step1/scripts/reread.py`, on pull.py's own client (`dart1.Dart`: the 15:30–23:30 KST window checked
before every call, the 8,000-a-day cap shared with every step of test 02, every try counted in `calls.log` and
`step0/calls.csv`, the first over-limit or key reply stops the day), pull.py's retry rule (15 failed calls in a row
stop the run) and the same lock file, so it can never run beside the pull. It makes no new call after 23:27 KST, so it
is done by 23:30. It commits and pushes its CSVs every 500 calls and when it stops. Phases, in this order:

1. **Job 2, 증자(감자) 현황** (`irdsSttus.json`): one call per company and report year in `step1/irds_targets.csv` →
   `step1/irds.csv` (every item DART returns, raw, and a row for each 013).
2. **Parser check** (40 calls): the XBRL of the *latest* version of 40 reports (a fixed random sample, 2–3 per fiscal
   year and CFS / OFS) is read with `xbrl1.py` and the pull's own reader, and compared with the cached
   `fnlttSinglAcntAll` answer of the same report → `step1/xbrl_validation.csv`. Job 1 runs only if at least 90% of
   them (and at least 20 compared) match on every key value (`ni`, `nio`, `nci_pl`, `eqo`, `eq`, `nci_bs`, `eps`, all
   three columns); otherwise the log says so and job 1 waits.
3. **Job 1, statements as known on each start date** (`fnlttXbrl.xml`): for every report the study can use at a start
   date (first version received before the date, fiscal year up to the latest report L(D)) whose version served by
   `fnlttSinglAcntAll` was received on or after the date, the last version in `reports.csv` received before the date is
   read. If DART has no XBRL for that version (013 / 014, possible for a 첨부정정), the version before it is read and the
   status says so. → `step1/fin_asof.csv` (fin.csv's value columns plus `rev`, one row per company · report · version ·
   fs · column, both CFS and OFS where the zip has them, with the version's rcept_no and rcept_dt, the version actually
   read, and a status) and `step1/fin_asof_changes.csv` (per start date: reports used, re-read, read, and how many
   company-reports and company-dates changed by more than 1% from the latest version).

**Parser check offline (no call), on the probe's cached zips:** both latest-version zips reproduce the cached
`fnlttSinglAcntAll` values exactly, all key values in all three columns, and every non-SCE row (95 / 95 and 110 / 110).
2 of 2. The FY2016 original of 00100717 differs from its correction in the current year (`nio` −362억 vs −1,414억,
`eqo` 1,092억 vs 93억), as the probe found. Only two latest-version zips were cached, hence the 40-report check first.

**Calls needed** (`reread.py --estimate`, from the cache alone): parser check 40 · job 2 162 · job 1 2,424 (2,425
versions, one already cached) · up to 35 more if a 첨부정정 has no XBRL · **2,626 in all (2,661 at most)**, against 0
counted so far today. Per start date, company-report-dates to re-read: 403 · 345 · 297 · 522 · 618 · 709 · 460
(2017 to 2023). In the probe each zip took 8–12 seconds, so job 1 needs about 6–7 hours of the 8-hour window. If it
is not done by 23:27, the same command the next day continues from the cache.

**Job 2's targets** (`step1/scripts/gate1.py`, no call): the 12-20 share-count gate on all 2,377 companies, with the
12-23 changes: 주식배당 as a basis event (item 1), the 자본변동표 line counted only when it points the same way (item 5),
DART counts ×1,000 or ×1,000,000 too big rescaled when within 5% of 자본금 ÷ 액면가, else that year has no share count
(item 6), and own-share trades as a match plus the event table refreshed from today's data branch (item 7: 214 rows from
data commit `18007ffd173a`, read-only, copied outside the branch). 13,989 year-end pairs, 1,201 beyond +30% / −20% after
the basis events. Targets inside some start date's window: 50 still unmatched (less 2 DART count errors, which a share
table cannot fix) and 112 explained only as a 무상증자 / 주식배당 without a ratio, in 148 companies → 162 calls, one per
company and report year (the later year-end of the pair). Count-error check: 20 company-years found ×1,000 or
×1,000,000 off their neighbours, 14 rescaled, 6 more than 5% from 자본금 ÷ 액면가.

**Choices made here** (for the look-ahead check to confirm or change):
- "Used at D" is every report of the company with its first version received before D and its period up to L(D); the
  version known at D is the last one in the report list received before D (the list's receipt date, not the rcept_no
  prefix, which differs in 129 reports).
- To place each XBRL element on its statement and name it, the cached `fnlttSinglAcntAll` answer of the same report is
  used (its structure only: no value is read from it). The same read with a map built from all cached answers is kept
  as `same_with_cache_wide_map`, so the effect of this choice can be seen.
- "Changed by more than 1%": any of the seven key values in any column; also `nio` or `eqo` of the current year alone.
- `irdsSttus.json` serves the report's latest version, like the other endpoints. It is read for the gate's share basis
  only.
- Client changes (stricter only): a file endpoint's XML error reply (`<status>020</status>`) now triggers the same stop
  rule as a JSON one, and a broken zip is no longer cached.

**Files:** `step1/scripts/reread.py`, `xbrl1.py` (XBRL reader), `gate1.py` (share-count gate and targets),
`test_reread_offline.py` (37 offline checks: parser on the cached zips, counting, window, 23:27 stop, cap, XML and JSON
020, 15 failures, broken zip, 013 fallback, resume, `--estimate`, `--reextract`, no key anywhere). Zips are cached in
`scratchpad/br02cache/raw`, per-version reads in `scratchpad/br02cache/xbrl_ext`.

**How to resume:** from the worktree, `setsid nohup python3 -u step1/scripts/reread.py --wait >>
<scratchpad>/br02cache/reread_<date>.log 2>&1 < /dev/null &`. Anything already answered costs no call. `--estimate`
prints what is left; `--reextract` reads the cached zips again with no call (after a parser fix).

## 2027-01-02: `share_table.csv` (spec 12-20 item 4)

The year-end 유통주식수 table, for the product to reuse: every company, every year-end held (FY2015–FY2022 reports),
one row each (16,364 rows, 2,375 companies). Written by `step2/scripts/stage_a.py` from `shares.csv` through the
share-count gate (`step1/scripts/gate1.py` as run, plus stage A's derived basis events). Every year held is used, so
this table is not a test input; the test's own counts at each start date are in `step2/inputs.csv`.

| Column | Meaning |
|---|---|
| `corp_code`, `stock_code`, `name` | the company |
| `bsns_year`, `stlm_dt` | the report's business year and the year-end the count is for |
| `count_reported` | year-end common shares outstanding (issued minus treasury) as DART serves it (else the total); after the 12-23 item 6 rescale when `rescaled` says so |
| `count_how` | `parsed` (common row read), `common_raw` or `total_raw` (fallbacks) |
| `rescaled` | `/1e+03` or `/1e+06` when a DART unit slip was rescaled and confirmed by 자본금 / 액면가 within 5% |
| `issued`, `treasury` | common issued and treasury shares at the year-end |
| `factor_to_last_year_end`, `count_on_last_year_end_basis` | multiply to put the count on the share basis of the company's last year-end held (splits, 병합, 무상증자, 주식배당, 감자 with a ratio) |
| `factor_to_today`, `count_on_today_basis` | the same to the basis of today (events up to data commit `event_table_commit`) |
| `chg_same_basis` | change from the year-end before, on one basis |
| `basis_factor_from_prev`, `basis_events_from_prev` | the basis events placed between the two year-ends, and their product |
| `large_change` | 1 when `chg_same_basis` is beyond +30% / −20% (the gate's band) |
| `verdict`, `explained_by` | for a large change: `matched` with the evidence (held event table, the same year's statements, 증자(감자) 현황, par value, own-share trades), `no-ratio` (a 감자 / 병합 or 무상증자 the statements show with no ratio held), or `unmatched` |
| `real_events`, `struct_events`, `hold_days` | events near the pair: real issues / 소각 (DART decisions), 인적분할 / restructure / merger days, unconfirmed share-count days |
| `event_table_commit` | the data branch commit the event table was refreshed from |
