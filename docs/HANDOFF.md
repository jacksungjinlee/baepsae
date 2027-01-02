# 뱁새 — Handoff to Claude Code (2026-10-30)

This document carries everything decided in ~3 months of building 뱁새 in claude.ai chat (v9 → v17.4,
2026-07-30 → 2026-08-20, then a pause). Read it once fully. `CLAUDE.md` holds the rules; this file holds the context.

---

## 0. Current state and next steps (updated 2027-01-02 KST — read this first)

**Quarterly reports matched to each company's own fiscal year (branch `claude/kr-nondec-fy-pair`, 2027-01-02, #322; `fetch_data.py` new `kr_q_fy_month` · `nondec_q_line` · `nondec_q_order`, `DartClient.q_fy_m` set in `main` after `kr_q_nondec_read`, `enrich_with_dart` / `one_inner` pick `(qy_r, r)` per company; `tests/test_kr_nondec_quarters.py`).** DART's bsns_year is the calendar year of a report's period end. TTM = annual(yr) + YTD(qy_r, r) − YTD(qy_r − 1, r) was right only for December year ends (qy_r = yr + 1). For a company whose every 사업보고서 end in the previous publish's `divCheck.per.ends` is one month m in 1–11, the step now asks the three quarters of the fiscal year after the annual report ending in m/yr, ordered by period end, only those already ended. Before the 2027 move (annual year 2025), a March company gets the 12 months to 2025-12; from the first 2027 publish (Tue 1-5, annual year 2026), the 12 months to 2026-09. No record, or two or more end months: the old choice, logged loudly. Goes with #323 (no 2.0 quarter label for these companies), merged just before it (5971d492). No hand run before the 1-5 publish: on a run with annual year 2025 this code gives a March company the 12 months to 2025-12 and its balance sheet moves back to 2025-12 too (review finding 1). Follow-ups from the review: (a) the annual year is pinned to price year − 1 and the gate row 「사업보고서 연도 범위」 allows price year − 2 to − 1, so a non-December company's TTM can't move past the fiscal year right after that annual (March companies stay at the 12 months to 2026-12 from about 2027-02 to 2028-01, three quarters behind DART by December; the windows stay true) — changing it touches a gate row, so it is Jack's call (category 2); (b) `dart_entry_due` / `report_deadline` and the post-deadline re-ask window follow December deadlines, so a non-December company's newly filed quarter can wait up to 7 days.
**No 2.0 quarter label for non-December companies (branch `claude/v2-quarter-label-nondec`, 2027-01-02, #323; `src/repair.js` new `notDecEnd(co, ends)`, `src/v2/company.js` new `perEndsFor(load)`, `src/v2/cotabs.jsx` `valueBasis(co, ends)` and `Decomp({ ends })`, `src/v2/company.jsx` `warnSource(w, qOff)` in `Warnings`; two tests added to `tests/test_kr_period_line.py`, new `tests/test_v2_warn_quarter_nondec.py`).** co.value.basisQ, co.decomp.basisQ and co.warn.quarter read corp.json `bq` as a calendar quarter; DART's quarter number for a non-December company is its fiscal quarter. The label is left off when the record of 사업보고서 period ends (data.json `divCheck.per.ends`, used only when data.json and corp.json are one publish) shows any non-December end for the company; the 사업보고서 labels (basisY) show as before. bqLag companies keep the label (true for their numbers). Goes with #322. Reviewed twice, no blocker; real-data checks 3/3 · 14/14 · 174/174 on the 12-30 data. Open for Jack (review round 2, wording, not blocking): for these companies the 재무 경고 card's source line now reads only 「{year}년 사업보고서 기준」, although 유동비율, 이자보상배율 and 자본잠식 use the latest quarter; the same line already shows alone for companies with no quarter. A true line needs new wording.

**Line 5, the period behind PER · EPS, ROE and PBR, for Korean stocks (branch `claude/kr-period-line5`, updated 2027-01-02, #308; `src/repair.js` (new `krPerEnds` · `krPeriods` · `krPeriodsShown` · `samePeriods`; `krPeriods` returns `bqLag` for a company with corp.json `bqLag`), `src/copy/v2.js` (`co.period.year` · `co.period.quarter`), `src/v2/company.js` (`krPeriodOf` · `mapPeriods`), `src/v2/cotabs.jsx` (Scatter), `src/v2/pick.jsx` (Receipts), `src/fixnote.jsx` (`FIX_PERIOD_LINE` · `FIX_PERIOD_YEAR` · `FIX_PERIOD_QUARTER` · `PeriodLine`), `src/data.js` (`pubOf` carries `perEnds` · new `periodEndsFor`), `src/corp.jsx` (`epsPeriodSub`, CompanyView · CompareView · ScreenerView · MarketView), `src/detail.jsx` (`stockPeriodOf` · StockRow), new `tests/test_kr_period_line.py` (23 tests, 8 of them for `bqLag`), three test edits listed in the PR; app.html, app-preview.html, baepsae.html and styleguide.html rebuilt; no pipeline or gate change):** Jack's 12-30 answer 5a. Line 5 「PER과 EPS는 최근 4개 분기 이익, ROE는 {fy}년 사업보고서, PBR은 {y}년 {q}분기 말 순자산으로 계산했어요.」 and its short forms 「{fy}년」 · 「{y}년 {q}분기 말」 show only where they are true for that company: a December year end confirmed by data.json `divCheck.per.ends` (#287's record), EPS from the latest four quarters (`epsIn.p` ttm), PBR on that quarter's equity (`bpsIn.p` ttm), ROE from the 사업보고서, won statements, data.json and corp.json from the same publish, and no corp.json `bqLag` (#311's mark for a company whose newer quarterly report is on DART but unused: there 「최근 4개 분기」 and the quarter named would not be the latest; #308 review S1); each company's own quarter. A company with `bqLag` also counts as "periods not the same" on a table or map. Old app: under the 기업분석 투자지표 tiles (the subtitle's 「· 최근 4개분기 합산(…)」, which sat over ROE too, is gone for every company), each company's cell in 기업 비교, under the 조건 검색 table when every company shown has the same periods, the 시장 지도 04 axes on the same rule, and under the tiles of a Korean stock opened in 종목 고르기. 2.0: the short forms beside PBR and ROE in the 후보 receipt and at the end of the 업종 지도 axes on 가치 자세히 (every point the same periods); `co.value.basisQ` under PER stays. On the 01-01 publish (pxDate 12-30): 투자지표 and 종목 고르기 1,385 of 2,471 Korean companies (1,389 without the `bqLag` rule: 경동도시가스, 디바이스, 인지소프트 and KT나스미디어 lose it), 후보 receipt PBR 2,197 and ROE 2,192 (2,207 and 2,202 without it: those four and 동국S&C, 코셈, 지엘팜텍, 쿼드메디슨, 세종메디칼, 에스에스알), 가치 자세히 map axes 284 of 2,279 maps (unchanged); 조건 검색's default view and 시장 지도 04 none. Left without the line and sent back to Jack: 812 companies whose PER, PBR or ROE is blank (mostly losses; 818 with the six `bqLag` ones), existing period labels found untrue (on the 12-29 data: `co.value.basisQ` on 28 non-December companies, the old 「· 직전 사업보고서」 subtitle over a quarter's PBR on 9 and on 25 fy-2024 companies that have filed their 2025 사업보고서; on the 01-01 publish: `co.value.basisQ` 「PER은 {y}년 {q}분기까지 최근 4개 분기 이익 …」 on all 10 `bqLag` companies with a quarter). Next: Jack's answers on those; the 주의할 점 box label question from #305 stays open. **Gap from April (round-2 review N1, 0 companies today):** the daily run writes `bqLag` only for the lag reasons fs · fsTtm · prev · ttm (`Q_LAG_MARK`), not for ask · other · err; from the 2026 사업보고서 deadline (2027-03-31) until 2027.1Q is the market quarter, every lagging company gets fy0 or other, so none is marked, and a company whose newer 사업보고서 is on DART but unread could show line 5 untrue again. First follow-up, before 2027-03-31: an app-side guard in `repair.js krPeriods` (no line when the company's own 사업보고서 record in `divCheck.per.ends` includes `${fy + 1}.12`; hides 0 of 2,197 today), then the pipeline writes a lag reason for every company behind the market quarter.

**CI's watch-list test and #293's line 1b (branch `claude/ci-watch-test-line1b`, 2027-01-02, #321; `tests/test_watch_small_yield.py` only).** From the 2027-01-01 08:51 publish on, `test_off_or_without_both_lines_everything_is_as_on_main_for_every_stock[repo]` failed in CI on every PR (main 45097eb8 too): CI puts the data branch's files in the checkout (`tools/prev_data.sh`), and that publish was the first to carry #293's full-year yields (`dvPer` 2 · `dvYn` · `dpsY` · `dvCut`), so today's watch cards drew line 1b (`div-period-year`) and line 6d (`div-period-cut`), which the frozen main 5d12ef1 cannot draw. The test now treats #293 as it treats #181: on the file as published, main's screens get exactly those lines (rendered with `ui.jsx` Note, `format.js` fill · divCutText, as `watch.jsx` WatchCard draws them) right before the closing tag of exactly the cards whose 배당수익률 condition is not blank on a stock `company.js divYearOf` gives a full-year yield, and then everything is compared; on the stripped copy, #293's three fields are removed too (`leftYear` must be 0) and nothing is added. The screens now hold every full-year stock (`odd` includes `divYearOf`), and the as-published file gets a made-up full-year row with a cut (`reitYear`, shaped like 396690), with `n293 >= 2` and `n293cut >= 2` asserted, so line 6d is always covered (review N1). On the 01-01 data: 11 stocks stripped; 24 cards get line 1b and 6 of them line 6d per case (fixture: 2 and 2); a doubled line and a change to line 6d's spacing both fail. Jack's 12-07 rule (a test edit that only accepts approved text exactly where approved is not loosening), listed under 안전 규칙 변경. `update-data.yml` and `deploy.yml` run no pytest, so publishing was never blocked. Lesson: a test that reads the data branch can turn red a day after a merge, when the first publish carries the new fields; the [repo] case is where a data-side change meets the old copy. **Next:** the held PRs' CI reruns on their next push.

**New Year's Day: the annual-report year follows the price date (branch `claude/kr-annual-year-pxdate`, 2027-01-01, #320; `fetch_data.py` (new `dart_annual_year`, `DartClient.px_date`, `enrich_with_dart` and `main`), new `tests/test_dart_annual_year.py`).** The 2027-01-01 06:40 run stopped at the publish check's 「사업보고서 연도 범위」 row (범위 밖: [2026], 기준 2024–2025): `enrich_with_dart` took the year from the calendar (`today.year - 1` = 2026) while the price date was 2026-12-30, so non-December companies' 2026 사업보고서 came in and the quarter choice looked for 2027 quarters (log: 「70% 넘게 낸 2027년 분기가 아직 없어」; against the 12-31 06:40 run: EPS from one annual report 9 → 54 companies, TTM 2,304 → 2,257). Nothing bad was published: the site kept the 12-31 20:03 data. Now the year is the price date's year − 1 (never later than the calendar's), the same base as the check, with one log line when they differ. Until the first 2027 close is published the step asks for the same reports it asked for on 12-31; from then on it moves to 2026 사업보고서 and the check's range moves to 2025–2026. Next: before the first 2027 publish (Tue 1-5 morning, price date 1-4), check that move on the 1-1 run's log, since that is the first time it runs (the 54 · 51 one-report EPS · BPS companies and the 51 '2026.4Q' TTMs).

**REIT full-year dividend yield (branch `claude/kr-reit-dy-fullyear`, PR #293, updated 2026-12-31 with Jack's 12-30 answers 6a · 6b · 6c · 6d; Jack's 12-23 answers A1 · A3 · A4 · A5 · A6 and lines 1b · 1c; `fetch_data.py` (`kr_per_year_step` · `kr_per_year_fail` · `per_yr_*` with new `per_yr_wait` (6c) and `per_yr_cut` (6d), new `kr_per_year_recheck` (6b) run in `main` just before the percentiles, `KR_PER_YR_*` with `KR_PER_YR_WAIT` 90, `apply_div_basis` clears `dpsY` · `dvYn` · `dvWait` · `dvCut`, `CORP_DIV_KEYS` dpsY · dvYn · dvWait · dvCut, UNITS), `validate_data.py` (`per_yr_ws` · `per_yr_rec` · `per_yr_ok` · `per_yr_cut`; the dyt row and `check_div_per` take the record's stocks; warning-only row 「짧은 회계기간 1년 치 배당수익률 (divCheck.per.yr · 줄 1b · 1c)」 also checks `dvWait` · `dvCut` and names stocks the check before writing blanked), `src/copy/v2.js` `co.div.periodYear` (6a) · `periodShort` · `periodWait` (6c) · `periodCut` (6d), `src/v2` engine.js (`krDivYear` carries `cut`) · company.js · company.jsx · cotabs.jsx · pick.jsx · watch.jsx · compare.jsx · format.js (`divCutText`), old app `src/data.js` `oldDivPer` · `src/corp.jsx`, tests `tests/test_kr_period_div_year.py` · `tests/test_kr_period_div_year_app.py` · new `tests/test_kr_period_div_answers.py` · `tests/test_kr_period_div_answers_app.py`, fixtures in `tests/fixtures/kr_period/`; live from the first DART-on publish after the merge):** each stock #287 hid gets the dividends whose 배당기준일 falls in the 12 months to `pxDate`, read from its own 배당결정 공시, added up and divided by today's close, with line 1b 「최근 1년 배당 {n}번을 합쳐서 계산했어요.」 where it shows (2.0 요약 tile, 배당 tab, 후보 receipts, 관심 종목, 비교; old app tile), plus line 6d 「가장 최근 배당은 1주당 {latest}원으로, 그 전 배당 {prev}원의 절반이 안 돼요.」 when the latest dividend is under half of the one before (미래에셋글로벌리츠 56 · 130, 신한글로벌액티브리츠 34 · 130); listed under 12 months with no earlier dividend: line 1c; blank only because the next decision isn't filed yet (the period ended at most 90 days ago, at the company's own record-date offset): line 6c 「1년 치 배당 공시가 아직 다 나오지 않아 배당수익률을 비워 두었어요.」; anything else in doubt keeps line 1a and is logged with its reason (RUNBOOK "The full-year yield"). Before the files are written `kr_per_year_recheck` checks every 1b stock against its record with the gate's own functions and blanks (line 1a, one `!!` log line, publish goes on) any that doesn't match; the gate's dyt row still fails a mismatched figure that would be shown. On the 12-30 data (decisions cached to 12-24, no DART calls): 11 of 16 get a figure, 3 on line 6c (NH프라임리츠, 미래에셋맵스리츠, ESR켄달스퀘어리츠), 2 on line 1a (제이알글로벌리츠: its 2026.06 decision is 183 days late; 코람코라이프인프라리츠: it moved its record date to 3 months after the period end, so the next one falls after the window), none on 1c. Replayed day by day on the 2026 filings, a REIT is blank about 48–146 days a year from filing timing alone, mostly on line 6c. Bars, 증가·감소·유지 and the daily 배당 삭감 check stay as #287 left them; 100만원어치 uses the 12 months' dividends with line 1b under it. Round 3 (2026-12-31) found no blocker; its N2 (the recheck's crash logged as the step's) is fixed. **Open for later:** line 1a is not strictly true on 제이알글로벌리츠 and 코람코라이프인프라리츠 (Jack asked for a true line for each, 2026-12-31 update); on a DART-down run line 6c can rest on a day-old filing list (round 3 N1, left as it is); the old app rounds `dyt` with `toFixed` (6.35 → 6.3% there, 6.4% in 2.0), as on about 120 other stocks (round 3 N3). The REITs' full-year 실적 figures (line 4b) are a separate PR.

**Short fiscal periods, line 4c: every one-period figure hidden (branch `claude/kr-short-period-4c`, 2026-12-30, follow-up to #307; `fetch_data.py` (`KR_SHORT_CORP` · `KR_SHORT_FIN`; `kr_short_hide` drops the EPS and ROE receipts; `build_corp` blanks `op` · `ni`, leaves out `nio3` · `nio3Hyb` · `evE` · `evR` · `pcf`, sets `dcfReady` false and takes the 3-years-of-losses check out of `fl` and `flRan`, fired or not (#310 review S4), with a `!!` log line), `validate_data.py` (row renamed 「짧은 회계기간 실적 숨김 (perHide · perShort · 줄 4c · 경고만)」, `SHORT_CORP`, four more warning notes; still warning only), `src/repair.js` (`PER_SHORT_CORP` · `perShortHold`; `epsBase` bad and `epsInOf` without `epsInHeld` for a marked company), 2.0 (`company.js payoutShortOf` and `impliedGrowth` "short"; `cotabs.jsx` 실적 tab · 실적 자세히 · DCF · 계산 · ValueMore EV/P/CF rows · DivTab `co-payout-short`; `company.jsx` `shortTiles` · `tilesShown`; `compare.jsx oneShortLine`; `rules.js evalOp` short; `daily.jsx` once per holding and `shortLineIn` · `shortRuleOf`, `company.jsx summaryShortAt` and `why.jsx` once per screen for a holder (#310 review S1); `load.js` holds an older corp.json), old app (`src/corp.jsx` cards 02 · 04 · 05 and captions, `SHORT_COLS` + evE · pcf; `src/data.js corpPerShortHold`), line 4c in `src/copy/v2.js` and `src/fixnote.jsx`, tests added to `tests/test_kr_short_hide.py` and `tests/test_kr_short_hide_app.py`, `tests/smoke_v2.py scene_per_short` · `scene_per_short_held`, RUNBOOK § "Short fiscal periods: hidden one-period figures", approved-in-chat row `fix.perShort`).** Jack's answer 4 of 12-30, option b ("Line 4c replaces 4a everywhere on these stocks"): on the 20 marked REITs 영업이익, 순이익, the owners' profit, EV/EBITDA, EV/매출, P/CF, the reverse DCF, 직접 계산해 보기, 배당성향, the 영업이익 holding rule and the 3-years-of-losses check (fired or not: 2.0 counts it among the checks it could not run) are blank or left out too; 영업이익률, 부채비율, PBR, BPS, 유동비율, 자본잠식, 이자보상배율 and the dividend figures stay. Line 4c 「보고서 하나에 담긴 기간이 1년보다 짧은데 1년 치로 계산하고 있었어요. 고치는 동안 매출과 이익, 그리고 이 숫자로 계산하는 지표를 비워 두었어요.」 replaces 4a in every place, once per screen (also for a holder: 요약, 왜 움직였나 and an opened 포트폴리오 row), Korean only. Not merged yet (#307 is live; this PR goes to main next). **Next:** line 4b (the full-year figures from two reports, a later PR), then these stocks' figures come back; a possible small follow-up shows the latest 영업이익률 on 2.0's 실적 tab for them (its per-year margins are in the table that is left out).
**Small 무상증자 waiting line, Jack's answer 18, second line (branch `claude/v2-bonus-wait-line`, 2026-12-31, #316; `fetch_data.py` (new `kr_bonus_small_ex_ok` · `kr_bonus_small_ex_why` · `kr_bonus_small_self` · `kr_bonus_small_cal` · `kr_bonus_small_pend_keys` · `kr_bonus_small_ex` · `kr_bonus_small_ex_say` · `kr_bonus_small_x_fill`, constants `KR_BONUS_SMALL_X_MAX` = 6 · `KR_BONUS_SMALL_CAL_BACK` = 20 · `KR_BONUS_SMALL_CAL_AHEAD` = 20 · `KR_BONUS_SMALL_X_WHY`; `kr_bonus_scan` records each new decision's x, `kr_prev_bonus_small` · `kr_bonus_small_out` carry `ex`, `_kr_bonus_fields` names the candidates that wait unjudged (private `_smallWait`, popped before publishing), `_kr_splits_fields` re-reads missing ratios inside the 무상증자 cap, keeps only the waiting events' entries and sets the 권리락 days, `kr_splits_carry` logs the count), `src/v2/sdivwait.js` (new `readBonusWait`; `setSdivWait` · `sdivWaitFor` read both kinds, kind "bonus"; a 주식배당 and a 무상증자 waiting on one stock with the 배당락 on or before the 권리락: neither line), `src/v2/splitline.js` (`bonusWaitLine`), `src/v2/fixnote.jsx` (`SdivWaitNote` picks the line by kind, `data-kind`), `src/copy/v2.js` `rec.bonusWait`, the approved-table row (moved from "Approved but not shipped (Jack, 2026-12-30)"), new `tests/test_kr_bonus_small_wait.py` · `tests/test_v2_bonus_wait.py`, smoke_v2 `scene_bonus_wait`; no gate change):** wrong number 11. A small 무상증자 (DART decision, up to 0.12 new shares per share) waits like a 주식배당: from its 권리락 day the price is on the new count, but its `splits` row (bonus receipt) is published only after the listing; the decision waits in `splitsKr.bonus.small.dec` ([code, receipt, 신주배정기준일, 상장예정일], unchanged). The daily run now writes beside it `splitsKr.bonus.small.ex` = [[code, receipt, x or null, 권리락 day or null]], or [code, receipt, null, 권리락 day or null, why] when it wrote no ratio: x from the decision when the scan finds it, or, for a decision found before (the 12-31 file has three, none with ex), by reading the same filing once more (fricDecsn then pifricDecsn, the scan's own calls, at most 6 decisions a run, inside the 무상증자 cap); the 권리락 day by `kr_bonus_small_day` on the holiday table (null outside it). No ratio (loud, with why) when the filing's own numbers show the listed row will not publish by itself (review B1: treasury share τ outside 0 to 5%, 'tau', as 유한양행's yearly ×1.05 at τ 6.8%, or numbers that disagree, 'diff'), when DART answers without the decision ('nodoc', not asked again) or when the decision's cells cannot be read ('unread', asked again next run). After the listing the entry is kept only while the candidate waits unjudged for its DART check (`wait` or `late`); once the check judges it (published, held for a person, refused) or the lookup fails, the entry is dropped, even while the candidate stays in `splitsKr.bonus.pend`. 'rc' and a listing date that differs from the filing can only be known after the listing: such a line shows until the listing and goes with the first run that judges it. Every run logs one count line (「한국 무상증자 (작은 · 기다리는 사건)」: decisions waiting, pending candidates, how many have x, the day, both; loud when any lacks one). 2.0 shows `rec.bonusWait` in every place `rec.sdivWait` shows (#314), under the same rules read for a 무상증자: `bonus.on` on; an ex entry with both numbers (no entry, or a null, means no line, said in the console); priced on the 권리락 day or later; this 무상증자 not counted yet (a stored split or a data.json row of ratio round(1 + x, 7) within 10 days, marked by its receipt, or unmarked on the day); no other data.json row or published 주식배당 of the stock on the day or after, the day not inside a published 주식배당's window; not left out (`spHeld`: 고려제강 002240 stays out, on the hold list); at least one whole new share by sdiv.js `sdivAdds` on a trial copy with the row added; no 주식배당 of the stock waiting with its 배당락 on or before the 권리락, or before a waiting decision's 신주배정기준일 even without its ex entry (then neither line shows, #314's included, since one of the two rows may be held back and the data cannot tell which; it can also hide a line that would have been true: review S1 and round 2, a fact for Jack). Offline on the 12-31 publish: 권리락 days 024850 → 12-17, 348210 → 12-30, 002240 → 12-29 (on hold); the three ratios are read by the first daily run after the merge (3 calls, at most 6), so the line appears from that publish. **Next:** review round 2 and the dry run on the final head, then the merge; after the first run, check the count line says 둘 다 있는 것 for HLB이노베이션 and 넥스틴 (or names why not), and the line on a real holding.

**주식배당 waiting line, Jack's answer 18 (branch `claude/v2-sdiv-wait-line`, 2026-12-31, #314; new `src/v2/sdivwait.js` (`readSdivWait` · `setSdivWait` · `sdivWaitFor`), `src/v2/load.js` (calls `setSdivWait` beside `setNofile`), `src/v2/splitline.js` (`sdivWaitLine`), `src/v2/fixnote.jsx` (`SdivWaitNote`, `sdiv-wait`), `home2.jsx` · `portfolio.jsx` · `pfview.jsx` · `company.jsx` · `records.jsx` · `why.jsx`, `src/copy/v2.js` `rec.sdivWait`, new `tests/test_v2_sdiv_wait.py`, smoke_v2 `scene_sdiv_wait`; no pipeline, gate or data change):** wrong number 9. Between a 주식배당's 배당락 and the listing of its new shares (after the shareholders' meeting) the daily run keeps the decided event in data.json `splitsKr.sdiv.dec` and publishes its `splits` row only after the listing, so a holding bought before the 배당락 counts its old shares at the price that already shows the 주식배당. Such a holding now shows 「{date}부터 주가에는 주식배당(1주당 {x}주)이 미리 반영됐어요. 새 주식은 주주총회를 거쳐 상장되면 주식 수에 넣을게요.」 under its numbers (홈 가진 종목, 포트폴리오 both kinds and a row sold out after the 배당락, the company page's 내 포트폴리오 rows, the 기록 sheet, and once on 왜 움직였나 beside the weight), only when: the file's `sdiv.on` and `sdiv.exact` are both on; the stock is Korean and priced on the 배당락 day or later; the portfolio has not counted this very event (the same 주식배당 stored or published, or the same event as a split of ratio 1 + x; another split, 무상증자 or 주식배당 nearby does not count it); no other data.json row of the stock is dated on or after the 배당락 (the daily run would hold this one back: 'dup' or 'near'); the holding is not left out for an unconfirmed split; and its own records held shares before the 배당락 and get at least one whole new share. Not on 점검 (it shows a 가진 종목 넣기 portfolio before it is saved, made on or after the 배당락, so never true there) nor on 종목 바꾸기 / 빼기 (share count only, which is what the brokerage holds until the listing). Decisions for Jack in the 12-31 report: no line for a holding whose part is under one share (the second sentence would not be true); the 무상증자 version is not built (the small 무상증자 decisions in `splitsKr.bonus.small.dec` carry no ratio and no 권리락 day; HLB이노베이션 and 넥스틴 wait that way on the 12-31 publish), approved and parked under "Approved but not shipped (Jack, 2026-12-30)". Next: if Jack wants the 무상증자 line, the daily run adds the ratio and the 권리락 day to `bonus.small.dec` first (a pipeline PR), then the app reads them as it reads `sdiv.dec`.

**Question 5's lines, 5-1 to 5-5 (branch `claude/q5-lines`, 2026-12-31, #313; `src/fixnote.jsx` (new `FIX_NEG_EQ_DEBT` · `NegEqDebtLine` · `negEqDebtRow`, `FIX_AVG_OUT` · `FIX_AVG_OUT_ALL` · `avgOut` · `avgOutText` · `AvgOutLine`), `src/detail.jsx` (StockRow, MetricsPanel, FactorTiltCard; MetricsPanel exported for tests), `src/copy/v2.js` (`build.s1.blanks` changed; new `rank.line.stableOut` · `rank.line.stableOutUs`), `src/v2/ranks.js` (new `stableOutCount`), `src/v2/rank.jsx`, `src/v2/report.jsx` (ByStock: line 10b `rpt-debt-negeq`, the cell's label), approved-table rows, new `tests/test_q5_lines.py`, one smoke edit (`tests/smoke_v2.py` rank_check_list expects the 5-4 line on the 재무 안정 list; new helper `rank_stable_out`); baepsae.html, app.html, app-preview.html and styleguide.html rebuilt; no pipeline, gate or threshold change):** Jack's answers to the 12-30 evening update, question 5 ("lines below. You can also use 10b in the 종목별로 보면 cell for DVA's 재무 안정."), each line only where it is true. 5-1: the old app's 종목 고르기, under an opened US company with the negEq mark whose 부채비율 tile reads "–" (Korean screen, not 간단). 5-2: 점검 · 종목별로 보면, once under the legend when a holding's 재무 안정 cell is "–" because its equity is below zero (company.js usDebtNegEqOf); those cells no longer count for the dash line and read 10b as their screen-reader label (the note is hidden from screen readers, so it is heard once). 5-3: 포트폴리오 만들기's left-out count (engine.screen blanks: no data or a figure 뱁새 does not calculate). 5-4: 종목 순위 · 기준별 · 재무 안정, a second line under the list's line when it shows rows; {n} = companies of the base left out as financial or with no debt figure, the listings of one company once, none ranked through another share class (answer 12). 5-5: the old app's 가중 PER (short-period companies) and 팩터 성향 가치 · 퀄리티 (US companies whose equity is below zero; 퀄리티 also short-period companies), under each average that leaves them out; once below the bars without 「이 지표를」 only when every bar shown leaves out the same holdings (규모 and 모멘텀 never leave anyone out, so with them shown it is a line per bar: review B1); names are the old app's own with Yahoo's cut-off tail trimmed in code (`avgOutName`: an unclosed bracket, trailing commas and spaces). Left alone, facts for Jack: Korean companies whose 자본총계 is below zero (their 부채비율 is liabilities over total equity, not the owners' share; 8 in corp.json on 12-31, none over the trading-value floor), the averages' other left-out reasons (loss makers, missing data, KR PER blanked by other checks), 포트폴리오 전체로 보면's 재무 안정 average (it leaves DVA out with no "–"), 종목별로 보면's 수익성 "–" for the same companies (ROE blanked by #289; it still gets the general dash line, though Jack's `co.tiles.roePbrNeg` would say why, if he agrees to the placement), and names that keep a comma or bracket of their own (Cytokinetics, Incorporated · Clorox Company (The)). The fresh-eyes review found one blocker (the combined 5-5 line below all four bars) and two should-fixes; fixed in the same PR. **Next:** the merge checks, then the live check on the first publish after the merge.

**Statement kind changed: companies stuck on an older quarter are named and marked; the separate-statement fix is built but OFF (branch `claude/kr-quarter-other-kind`, 2026-12-31, #311; `fetch_data.py` (new `KR_Q_OTHER_KIND` = False · `KR_Q_OTHER_PER_RUN` = 100 · `KR_Q_BASE_KEYS` · `kr_q_nondec` · `kr_q_nondec_read` · `dart_q_other` · `fin_q_base` · `q_other_apply` · `dart_q_other_ttm` · `q_market` · `q_lag_key` · `q_lag_note` · `q_lag_line` · `q_other_line` · `Q_LAG_KO` · `Q_ASK_KO` · `Q_LAG_QUIET` · `Q_LAG_SHOW` = 20 · `Q_LAG_ORDER` · `Q_LAG_MARK`; `dart_financials(kinds=)`; `dart_late_want(other=)`; `enrich_with_dart(nondec=)`, which `main` feeds through `client.q_nondec` / `client.q_nondec_why` from the previous data.json's `divCheck.per.ends`; `eps_source` · `bps_source` · `annual_only` · `icr_inputs` · `imp_equity` · `unit_check` · `fill_multiples` · `build_corp` read `fsQ` / `fyQ`, which only the switch writes), new `tests/test_kr_quarter_other_kind.py`; no screen, wording, gate or threshold change):** wrong number 10 (the 12-30 diagnosis): 9 December year-end companies (경동도시가스, 디바이스, 인지소프트, KT나스미디어, 동국S&C, 지엘팜텍, 코셈, 세종메디칼, 에스에스알) lost their subsidiaries, so DART has only separate statements for their 2026 반기/3분기; the run kept asking the consolidated kind of their 2025 사업보고서 and silently fell back to 1Q or 2Q (세종메디칼's 유동비율 warning 56% comes from 1Q; its 3Q separate balance sheet gives 332%). **Live after merge (always on):** one log line 「최신 분기가 시장 분기(…)보다 앞선 회사: n곳 (…)」 names each lagging company with its reason, every count complete and at most 20 names per reason (「외 n곳」; loud `!!` unless the only reason is `fy`, the non-December year-end, which the line doesn't check: 「… 늦었는지 따지지 않아요 · 확인 필요」, because the 12-30 diagnosis found 6 REITs stale for that reason), and corp.json rows get `bqLag` (e.g. "2026.3Q") and `bqLagWhy` (`fs` · `fsTtm` · `prev` · `ttm`, the log's words) where DART has a newer quarter report the numbers don't use, for the app's line 5 later. To know whether the separate report exists, the run asks DART for it once per lagging company (only after the quarter's daily re-ask window has ended, at most 100 a run, the usual 7-day retry, and not on a day already over `DART_LATE_DAY_STOP` = 10,000 calls: 「다른 재무제표 묻기(분기 · 별도)를 쉬었어요」), so the late-window plan and every published number stay as on main (14-run replay on one kept cache: equal every day except `bqLag` / `bqLagWhy`). The company's numbers are stored before its reason is worked out; an error there is logged as 「최신 분기 까닭을 따지다 오류: n곳」 (reason `err`) and the company keeps its numbers. The DART step logs 「· 12월 결산이 아닌 회사 n곳 (직전 발행본 divCheck.per.ends)」 (65 on 12-30), loud when the list can't be used. Expected on the 12-30 data: about 97 names (32 `fy`, 9 `fs`, 쿼드메디슨 `prev`, 금양 `nofile`, 52 December companies on 연간만 whose reason depends on DART's stored answers), 10 to about 62 `bqLag` rows. **Built, OFF:** `KR_Q_OTHER_KIND = True` builds the whole TTM from separate statements (separate 2025 annual + separate 2026 YTD − separate 2025 YTD), takes the quarter balance sheet and `bq` from it, marks the row `fsQ: "OFS"`, logs 「분기 연결→별도 전환: n곳」 and asks the separate quarter in the daily re-ask window too; ROE and the 3-year figures stay on the consolidated 사업보고서. Simulated on the 12-30 publish with real DART replies: 8 of the 9 move to 2026.3Q (세종메디칼 EPS −16 → 83, PER – → 5.0, 유동비율 warning gone, 332%); KT나스미디어 can't (DART has no separate 2025 사업보고서) and stays on 1Q; 쿼드메디슨 (cause ii: no consolidated 2025 3Q) stays on 2Q either way. **Next:** check the first DART-on publish's line and marks; turning the switch on needs Jack's yes and the design chat's line for the switched companies (the screen must say the quarter numbers are the company's own statements while ROE and 3-year figures are the 2025 consolidated report); the app must also read `fsQ` (epsIn `b: "s"` with `fs` CFS) before the switch goes on. Before switch-on, also the review's L1–L5 (a normal company switched for a week while its consolidated quarter is late; the late-window `other` ask too wide; the app reading `fsQ`; 089600 asked weekly forever; `unit_check` with `fsQ` not fully traced).

**Naver daily-price request size capped at 3,000 days (branch `claude/naver-count-3000`, 2026-12-31, #312; `fetch_data.py` (new `naver_fchart_count`, `_naver_fchart_reader`, `fdr_naver_cap`, `fdr_naver_cap_note`; `kr_fund_series` and `fetch_korea` call `fdr_naver_cap()` after importing FinanceDataReader); `tests/test_naver_fchart_cap.py` (added)).** On the evening of 2026-12-30 KST Naver's chart address (`fchart.stock.naver.com/sise.nhn`) started answering HTTP 403 to any `count` above 3,000; FinanceDataReader 0.9.202 always asks for 6,000, so `fdr.DataReader("005930")` and every other Korean stock or ETF series came back empty (dry run 52768704702: 「한국 시세 완료: 0 / 2,500개 · 빠짐 {'오류 KeyError': 2500}」, then 「받아온 종목이 너무 적습니다」). The library's Naver reader is now swapped, once per run, for one that gives the same result (same address, columns and date cut) but asks for weekdays from the start date to today + 30 bars, at most 3,000 (about 840 for the 3-year series). A refusal now raises with its HTTP status; a start so early that 3,000 bars don't reach it is counted loudly under 「한국 시세 완료」. The KOSPI index (KRX source), already_published.py and validate_data.py (count 30 and 60) were not affected. Next: if Naver tightens the limit again, lower `NAVER_FCHART_MAX`; if the library is upgraded, check that `FinanceDataReader.naver.data._naver_data_reader` still exists (the swap logs a loud line if it does not).

**Short fiscal periods: PER, EPS, ROE and 매출 hidden (branch `claude/kr-short-period-hide`, 2026-12-30, #307; `fetch_data.py` (new `kr_short_hide`, `KR_SHORT_DATA`; `main` calls it right after `apply_div_basis`; `build_corp` blanks `rev` and copies `perShort`; data.json `perHide`; UNITS `perShort` · `perHide`), `validate_data.py` (new warning-only row 「짧은 회계기간 실적 숨김 (perHide · perShort · 줄 4a · 경고만)」, `check_per_short`, `SHORT_DATA`), `src/repair.js` (`perShort` · `epsInOf` · `perShortNeeded`), 2.0 (`fix.js perShortFor` · `PER_SHORT_CARDS` · `perShortRowsBlank`, line 4a in cotabs · company · pick · compare · rules/daily), old app (`src/fixnote.jsx FIX_PER_SHORT` · `PerShortListLine` · `epsLoadedKind`, `src/corp.jsx`, `src/detail.jsx StockRow`, `src/data.js mergeStocks`), new tests `tests/test_kr_short_hide.py` and `tests/test_kr_short_hide_app.py`, RUNBOOK § "Short fiscal periods: hidden PER, EPS, ROE and 매출").** Jack's answer 4 of 12-30, option a: hide now with line 4a 「보고서 하나에 담긴 기간이 1년보다 짧은데 1년 치로 계산하고 있었어요. 고치는 동안 매출과 PER, EPS, ROE를 비워 두었어요.」, by #287's rule (divCheck.per T, no hand list). Live after the merge: on the first daily run, the 20 caught REITs lose PER, EPS, ROE, 매출 (three years), 매출 증가율 and the 수익성 score, before the scores (other stocks' 수익성 scores re-rank without them); 이엠티 has nothing to blank and stays. The EPS receipt is kept aside (`epsInHeld`) so 영업이익, 순이익, EV/매출, P/CF, the reverse DCF and 2.0's 배당성향 are unchanged for now; they are also one-period figures (listed in #307). **Next:** line 4b, adding up 12 months of reports for the full-year figures (Jack: "Add up 12 months later with line 4b"); first, the line 4c follow-up (Jack, 12-30 evening, answer 4 option b): hide the other one-period figures (영업이익, 순이익, their growth, EV/매출, P/CF, EV/EBITDA, the reverse DCF, 배당성향 and its 「배당금이 순이익보다 많아」 line, anything comparing one period's figure with a price, a balance sheet or a year; keep 영업이익률 and 부채비율), line 4c replacing 4a on these stocks everywhere, with the full hidden/kept list and reasons for Jack.

**Live, with Jack's yes of 2026-12-30 evening (category 2: it loosens a publish check): the old app's maker-name screen check leaves out that day's insider-name cells (branch `claude/smoke-gone-insider-names`, 2026-12-30, #306; `tests/smoke_app.py` (`about_footer`, new `insider_name_cells` · `_TEXT_WITHOUT_CELLS_JS` · `DATA_NAME_CELLS`), new `tests/test_smoke_gone_names.py`, an invisible `data-insider-name` marker on the old app's insider-name cell in `src/disc.jsx` and `src/corp.jsx` (`baepsae.html` rebuilt); no pipeline, wording or 2.0 change):** on 12-30 엠플러스 (259630) 전무 이성진 filed an insider report; the old app's 공시·수급 tab lists it as 「이성진 · 전무」 and smoke_app's `GONE` check (no maker line on old-app pages, Jack 11-03) fails on it, which stops the daily publish while the filing is among the tab's newest 40. With this change the check hides, just for its own reading, only the marked cells on screen whose text (spaces collapsed) equals a `disc.json` insider row's 「{nm} · {pos}」 (or 「{nm}」) where nm holds a `GONE` word, reads the page again, and logs which cells; the name anywhere unmarked (a footer, a credit line) still fails (review round 1, B1). Next (Jack, 12-30 evening): right after the merge, one test run on `main` with data that holds the 엠플러스 filing; later, a read-only list of other screen checks that search a whole page for a word a real filing, company name or person's name could contain (e.g. 추천), changing nothing. Any change to what this check accepts needs Jack's yes again.

**The 후보 receipt's report-year label is off (branch `claude/pick-receipt-label-off`, 2026-12-30, #305; `src/v2/pick.jsx` (Receipts), `tests/smoke_v2.py` (one scene line), app.html and app-preview.html rebuilt; no pipeline, gate or wording change):** Jack's 12-30 answer 5b ("If line 5 can be live at the next publish, replace the old label. If not, take the old label off first."). 포트폴리오 만들기's 후보 receipt ended with 「{year}년 사업보고서 기준」 under PBR, ROE and the other rows; true for ROE, false for PBR (the latest quarter's equity) on 2,267 of 2,326 Korean stocks (wrong number 6, found 12-23). Line 5 (「PER과 EPS는 최근 4개 분기 이익, ROE는 {2025}년 사업보고서, PBR은 {2026}년 {3}분기 말 순자산으로 계산했어요.」, Jack 12-30) replaces it in a later change, with the old app's 투자지표 subtitle and the other places question 5 listed. Not changed, and a yes/no for Jack: the 주의할 점 box above the receipt keeps its own 「{year}년 사업보고서 기준」 line. It is true for the annual-report warnings but also sits under the PBR and volatility lines (on 12-29 data: 1,299 Korean stocks show the box's label, 335 of them with the PBR line and 280 with the volatility line, 현대차 among them; #305's review). Next: line 5 everywhere PER, EPS, ROE and PBR appear together (Korean stocks), each stock's own quarter.

**Korean one-day change against KRX's base price on reset days with a known share-count event (branch `claude/kr-d1-base`, 2026-12-30, #303; `fetch_data.py` (new `kr_d1_reset` · `kr_d1_reset_plan` · `kr_d1_reset_cal` · `kr_d1_reset_known` · `kr_d1_reset_apply` · `kr_d1_reset_note` · `kr_d1_reset_main` · `d1_reset_undo` · `d1_reset_rows` · `d1_reset_final` · `d1_reset_publish`, constants `D1_RESET_MAX` = 100 · `D1_RESET_KINDS` · `D1_RESET_RATIO_TOL` = 0.01 · `D1_RESET_KEPT_KO` · `D1_RESET_LOUD` · `D1_RESET_EX` · `D1_RESET_V`, the gate's `MUST` imported as `GATE_MUST`; `fetch_korea` proposes right after `kr_d1_split` into `meta["_d1Reset"]` (not written); `main` applies after the Korean split steps, before the payload, and `d1_reset_publish` writes `payload["d1Reset"]` before `d1Blank` is counted; `c1w_pub_rows` reads the record; UNITS `d1` · `d1Why` · `d1Reset`), new `tests/test_kr_d1_reset.py` and `tests/fixtures/d1_reset/`).** Found 12-30: on the 12-29 publish ten stocks had a false one-day drop because `d1` was close ÷ previous close − 1 on a day KRX reset the base price (nine 주식배당 and 고려제강's small 무상증자), e.g. 094170 −7.29% where KRX says +1.77%. Now, on days the run uses the previous trading day's final file (`ok_prev`), a traded stock whose link 'breaks' by the c1w rule (`kr_ref_links`: today's Close − Changes more than 1원 from yesterday's official close) gets `d1` = (close − base) ÷ base with KRX's rounding (`kr_change_ratio`) only if the run knows a share-count event for it that day (`kr_d1_reset_known`): a `splits` row dated that day of type split / merge / bonus / sdiv, a `splitsKr.sdiv.dec` row with that ex-date (its prices within 1원), or a `splitsKr.bonus.small.dec` row whose 신주배정기준일 gives that 권리락 day (`kr_bonus_small_day`), and only if the value is within 0.01 of that row's ChagesRatio. The base is single-source (the official close's own row); the 1원 and ChagesRatio checks are same-file consistency checks. The gate's must-haves always keep main's value (`must`; changing that needs Jack's yes on 「필수 종목 d1 (야후)」). Everything else keeps the old value and is named in the log by reason (`none` rights issues, large 무상증자 on the 권리락 day, unexplained · `pref` 우선주 of an event company · `reduce` 감자 · `kind` · `pb` · `ratio` · `wait` DART-unconfirmed 주식배당 · `hol` · `src` records missing · `row` · `gone`; loud for all but none / pref / gone). Explained stocks beyond ±30% of the base are blank `range` (0 times in December); unreadable bases or more than 100 resets keep the old value (loud); any error puts every changed value back. Closes, `c1w`, series, splits rows, the hold list and the gate are unchanged. `d1Reset` rows hold only applied, published stocks, with the old value for the c1w rescue; an applied stock that drops out of the record gets its old value back. Replays: 12-29 → exactly the 10; 11-30 → 12-29 with each day's published records → 15 of 22 resets change (each equal to ChagesRatio, 0 shown numbers blanked, every other stock identical to main), 7 keep the old value (293580 and 038060 감자; 032580, 290740, 114810 and 192440 on days the 주식배당 / small-무상증자 records were not live; 014130 awaiting DART). Known side effect (RUNBOOK): on a 주식배당 ex-date before the new shares are counted, the 2.0 portfolio's 오늘 amount (value − value ÷ (1 + d1), `src/v2/dayshare.js`) shows +N × 320원 for 094170 while its 평가금액 fell N × 1,450원. Next: after merge, the next publish's log line 「한국 d1 (전일 대비): …」 and that data's `d1Reset`.

**The owners'-profit cap holds back only new catches (branch `claude/nio-cap-keep-known`, 2026-12-29, #302; `fetch_data.py` (`nio_guard(px=, hol=)`: on a capped or wide-capped run each company's years to blank, `h["idx"]`, are the hand list's and the already-known ones (`kys`), `kept` on capped runs, `wide.held` = only new years held, `knownCarry` on capped records, the loud 「한도에 걸려 새로 걸린 …」 line; `nio_known(prev, px, hol)` adds a capped record's `knownCarry` and reads an error record's; new `nio_carry_age` · `nio_carry_read` · `nio_carry_make`, `NIO_CARRY_KEY`, `NIO_CARRY_MAX_DAYS` = 5; main passes `px_date` and `hol` and its except path writes `knownCarry`; UNITS `nioChk`), new `tests/test_nio_cap_keep.py` (frozen copy of main's `nio_known` · `nio_guard` as the reference), `validate_data.py` (wording of the 「지배주주 순이익 검사」 row's two cap warnings only: same records, still warnings), two source-string edits and one stricter assertion in `tests/test_nio_guard.py` · `tests/test_nio_hand.py`, the wide-cap warning string in `tests/test_nio_wide.py`, RUNBOOK; no screen or user-facing wording change, no gate verdict change; live from the first DART-on run after the merge).** A review on 12-29 found that a run with more than 25 new #262 catches (`NIO_CHK_MAX`) blanked only the hand list's years, putting every company blanked the day before back on screen with its wrong filed figure, and that its record (bad = the hand list only), like an errored run's (`err`), made every old catch 'new' the next day, so the cap stayed on until the code changed. Today 16 companies are caught by the #262 rules and the wider search will add about 20–30, so the latch became reachable. Now a capped run blanks every year already known from the last record exactly as a normal day (E1 / blank / E2, `nioMin`, must-have `kept`, separate statements not blanked) plus the hand list, and holds back only new catches (named, `!!`, as before); a wide-capped run holds back only the wider check's new years (`wide.held`, which the next run still counts as new). Records: a capped one carries `knownCarry {v, known}` (known years still caught, separate-statement and must-have years included, plus what it blanked, minus held years); an errored run copies the last record's known set into `knownCarry {v, d (its pxDate), hops, known}`, used by the next run only within 5 KR trading days of `d` (holiday table), with a loud line giving its age, else treated as no record (loud). Unchanged: `NIO_CHK_MAX` · `NIO_WIDE_MAX` · `NIO_CHK_NCI_MAX`, the rule for counting (`n_cap` / `n_wide` count companies not in the last good record), every existing record field's meaning, every gate verdict. What does change: a capped or errored day no longer wipes that record, so the day after one counts against the list from before it (for an error, only within 5 trading days) and the limit no longer stays tripped by itself (it still can with no usable earlier list: no record, an errored record without a carry, a carry older than 5 trading days; RUNBOOK says what to do). On a day the branch itself caps, every extra blanked year was already known, and every company's blanked years always include main's. **One part is looser and waits for Jack's yes:** after a bad day, up to 25 new catches (counted against the last good list) are blanked the usual way, where main held back every new catch until the code changed. Evidence: a property test (600 one-day cases and 40 ten-day sequences with capped and error days) shows every day's blanking a superset of main's code that adds only already-known years on capped days, and days after a normal day under the limit identical to main's; offline replay of the 12-28 publish (217 stocks with saved statements, prev record of 12-24): main and branch give the same record, figures and corp.json (not capped); with 26 injected new catches main blanks only 080160 · 347860 (24 companies' wrong figures back on screen), the branch keeps all 26 blanked as on 12-28 and holds back the 29 new ones (the 26 injected and 3 that only the older saved statements catch). The gate's two cap warnings now say so (「… 검사가 새로 잡은 해는 비우지 않았어요 (오류 없이 검사한 마지막 발행본까지 걸린 해 · 손 목록의 해만 비웠어요)」, 「… 그 검사로만 새로 잡은 해는 비우지 않았어요 (오류 없이 검사한 마지막 발행본까지 걸린 해는 비웠어요 · …)」, that part only when blanking is on); the logs name the publish the list came from after an errored run; when the cap trips but nothing new is held back, the summary line (「… 이미 걸려 있던 m곳은 계속 비웠어요」) says that instead of an empty list. **Next:** Jack's yes/no on the looser part before the merge; then nothing to watch on a normal day (no capped run so far); on the first capped day, check that the 「한도에 걸려 새로 걸린」 line's m equals the previous publish's blanked companies still caught.

**US companies with no debt show 차입금 비율 0% (branch `claude/us-zero-debt`, 2026-12-29, #300; `fetch_data.py` (new `us_debt_zero_fill` · `us_debt_zero_fill_line`; `fetch_us` passes `_usDebtZero`, not written to the file; `usYNoDebt.zeroPct`), `src/data.js` (`oldDebt`), new `tests/test_us_zero_debt.py`).** The #291 follow-up told to Jack on 12-24: Yahoo omits debtToEquity when totalDebt is 0, so ANET · GTLB · IMVT · ISRG · SLAB · SYRE · UTHR showed "–". The run now writes debt 0.0 at the end of main, after the size step attaches qeq, only for non-financial US company shares (by industry group or sector) with totalDebt exactly 0 and qeq above 0; equity at or below 0 or unknown stays blank and is counted (non-dollar statements counted apart, not loud). Review guards: a company with a debt figure above 0 in the previous publish is not written that day (loud), and if more than `US_DEBT_ZERO_MAX` = 20 qualify none is written (loud), so a Yahoo glitch cannot top the 재무 안정 list with false zeros. 2.0 shows the rank (8-card sheet, 재무 안정 card: 상위 1%) and 0% (후보 고르기 receipts, 종목 순위 「차입금비율 0.0%」); the old app keeps "–" for a US 0 (`oldDebt` in `src/data.js`), because it labels the figure 부채비율 (total liabilities ÷ equity). No new wording. Next: 12-30 publish ranks the seven (ANET's 8-card sheet: 상위 1%); Jack's 14 open questions (12-29 morning update); test 02's original-version re-read and 증자(감자) 현황 (12-29 window); the wider owners'-profit check after test 02's last DART day.

**Jack's answers of 12-15 (design chat, relayed by Jack; every Korean line in it approved verbatim):** yes as recommended to 1 (#224's
removal test edits: only that stock's tests, each named under 안전 규칙 변경), 3 (#235), 6 (156100 2020 off the left-out list), 9 (say-why
a–k), 11, 14 (#254) and 15 (c: a line per tile only). With a condition or a line: 2 (split checks stay at 50 calls a run: at 75 a broken
DART reader would stop nearly every publish (23 of 23 simulated runs) instead of 8 of 37, so 75 itself makes a stop likelier; #239 closed),
5 (new left-out line), 7 (#244: three skips with lines), 10 (#249: if the 배당 tab's old line only becomes less precise, the follow-up merges
before Wed 12-16 21:00 KST), 17, 18c and 19 (negative-equity PBR line), 20 (주식배당: whole shares only, two lines; switch on once built).
Facts or wording first: 4 (나노 2018), 12 (ETF risk line: take the wrong line off now; answered 12-16 evening with two lines, shipped in #264), 13, 16 (#255: before → after to Jack), 18a/b.
v17.6 3c (lock `main`) waits for Jack's clicks: the session's GitHub access refused to create the ruleset (2026-12-15).

**Three more known-wrong owners' profit companies on the hand list (branch `claude/nio-hand-three`, 2026-12-18, #283; `data/nio_known_wrong.csv` +5 rows and a dated comment, new `tests/test_nio_hand_three.py` + fixture `tests/fixtures/dart_nio_hand_three.json`; no code, threshold, gate or wording change; live from the first DART-on publish after the merge; 멕아이씨에스's blank is Jack's 12-30 answer 2, "Option a. Keep the 2% rule."):** Jack's rule of 12-16 evening ("Don't wait for the wider check to deal with the ones already found … take the known-wrong figures that #262 won't catch off the screen by name, with those same lines"). While building #278, a replay with the filings' full lines found three companies the daily run can't see: their DART cache entries were saved without the 3-year evidence (nioEv) and their cached values don't look suspicious, so neither re-read rule (nio1, nio3) fetches them again. Checked against DART on 12-18 (8 calls: the three 2025 사업보고서, same receipts and values as the saved copies, plus the earlier reports): in every one of these years the owners' (and minority) profit lines add up to total comprehensive income to the won, not to the profit. 058110 멕아이씨에스 (2025 report 20260317000499): owners + minority − profit = −9.9억 (2023, 6.1%), −0.9억 (2024), −0.5억 (2025, 2.0%); right value = profit − minority line (−161.2, −101.7, −25.3억; the 2023 EPS of −1,029원 points the same way: about 15.7M shares on −161.2억, as in 2024–2025, against 16.6M on the listed −171.1억); its 2024 report (as amended 2026-03-16) has the same lines. 348340 뉴로메카 2024 (20260319000890): −166.7 shown, −167.5 right (no minority that year; its 2024 report has the same error; 2023 is off by 0.07억, inside the rounding tolerance, not listed). 360350 코셈 2023 (20260320001122): 16.0 shown, 16.8 right (its own 2023 report was separate-only: profit 16.8억, CI 16.0억). No hybrid capital and no discontinued operations in any of them. Paths (the list's rows take #262's own path): 멕아이씨에스 2025 → the blank line (its minority part is not under 2%: 2.96% = last year-end minority 0.8억 ÷ 27.0억 once its evidence is read; "can't measure" before), so EPS 185 · PER 7.7 · ROE −7.1 go blank with 「공시된 지배주주 순이익이 다른 재무 숫자와 맞지 않아 PER·EPS·ROE를 비워 두었어요.」 (5 places on its 2.0 page; PBR stays; no cash dividend, so no 배당성향 line); its 2023 and 2024 are blanked with it (no E2 line: the blank line covers the cards). 코셈 2023 (two years back): its 주가는 무엇으로 움직였나 card shows 「2023년 지배주주 순이익은 공시된 숫자끼리 맞지 않아 비워 두었어요.」 instead of 「적자인 해가 있어서 …」 (HEM파마's shape, as #262 pinned). 뉴로메카 2024 (one year back) is on no screen. Offline replay of the step on the 12-18 publish (pxDate 12-17), main's 4-row list vs the branch's 9 rows, three evidence states (as the live run had it; plus 멕아이씨에스 re-read; every statement with evidence) × three previous records: exactly those 5 years in those 3 companies are added (26 → 29 companies, 51 → 56 years), nothing else changes, no cap. The list's 멕아이씨에스 2025 row makes the next DART-on run read its 2025 report again (nio2, 1 statement), after which #262's sum check catches its three years itself (`self`, same years and line); 뉴로메카 and 코셈 stay `hand` (older-year rows trigger no re-read) until their reports are read again for another reason. **Next:** after the first DART-on publish with it, the hand line must read 「목록 9줄 → 비움 9건 (E1 1 · 비움 1 · E2 7) · 그중 검사가 스스로 잡은 줄 6」 (3 if the nio2 re-read failed), 「지배주주 순이익을 비운 회사」 29 companies and 56 years (plus any new filings), nioChk.na with 058110; this replaces #278's expected 4-row line if both land in the same publish. Open 058110 (PER · EPS · ROE blank with the line), 360350 → 실적 (the 2023 line) and 348340 (unchanged). If the list's rows go stale (a corrected filing or the March 2027 report), the run says '!!' and the gate warns, as for the other rows.

**US companies with equity below zero: no ROE and no PBR, with Jack's lines (branch `claude/us-negeq-roe-pbr`, 2026-12-23, #289; `fetch_data.py` (us_neg_eq_blank · us_neg_eq_line · us_neg_eq_step, run at the end of `main` right after `us_size_step`, before data.json is written again; record `usNegEq`; UNITS), `validate_data.py` (new warning-only row `check_us_neg_eq` and the shared definition `us_neg_eq_of`), `src/copy/v2.js` (two keys for approved lines), `src/v2/company.js` (usNegEqOf · roePbrNegOf; pbrNegOf's US branch), company.jsx, cotabs.jsx, pick.jsx, compare.jsx, rules.js, daily.jsx, new `tests/test_us_neg_eq.py` (added) and `tests/test_say_why_h1.py` (three tests now accept the 12-16 line on US pages; Jack's yes came on 12-30, answer 1), RUNBOOK section, `docs/tasks/v18.3-approved-in-chat.md` (both lines get keys); live in the app once merged and deployed, in the data from the first publish after the merge):** Jack, 12-23: "If equity is below 0, ROE should be blank with a reason, the same as the US case in question 8." The daily run blanks `roe` and `pbr` (and `pbrZero`) on a US company share whose latest-quarter equity `qeq` is below 0 and whose Yahoo PBR is not above 0, and ranks the US factor scores again; on the 12-22 data that is ROE on COKE, DVA, FDXF, HALO, IT and LVS, PBR on none (45 companies below 0 of 729 with `qeq`). A row with a PBR above 0 is left alone and named in the log, the record (`kept`) and the gate row: Yahoo's quarterly `qeq` can be a quarter old (#289 review B1: HPQ −92M at 07-31, its 10-K +527M at 10-31, PBR 53.59 right). If the step stops partway it puts every field it may change back, logs `!!`, and the file is written as it was. 2.0 shows 「주주 몫의 순자산이 마이너스라 ROE와 PBR을 계산하지 않았어요.」 (12-16, now `co.tiles.roePbrNeg`) where both are blank, once per place (요약 가치 tile, 가치 tab, US 실적 tab, 가치 자세히, 후보 receipt, 비교's PBR cell), never with `co.tiles.pbrNeg`, which stays where only the PBR is blank; a held US stock's ROE rule shows 「자기자본이 마이너스라 ROE를 계산하지 못했어요. 확인이 필요해요.」 (12-23 Q8, `daily.negEqRoe`) instead of 「ROE 자료를 받지 못해 …」 only where `qeq` is below 0 and there is no PBR above 0. The gate's new row warns (never fails) on the file now on the site (8 cells on the 12-30 file: seven ROE and DVA's 차입금 비율) until the first publish after the merge. **Jack's 12-30 answer 1** ("Yes to all of it, including DVA's debt ratio and the old app's 45 pages. Use line 10b below for the debt ratio, so DVA never shows a bare "–"."), same PR: the daily run also blanks `debt` (차입금 비율, Yahoo debtToEquity) on those rows (`validate_data.US_NEG_EQ_ALSO`, `us_neg_eq_blank`; record `usNegEq.debt` and the log part 「차입금 비율 비움 n (tickers)」 only when one is blanked; restored on a stop; not a factor-score input, so no re-rank for it); the gate row, renamed 「미국 자본이 0 밑인 회사에 ROE · PBR · 차입금 비율 없음 (data.json · 경고만)」, also names a debt left (still warning only). 2.0 shows line 10b `co.tiles.debtNeg` 「주주 몫의 순자산이 마이너스라 차입금 비율을 계산하지 않았어요.」 where a US company's 차입금 비율 is blank and its equity is below zero by the same rule (`company.js usDebtNegEqOf`; never a financial company, never the question-4 line): the 후보 receipt (`receipt-debt-us-negeq`) the 8-card sheet (`co-fit-debt-negeq`, through `fixnote.jsx usDebtFitText`) and, after review round 3 (S1), 요약's 내 기준 card when a deck puts 재무 안정 on it (`company.jsx Fit` `debtNegCard`; the card's dash line then counts that row as explained); 44 companies on the 12-30 file, 45 after the next publish (DVA joins; MSCI is a financial company). The old app shows the 12-16 line (`src/fixnote.jsx FIX_NEG_EQ`, `NegEqLine`; mark `negEq` from `data.js mergeStocks`) under an opened US company's tiles in 종목 고르기 when ROE and PBR are both blank: 39 companies on the 12-30 file, 46 after the next publish (Jack's "45" was the 12-22 count; TENB joined). New `tests/test_us_neg_eq_debt.py` (added). Not covered, facts for Jack: the old app's 부채비율 tile reads "–" with no line on those 46 (it names the figure 부채비율, so line 10b would not match its label), and so do its 간단 점검 rows (수익성 · 안정성 "—"), its 같은 섹터 비교 ROE column and its English screen; 2.0's 요약 card of 내 기준과 맞는 정도 keeps the general dash line for a 재무 안정 "–" (as for the question-4 companies); the out-of-range ROE line of Q8 (another task); the Korean case of Jack's rule (Q14, 멕아이씨에스) is still open. **Next:** after the first publish, check the run log's `· 미국 자기자본 마이너스` line (PBR 이 0 보다 커서 뺀 회사 1 (HPQ) · 차입금 비율 비움 1 (DVA)) and the gate row (PASS, "ROE 비움 …"), then 2.0 on COKE (the line), DVA (both lines in the 후보 receipt) and HPQ (PBR 53.59, no line), and the old app on COKE (the line under the tiles).

**Corrected DART reports are re-read (branch `claude/kr-dart-corrections`, 2026-12-24, #295; `fetch_data.py` (new `dart_rcept` · `dart_corr_key` · `dart_corr_due` · `dart_corr_state` · `dart_corr_scan` · `dart_corr_pick` · `dart_corr_expire` · `dart_corr_start` · `dart_corr_end`, constants `DART_CORR_*`, `DartClient.report` re-reads marked keys and stores `rc` (the reply's receipt number) on every 000 entry, `DartClient.save` writes the state to the cache's `meta.corrScan`, `enrich_with_dart` turns it on before the quarter choice), new `tests/test_dart_corrections.py` with `tests/fixtures/dart_corrections_samples.json` (rows cut from real 12-24 DART replies), RUNBOOK § "DART: re-reading corrected reports"; no gate row, threshold, screen or wording change; live from the first run after the merge):** the 12-24 investigation found 6 companies on figures from a superseded 2025 사업보고서 (412540 제일엠앤에스 worst: PER 9.8 → none, equity −789.7억) and 7 six-month-term REITs whose second 반기보고서 of 2026 was never read (350520 EPS 227 → −46), because a found report is re-checked only after 90 days. Once a KST day the first DART-calling run lists periodic reports filed since the last check (3-day overlap, at most 50 days back; about 40 calls the first time, 1–3 on a normal day, up to about 60 around a deadline) and re-reads, once and only when the run uses it, each key filed after its saved copy (a correction also when the copy was saved up to 3 days after it; original 분기보고서 never, and a quarterly key holding another quarter's report (June/September year-ends) is dropped after one read, review S1; 60 a run; a non-000 reply keeps the copy; DART still serving the old version → tried daily for 5 days, then a loud log line). Off in `dart=full`, empty-cache, no-call and DART-down runs and past `DART_LATE_DAY_STOP`. **Next:** after the merge, check the first two or three daily runs' "DART 정정 공시" log lines (about 105–150 re-reads expected, 60 a run) and that 412540, 040350, 223310, 127120, 317240, 368970 and the 7 REITs show DART's current figures; 365340 when DART serves its 12-24 correction. Not done here: restated prior-year figures inside newer reports (the TTM still subtracts the prior-year quarter as first reported, so 412540, 040350 and 223310's new TTM mixes the corrected 2025 year with the 2025 9M as first reported; follow-up), and spreading the February 2027 90-day re-check cliff (investigation side findings 2 and 4).

**Korean 부채총계 · 자본총계 by the standard account code (branch `claude/kr-total-liab-label`, 2026-12-24, #294; `fetch_data.py` (new `bs_total` · `bs_total_old` · `needs_bs_totals` · `bs_totals_backlog` · `bs_totals_targets` · `bs_totals_count` · `bs_totals_log`, the re-read tag `bal1` (`BS_REDO_TAG`), `_inc.bs` in the parsed 사업보고서, `client.bs_redo_ev`), new `tests/test_kr_bs_totals.py` with `tests/fixtures/dart_bs_totals_samples.json` (rows cut from seven real 2025 CFS responses); no screen, wording, gate or threshold change; live from the first run after the merge):** `parse_dart_list` took `li` and `eq` only from a row named exactly 부채총계 / 자본총계, in any statement. It now takes the balance-sheet row with `ifrs-full_Liabilities` / `ifrs-full_Equity` first (a code row whose name contains 자본 is never taken as 부채총계, nor one containing 부채 as 자본총계, so a mis-coded 부채와자본총계 is out), then the balance-sheet row named 부채총계 or 부채합계 / 자본총계 or 자본합계 with spaces removed; blank amounts are passed over as before. `debt` is still li ÷ eq × 100. On the 12-23 data 9 of the 25 ranking-base companies without a 부채비율 get one (삼성SDI 「부채 합계」, 포스코인터내셔널 and 신세계 「총부채」, 에코앤드림 「합계」, 엘앤에프 and 세진중공업 「기말자본」/「기말 자본」, 현대지에프홀딩스 · 아가방컴퍼니 · 시노펙스 「부채」 and 「자본」); 14 listed in 2026 wait for their first 사업보고서 (March 2027), 제너셈's 2025 statement has blank balance-sheet amounts on DART, 삼성생명 stays blanked by the 공시 단위 check. 14 control companies parse the same as before. The DART cache keeps parsed values, so `bal1` re-reads once, within the 800-a-run re-read cap, only the cached 사업보고서 whose `_fin` lacks li or eq and that the new reader has not seen (`_inc.bs` missing): about 60–70 calls on the first run, never in a `dart=full` run, and not a full-DART run (the cache is not emptied; a cache version bump would be one, about 15,000 calls). The log counts how each total was found (code / 부채총계 / 부채합계 / none / old cache) and names, with `!!`, any statement where the old name rule would have read a different value. Review S2: every annual statement is checked for 자산총계 (`ifrs-full_Assets` first, then 자산총계/자산합계) = 부채총계 + 자본총계 within `BS_SUM_TOL` 100만원 (`bs_sum_check`, `_inc.bs.sum` ok/miss/na); a miss is a loud `!!` line naming company and year, counted in the 「부채총계 · 자본총계 줄」 line; log only (no value, gate or publish change). On the 26 saved annual responses: 24 ok, 2 skipped (제너셈's blank amounts), 0 miss. Review S3: the 자본잠식 check (`imp`) takes equity from `imp_equity`: the latest quarter's `bs2.eq`, else that quarter's code-first `bs2.bal` 자본총계 (cached since 11-13, no calls; 엘앤에프 2026 3Q 「기말자본」 → 7,476.9억 against 자본금 203.4억, no 자본잠식), else the annual `eq`; a `·` line counts each source. Not changed: the quarterly reader `parse_dart_quarter` itself still reads 자본총계 by exact name (so `bs2.eq` itself stays blank for 엘앤에프's 3Q, and its other uses fall back to the annual figure as before), and `nio_evidence`'s prior-year 자본총계 too; 유동자산 · 유동부채 · 자본금 missed no real company in the 25 responses. Next: after the merge, read the first run's 「부채총계 · 자본총계」 log lines and the re-read count; the quarterly reader is a follow-up if Jack wants it.

**US say-why lines of Jack's 12-23 answers 4 and 5 (branch `claude/us-saywhy-45`, 2026-12-24, #291; screen + copy + approved-table rows + styleguide.html rebuilt + pipeline (`fetch_data.apply_us_info`: no `debt` in `yNo` when Yahoo's `totalDebt` is 0 or the cache entry predates it, `us_debt_zero`, `us_debt_zero_line`, `totalDebt` in `US_INFO_KEYS`, the entry marker `US_INFO_TD_SEEN`, the data.json record `usYNoDebt`; app: `engine.usDebtRule`) + new tests `tests/test_us_saywhy_45.py` + one test edit (`tests/test_say_why_4.py::test_the_fit_sheet_wires_the_dash_and_the_few_line`, the sheet's dash-line source); no gate or threshold change; live once merged and deployed, the pipeline part from the first daily run after the merge):** Q4 — 「{names} 자료를 받지 못해 비워 두었어요.」 (`co.earn.usNo`, unchanged; {names} = 「차입금 비율」, taken from `pick.receipt.debtUs`) where the US 차입금 비율 is blank because Yahoo sent no value (data.json `yNo` lists `debt`; `company.js usDebtNoOf`): 포트폴리오 만들기's 후보 receipts (`pick.jsx` Receipts, `receipt-debt-us-yno`, in the debt row's place) and the 8-card sheet under its rows when 재무 안정 reads "–" (`company.jsx` Fit sheet, `co-fit-debt-yno`; the sheet's general dash line then skips that row). Never with equity below 0 (`qeq`), a financial company (재무 안정 is 해당 없음), statements not in dollars (`fcur`), a figure 뱁새 dropped (not in `yNo`), outside the market's ranked list. Not where Yahoo left the ratio out because the company's total debt is 0 (#291 review S3): the daily run no longer lists `debt` in `yNo` then and logs those companies by name (「· 빚이 0이라 야후가 차입금 비율을 보내지 않은 미국 종목 …」). By Yahoo's 12-24 figures that is 7 of the 9 marked on 12-23 (ANET, GTLB, IMVT, ISRG, SLAB, SYRE, UTHR: today's screen, the general dash line), leaving 2 with the line (FISV: Yahoo sends no financial figures; SUPN: total debt $501 million, no ratio). `totalDebt` joins `US_INFO_KEYS` with the schema unchanged (no extra Yahoo calls). The info cache keeps no empty fields, so an entry fetched before the change looks the same as "Yahoo sent no total debt": each refreshed entry now carries a marker outside its info (`tdSeen`, `US_INFO_TD_SEEN`), and for an entry without it the daily run does not list `debt` (the reason is unknown) and logs how many (「· 차입금 비율 — 보관본이 이 규칙 전에 받은 것이라 아직 모름 n」, on the same log line, which turns loud, 「!!」, while that count is above 0). Entries refresh within 3 days (an entry Yahoo keeps refusing is reused for up to 14). The 7 with no debt get no line while Yahoo reports their total debt as 0; on a day Yahoo sends one of them a partial answer without total debt, the line shows for that day (true that day: the figure did not arrive), until the next run asks again. Every run with the new code also writes data.json `usYNoDebt` = {v 1, zero, unknown} (always, counts may be 0; `fetch_data.us_debt_rec`; counted at the end of the US step, so rows a later step drops are still counted; the app reads only `v`), and the app shows the debt line (only that line, not the 실적 tab's ROE · 영업이익률 line) only on a file that has it (`engine.usDebtRule`, read with the data shape; `company.js usDebtNoOf`): a file written by the old rule may mark a company with no debt, so on today's live data no company gets the line, and the sheet keeps its general dash line. From the first publish with the new code the rule applies; FISV and SUPN get the line once their entries refresh (within 3 days). Not wired on 종목 순위 (a company without the figure is left off that list, nothing on it is blank) nor on the 요약 내 기준 card. Q5 — under the 요약 가치 tile's 「업종 비교 자료가 부족해요」 (`tile-value-few-cos` / `-data`) and the 가치 tab's 「업종과 비교할 자료가 부족해요」 (`co-value-few-why`), `company.js valueFewWhyOf`: `co.value.fewCos` 「같은 업종으로 묶을 회사가 {n}곳뿐이라 업종 비교는 하지 않았어요.」 only when the company has no group because its whole group was dropped for size (`indSmall`) and that group has n ≥ 2 companies, counted with `engine.companyCount` (two share classes are one company; #291 review S1) (12-23: CRH · MLM · VMC, 3, tile and tab); `co.value.fewData` 「같은 업종 회사들의 자료가 모자라 업종 비교는 하지 않았어요.」 when its group has 5 or more but fewer than 5 with a PBR (12-23: APTV · AUR · GPC · DAL · LUV · RYAAY · UAL, both places). A US fine group under 5 (`indFine`: APP · OMC · TTD 3, NTES · TTWO 2, DOW 1) gets no tile line: their wider industry has more companies (#266 review B1), so the line waits for Jack (#291 review S2). Korean companies unchanged (US only). **Next (questions for Jack):** (1) the fewCos line on APP · OMC · TTD · NTES · TTWO's 요약 tile (their 세부 업종 count); (2) DOW (n = 1); (3) the 4 debt figures 뱁새 dropped as out of range, all 2,000 % or more on Yahoo's 12-24 data (ARWR, CLX, CVLT, MTD), and VFS (statements in VND), which need a different line; (4) a line for a blank debt ratio with equity below 0 (42 non-financial companies, e.g. AZO, COKE); (5) a line for 종목 순위's 재무 안정; (6) the 7 companies with no debt (ANET, GTLB, IMVT, ISRG, SLAB, SYRE, UTHR): their 재무 안정 stays "–"; showing 0% for them would be a new number with a new line.

**US one-day change against the previous US trading day (branch `claude/us-d1-gap`, 2026-12-24, #292; `fetch_data.py` (new `us_d1_prev_ctx` · `us_acts_between` · `us_d1_prev_band` · `us_d1_pick(_safe)` · `us_d1_prev_rec` · `us_d1_prev_line` · `us_d1_prev_carry` · `us_d1_prev_done_safe` · `us_age_days_of` · `us_index_gap(_safe)`, `fetch_us` uses them, UNITS `d1` and `usSrc`), `validate_data.py` (new warning-only row 「미국 그 전 거래일 종가 (usSrc.d1Prev · idxGap · 경고만)」, `check_us_d1_prev`; `us_idx_gap_days` · `us_age_days` for the last-confirmed-close ages), new `tests/test_us_d1_gap.py`, RUNBOOK; no screen or wording change; live from the first run after the merge):** on 12-24 KST Yahoo blanked the 12-22 close of every US stock and of ^GSPC, so the 12-24 publish showed 12-23 ÷ 12-21 (two days) as each US stock's d1 and lost the 12-22 row of `idxHist.SP500` (the S&P 500 tile showed +0.40%, one day was +0.82%). Now P = the US trading day before `usPxDate` (holiday table); a stock whose bar before D is older than P gets d1 = D ÷ the previous publish's P price − 1 when that publish is on P and cross-checks against Yahoo's Q close (rounding band, no dividend or split after Q to the end of the download; Yahoo's blank P cells leave that day to the price check), keeps the previous publish's d1 on a same-day re-run that recorded the same P (unless that run listed it as unconfirmed; a stock the last-confirmed-close step carries from such a run is listed again, `us_d1_prev_carry`), and otherwise keeps today's behaviour (last bar ÷ the bar before, a multi-day move), named in the log, in `usSrc.d1Prev.old` and in the warning row. Leaving such stocks out (a blank d1 would fail the pxd row) is on the stacked branch `claude/us-d1-gap-leftout`, pushed and not merged: in the mass case it can hold a publish, so Jack decides. The S&P 500 history puts back a row the previous publish had and Yahoo blanks (same publish, 5 rows before within 1 cent, Yahoo current, at most 5 days). Only the history uses it: the ages of last confirmed closes are counted without the restored days, exactly as on `main`, by one rule in the carry step, the final check and the gate (`us_age_days_of` / `us_age_days`); counting the restored day would make the US count rows able to stop a publish one run sooner, so that waits for Jack on the unmerged branch `claude/us-d1-gap-ages`. `usPxDate`, beta, `usVol` and c1w stay on Yahoo's series (a c1w warning is possible when the restored day is the last session before the week). A crash in the context, the re-marking or the record writes `{v, d, err}`, which the gate row reports as 「확인하지 못함 — …」 and a same-day re-run doesn't use. Records `usSrc.d1Prev` and `usSrc.idxGap` appear only on such a day; an ordinary day's files are unchanged key for key. Real data (Yahoo on 12-24, previous publish de2c6e6f): AAPL 0.26, MSFT 0.28, NVDA 4.36; 799 of 801 filled, 0 mismatches, 2 kept on the old d1 and named (LNG −1.84, MWH 0.34: not in that publish), 12-22 7,318.07 kept, S&P 500 one-day +0.82%. Limits: the live 12-24 data cannot be repaired by a re-run (its previous publish is already on 12-23 with the two-day numbers: a re-run with the blank still there keeps all 801 on the old d1, the same rows `main` makes, and names them); the next publish (US 12-24, P 12-23) is normal; the live 12-24 publish has no 12-22 row, so that hole stays in `idxHist.SP500` and the 「휴장일 표」 row warns 「US 2026-12-22 봉 없음·표에 없음」 for about 90 days. **Next:** the lead's `dry_run` with `prev_ref=de2c6e6f`, review, merge; check the 12-25 publish has no `usSrc.d1Prev`; Jack's yes or no on `claude/us-d1-gap-leftout` and on `claude/us-d1-gap-ages`.

**18 missed share-count events in 9 stocks on the hold list (branch `claude/kr-hold-joined-1209`, 2026-12-23, #290, stacked on #288; `data/kr_hold_seed.csv` 18 lines (`reduce` ×7, `merge` ×6, `split` ×3, `bonus` ×2), `tools/kr_hold_seed_no.csv` two lines, `tests/test_kr_hold_odd.py` (one new test; the seed counts pinned 152 → 170 lines, 128 → 137 stocks, reduce 17 → 24, merge 9 → 15, split 7 → 10, bonus 13 → 15, 18 → 20 lines with a price_date, 009620 and 196700 added to the list whose entry day is the price_date, and the log/tool counts), RUNBOOK; no code, screen, wording or gate change; live from the first run after the merge):** a helper re-ran the hold rule (with and without the halt condition) and the 무상증자 pairing on Daum's rows for the 21 non-KONEX stocks in the 12-22 publish that were not in the 12-08 file, and judged every candidate on DART's filing list (89 calls). 18 were holder events on no list: 009620 삼보산업 (2017-12-14 무상증자 0.5 per share, 2019-05-20 액면분할 ×5, 2024-12-06 무상감자 5:1, 2026-09-17 병합 5:1), 011090 에넥스 (2026-05-20 병합 5:1), 018700 졸스 (2026-05-12 무상감자 3:1), 032080 아즈텍WB (2026-10-13 병합 2:1), 065060 지엔코 (2025-05-20 무상감자 10:1, 2026-05-07 병합 5:1), 078860 아이오케이이엔엠 (2016-05-25 분할 ×5, 2018-05-25 병합 5:1, 2023-12-27 무상감자 20:1, 2025-02-20 분할 ×5, 2026-04-30 무상감자 10:1), 118000 메타케어 (2026-05-18 무상감자 10:1), 123840 뉴온 (2024-12-20 병합 10:1, 2026-05-08 무상감자 10:1) and 196700 웹스 (2018-09-10 무상증자 1 per share). Every filing's share counts equal Daum's to the share. Before, 2.0 counted a holding bought before any of them at the number bought with no line (100 아이오케이이엔엠 bought 2016-05-25 … 2018-05-24 showed 100; the real count is 0). Now each such holding leaves the totals with #213's two lines. Two candidates were not holder events and go in the no-file: 154030 2018-02-12 (KONEX → KOSDAQ transfer with a public offering) and 019570 2026-05-29 (conversion shares). **Next:** the 16 split, 병합 and 감자 lines also pass `kr_split_dart`'s three checks, so they can move to `data/kr_splits_seed.csv` as confirmed rows (the count is then adjusted instead of the holding left out); the 2 무상증자 (009620 2017-12-14, 196700 2018-09-10) as bonus-seed lines (the pairing rule finds both); a pipeline check so a stock that joins later gets the same history audit (the cause of both #288 and this PR). For information: 123840 뉴온 filed another 주식병합결정 on 2026-12-08 that has not happened yet; the daily step should catch it.

**우진비앤지's four missed share-count events on the hold list (branch `claude/kr-hold-sdiv-missing`, 2026-12-23, #288; `data/kr_hold_seed.csv` four lines (`bonus` ×3, `merge` ×1), `fetch_data.kr_hold_odd_step` (log only), `tests/test_kr_hold_odd.py` (six new tests; the seed counts pinned 148 → 152 lines, 127 → 128 stocks, merge 8 → 9, bonus 10 → 13, 15 → 18 lines with a price_date, 018620 three times in the list whose entry day is the price_date, and the two log/tool counts), `tests/test_kr_split_hold_app.py` (one new test), RUNBOOK; no screen, wording or gate change; live from the first run after the merge):** 018620 우진비앤지 had four events on no list: the 2016-12-28 주식배당 (×1.05, 주식배당결정 20161212900115; #286's table, its reader skipped the 3-digit treasury count), the 2018-02-06 무상증자 (×1.1, the 무상 part of 유무상증자결정 20171120000529; new shares listed 2018-02-28, while the ×1.2 of 2018-02-20 is the 유상 part, which leaves holders' counts as they were), the 2026-05-21 주식병합 (5 → 1, 주식병합결정 20260311900646, base 746 × 5 = 3,730 on reopening after a halt from 2026-04-23) and the 2026-06-12 무상증자 (×1.2, 무상증자결정 20260529000302, listed 2026-07-06). The fresh-eyes review found the last three: the 12-09 audit (`tools/kr_hold_seed.py`) scanned the 12-09 publish's stocks as of the 12-08 file, and 018620 is one of 22 stocks that joined after the 12-08 file (3 of them by the 12-10 publish, the rest later). Before, 2.0 counted every 우진비앤지 holding bought before 2026-06-12 at the bought number with no line (100 bought in 2016–2017 shown for about 26–28 today, 100 bought 2018 → 2026-05-20 for 24, 100 bought 2026-05-21 … 06-11 for 120). Now each such holding leaves the totals with #213's two lines and pauses its weights, the same as 아이윈; one bought on or after 2026-06-12 counts. The numbers are Daum's daily rows; the filings are DART's list (2 calls, 12-23). The odd step's log line now ends with 「· 그중 bonus (무상증자 · 주식배당) K: 코드 날짜, …」 (names up to `KR_SPLIT_SHOW`). **The other 10 주식배당 from #286's table cannot go on the hold list without a category-2 change:** 케이탑리츠 145270 (2016, 2017, 2018, 2019, 2021), 딥커머스 900110 (2016, 2017), 씨엑스아이 900120 2016, 엘브이엠씨홀딩스 900140 2018 and 크리스탈신소재 900250 2016. In Daum's rows the base equals the previous close on those 배당락 (their 전일 대비 there is measured from the previous close), though Daum's up/down mark says the base did move on at least six of them; the loader's `kr_hold_odd_ok` refuses such a line and with it the whole file (tested). 딥커머스, 씨엑스아이 and 크리스탈신소재 holdings bought before them are already left out (later `nofile` entries); 케이탑리츠 and 엘브이엠씨홀딩스 holdings still count short with no line. **Next:** the audit of the other 21 stocks that joined after the 12-08 file is done (#290: 18 events in 9 stocks; 154030's candidate was a KONEX → KOSDAQ transfer, not an event); Jack's yes or no on the 10 주식배당 above; the 2026-05-21 주식병합 as a confirmed split row (it would then adjust the count instead of leaving the holding out); the 미래에셋증권 006800 2026-03-16 question as before.
**REIT dividend yields hidden by rule until the full-year figure ships (branch `claude/kr-reit-dy-hide`, 2026-12-23, #287; Jack's 12-23 answers, section A2 · A5 · A6 and line 1a; `fetch_data.py` (new `kr_per_*`, `apply_div_basis(per=)`, `CORP_DIV_KEYS` dvPer, UNITS), `validate_data.py` (`per_caught` · `per_rec` · `per_hid_set` · `check_div_per`, the "배당 기준 증명 기록" row takes `dvLine` 5 only on recorded stocks), `src/copy/v2.js` `co.div.periodHidden`, `src/v2/company.js` · `cotabs.jsx` marks, old app `src/data.js` `OLD_DIV_PER_HIDDEN` · `src/corp.jsx`, new `tests/test_kr_period_div.py` · `tests/test_kr_period_div_app.py` and fixture `tests/fixtures/kr_period/`; live from the first publish after merge):** stocks whose fiscal period is shorter than 12 months (two 사업보고서 period ends less than 12 months apart, within 15 months; 22 on 12-23: 20 REITs + 이엠티 + 아시아종묘) lose their one-period yield with line 1a (RUNBOOK "Short fiscal periods"). **Next (Jack A1 · A3 · A4):** the full-year figure (dividends whose record date falls in the 12 months to the price date, line 1b; under 12 months of history, line 1c), then switch this hide off for the stocks it covers.

**서부T&D's 2017 주식배당 in the seed, and the other 주식배당 the seed lacks (branch `claude/kr-sdiv-seed-missing`, 2026-12-23, #286, stacked on #285; `data/kr_sdiv_seed.csv` one line, `tests/test_kr_sdiv.py` (two new tests; the seed counts pinned 281 → 282), RUNBOOK; no code, gate, screen or wording change; live from the first run after the merge):** 서부T&D (006730) paid 0.1 new shares per share: 배당락 2017-12-27, 배당기준일 2017-12-31, 주식배당결정 20171204900032, 4,701,753 shares listed 2018-04-26, base 14,600 → 13,300. Same cause as NHN KCP: its 2017-11-20 무상증자 (×1.25, a published row) listed on 2017-12-19, 8 days before. 2.0 counted every holding bought before 2017-12-27 about 8–11% short with no line (100 bought 2017-12-01 shows 129 today, really 140). Built with the same functions; both checks and the F1 rule pass. **The search:** a filing-side census on DART (every 거래소 수시공시 filed 11-16 … 12-31 of 2016 … 2025 and in February and 06-10 … 06-30 of 2016 … 2026; 1,715 list calls) found 343 주식배당 filings; every one of the 282 seed lines has its filing there. Not in the seed, not among #243's 18 and still listed, beyond NHN KCP and 서부T&D: 우진비앤지 018620 2016-12-28 ×1.05 (20161212900115; the stock was not in the 12-09 publish 12a scanned, and `parse_kr_sdiv_doc` reads it as 'tie' because it skips the 3-digit treasury count 457, though the filing's numbers tie exactly); 케이탑리츠 145270 (a REIT) 2016-12-28 ×1.02, 2017-12-27 ×1.02, 2018-12-27 ×1.02, 2019-12-27 ×1.025, 2021-12-29 ×1.04, and the foreign issuers 딥커머스 900110 2016-12-28 ×1.1 and 2017-12-27 ×1.1, 씨엑스아이 900120 2016-06-29 ×1.05, 엘브이엠씨홀딩스 900140 2018-12-27 ×1.07 and 크리스탈신소재 900250 2016-12-28 ×1.1 (KRX moved no base price on these 배당락, so the price check can never confirm them; the new shares listed 4–6 months later); 미래에셋증권 006800 2026-03-16 (0.0073206 per share, paid also to its preferred shares in common stock; the base moved 0.43%, under the scan's 0.5%, and the filing reads 'tie'). None of these is in a PR: each needs a reader change or a new kind of check (category 2). Their holdings stay at the old count with no line; the PR's description has the full list with the holdings affected. **Next:** Jack's decision on those; the 2018-02-06 무상증자 of 우진비앤지 (권리락(무상증자) 20180205900754) is on no list either (not checked further here: outside this task).

**NHN KCP's 2021 주식배당 in the seed (branch `claude/kr-sdiv-nhnkcp-2021`, 2026-12-23, #285; `data/kr_sdiv_seed.csv` one line, `tests/test_kr_sdiv.py` (two new tests; the seed counts pinned 280 → 281 and 177 → 178), RUNBOOK; no code, gate, screen or wording change; live from the first run after the merge):** NHN KCP (060250) paid 0.12 new shares per share: 배당락 2021-12-29, 배당기준일 2021-12-31, 주식배당결정 20211220900417 (no 정정), 4,144,196 shares listed 2022-04-22 (36,016,415 → 40,160,611), base 36,750 → 33,000. The seed lacked it: 12a's candidate search dropped every base-only drop within `KR_HOLD_NEAR_DAYS` (10) days of a date already on a list for the same stock, and the 2021-11-25 무상증자 listed its new shares on 2021-12-20, 9 days before. So 2.0 showed 100 shares instead of 112 for holdings bought 2021-11-25 … 2021-12-28, with no line (112 now). The line is built with the same functions as the other 280 (`parse_kr_sdiv_doc`, `kr_bonus_small_day`, `kr_sdiv_listing`, `kr_sdiv_check`; Daum cache and a fresh Daum read give the same line) and passes both receipt checks and the F1 date rule. Holdings bought before 2021-11-25 stay left out with the existing line: the 무상증자 stays `bheld` (τ 6.0%, above 5%; the company's own 자기주식취득결과보고서 20211110000356 states 1,475,477 treasury shares on 2021-11-10, the number the 무상증자 filing excludes), and neither event's window contains the other. Their value stays blank and out of the totals as before; their share count on screen now includes the 주식배당 too (100 bought 2017-11-01: 123 → 137, about 206 with the held 무상증자), and the 기록 sheet gains the 주식배당 line, as for the 8 live stocks that already have a hold day followed by a 주식배당 row (review, minor). An offline run of the split stage on the 12-22 data: the only difference from `main` is the new row and its receipt. The first run after the merge logs 「주식배당으로 설명된 비율 변경: 281건 — 깨끗한 분수가 아닌 배율 178건 · 오늘 처음 싣는 줄 1건」 and the gate warns 「새 줄 정수 아닌 배율 1: 060250 2021-12-29 ×1.12」 that day only; 281 · 178 · 0 after. **Next:** the same cause and similar ones (stocks the 12-09 scan never read, drops under 0.5%) hide more 주식배당; the list is in this PR's description and the follow-up PR.

**US minimum size: log, comment and console wording after #236 (branch `claude/us-min-log-wording`, #284, 2026-12-23; wording only: no behaviour, threshold, switch, gate row or user-facing text changes; live in the console once merged and deployed):** text written before #236 still said the US minimum covers only 수익성 and turns on at `usSize.pending` 0 alone. The daily run's log (`fetch_data.us_size_step`: the "미국 회사 크기 다 받았는지" line and the "미국 회사 크기가 빈 회사" line), the comments by `usSize` and data.json's `units.usSize` description now say each list switches on by itself (성장 on `qrev`, 수익성 on `qeq`) and only when that figure is on at least 90% of the companies with dollar statements (`ranks.US_MIN_FILL_PCT`); a blank 매출 leaves 성장, a blank 자본 leaves 수익성. `tests/test_us_min_sizes.py` pins the new "빈 회사" line just as strictly (same counts, same structure). In 2.0 (`src/v2/ranks.js`, `noFigure`) the developer console no longer says a file without the figure was "published before the pipeline added it": it says the file carries none for the US companies the lists rank, so that minimum stays off, and names `usSize.stopped` when it is there. **Next:** the queue below as it stands.

**US 성장 list: its minimum size is on, with Jack's line (branch `claude/us-growth-min`, #236, 2026-12-21; screen + its tests + docs + the gate row's message text, no pipeline, threshold or pass/fail change; live once merged and deployed):** Jack's answer Q1 of 12-13: "yes. Use \"분기 매출 25억원 이상\" word for word." `src/v2/ranks.js` `US_MIN_GROWTH_ON = true` and `src/copy/v2.js` `rank.p.floorGrowthUs` = "분기 매출 25억원 이상" (row moved from the pending doc to `docs/tasks/v18.3-approved-in-chat.md`). On 종목 순위 · 기준별 · 성장 under 미국, a company whose latest quarter's revenue (data.json `qrev`, dollars) × the day's rate (`fx`) is under 25억원, or unknown (no dollar figure), leaves the list, and the line ends "· 분기 매출 25억원 이상)예요."; until every US size is fetched (`usSize.pending` 0) the list and line are as before (`ranks.usMinState`). **Fill check (review round 1, B1):** `pending` counts only companies still waiting their turn, not one whose answer came back without the line (`noRow`), so a US minimum now also needs its figure on at least 90% of the US companies with dollar statements in the file (`ranks.US_MIN_FILL_PCT`, counted from the rows by `ranks.usMinFill` on the gate row's base: cls us, not an ETF or fund, no `fcur`, not in `usFcurUnknown`; the same 90% as the gate row's "채움이 90% 아래" warning, a test ties the two); below it the list and line stay as before, with a console warning and the counts. It covers 수익성 (`qeq`) too, where nothing changes on screen (`qeq` 728 of 729). Without it the branch would have shown 408, 115, 4, 3 and 294 companies under the line on the publishes of pxDate 12-08, 12-09, 12-10, 12-11 and 12-15 (the 12-16 00:44 KST run) instead of about 750; with it all five show the list as before, and pxDate 12-16 · 12-17 · 12-18 still apply it (750 → 705, 750 → 705, 751 → 706). The gate row's message now says so (S1: a blank leaves the list once the minimum is on; under 90% the app keeps it off). Held from 12-13 because the live data had lost `qrev` (4 of 768 on the 12-12 publish); after #235 the publishes of pxDate 12-17 and 12-18 carry it for 724 of 729 dollar filers (`usSize.qrevSrc` OperatingRevenue 724, `lost` 0; gate row "미국 회사 크기 (qrev · qeq · 경고만)" PASS without a warning). On the 12-18 data, through 2.0's own load and list code: 751 → 706 companies. 43 leave with no dollar revenue figure (38 other-currency filers such as TSM, ASML, NVO, SAP and SONY; BHP, DEO, RIO and WSE with no quarterly line; HSBC with an old quarter) and 2 under 25억원 (CGON 21.5억원, DNTH 16.2억원); in the top 10 DNTH (#8) leaves and ASTS comes in at #10. Against 12-07's data (747 → 700): FORM and POWL now have a dollar figure (OperatingRevenue) and stay, AUGO is no longer in the data, DNTH is new; FISV (#271) is in the list, unaffected. Today's `qrev` is Yahoo's OperatingRevenue for every company (TotalRevenue is still missing). Of the 696 kept companies with a same-quarter TotalRevenue on 12-07, 87 differ by more than 0.5%, from 0.28× (MAR) and 0.39× (HLT) to 1.98× (MRNA) of it; the source does decide some companies: FORM and POWL are in only because OperatingRevenue gives them a figure (no TotalRevenue line on 12-07), and DNTH (out, new since 12-07) can't be checked against TotalRevenue. Every kept company with a 12-07 figure is at 25억원 or more under both (the smallest, AUR 40.1억원 and QNT 121.1억원, are the same under both), and the 10 kept with no 12-07 figure are all at about 1,500억원 or more (the smallest, PI, is 1,499.8억원), so the line is true of every company shown today. **Watch:** if Yahoo drops the quarterly revenue line again, `pending` stays 0 while `qrev` empties; under 90% fill the app now keeps the list as before, and the gate row's "채움이 90% 아래" warning and `usSize.lost` are the signs to act on (RUNBOOK, US minimum sizes; to switch it off, `US_MIN_GROWTH_ON = false` with the matching checks). **Next:** after the deploy, on the live site 종목 순위 › 기준별 › 성장 › 미국: the line ends "· 분기 매출 25억원 이상)예요." and about 706 companies; then the queue below as it stands.

**The new shares of a 무상증자 or 주식배당 come from what a brokerage account holds that day (branch `claude/v2-count-residue`, 2026-12-18, #282; #281 review, a wrong share count on `main`; `src/v2/sdiv.js` (`sdivAdds`' S now from new `holdingOn`; new `unitsBefore`; held.js's rounding moved here unchanged as `countUnits`), `src/v2/held.js` (uses it), `src/v2/lots.js` (`heldOn` reads `unitsBefore`: held = at least half a unit), `src/v2/reccompact.js` (comment), new `tests/test_v2_count_residue.py` (9 tests), `tests/test_v2_record_subunit.py` edited (PR 안전 규칙 변경); no change to records, storage, data, the pipeline or the gate; no new or changed wording; live once merged and deployed):** `sdivAdds` took floor(S × x) of S = the plain sum of the records before the day. After a sale of everything following a 병합 whose factor × 10,000 isn't whole (1:3, 1:6, 1:7 …), 팔았어요's sell-all quantity is rounded up to a whole unit, so the plain sum of a later buy-back is a part of a unit short: 025620 (1:3 2016-05-23, ×1.2 2021-08-02), 2 bought 2016-03-02, 0.6667 sold 2018-03-02, 5 bought 2019-03-04 → S 4.9999667 → 0 new shares where a brokerage credits 1 (and the sheet said a part was paid in cash). Now S is what a brokerage account holds just before the day, on that day's share basis, walked record by record with the split ratios as exact fractions: a position ends at a sale after which the share count (today's basis, records dated before the day) is exactly 0; a typed sale leaves the nearest whole number of 1/L shares (L: the split denominators since the position began) when within half a unit, else what was typed; under half a unit S is 0. n, the part sentence, the 기록 sheet's "held" (`heldOn`) and the compact form read this one number, so #281 (`lots.partOn`) is no longer needed. S is not the screen's count before the day (it differs by a few units on ~0.2% of event days, never changing n against the references): the PR's first version used the count's own units and dropped a whole share on plain holdings (10 shares through a 1:3 are 3.3333 units-wise, × 0.3 gave 0; review round 1 blocker). Numbers (the reviewer's round 2, an independent exact reference, 56,184 random portfolios, main- and branch-made): `main` short on 119 event days and over on 8; this branch short on 7, all one contrived shape (a typed sale leaving a 0.0001–0.0003-share sliver that a later 병합 closes on today's count, then a ratio like 0.3333333), where it gives what the share count shows; none on the 12-17 data; fewer than `main` on 15 days (8 where `main` over-counts, plus those 7). 12-17 data: 4,700 plain holdings (445 stocks) identical; sold-out-and-bought-back holdings on every stock with a split before a whole-share event: only 025620 and 025560 change (with 팔았어요's quantity 21 025620 holdings gain the missing share, e.g. 0.25 → 0.3주 today, 평균 단가 follows, and 21 lose an untrue part sentence; with typed quantities 58 gain a share, 42 on 025620 and 16 on 025560 (1:50 감자 then ×6: a typed 0.1401 sold all 0.14 shares, `main` gave 24 new shares, 25 is right), and 42 lose an untrue part sentence). #281's E1 (a typed 3.3334 sale of 10/3 shares) now reads as sold out: no 2021 line, and 2023's 5 new shares have no part sentence. **Stored records saved on `main` after such a day (rare, for the lead/Jack to judge):** a later "sell everything" recorded with `main`'s short count now leaves the missing share visible (025620: 0.05주; up to 0.3125주 after a typed over-sale on 025560); in random portfolios a part-share sale that only `main`'s short count allowed can make further sales of that stock refused (6 of 43,936 stored), and in 2 of 12,437 heavy 주식배당 portfolios the store's check would set the portfolio aside; separately, where `main` over-counted (a typed sale through a 1:3, then a ratio like 0.3333333) a later sell-all of `main`'s count is set aside on the branch (1 of 7,703 in one reviewer run; `main` over-counts on 0 holdings of the 12-17 data). On real data only 025620 has the 팔았어요 shape (025560 only a typed over-sale), neither has a 주식배당, and the branch opens every such 025620 record set that `main`'s own store accepts. A per-stock "keep the old S" exception is possible; not built. **Next:** after the merge, nothing to watch on the live site's own data.

**"Held" on the 기록 sheet = what the share count holds (branch `claude/v2-held-half`, 2026-12-18, #280; #279 review S1's follow-up, the known gap below; `src/v2/lots.js` (new `heldOn`; `sdivsFor` · `heldBeforeFor` · `bonusEvents`' part and held), `src/v2/reccompact.js` (`compactWhy`'s part, history and unheld checks; a comment on its own `bonusUnheldFor` call, review nit), new `tests/test_v2_record_subunit.py` (10 tests); display only: no change to how shares are counted, to records, storage, data, the pipeline or the gate; no new or changed wording; live once merged and deployed):** the sheet decided "held shares just before a 무상증자 or 주식배당 day" as S > 1e-9 shares, S being the exact sum of the records on that day's share basis. After selling everything following a 병합 whose factor × 10,000 isn't whole (1:3, 1:6, 1:7 …), S can keep a leftover under one 1/10,000-share unit (025620: 10 bought 2016-03-02, 1:3 병합 2016-05-23, 3.3333 sold 2018-03-02 with 팔았어요's sell-all quantity: 0.0000333 left) that the count shows as 0; the sheet still listed 「2021년 8월 2일 전에 갖고 있던 주식은 무상증자로 1주당 0.2주를 더 받았어요. …」 (a 주식배당 there listed too, and the compact form could show a "+0주" row). Now `lots.heldOn(recs, t)(D)` asks the share count: the whole units held.js `unitEvents` gives the record set's events dated before D (today's share basis, rounded position by position, the units `heldUnits` adds up for the count shown) add up to at least one unit, or the count added whole new shares on D. Used in all five places the sheet decides held or part. Exception: an undated 가진 종목 넣기 row counts from the portfolio's creation day (as `sdivAdds` reads it), so in a portfolio made on or after an event day it was not held before that day (both fuzz harnesses leave such portfolios out). On a held day, whether a part below one share was left out still comes from `sdivAdds`' exact sum, as on `main`; review round 2 found a rare case where that disagrees with the count (several lots before an uneven 병합, then a typed sale 0.0001 above the shown count: count 0.0001주, 0 added, no part sentence). Its fix is its own PR (branch `claude/v2-part-on`). A first version (S × UNIT ≥ 0.5 on the event day's basis) failed review: a split after the day can make the count hold a unit that rule calls none (a later 2:1 after a hand-typed 3.3333 sale: 0.0001주 shown, line dropped), and a 병합 after it the other way round (025620's own 1:20 on 2022-12-19 with 3.3324–3.3332 typed: count 0, line shown; also on `main`). Counts did not change (the count reads none of these lines): a fuzz harness bundling the code before #279, `main` (#279), the first version and this branch side by side over 30,000 random portfolios (16,643 the app accepts; later 2:1 · 5:1 · 1:2 · 1:3 · 1:20, hand-typed and sell-all sales, history entries) found the count, every day's count and the whole-share events identical on all four; checked against the count itself (held.js `heldUnits` on the day before), every 주식배당 and 무상증자 line, part sentence and compact row on this branch matches, 0 mismatches. Side effect, stated in the PR: a history entry whose count is 0 no longer blocks the compact form (`history`) or turns a line into rec.bonusPart, and a 주식배당 day with count 0 drops out of the rows like any 주식배당 day with no shares. On the 12-18 data (pxDate 12-17) only 025620 has such a 병합 followed by a 무상증자: 5 of 9 sold-out holdings tried lose exactly that one line (the other 4 leave a negative leftover, already hidden by #279); with typed quantities and a later split or 병합 added, every line matches the count; #279's own sweep shape (748 holdings the app accepts, 437 stocks) is unchanged. **Next:** after the merge, nothing to watch on the live site's own data (only a 기록 sheet of a stock sold out after an uneven 병합 changes).

**No 무상증자 line on the 기록 sheet for a day the records held no shares (branch `claude/v2-rec-unheld`, 2026-12-18, #279; #276 review S1's follow-up, already reported to Jack as a fix with no new wording; `src/v2/lots.js` (heldBeforeFor · bonusFor · bonusUnheldFor), `src/v2/reccompact.js`, `src/v2/records.jsx`, new `tests/test_v2_record_unheld.py`, smoke_v2 `scene_rec_unheld` (390, 320); display only: no change to how shares are counted, to records, storage, data, the pipeline or the gate; no new or changed wording; live once merged and deployed):** a holding whose every share was sold before a 무상증자 (bought back later, or not) still listed 「{date} 무상증자로 1주당 {x}주를 더 받았어요. …」 (or rec.bonusPart) for that day, though none of its new shares came to these records (the count already added 0). `bonusFor` now lists a 무상증자 only where the portfolio's own records, or a history entry still in the portfolio that day, held more than 0 shares just before the 권리락 day: `heldBeforeFor`, which reads each record set exactly as sdiv.js `sdivAdds` reads the S it takes floor(S × x) of (same records, order and sums), the rule `sdivsFor` already had for 주식배당. records.jsx applies the same rule to a 무상증자 still read × r (#269's exception, rec.bonus through splitLine). 분할 and 병합 lines stay wherever a record is dated before them: they say what happened to the company's shares and how earlier records are read, true with no shares held. The compact form is unchanged: compactWhy still reads the left-out days (`bonusUnheldFor`) and falls back to the full lines (`unheld`), now without the untrue line. Two test helpers that copy the sheet (test_v2_record_compact `full` · `splitLines`, test_kr_bonus_whole `lines`) apply the × r rule too, and one #276 assertion that pinned the untrue line now expects it gone (PR 안전 규칙 변경). On the 12-18 publish (pxDate 12-17): for each of the 380 Korean stocks with a 무상증자 receipt and each of its 무상증자 days (499 cases), 100 shares bought before its first event, all sold 5 days before that day and 10 bought back 5 days after: on `main` that day's line shows in all 499; on the branch it is gone in all 499 and nothing else changes (share count, 평균 단가, compact form and every other line equal); 264 of those holdings then show no event line at all. **Known gap (review S1, not new: `main` has it too):** "held" means more than 1e-9 shares, the same threshold `sdivsFor`, `bonusEvents`' part and `compactWhy` use. A leftover below one storage unit can stay after selling everything following a 병합 whose factor × 10,000 isn't whole (1/3, 1/6, 1/7 …): 025620 (1:3 병합 2016-05-23), 10 shares bought 2016-03-02, 3.3333 sold 2018-03-02 (팔았어요's sell-all quantity), 5 bought 2022-03-02 → the count holds 0 before the 2021-08-02 ×1.2 무상증자, but S is about 0.0000333 shares, so the sheet still shows that day's line with the part-share sentence (a 주식배당 there would list too, with 0 added). The sheet and the count agree on sdivAdds' S, not on the whole shares shown. Follow-up: "held" = at least half a storage unit, applied the same way in all four places (the counts can't change: floor(S × x) is 0 there). Done in #280 above, with "held" read from the share count itself (half a unit on the event day's basis failed that PR's review when a split or 병합 comes after the day). **Option for Jack (not built):** with the untrue rows gone, the compact form could be built from the held rows when two or more remain, as it already is for 주식배당 days with no shares (since #276: 셀트리온 sold out 2019-01-10 and bought back 2021 reads 「주식배당과 무상증자로 16주가 늘었어요.」, 2019 and 2020 not listed). **Next:** after the merge, nothing to watch on the live site's own data (only a 기록 sheet of a sold-out stock changes).

**Test cleanup fix (branch `claude/test-bundle-pop`, 2026-12-18, #277; test-only):** `tests/test_kr_split_old_holdings.py`'s module cleanup pops `_B["p"]` as it deletes the esbuild bundle, so a later borrower (`tests/test_kr_split_nofile_keep.py` (i)) re-bundles instead of reading a deleted folder. Order old_holdings → nofile_keep failed before (1 failed, 32 passed) and passes now (33 passed). No expectation changed.

**Compact 기록 sheet for two or more 주식배당 / 무상증자 lines (branch `claude/v2-record-compact`, 2026-12-17, #276; Jack's 12-17 answers, design chat item 1, his yes: it changes what the sheet shows; new `src/v2/reccompact.js` (compactWhy · compactFor · compactText), `src/v2/records.jsx`, `src/copy/v2.js` `rec.compactBoth` · `compactSdiv` · `compactBonus` · `compactRowSdiv` · `compactRowBonus` · `compactCash`, new `tests/test_v2_record_compact.py`, smoke_v2 `scene_rec_compact` (390 light and dark, 320); display only: no change to how shares are counted, to records, storage, data, the pipeline or the gate; live once merged and deployed):** when the 기록 sheet lists two or more 주식배당 or 무상증자 lines for a stock, they become one line on top (「주식배당과 무상증자로 {k}주가 늘었어요.」, or 「주식배당으로 …」 / 「무상증자로 …」 when only one kind applies), one short row per event (「{date} · 주식배당 · 1주당 {x}주 · +{n}주」, 무상증자 the same way) and 「1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요.」 once, only where some event's part below one share was left out for these records. The events are exactly the ones the sheet listed before (lots.js `sdivsFor` · `bonusFor`); a row's +n is that event's whole new shares for the portfolio's own records from sdiv.js `sdivAdds` (the count's own reader); {k} is the rows' sum and is checked against what held.js `unitEvents` added (else full lines). One event keeps today's full line. Today's full lines also stay, with the reason in the console, where the compact form would not be true: a 무상증자 still read × r (#269's exception), a history entry that held shares on one of the days, a 분할 or 병합 after the first event (the rows' shares would be on an older share basis), or no whole share added at all ({k} = 0, e.g. 서린바이오 10주: ten lines, 0 new shares). A 주식배당 taken back by an "out" row follows today's sheet (taken out: no row and not counted; kept because a sale rests on it: a row and counted). 셀트리온 100주 bought 2016-03-02 reads 「주식배당과 무상증자로 33주가 늘었어요.」, nine rows (+5 +2 +2 +5 +2 +2 +4 +6 +5) and the cash line once (133주, unchanged). On the 12-17 publish (pxDate 12-16, no 주식배당 rows yet) 64 Korean stocks have two or more 무상증자 rows; a holding of 100 shares bought before the first of them gets the compact form on 62 (보령 and 아이퀘스트 keep full lines: a split or 병합 after the first event); with #263's first rows simulated, 128 stocks, 119 compact, 9 full (split after). **Next:** after the merge, open a 셀트리온 holding from before 2016-12-28 on the live site once the 주식배당 rows have published (133주 and the compact sheet).

**Wider owners' profit check (branch `claude/kr-nio-wider`, 2026-12-17, #274; `fetch_data.py` nio_nomin · nio_check_wide · nio_now_nomin · nio_wide_suspect · needs_nio_wide · nio_wide_backlog · nio_wide_targets, re-read tag `nio3`, a reason `nomin` and the record `nioChk.wide` in `nio_guard`, `nio_minority` pl0, `nio_known` wide.held; warning-only text in the 「지배주주 순이익 검사」 gate row; `data/nio_known_wrong.csv` kept its 22 rows until the first live publish, then #278 took off the 18 the check catches (4 stay); new `tests/test_nio_wide.py` + fixture `dart_nio_wide_samples.json`; no app or wording change; live from the first DART-on publish after the merge):** Jack's answers of 12-16 evening (item 1 of "The four problems") and 12-17 midday (answer 3: merge by Tue 12-22; a filing whose minority profit is 0 gets E1, not the blank). #262's sum check runs only where a filing has a minority profit line. Now, in every year where the same 사업보고서 shows no minority at all (no minority line in the income or comprehensive income statements, or one that reads 0 or is blank that year; no minority on the balance sheet at that year end and the year before (for the year two back, whose balance sheet the filing doesn't show: that year's minority profit line where it can be read, otherwise no minority on the balance sheet the filing does show, review S3); read from the 3-year evidence `nioEv`, never from cached values alone, because a minority that left mid-year leaves a year-end 0: SFA반도체), the owners' profit must equal the whole company's profit within 0.1억 (a hybrid payout taken off the owners' line still adds up; a hybrid whose side is unknown is skipped and counted) — consolidated and separate statements alike (separate ones are named, never blanked, as in #262). A failed year takes #262's path: this year E1 where the minority part is under 2% (`nio_minority`), else PER·EPS·ROE blank; an older year that year only (E2). `nio_minority`: in a this-year figure the wider check caught (reason `nomin`; review B1: not one only #262's rules or the list caught), where a filing has no comprehensive-income minority line but its minority profit line reads 0.0 this year, the minority part is small (`pl0`, E1: 삼익제약, 티케이지애강, 쿼드메디슨); a blank or missing line is unchanged (still blank: 오디텍, 엔케이젠바이오텍코리아, and now 아진전자부품, 큐리오시스). Statements saved without the evidence that look suspicious on cached values are read again once (`nio3`, inside `DART_REDO_PER_RUN`; about 80 on the first run). Caps: a company counts toward #262's 25-company cap exactly as before (years only this check caught are left out), and companies with a year only this check caught have their own cap (`NIO_WIDE_MAX` 25): above it those years are not blanked (#262's and the list's still are), named with '!!' and a gate warning, and kept out of the next run's 'already caught' set (`wide.held`) so a fault stays capped. Every run logs one line with counts per path (years seen, caught, consolidated/separate, this year/older, caught only by this check, new companies, hybrids skipped, E1 by the zero rule), and a '!!' line naming suspicious companies it could not see for lack of evidence (also a gate warning). Hand list: the 18 known-wrong rows (#268) the check now catches stayed on `data/nio_known_wrong.csv` until the first live publish showed each of them caught by the check itself (`self`), so a failed DART re-read on the first run couldn't put a wrong figure back on screen. That publish (12-18, update run 50164129738, data e9a14e59, pxDate 12-17) showed all 18 as `self`, with the same years blanked and the same lines as the list gave (this year: E1 on 에너토크 and 재영솔루텍, the blank on 오디텍 and 엔케이젠바이오텍코리아; 14 older years), so #278 (2026-12-18, branch `claude/nio-hand-trim`) took them off the list; an offline replay of the step on that day's data gives the same blanked years and lines with and without them. 4 rows stay for good (모두투어 2023–2025 and 알체라 2023: minority shareholders, so the wider check never sees them and only #262's sum check can catch them once their evidence is read; on 12-18 it caught 모두투어's three from the evidence the list's `nio2` re-read fetched, and only the list blanked 알체라 2023). Replay on the 12-17 data (219 statements, 100 DART calls in the session): 21 more figures blanked in 13 companies, none un-blanked; this-year E1 on 6 more pages (삼익제약, 티케이지애강, 이노메트리, 에이치엠넥스, 파로스아이바이오, 쿼드메디슨), blank on 2 (아진전자부품 1.4%, 큐리오시스 1.3%: no minority line this year, as 오디텍), older years only on 5 (남광토건, 상지건설, 앱코, 오리엔트정공, 쓰리빌리언). **Next:** after the first DART-on publish, read the log's 「더 넓은 지배주주 순이익 검사」 line (expect about 40 years caught, 7 new companies, 0 unseen), the hand list line (22 rows, 21 self) and the re-read line (its 'left' count is the whole cache's and never reaches 0), and open 302430, 014950 and 009320. The 12-18 publish's log read 40 years caught, 7 new companies, 0 unseen, and the hand list 22 rows, 21 `self`; the 18 rows came off the list in #278. **Next (#278; replaced by #283's block above once #283 merges):** after the first DART-on publish with it, the hand line must read 「목록 4줄 → 비움 4건 (E1 1 · 비움 0 · E2 3) · 그중 검사가 스스로 잡은 줄 3」 (or 4 `self`), and 「지배주주 순이익을 비운 회사」 must still name the same 26 companies and 51 years as 12-18 (plus any new filings), with the wide record's `noEv` 0 and no cap; if any of the 18 years comes back on screen, revert #278. Known trade-off: a run whose cap trips, or that restores a cache from before 12-18 and whose own re-read also fails, shows those years for that run, with a gate warning.

**US 실적 tab says when Yahoo sent no ROE or 영업이익률 (branch `claude/us-ynone-saywhy`, 2026-12-17, #275; Jack's 12-17 answers, question 6; `fetch_data.apply_us_info` · `us_yno_line` · UNITS, `src/v2/company.js` usYahooNoOf, `src/v2/cotabs.jsx` EarnTab, `src/copy/v2.js` `co.earn.usNo`, new `tests/test_us_yahoo_blank.py`, smoke_v2 `scene_us_yno`; no gate change; live from the first publish after the merge):** `apply_us_info` writes data.json `yNo` = the fields among ROE · 영업이익률 · 차입금 비율 (US_YNO_FIELDS) Yahoo sent no value for (missing, null or not a number), never one it dropped as out of range or `us_info_cuts` blanked, company shares only, cleared every time; the run logs "· 야후가 값을 보내지 않은 칸 (data.json yNo): ROE n · 영업이익률 n · 차입금 비율 n". The 2.0 US 실적 tab shows Jack's 「{names} 자료를 받지 못해 비워 두었어요.」 once under its figures (in their place when neither is left), names in the order ROE · 영업이익률 joined by "·", for a figure blank there and listed in yNo; never with `fcur`, never a ROE with `qeq` below 0. With the marks the run would write (Yahoo details of 12-17 for the 73 companies with a blank ROE or 영업이익률): ROE on 12 pages (ARGX, ARXS, BA, BSP, BUD, CBRS, FERG, INIO, MTD, QNT, SPCX, SUPN), ROE·영업이익률 on FISV. Still without a line (for Jack): ROE dropped as out of range (KOD, NTNX, CLX, HPQ, MIRM), 영업이익률 cut or dropped (20: ERAS, ERIC, IMVT, KOD, KSPI, ORKA, PCVX, PRAX, SMMT, SYRE, VFS · ABVX, AUR, CGON, CYTK, DNTH, MSTR, QNT, ROIV, RVMD), ROE with equity below 0 (38), VFS (statements in VND). Jack's "부채비율 too": the US 실적 tab shows no 차입금 비율 (US debt is labelled 차입금 비율, never 부채비율), so the line is never named there. The US debt figure does show, and goes blank with no line, in three other places: 포트폴리오 만들기's 후보 receipts (the 「차입금 비율 (차입금 ÷ 자기자본)」 row is left out; so is the US ROE row), the company page's 8-card sheet (재무 안정 and 수익성 rows read "–" with only the general dash line) and 종목 순위 재무 안정 (the company is left out of the list); 92 of 768 US companies had no debt figure on the 12-16 publish. A follow-up for Jack (app-only: the daily run already lists `debt` in yNo). **Next:** after the first publish, the log line and `yNo` on those 13 (plus ROE-less companies with equity below 0, which the app leaves out), then BA → 실적 (ROE line under 영업이익률) and FISV → 실적 (ROE·영업이익률 line alone).

**US companies whose own fine 업종 is under 5 say why (branch `claude/us-subgroup-small`, 2026-12-17, #273; Jack's 12-17 answers, design chat item 2; pipeline `fetch_data.assign_industries` · `ind_fine_lines` + `src/v2` (company.js `fineGroupOf` · `roePbrMapFine`, company.jsx Fit, cotabs.jsx ValueTab · Scatter) + `src/copy/v2.js` (`co.fit.indFine`, `co.map.fine`, `co.value.fine`) + new `tests/test_us_fine_groups.py` + smoke_v2 `scene_us_fine_group` (390 light and dark, 320); no gate change; live from the first publish after the merge):** #266 left APP · OMC · TTD (미디어·광고 3, beside 엔터·콘텐츠), NTES · TTWO (게임 2, beside 소프트웨어 · IT 서비스 · 인터넷) and DOW (화학 1, beside 정밀화학·소재) without a mark (review B1: their family has more than 5, so #266's lines would be false). `assign_industries` now writes data.json `indFine` = the company's own fine group (the group the table first gave it, before merging up) on each such US company (`held`: its wider group was dropped while a group under it was kept), only when fewer than 5 US companies have that fine group and that group is a lowest-level one (no kept group under it, review N1: a company whose own group is the umbrella over a kept group, e.g. BHP · RIO under 철강·금속 if 비철금속 ever reached 5 on its own, gets no mark and stays on #266's held log line); US only (the lines say 미국 회사), never with `indSmall`, never on a company with a group, an ETF or a fund; cleared on every run, so a company whose fine group reaches 5 (and gets a group) loses it. The run logs "· 세부 업종이 5곳이 안 되는 미국 회사: n (…)" right after #266's lines. 2.0 reads the mark through `fineGroupOf` (only where the data agrees: no US listing has that group as its own, fewer than 5 listings carry it; otherwise no line and one console warning) and shows Jack's three lines: 8-card sheet in the switch's place, 가치 자세히 map card with its title (when the company has its own ROE and a PBR above 0), 가치 tab under 「업종과 비교할 자료가 부족해요」. Offline replay of the step on the 12-16 publish: `indFine` on exactly the six (media 3, game 2, chem 1); no `ind` or `indSmall` change against `main`'s code; all six have their own ROE and PBR, so each page gains all three lines (checked at 390 px, light and dark, on that data with the marks added). Not CRH · MLM · VMC (`indSmall`: #266's lines), FISV (in IT 서비스 since #271: no mark on the replay with #271) or any company in a group. Known gaps, unchanged (questions for Jack): CRH · MLM · VMC's 가치 tab shows 「업종과 비교할 자료가 부족해요」 with no reason under it (Jack's new 가치 line is for the six), and the 요약 tab's 가치 tile of the six still reads 「업종 비교 자료가 부족해요」 with no reason (Jack gave lines for three places only; review N2). **Next:** after the merge, the first publish's log line (6: APP·OMC·TTD · NTES·TTWO · DOW) and data.json `indFine` on those six only, then on the live site APP (기준 카드 8개 모두 보기 → the line; 가치 → the line under the headline; 가치 자세히 → the map card's line), CRH (#266's lines, none of these) and AAPL (switch and map as before).

**배당성향 line where the owners' profit check blanked the profit (branch `claude/v2-saywhy-1217`, 2026-12-17, #272; `src/v2/company.js` payoutNioOf, `src/v2/cotabs.jsx` DivTab, `src/copy/v2.js` `co.div.payoutNio`, new `tests/test_v2_payout_nio.py`, smoke_v2 `scene_payout_nio`; app only, no data, gate or pipeline change; live once merged and deployed):** Jack's 12-17 answers, design chat item 3 (오디텍): a Korean company that paid a cash dividend this report year (corp.json `cash3[0]` > 0) and whose this-year 지배주주 순이익 the owners' profit check blanked with PER · EPS · ROE (repair.js `nioNa`: #262, or #268's known-wrong list through the same path) had its 배당성향 card disappear with no line (#262 review S1 keeps the whole company's profit out of the owners' place). Now the 배당 tab shows 「공시된 지배주주 순이익이 다른 재무 숫자와 맞지 않아 배당성향을 비워 두었어요.」 once in the card's place, after 100만원어치. Not for a company that pays nothing (엔케이젠바이오텍코리아), an E1 company (card kept on the whole profit), an older-year blank (E2), a page with its own line (no statements, 우선주, statements not in won, the unit check), a US company or a file before exact data. The 12-16 publish has no blanked company (0 pages); from the first DART-on publish after #268, 오디텍 080520 (its card read 78% on the wrong 13.2억 before). `tests/test_nio_guard_app.py`: one docstring updated (comment only). **Next:** after that publish, open 080520 → 배당 (the line, no 배당성향 card) and 005930 → 배당 (card as before).

**FISV's empty Yahoo record filled from Yahoo data the run already reads (branch `claude/us-fisv-fill`, 2026-12-17, #271; `fetch_data.py` us_sp500_home · us_prev_fcur · us_sp500_usd · us_size_pick_prev (size cache `qrevY`) · us_g3_quarters · us_div_none · us_fill_step · us_fill_safe, `us_no_dividend_12m(div_none=)`, data.json `usFill`; `data/industry_overrides.csv` FISV → it_service; new `tests/test_us_fisv_fill.py`; no app, gate or wording change; live from the first publish after the merge, growth from the second):** Yahoo's company record for Fiserv has had no industry, statement currency, ROE, margin, revenue growth, debt or yield since 10-31; it was the only US company in `usFcurUnknown`, the size step skipped it and its 실적 and 배당 tiles read 「자료가 없어요」 with no reason. (1) Industry by hand: IT 서비스 (Yahoo's search listing: Information Technology Services, as FIS and JKHY). (2) An S&P 500 member Yahoo gives no statement currency is counted as dollar statements by the foreign-company check's own S&P 500 rule (S&P 500 = 10-K filer, minus the 21 hand-listed foreign companies; only on a day the S&P 500 list is trusted and the previous publish was read; never for a company the previous publish had with non-dollar statements (`fcur`), so the gate row 「어제 재무제표 통화가 있던 미국 종목이 오늘 통화 없음」 fails exactly as before, review B1), logged "야후가 재무제표 통화(financialCurrency)를 주지 않았지만 S&P 500 회사라 달러 재무제표로 본 회사 n곳"; it leaves `usFcurUnknown` (the gate's warning row passes) and the size step fetches its qrev · qeq. (3) Revenue growth only when Yahoo's record has neither `revenueGrowth` nor any financials (a company with financials but no growth is Yahoo's own call: AGNC's negative quarterly revenue would give −259%), from the size cache's latest quarter and the same row's quarter a year earlier (350–380 days), both above 0 (review S1), only while that quarter is confirmed as the latest reported one (Yahoo's `mostRecentQuarter` within 7 days, or, without it, a quarter end at most 90 days before the US price date); checked against 21 companies Yahoo gives growth for: within 0.05 points for the 13 where the conditions hold, up to 3.2 points where they don't (a table one quarter behind; banks and REITs whose quarterly row is not total revenue). FISV: −1.3% (Q3 2026 5,196M ÷ Q3 2025 5,263M, equal to its 10-Q). (4) 0% yield only for the same empty records (no financials at all; review N3: a company with financials but no yield stays blank and is counted in the log), when Yahoo gives no yield, its 12-month dividend is 0 and this run's price download has no dividend in 365 days and no day with a blank dividend value (Jack's 11-13 rule, `us_no_dividend_12m`, whose docstring wrongly said the run downloads no dividend events), and never for a company the previous publish had with non-dollar statements (review round 2 S-A: a 0 there would have turned the same gate row's warning 「통화 정보 · 숫자 없음」 into the failure 「통화 정보 없이 숫자 있음」; it stays blank, `usFill.dyBlank` "fcurY", logged with "!!", so the row behaves exactly as on `main` in both directions). Every fill and every blank is logged with counts and names. Effect on the 12-17 data: FISV 「매출이 비슷해요」 (최근 분기 매출, 1년 전보다 −1.3%), 「배당이 없어요」 (배당수익률 0.0% · 야후 파이낸스 기준), 「업종보다 싼 편이에요」 (PBR 1.19배 · 업종 4.92배); IT 서비스 median 5.55 → 4.92: ACN and SAIC 싼 편 → 비슷, EXLS and WSE (1.254 × the median) 비슷 → 비싼 편; every IT 서비스 company's 8-card 업종 ranks move (JKHY 가치 상위 50% → 하위 54%, CDW 배당 하위 54% → 상위 50%) and 93 of 768 US companies' market-wide 배당 or 성장 ranks move about 1 point (review S2). FISV's growth goes blank around 12-29 (90 days after 09-30) until Yahoo's table carries the December quarter (report expected about 2027-02-10), and blinks the same way every quarter. **Next:** after the merge, the first publish's log lines (S&P 500 rule 1곳 FISV; growth 0곳 with FISV "크기 보관본에 없음"; yield 0 1곳 FISV) and its `usSize.pending` 0 with FISV's qrev · qeq (pending 1 = FISV's first fetch failed, not a cache loss), then the second publish's growth line (1곳 FISV −1.3%), and on the live site FISV's 요약 · 실적 · 가치 · 배당 tabs and ACN's 가치 tile.

**무상증자 counted in whole new shares (Jack's answer 1 of 12-16; branch `claude/kr-bonus-whole`, 2026-12-16, #269; `src/v2` sdiv.js · held.js · lots.js · splitline.js · records.jsx + `src/copy/v2.js` rec.bonusPart + tests + docs; no gate or pipeline change; merges before the 주식배당 switch-on #263; live once merged):** every 무상증자 (a data.json split row that a `bonus` receipt of splitsKr.rows names, same code, day and ratio) now goes through #256's machinery instead of × r: from its 권리락 day a holding gets floor(shares its records held before that day × (r − 1)) new shares, event by event in date order together with the 주식배당 (splits and 병합 keep × r), each record set (a portfolio, or a history entry until its `out` day) on its own, sales between events counted. 셀트리온 100 shares bought in 2016: 104 today (×1.04 gives exactly 4) and 133 once #263 is on (133.12 without this PR); HLB 028300 10 bought in 2022: 10 (10.5 before; 100 → 105, and 109 with #263). Where any record set dropped a part of a share, the 기록 sheet shows Jack's line `rec.bonusPart`; otherwise the existing `rec.bonus` line stays. Storage is unchanged (`deck.splits` keeps {t, date, r}, the marks live only on the view, `VIEW_SPLITS` moved to sdiv.js), so the store's own check still reads the 무상증자 × r, never below the screen's count (it can still lack a part the screen's count has: the 117670 case below). One exception, per record set and stock (review B1/S1): when its own records do not read back with every 무상증자 whole (a sale takes the stock below 0, or a part-share sale on or after its first 무상증자 sells a part the whole count does not have: records saved while 2.0 counted the parts, such as HLB's 10.5 sold, a 0.5 part sold, or 11 of 한미약품's 11.487 sold), that stock's 무상증자 stay × r with the old line (`held.js` bonusKeep; remembered per purchases list, which relies on record lists never being changed in place). A sale made now is checked against the reading the records had before it (`BONUS_KEEP`, records.js checkSale; sellAllUnits), so a sale never switches the reading: a part a later 병합 leaves can be sold (203400 2.4주 → 2), a 금액으로 넣기 holding sells out to 0, and more than the whole count is refused. A 지우기 (checked under the old reading, then read afresh) or a back-dated 샀어요 can switch a stock's reading either way, always with the matching line; both need records that already don't add up (review round 2, S2). **The form runs the store's own check first (review round 2, the 117670 case):** where a 병합 comes before a 무상증자 the screen's whole count can show a part the store's × r count lacks (117670: 10:1 병합 2025-07-09, then 1:1 무상증자 2026-10-21; 15주 read 2.5주, the store 3). records.js checkSale and checkPurchase now build the portfolio exactly as withRecord saves it (`deckWith`) and run the store's `deckProblem` on it (`storeRefusal`): its part-share refusal of that stock becomes why "input" on the quantity (`plan.badInput`, the line a part on a whole holding already gets); the store check itself is unchanged. So selling that 0.5 (or 팔고 빼기's 2.5) dated after the 무상증자 is refused in the form, no longer taken and then failed with `store.unavailable`; dated on the 병합 (or any day before the 무상증자) it saves. withoutRecord already ran the store's check (`rec.delFail`, never the storage line) and is unchanged. Any other store refusal of a new record (e.g. more sold than held where the screen's count says otherwise: no approved line is true there) still ends in `store.unavailable` as before, so 팔았어요, 팔고 빼기 and deletion answer as main's code does on decks without a 무상증자 (tests/test_v2_split_round.py). One change there: a back-dated 샀어요 on a 병합 deck that would leave a part sold after it with no part (15 bought, 1:10 병합, 0.5 sold, then 5 bought before the 병합) was taken and then hit `store.unavailable` on main; it is now refused with `plan.badInput`. Known limit: such a holding cannot record selling its last part after the 무상증자 (only 117670 in the 12-15 data); Jack accepted that on 2026-12-17 (his answers to the 12-17 midday update, Q1: "yes. Merge #269, then #263"; review round 2, S3); he writes a clearer line once he has the one-sentence reason, sent in the 12-17 evening update. Holdings left out for an unconfirmed share count (`nofile`, `hold`, `spNo`) are left out on exactly the same days as on `main` (the 35 stocks with both on the 12-15 data, 1, 7, 10 and 100 shares bought before each 무상증자: 144 cases, live and with #263 simulated). **Rollback:** a plain revert is safe at any time (nothing new is stored); a record set that sold its whole-share count meanwhile would show the part (e.g. 0.5주) again after a revert. This PR builds on #256's `sdiv.js`: a revert of #256 now needs this one reverted first. **Next:** #263 merges `main` and re-runs its checks (셀트리온 then reads 133); Jack's take-back line (answer 3) waits: the published `out` row cannot tell a row taken back because it was wrong from other removals (only free text differs).

**Yahoo's blank S&P 500 close (branch `claude/us-index-blank`, 2026-12-17, #270; `fetch_data.py`, `already_published.py`, one warning-only
gate row in `validate_data.py`, two new test files, RUNBOOK; no screen, wording or source change; live from the first run after the merge):**
on 12-16 Yahoo's ^GSPC close for 12-15 was blank for hours; `_yf_close` drops a blank row, so five evening runs set the US date to 12-14 and
were held (「날짜가 뒤로 가요」), and `already_published.py` (which built its US calendar from ^GSPC days with a close) started them as full runs.
(1) `fetch_us` now downloads the stocks before it sets the US date, and `us_index_prev`: when ^GSPC has no close for D, the last finished
US trading day (`us_last_complete_day` judged against `data/market_holidays.csv`, so a real US holiday never triggers it and a day the
table does not cover is never judged), it reuses the previous publish's D close as the D row only if that publish has D (data.json
`usPxDate` = D, macro.json `idxHist.SP500` last row and `asOf` = D, both files the same `publishedAt`), Yahoo's last bar is the trading day right before D (blank on D
alone) and the 5 rows before it all match Yahoo within 1 cent, and at least 98% of the requested US tickers have their own finite D bar (counted before any
cut). Then the US date stays D, every US stock keeps its D close, `idxHist.SP500` ends on D (the gate's 「지수 이력」 row still checks
last row = `usPxDate`), the log says 「!! 야후 S&P 500 종가가 비어 있어요 (D) → 직전 발행본의 같은 날 종가 X 를 썼어요 · 그날 봉이 있는
미국 종목 n / N …」, data.json `usSrc.idx` records it (only on such a day; a normal day's file is unchanged) and the new row 「S&P 500
종가 출처 (usSrc.idx · 경고만)」 warns (never fails; PASS 「야후」 otherwise). Anything else is exactly as before, with a log line saying
why. (2) `already_published.py` takes the expected US day from the holiday table, Yahoo only as a cross-check (a Yahoo close on a day the
table calls a holiday raises the expectation), counts the US side as in when the published `usPxDate` is at least that day and not after the
last finished weekday, and uses the weekday rule when the table can't be read or the Yahoo calendar is missing (as before). Korea is
unchanged. Known trade-off: an unscheduled US closure the table doesn't know (e.g. a day of mourning) makes that day's scheduled runs full
runs that publish nothing (the safe direction). Naver as a second S&P 500 source needs Jack's yes and is not used. **Next:** after the
merge, the next scheduled runs' check lines (「· 미국 휴장일 표: …」, and on a blank day the note 「야후 ^GSPC 의 마지막 종가는 …」).

**Known-wrong owners' profit figures off the screen by name (branch `claude/owners-known-wrong`, 2026-12-16, #268; new `data/nio_known_wrong.csv`, `fetch_data.py` load_nio_hand · nio_hand_mark · nio_hand_report + a hand reason in `nio_guard` + re-read tag `nio2`, a warning-only addition to the 「지배주주 순이익 검사」 gate row, new `tests/test_nio_hand.py`; no app or wording change; live from the first DART-on publish after the merge):** Jack's answer A1 of 12-16 ("A warning in the log is not enough for figures we know are wrong … take the known-wrong figures that #262 won't catch off the screen by name, with those same lines"). The 12-16 sweep confirmed 32 wrong owners' profit company-years in 19 companies; #262 catches 8. 22 of the other 24 (13 companies) are rows in the list (디지캡's 2 are left out: it is on separate statements, which #262 never blanks, 2.0 already shows its whole profit, and listing them only added a daily gate warning; review S3), each with the code, name, year, field (`nio3`), the published value, the right value from the same filing (blank for 오디텍, whose filing contradicts itself), the cause and the 사업보고서 receipt. Before `nio_guard`, `nio_hand_mark` marks a row only when today's figure for that year still equals the listed value (±0.05억); `nio_guard` then treats it as a failed year (reason `hand`), so it takes #262's own path: this year → E1 where the minority part is under 2% (`nio_minority`), else PER·EPS·ROE blank; an older year → that year only (E2 where a card needs it); a listed company on separate statements would not be blanked, as in #262. Listed years don't count toward the 25-company cap and are blanked even in a capped run. The list never stops the publish: an unreadable file or row, or a row that no longer matches (company gone, year out of the 3, value changed), is skipped and named with '!!' in the run log and as a gate warning (data.json `nioChk.hand`); a row the check now catches by itself stays on the list, is still blanked and is only named on a '·' line, never a warning (review: a row yellow every day would hide a real problem). Every run logs "손으로 확인한 틀린 지배주주 순이익: 목록 N줄 → 비움 n건 (E1 a · 비움 b · E2 c) …". The list's this-year companies are read again once for the 3-year evidence (tag `nio2`, ≤ 5 statements, inside `DART_REDO_PER_RUN`). Emulated first publish on the 12-15 data: 22 of 22 blanked (E1 3: 에너토크, 재영솔루텍, 모두투어 · blank 2: 오디텍, 엔케이젠바이오텍코리아 · older years 17, of which 미래산업 and 알체라 show E2 and 15 were on no screen), 9 rows then caught by the check itself after the re-read, 0 stale; the count line is '·'. Review round 1 found 6 more years with the same filing error, all small (삼익제약 2025, 티케이지애강 2025 and 2023, 이노메트리 2025 and 2023, 남광토건 2023: the owners' line carries total comprehensive income in all three years of those filings), so the total is at least 38 company-years; they are not listed because #262's rule would blank PER·EPS·ROE on two this-year ones over a 1.7–4.5% error (삼익제약, 티케이지애강; 이노메트리 2025 would get E1) and blank the older-year cards of three over a 0.4–2% error (Jack decides). Open wording question for Jack: 오디텍's 배당성향 card leaves the 배당 tab with no line (#262's choice for blanked companies). Per-row table for Jack: the PR body. **Next:** after the first DART-on publish, read the log line and open 049630, 080160, 080520 and 025560; once the wider check (sum test without a minority line, and on separate statements) lands, it replaces the list and only the rows it still misses stay. Done: the wider check (#274) landed 12-17, and #278 (12-18) took the 18 rows it catches off the list; 4 rows stay (모두투어 2023–2025, 알체라 2023).

**Old app 배당 bars on today's share basis for split companies (branch `claude/old-div-trend`, 2026-12-16, #265; `src/data.js` krDivAdjBars, `src/corp.jsx` 배당수익률 tile, rebuilt `baepsae.html`, new `tests/test_oldapp_div_trend.py`; no 2.0, gate or wording change; live once merged):** the old app's 기업분석 labelled the 3-year dividend bars from the raw report DPS (`dps3[0] < dps3[1] × 0.97` → 감소), so a split or 무상증자 read as a cut (12-16 audit: 11 pages, 리노공업 3,000 → 800 = 600 → 800 per today's share). Narrowed to the one case 2.0 converts: divSt adj with a dividend this year, last year's figure, a verified yield (dyt 0–30), a report year (where 2.0's 배당 tab draws bars) and the latest year not recalculated (dpsF[0] 1 or blank; review B1: where the share count changed after the latest report, 2.0 pairs the line with its adjNote under the per-share figure, which the old tile lacks, and all three years are on one basis anyway). There the bars and label use 2.0's whole-won dps3a (krDivHistory) with the old ±3% band, and 2.0's co.div.barsAdjNote (byte-identical; the test reads `src/copy/v2.js`) shows where 2.0 shows it. Every other tile renders exactly as on main (the test keeps a frozen copy of main's tile code; on the 12-16 data only 38 adj tiles change, nothing else on any of the 2,470 pages). Labels on the 12-16 data: 감소 201 → 191, 증가 699 → 708, 유지 1,461 → 1,462 (10 감소 → 증가 · 유지, 3 유지 → 증가). Still raw, as before (pre-existing gaps for Jack): divSt nc and nd pages (19 payers show 「감소」: 탑런토탈솔루션 336680 clearly wrong, 3 right, 15 not decidable from the data), 아이퀘스트 262840 (2023 bar drawn tallest; per today's share 2025 is), cuts to 0 and no-dividend pages. **Next:** after the merge, open 058470, 000860, 005930 and 012450 in the old app (`baepsae.html?from=app#corp=CODE`).

**CI test repair (branch `claude/test-hold-days`, 2026-12-15, #260; test only, no app, wording or gate change):** from the 12-15
publish, `tests/test_kr_split_old_holdings.py::test_every_entry_of_the_repositorys_data_json` failed with `main`'s code and on every PR
(main's last CI run, before the publish, was green). It read the published `splitsKr.nofile` and the stocks' `spNo` marks but not
`splitsKr.hold`, which the app's `readHold` has joined to those days since #223. 270660's new `bwait` days (2021-02-17, 2022-09-06, from
#229's seed) surround its unconfirmed split day (`nofile` 2021-07-28), so the app rightly leaves out a holding bought on 2021-07-28 and
the test expected it to count. The test's `_days_of` now adds every hold entry's day as `readHold` does (any source; "" for an unreadable
day), and the test checks every day of each stock: the day before it is left out, the day itself is left out unless it is the latest
(review B1: checking only the earliest and latest days would have accepted an app that drops some days). 662 stocks checked (was 5 on
the 12-15 publish). The daily run does not run this test, so no publish was held. Next: nothing; the other open PRs pick this up when
they merge `main`.

**Jack's answers of 12-13 (all 14 questions; file relayed from the design chat): work continuously until Wednesday 12-16 21:00 KST
or about 95% of the week's usage, up to 4 helpers. Order: merge the 5 held PRs (#232 → #228 → #229 → #224 → #222), then 12b (small
무상증자 become exact rows, DART-confirmed only, daily run included) and 12c (주식배당 by the filing's ratio), the split hand-checks, the
dark-mode fixes, the say-why lines, the share-count follow-up, then v17.6 3c and branch protection. 12a (leave small-issue holdings
out) is no.**

**Say-why lines, batch G (Jack's answers of 12-13, § 4, audit rows 5, 6, 22 and 29: his newer words in place of older approved lines,
plus row 49's follow-up; branch `claude/v2-saywhy-g`, 2026-12-14, #255; 2.0 screens + copy + tests, no gate change; Jack's yes to all five rows on 2026-12-17 (his answers to the 12-17 midday update); live once
merged):** each only where it is literally true, counts on the 12-11 data. (5) the 내 점수 meter says "거래대금이 하루 5억원보다 적은 종목과
우선주는 처음부터 빼고 셌어요." ("처음부터" holds: engine.screen drops both before the 빼기 switches count anything). (6) "필요한 자료가 없어
재무 경고 신호를 다 확인하지 못했어요." wherever "필요한 자료가 없어서 확인하지 못했어요." showed (회사 재무 경고 card 123 pages, 두 종목 비교
cell, 담기 sheet, 재무 경고 0개 rule tile); the count line co.warn.uncheckedN keeps its words (92 pages). The words are Jack's; the
placement is the session lead's, and Jack said yes to it on 2026-12-17: the audit wrote row 6 for the case where some checks
ran, under "확인한 재무 경고 신호는 없어요" (the alternative: the new line only there, keeping the 11-14 line where none ran). (22) a 우선주's line reads "우선주예요.
회사 숫자는 보통주 페이지에서 볼 수 있어요."; the whole line is a button, its second sentence underlined, that opens the common share's
company page (code with last character 0, the pipeline's pair) on the company page and the 관심 종목 card (59 of 59 우선주 pages link;
두 종목 비교 keeps the words without a link). Only whole sentences are underlined: smoke_v2's visible-text check traces each piece on
screen to a whole approved sentence, so two words cut out of one would fail it.
**Known limit (row 22):** when the common share has no company page in today's data, the line shows without a link, exactly as main does;
then the words claim a page 뱁새 doesn't have, as main's line already does (0 pages on the 12-11 data). (29) "기준 점수를 매길 수 없는
우선주·ETF {n}개({names})는 비중 계산에만 넣었어요." when every unscored holding is a 우선주 or an ETF (104 of 108 one-stock cases); with a listed
fund that is not an ETF or KRX 금현물 (088980, 415640, 094800, 04020000) the older "…처럼" line stays. (49) a US page no longer adds
"원화는 {md} 환율 {fx}원으로 바꾼 값이에요." under "약 {won} · {md} 환율 {fx}원", which dates the rate itself (0 today; 768 on a day the rate's
date differs). Jack's 12-13 table gave only the won line's wording (#251); he said yes to dropping the older sentence on 2026-12-17, which also
covers the PR's three test edits for it (they remove an assertion that a line shows; listed under 안전 규칙 변경). **Next:** the live check after
the merge (a 우선주 page's link, a US page's won line, 재무 경고 on a page with missing data).

**주식배당 switched on (12c, the switch-on; branch `claude/kr-sdiv-switch-on`, 2026-12-16, #263; `validate_data.py` (the two switches,
the date rule `kr_sdiv_day_check` / `kr_sdiv_day_ok` on the 주식배당 calendar `kr_sdiv_cal`, the count line), `data/krx_closed_past.csv`
(new: KRX's closed weekdays 2016–2025), `fetch_data.py` (the same date rule; a date the calendar cannot tell is held, a `date` refusal
is retried; the count line), 2.0's record forms (`records.js` `sdivSince`, `records.jsx`, `plan.jsx`, `src/copy/v2.js` `rec.sdivPrice`),
tests (`tests/test_kr_sdiv.py`, `tests/test_kr_sdiv_whole.py`, a `smoke_v2.py` scene), docs; category 2, Jack's yes of 12-16 (answers
F1, F2, F4), two reviewers (r263a, r263b: no blocker; their should-fixes fixed); live from the first publish after the merge; merges
at least one day after the reader (#256) is live):** `KR_SDIV_ROWS_ON` and `KR_SDIV_EXACT_ON` become True
(`test_switches_are_on_after_jacks_yes` pins them). The first run publishes the 280 seed rows (103 simple ratios, 177 exact; 93 stocks),
each with its `sdiv` receipt, and the reader counts them in whole shares. Two gate loosenings: the splits row accepts a non-simple ratio
with exactly one passing `sdiv` receipt, and splitBlank no longer counts a new row with a passing `sdiv` receipt as bad; both only when
the filing matches the row on the date (the row's date is the T+2 배당락 day of the filing's 배당기준일 on KRX's calendar, exact for
every row from 2016 to the holiday table's last day, 2027-12-31; a date the calendar cannot tell is refused by the gate and held by the
pipeline until next year's holiday rows are in; new and stricter, F1) and the ratio (to 10⁻⁹, as before). Every run logs
`· 주식배당으로 설명된 비율 변경: n건 …` (pipeline and gate; 280 · 177 · 280 on the first publish; 「세지 못했어요 (…)」 with the reason if
the count fails). In 2.0, a 샀어요 · 팔았어요 dated before a 주식배당 with no price typed is refused with Jack's line
「주식배당 전 날짜의 거래는 거래한 가격을 직접 적어 주세요.」 (F2; a split alone keeps 「날짜·수량·가격을 다시 확인해 주세요」); two
portfolios round down separately (F4, as built). On real data 셀트리온 100 shares bought in 2016 read 133주 (128 from the eight
주식배당, then 5 whole shares from its 2025-06-09 무상증자 ×1.04, which #269 counts in whole shares; a broker shows 133) with 9 lines on the
기록 sheet; HLB 100 shares bought before its 2022-12-28 주식배당 read 109 (10 read 10, as today); 서린바이오 10 stay 10. Review r263b S2 (a later
무상증자 kept its fraction) is settled by #269. Merged on Jack's yes of 12-17 (Q1: "Merge #269, then #263"). **Rollback:** reverting this PR alone is safe (no new rows;
published rows and receipts stay, the gate keeps them, the reader keeps counting them), **except between the first publish with rows
and the next publish**: then the reverted gate's `--live` check (deploy, watchdog) fails '주식 분할 목록' on the 177 non-simple rows, so
revert after the next publish, or re-run Deploy after it (review r263a S2). Never revert the reader once a row has published (RUNBOOK
'주식배당', Rollback). **Next:** the first publish's check (280 new rows, the count line 280 · 177 · 280, no new FAIL, one first-day
warning) and a 셀트리온 holding from before 2024-12-27 on the live site (133주); add 2028's rows to `data/market_holidays.csv` and
confirm 2027-05-03 / 07-19 this month; F3 (a line for a 주식배당 taken back by hand) is "not yet"; 셀트리온's compact 기록 sheet (Jack's yes of 12-17, a follow-up PR).

**US groups dropped for size get a mark (Jack's 12-16 answers, H: "Pipeline mark for the 9 dropped US groups: yes"; branch `claude/us-small-groups`, 2026-12-16; pipeline (`fetch_data.assign_industries` · `ind_small_lines`, `data/industry_us.csv`, `data/industry_overrides.csv`) + `src/v2` + tests + docs; no new words, no gate change; live from the first publish after the merge):** `assign_industries` drops a group with fewer than 5 companies in its market (after merging it into its parent); each company of such a group now carries data.json `indSmall` = that group's id, but only when no group under the dropped one was kept in that market, so the whole family has fewer than 5 (review B1, Jack's 12-16 "Use each one only where it is true": DOW, merged into 화학·소재 and dropped while 정밀화학·소재 keeps 12 US chemical companies, would otherwise read 「같은 업종 회사가 5곳이 안 돼 …」, which is false). Never with `ind`, never on a 우선주, ETF or fund; cleared on every run. The run logs "· 업종 회사가 5곳이 안 되는 미국 회사: n (…)" and the same for 국내 (0 today), and on a line of its own the companies left unmarked for that reason, with the kept groups ("· 그룹이 빠졌지만 아래 그룹이 남아 표시하지 않은 미국 회사: n"). 2.0 reads the mark through company.js `smallGroupOf` (only when the data agrees: no listing keeps that group, fewer than 5 listings carry it; otherwise no line and one console warning) and shows Jack's existing row-48 line `co.fit.indFew` in the 8-card sheet (same place as for Korean companies) and #261's map line `co.map.few` on 가치 자세히 (`roePbrMapFewSmall`). Mapping (only where they belong): Yahoo "Other Industrial Metals & Mining" → metals 철강·금속 (BHP, RIO), "Broadcasting" → entertainment 엔터·콘텐츠 (NXST, beside FOX · FOXA · SKYD · DIS · SIRI; review S1), "Mortgage Finance" → finance (RKT; KSIC 649), and SharkNinja SN → appliance by company (`industry_overrides.csv`; Yahoo's "Furnishings, Fixtures & Appliances" also holds furniture makers, so the industry name stays unmapped and a new company there is logged). Offline replay of the step on the 12-15 publish (the replay with `main`'s tables reproduces every live US group): marked 3 (CRH · MLM · VMC, 시멘트·유리·건자재), each page gains both lines; left unmarked and unchanged 6 (APP · OMC · TTD beside 엔터·콘텐츠 14, NTES · TTWO beside 소프트웨어 66 · IT 서비스 13 · 인터넷 8, DOW beside 정밀화학·소재 12); BHP · RIO (metals 5 → 7), NXST (entertainment 13 → 14), RKT (finance 39 → 40), SN (hardware 11 → 12; US 가전 has under 5 and merges into it) gain 업종 rankings and a map; RKT, now a financial company (engine.isFin), shows 「금융회사는 해당 없음」 on 재무 안정 like the other 기타 금융 companies; knock-on: FCX · NEM · NUE · RGLD · STLD get a map instead of the too-few line, ANET · LOGI · P · SMCI · SONY get a map where they had none (5 of the 10 "one extreme peer" pages of 12-16 H), NWS's 가치 verdict moves 비슷 → 싼 편 (NXST raises the 엔터·콘텐츠 PBR median 2.19 → 2.32), the members of metals, entertainment, finance and hardware see their 업종 percentiles move by a few points, and 36 other US pages' market-wide 재무 안정 rank moves by 1 point (RKT leaves that pool). FISV (no Yahoo industry) has no mark and no line. Gate on the replayed copy: only "미국 업종 그룹 채움" moves; every group still ≥ 5. **BHP and RIO join 철강·금속 on Jack's yes of the 12-16 evening (Q5: "BHP and RIO go under 철강·금속. The other effects listed in #266, including NWS moving to 싼 편, are accepted"; it replaces his 11-14 "BHP/RIO without an 업종 group", RUNBOOK, PR #126).** To undo it, take the `Other Industrial Metals & Mining` row out of `data/industry_us.csv` with its test rows and these docs: BHP and RIO then keep no group, no mark and no line (as FISV), metals stays at 5 and FCX · NEM · NUE · RGLD · STLD keep #261's too-few line. **Next:** after the merge, the first publish's log lines (미국 3 marked · 6 unmarked; 국내 0 · 0) and data.json `indSmall` on CRH, MLM and VMC only, then on the live site: CRH (기준 카드 8개 모두 보기 → the line; 가치 자세히 → the map line), DOW and APP (neither, as today), BHP and NXST (업종 안에서 switch and a map), FISV (neither).

**배당 삭감 compares what it honestly can (the #241 follow-up found by its two reviews; branch `claude/v2-div-cut-zero`, 2026-12-14,
company page 2026-12-16; 2.0 rule check, company page and tests, Jack's line of 12-16 evening, no gate or pipeline change; live once merged):** the cut check compares this report with last year
(and last year with the year before when both are after the purchase report). A Korean stock whose history is not comparable as a whole
(`divSt` "nc" or "nd") used to stay 준비 중 even when those years could be compared. Now (`engine.divCutPairs`) a pair of years is compared
when (b) both are on today's share count (`dps3a`) as the report gave them (that year's `dpsF` exactly 1, or the year paid 0: a
year recalculated for a split or bonus issue is never compared, #249 review SHOULD 2, because the rule has no line saying so; 탑런토탈솔루션's
100 → 50 after its 1:1 무상증자 stays 준비 중), or (a) the later year paid 0 (`dps3` and `dps3a` both 0) after a year that paid more
than 0 as reported: a cut to 0 is a cut on any share basis, and the earlier year is shown as the report gave it. Every pair the check
needs must compare, on a report from the purchase year or later; otherwise 준비 중 exactly as before (with #241's line where it applied).
Never compared: marks 3 and 4, the #241 unsure list (divCheck proof.failT · proof.dataT · why.failT · raw.contra · prefOnly · dpsBad),
우선주, US stocks, files before exact data; a blank year is never read as 0, and a company that has not filed this year's report still has
last year's `fy`. The rule book (매수 계획) and 후보 고르기's 배당 감소 caution read the same pair. **On the 12-11 data, through 2.0's
modules (this head):** a holding bought on last year's report (what the check gives once next year's reports arrive) gets a verdict for
50 stocks: 27 from 준비 중 to 확인 필요 (22 cuts to 0 on any basis, the 10 "nc" ones that showed the row-9 line among them: 삼성SDI 1,000 →
0, SK이노베이션 2,000 → 0, 한화솔루션 300 → 0 …, and 12 "nd" such as AK홀딩스 400 → 0; OCI 2,200 → 0, 이닉스 and 신흥에스이씨 to 0 on
today's basis; 에코프로에이치엔 300 → 200, 우진엔텍 200 → 150) and 23 from 준비 중 to 괜찮아요 (HMM 600 → 700, 효성 3,000 → 5,000 …); the
two REITs stay 준비 중 with the row-9 line (below). A holding bought on today's report (every 2.0 holding saved so far) and 매수 계획 change
for 28 payers (26 from 준비 중 to the rule with its numbers, the 2 smaller cuts as the pre-purchase 확인 필요 pair on 매수 계획; the two REITs to
the row-9 line); 후보 고르기 names 배당 as checked for 84 more stocks, 27 of them with the 배당 감소 caution. The row-9 line shows for 39
held-last-year cases and 40 on 매수 계획 (this year or last year really not on today's basis, e.g. 한화에어로스페이스, and the two REITs). Test edit (listed in the PR): `tests/test_say_why_3.py`'s HMM · OCI ·
삼성SDI-like rows now expect the compared results (they pinned the old 준비 중, marked "not compared yet: follow-up"). **Company page (Jack's decision of
12-16 evening):** where only the year two back could not be put on today's share count (`engine.divTwoYears`: `divShareChanged`, the
cut check's first pair as the report gave it, the year two back with a report figure but no `dps3a`, a payer with a verified yield) and
the two years were paid on about the same number of shares (corp.json `cash3` ÷ `dps3` within 15%, the pipeline's `DRIFT_TOL`), `divKr`
gives the trend on those two years with `leftOut`: the 배당 tab shows the trend headline, two bars and Jack's line
「{y}년 배당은 지금 주식 수 기준으로 맞추지 못해 빼고 최근 2년만 비교했어요.」 (`co.div.twoYears`) instead of #241's years line, and the 요약
tile shows the same trend. On the 12-16 data 22 pages (15 늘렸어요, 5 비슷하게, 2 줄였어요: 에코프로에이치엔 300 → 200, 우진엔텍 200 → 150),
all with 2023 left out. Left as they were: 동운아나텍 and 케이엠 (#249 review B1: the new shares of a 주식배당 with record date 2024-12-31,
동운아나텍 10% and 케이엠 5% (배당락 2024-12-27; 케이엠 again 2025-12-29), did not get 2024's dividend, so 2024 is not on today's share
count either and Jack's line would not be true;
`splitsKr.sdiv.held` lists only the newest 30 of 280 rows, so `engine.DIV_TWO_YEARS_HOLD` names them, code → the last year paid on fewer
shares, with the seed rows in its comment; `divCutPairs` leaves out every pair that includes such a year, so both stocks show exactly as on
`main` on every screen (후보 고르기, 매수 계획, both daily checks, the company page) until a report moves past it; a test checks every row
against `data/kr_sdiv_seed.csv`, and #263's data rule replaces it; the
other 22 pages have no share count event in any of the repo's lists after their 2024 record date), 신한알파리츠 and 디앤디플랫폼리츠 (shares
paid +34% and +37% between 2024 and 2025: a 주주배정 rights issue sits between the two compared years too, so 2024 is not clearly on
today's share count) and the four divSt nd pages with the
same gap (SFA, 티쓰리, TBH글로벌, 포시에스: nd only says the factor could not be derived; SFA's and TBH글로벌's 2023 dividend tables don't add up
with their share counts). New test `tests/test_div_two_years.py`; `tests/test_say_why_3.py`'s HMM row now expects the new line instead
of the years line. **The cut check reads the same test (the session lead's decision, Jack's rule that a cut verdict which may exist only
because the share count changed is wrong):** `divCutPairs` case (b) compares two paying years only when the report's totals show they
were paid on about the same number of shares (`engine.divPaidShares`, within 15%; without the totals, not compared; a year that paid 0
needs no count). On the 12-16 data that changes only the two REITs on 후보 고르기, 매수 계획 and the daily check: back to 준비 중 (as on
`main` before #249), now with #241's 「주식 수가 바뀌어 작년 배당과 비교할 수 없어요.」 (`divNcVsLastYear`: an "nc" pair as reported whose
shares paid are apart), and no 배당 감소 caution. `tests/test_div_cut_pairs.py` fixtures carry report totals, plus a narrowing test.
Two stricter rules from the review (fixture tests in the same file): case (a) needs the earlier year's `cash3` blank or above 0 (S1: 국전's
10원 a share with a total of 0 is not a cut to 0, back to `main`'s 준비 중; EG's pair one year back likewise), and case (b) gives no verdict
when the drop is no bigger than the rise in shares paid (S2, `divDropWithinShareRise`: the total paid did not fall; 준비 중 with the row-9
line on an "nc" stock, the generic line otherwise; 0 cases on the 12-16 data). Review round 2 (S-a): `divPaidShares` also refuses a year
that paid 0 beside a paying year whose total is 0 or less, so case (b) can't read 국전's contradiction as a cut to 0 either (0 changes on
the 12-16 and 12-11 data).
**Next:** #263 (주식배당 switch-on) replaces `engine.DIV_TWO_YEARS_HOLD` and its guard test with a data rule, before the 2026
사업보고서 arrive (March 2027): 케이엠 has paid a 주식배당 every December since 2016, and the list only knows those in the seed; 포시에스 and other divSt nd
pages whose count really changed (a rule for "nd" pages, for Jack); 후보 고르기 has no line saying
why 배당 isn't among a REIT's checks (design chat); 탑런토탈솔루션's 「감소」 in the old app (raw 100 → 75; 50 → 75 per today's share),
pre-existing.

**Owners' profit check (branch `claude/kr-owners-profit-guard`, 2026-12-15, #262; `fetch_data.py` + a warning-only gate row in
`validate_data.py` + tests + Jack's three lines of 12-16 (E1, E2) in both apps; live from the first DART-on publish after the merge):** corp.json `nio3`
(지배주주 순이익 [fy, fy−1, fy−2], 억원) was copied from the 사업보고서's income statement with no check, and two pages were wrong without
saying so. 블랙야크아이앤씨 478560: its 2025 filing swapped the owners' and minority rows (owners 0.9 · 0.0 · 0.0억, minority −57.3 · 69.8 ·
62.1억, basic EPS −299 · 355 · 327원), so the page showed ROE 0.2% (really about −15%), PER 5.5 on an owners' TTM of 156.2억 (really about
98억) and a 지금 가격이 가정하는 것 sentence worked from a 0.9억 profit. HEM파마 376270: the 2023 owners' cell is 0 (whole −116.7억, EPS
−1,938원). Now `parse_dart_list` also keeps, per year of the same report, the minority profit and the company's basic EPS (`nioEv`: the
coded EPS row, else one uncoded row named 기본…주당…이익/손익/손실, which is where 478560's is), and `nio_guard` (after `blank_non_won`,
before EPS, ROE and corp.json) checks each year: owners + minority = whole within 0.2억, and the owners' figure has the EPS sign when EPS ×
today's shares is at least 1억 (on the loss side after that year's owners' hybrid payouts; skipped when they are unknown). A failing year's
owners' figure is blanked, never set to 0 or derived, because the check alone cannot tell which row is wrong (in 478560's swap the minority
row is wrong too). This year blanked: EPS/PER on the whole company's profit (`epsIn.b` "t", new `how` "chk", so the approved '지배주주 몫
순이익을 따로 공시하지 않아' line, which is for `how` "total" only, does not show: it would not be true), ROE whole ÷ whole, and corp.json
`nioChk` lists the blanked years; data.json `nioChk` keeps the run's counts. Must-have stocks keep this year's figure (blanking it would stop
the publish; a warning instead). A company on separate statements (`fs` OFS) is not blanked: its owners' figure is its whole profit, so
blanking changes nothing it shows; it is listed in data.json `nioChk.noBlank` with a loud log line and a gate warning. More than 25 hits
that are new against the last publish's record (`nioChk.hy`; all hits when there is no record; after a capped run only what it blanked)
blank nothing, and the gate row 「지배주주 순이익 검사 (nioChk · 경고만)」 warns (new hits by name, old ones as a count, every
not-blanked case), never fails. Companies without an integer `fy` are skipped and logged. Entries cached before this read have no evidence, so this year's coded EPS (`epsRep`) is the only check until they are
read again: the suspect consolidated statements (owners 0.0 with a whole figure, or opposite signs; 88 on the 12-15 data, one of them on
separate statements, so at most 87) once in the first DART-on run (tag `nio1`, inside `DART_REDO_PER_RUN`), the rest through the 90-day
revalidation (about 300 a run), which reaches the statements cached around 2026-11-08 only from about February 2027 (or with the March 2027
사업보고서). DART checks of 38 statements (30 calls) also found
JW신약 067290 2023 (owners 14.0억 + minority −0.2억 ≠ whole −374.0억), 아진전자부품 009320 2023 and 새론오토모티브 075180 2025 (both copy the
comprehensive-income owners' row into the profit row; caught only where the sign differs). Of the 29 other pages on the 12-15 list of
owners/whole gaps, 28 were checked against DART (042370's download failed) and pass, except 009320, which is wrong data after all (EPS +5원
against owners −4.6억); 한일철강 002220 2023 passes (0.0 is right: 740,696원). What users see after the first DART-on publish: 478560 PER 8.7 (EPS 385원, receipt "주당순이익 385원") with Jack's E1 line, the
지금 가격이 가정하는 것 card holding that line instead of its numbers, and 「순이익이 없거나 적자라 배당성향을 계산하지 않았어요.」 on its 배당 tab;
376270's 주가는 무엇으로 움직였나 reads 「2023년 지배주주 순이익은 공시된 숫자끼리 맞지 않아 비워 두었어요.」 instead of 「적자인 해가 있어서 …」. **Jack's lines (12-16, E1–E3):** where this year is blanked, `nio_minority` measures the minority part from the same reports (the profit rows
are the suspect ones), and every measure must be under 2%: minority equity at the start and end of the year and at the latest quarter, each ÷
the smaller of the whole profit and equity, and the minority's share of comprehensive income (`nioEv` c, read by the same re-read) ÷ the
whole profit; a missing share counts as not small unless the company has no minority rows at all and equity = owners' equity at both ends
(review B1: a minority that leaves during the year shows 0 at year end). In practice E1 means a company with almost no minority holders → PER, EPS and ROE on the whole company's profit with 「공시된 지배주주 순이익이 다른
재무 숫자와 맞지 않아 PER·EPS·ROE는 회사 전체 순이익으로 계산했어요.」 (`fix.nioChk`, old app `FIX_NIO_CHK`), which also stands in the three
cards (478560 1.6%: 0.9억 ÷ 56.4억, its comprehensive-income share the same 0.9억; 075180: no minority rows at all); otherwise or unmeasurable → PER, EPS and ROE blank (`nioNa`, corp.json
`nioMin.ok` false, no epsIn) with 「…PER·EPS·ROE를 비워 두었어요.」 (`fix.nioNa`, `FIX_NIO_NA`); its 배당성향 is blank too, with no line (no approved line names 배당성향: a latent case for Jack), and a held stock's ROE rule shows that line instead of 「…자료를 받지 못해…」. A year two back blanked: 「{year}년 지배주주
순이익은 공시된 숫자끼리 맞지 않아 비워 두었어요.」 (`fix.nioYear`) on 주가는 무엇으로 움직였나 and in place of 지금 가격이 가정하는 것's 지난 2년
bar. Still open (category 2): whether a tripped cap, a kept must-have or a blanked year still filled should ever stop the publish (all warn
only). **Next:** after the
merge, the first DART-on run's log line 「지배주주 순이익 검사: …곳 중 어긋남 N (…)」 names every hit; check each against DART before
trusting the blanks, and the gate row's count.

**주식배당 counted in whole shares, still switched off (12c, the reader; Jack's answer 20 of the 12-15 update; branch
`claude/kr-sdiv-on`, 2026-12-16, #256, draft; `src/v2/sdiv.js` (new) with `held.js`, `lots.js`, `store.js`, `records.js`, `app.jsx`, the
기록 sheet and `src/copy/v2.js`, tests, docs; no gate change; no change for users until the switch-on):** 2.0 learns to count a
published 주식배당 row like a broker, while `KR_SDIV_ROWS_ON` and `KR_SDIV_EXACT_ON` stay False (`tests/test_kr_sdiv.py` pins them off, as
on `main`), so no row publishes and today's screens are unchanged (real-data checks). A row of data.json splits that an `sdiv` receipt
names is never read as a split: from its 배당락 day a holding gets floor(shares its records held before that day × x) new shares, x the
filing's 1주당 배당주식수 exactly as filed; the part below one share is not counted; records are never rescaled; the new shares cost
nothing (원금 stays, 평균 단가 falls, as for a 무상증자). A portfolio stores the events its records need (`deck.sdivs`). 셀트리온 100 shares
bought in 2016 → 128, 서린바이오 038070 10 → 10, HLB 10 → 10 (`tests/test_kr_sdiv_whole.py`; all 280 seed rows read as whole shares,
`tests/test_kr_sdiv.py`). Line 1 of answer 20 is `rec.sdiv` (approved 12-15, design chat, relayed by Jack); line 2 is shown nowhere (뱁새
recalculates no price for a 주식배당). Review round 1 (B1 rollback text, S1–S3, N1–N7) is addressed: a taken-back 주식배당 shows no
「주식 분할 정보가 바뀌어서 …」 line (S2), a data.json split is matched to a 주식배당 only on its own day (N2), more tests (N1).
**Rollback:** reverting this PR alone is safe only while the switch-on is not merged (merged but not yet published: revert the
switch-on first); once a row has published never revert it (main would read the rows
as fractional splits with no line): fix forward, or take rows out with `out` rows (RUNBOOK '주식배당', Rollback). **Next:** the switch-on,
branch `claude/kr-sdiv-switch-on` (both switches and the pin test only; category 2, two gate loosenings; questions for Jack in its body: S3
blank price before a 주식배당, N6 two portfolios rounding down separately, the S2 wording); it merges at least one day after this is
live (old tabs, review S1); after it, the first publish's check (280 rows: 103 simple, 177 exact) and a 셀트리온 holding from before
2024-12-27 on the live site.

**점검 2022: ETF·펀드·금 (branch `claude/v2-saywhy-h`, 2026-12-16, #264; `src/v2` pf.js · report.jsx + copy + tests + docs, Jack's two approved lines of the 12-16 evening (problem 3) only, no gate, pipeline or 매수 계획 change; live once merged):** 점검's 2022 card (report.jsx Y2022) gave a held ETF, listed fund (088980, 415640, 094800) or KRX 금현물 the wrong reason 「일부 종목(비중 {pct}%)은 베타·변동성 자료가 없어요. …」: all 49 such listings have both; the figure leaves them out because 뱁새 uses beta for company shares only and its price history (about 3 years; macro gold from 2024) does not reach 2022 (114260 and 132030 have a real 2022 result and stay in). pf.noRecord2022 counts their share (`efg`: every listing flagged etf or fund), and the card shows, with a figure, 「2022년 가격 기록이 없는 ETF·펀드·금(비중 {pct}%)은 빼고 계산했어요.」 (rpt.y2022Efg; the fund and the ETF together, which fixes #264 review B1's mix where the old line said more of the money was used than was); stocks without a usable beta keep riskPartialBeta with their own share, names added by hand keep y2022Out. Without a figure (the section already shows no 내 포트폴리오 row and no sentence there): 「2022년 가격 기록이 없는 ETF·펀드·금이 투자금의 절반을 넘어 위험 수치를 계산할 수 없어요.」 (rpt.y2022EfgHalf) when they alone are more than half; with none held, riskHalf / riskNone as before; with some held, riskHalf only when the other holdings left out are by themselves more than half, never riskNone, and no line when neither group alone is (e.g. ETF 30% + a stock without beta 25%; a line for that mix is a question for the design chat). His 12-16 line 「ETF의 위험 숫자는 보여 드리지 않아요.」 never shipped and is gone. **Next:** after the merge, check 점검 with 삼성전자 + KODEX 200 on the live site (one line, 비중 with the ETF's share); a line for the mixed no-figure case if Jack wants one.

**Say-why H1 (branch `claude/v2-saywhy-h1`, 2026-12-16; `src/v2` company.js · cotabs.jsx + copy + tests + docs, Jack's approved line of 12-16 only, no gate or pipeline change; live once merged):** (H1) 가치 자세히 keeps the 업종 지도 card with 「같은 업종에 숫자 차이가 너무 큰 회사가 한 곳 있어 이 지도는 그리지 않았어요.」 (co.map.oneFar) when the map is not drawn only because exactly one other company of the group with ROE and a PBR above 0 has |ROE| above 100% while 4 are inside the range, so counting that one inside would make the 5 the map needs (company.js roePbrMapOneFar; the page's own ROE and PBR present, not a 우선주, an industry group): 003490, 020560, 089590, 272450, 298690 on the 12-15 data (outlier 091810 트리니티항공 −652.5%, whose page draws its map). ANET, LOGI, P, SMCI and SONY (4 far peers: AAPL, SNDK, STX, WDC) keep no map and no line. (H2) not shipped: 036420 and 284620 have a ROE (−68.1%, −676.5%, from 사업보고서 owners' equity; used for the 수익성 rank), so "ROE와 PBR을 계산하지 않았어요" is untrue; only their PBR is missing (recorded under 'Approved but not shipped' in docs/tasks/v18.3-approved-in-chat.md). (H3) facts for Jack, no code: on the 12-15 data 173 pages lack the 업종 지도 for want of their own ROE or PBR (139 + 34); 145 of them already say why elsewhere on the page; a true number fallback exists only for 3 US pages (P/B = market cap ÷ equity: ARGX, SUPN, NTSK; only NTSK would gain a map); about 8 Korean pages look like reader gaps (equity row or net income not found). (B) the ETF line for 점검's 2022 card (「ETF의 위험 숫자는 보여 드리지 않아요.」, 12-15 question 12) is built on `claude/v2-saywhy-h` (#264) and held: with it the 2022 % and 원 figure no longer say they were worked out without the ETFs (#264 review B1), a question for Jack. **Next:** Jack's answers on B (a share in the ETF line), on the listed funds and KRX 금현물, which still get "베타·변동성 자료가 없어요" though they have both (#264 review S1), on words for a missing PBR alone (036420, 284620), and next week on pinning the far company at the map's edge instead of H1's line. After the merge, check 003490 가치 자세히.

**Say-why batch G (branch `claude/v2-saywhy-g2`, 2026-12-15, #261; `src/v2` + copy + tests + docs, Jack's approved lines of 12-15 only, no gate or pipeline change; live once merged):** answers 9 b, 9 e (to the 12-14 questions), 17, 18c and 19. (1) 가치 tile and tab: 「순자산이 마이너스라 PBR을 계산하지 않았어요.」 when there is no PBR because the equity is below zero (company.js pbrNegOf: Korean, corp.json eq below 0 and the latest 자본잠식 check below the capital, 3 pages on the 12-14 data, DART Q3 confirms all three; US, Yahoo's latest-quarter common equity qeq below 0, 46 pages). Two 부분 자본잠식 companies show no PBR and no line: 036420 콘텐트리중앙 and 284620 카이노스메드 (the pipeline makes BPS from owners' equity, negative in the latest quarter, while total equity is still positive; Jack's call whether the line applies there). Other gaps with no line: 412540, 084850, 017040, 365590 (latest quarter negative on DART, not in our data), 9 US pages with positive equity and no PBR. (2) 가치 자세히: the 업종 지도 card keeps its title with 「같은 업종에 비교할 회사가 5곳이 안 돼 지도를 그리지 않았어요.」 when fewer than 5 other companies of the group have ROE and a PBR (company.js roePbrMapFew, no ROE cap: 32 pages). The 10 pages where 5 or more do but the map's ±100% ROE cut leaves too few (the 대한항공 group, ANET, LOGI, P, SMCI, SONY) keep no map and no line, as before: wording for them waits for Jack (#261 review B1). (3) 두 종목 비교: "–" with 「인프라펀드와 금현물은 회사가 아니라서 PER·PBR이 없어요.」 instead of 「자료가 없어요」 for a held 088980, 415640 or 04020000 only (fcur.js INFRA_GOLD; 094800 맵스리얼티 keeps 자료가 없어요). (4) The 내 기준 card's dash line leaves out rows the tiles above explain (company.jsx pageSaidRows: 191 → 39 cards; the sheet keeps its rule). 15c/15d: already as Jack asked (one line per tile; 국고채 3년's line on 홈 and 시장), no change. **Not in this PR:** 9 c (#261 review B2: of the 15 US pages with no group, 9 were classified but their group was dropped for having fewer than 5 US companies (APP, OMC, TTD, CRH, MLM, VMC, DOW, NTES, TTWO), 5 have a Yahoo industry 뱁새's table does not map (BHP, RIO, NXST, RKT, SN), only FISV has none; the app can't tell them apart without a pipeline mark), question 12 (the ETF risk line stays until Jack answers), 9 f, 15e, 18a/b, the US growth mark, #255; also the same PBR blank in 두 종목 비교 and 관심 종목 for the 49 negative-equity companies (no line there yet), and the 171 pages that lose the 업종 지도 for lack of their own numbers (138 without their own ROE, 33 more without their own PBR; no line, as before). **Next:** after the merge, check 068240 and AAL (가치 tile and tab), 011200 가치 자세히.

**엘앤케이바이오 156100 2020-05-06 off the left-out list (branch `claude/kr-hold-clear-156100`, 2026-12-15, #259; Jack's yes of 12-15 to
the 12-14 question 6; one seed line out, one line into `tools/kr_hold_seed_no.csv`, eight numbers in three tests of `tests/test_kr_hold_odd.py`, RUNBOOK; no
app code, wording or gate change; live from the next publish once merged):** the 2020-05-06 rise in listed shares (10,778,736 → 12,205,267)
is exactly the 1,426,531 common shares made from preferred shares on 2020-04-07 (DART 반기보고서 20200814002833, 증자(감자)현황), so common
holders kept their count and a 2.0 holding bought before that day counts again. DART: 2 OpenDART calls. **Next:** after the merge, the next
publish's `splitsKr.hold` has no `[156100, 2020-05-06, odd]` entry.

**US quarterly revenue (`qrev`) fills again (#235, merged 2026-12-15 after Jack's yes of 12-15 on the pinned Yahoo-call test (question 3: "Yes. It's a stricter check, so list it under 안전 규칙 변경."); branch `claude/us-qrev-fix`, built 2026-12-13; pipeline + its gate row's warn-only
text + tests + RUNBOOK; no screen or wording change):** from about 2026-12-08 Yahoo stopped returning `TotalRevenue` (quarterly,
annual and trailing; `CommonStockEquity` unchanged), so every refresh wiped that company's `qrev` as `noRow`: 719 filled on the
12-08 publish → 424 → 127 → 6 → 4 on the 12-12 publish. Only the gate's "fill under 90%" warning showed it. The live site was not
affected (the US 성장 minimum that reads `qrev` is off; 수익성 reads `qeq`). Probe on 12-13 (73 Yahoo requests, no refusal):
`OperatingRevenue` is there for 60 of 60 random dollar filers; 51 of the 58 that had a 12-07 value in the same quarter match within 0.5%,
and the other 7 (HST, NWSA, SPG, EVRG, VICI, ROL, OXY) differ by −9.8% to +7.8%. No company on 12-07's data sat within 10% of the 25억원 line. **The fix:**
the same single request also asks `OperatingRevenue` (`US_SIZE_ALT`), used when `TotalRevenue` is missing or an older quarter; the
log and `usSize.qrevSrc` count both sources; a wipe of a good cached value is logged `!!` with names and counted in `usSize.lost`,
and the gate row (still warning only) warns at 10 or more; entries wiped since 12-08 are asked again once (`us_size_reask`) instead
of waiting 7 days. Offline replay of the 60 real replies through the new step: 60 / 60 `qrev` filled, all from `OperatingRevenue`.
**Next:** check `qrevSrc` and the `usSize.qrev` count over the next two or three publishes
(about 300 a run). `claude/us-growth-min` (Jack's yes to "분기 매출 25억원 이상", Q1 12-13) waited for a real publish with `qrev` full;
the pxDate 12-17 and 12-18 publishes had 724 of 729, and it went in as #236 (above).
**#182 switch-on: repaired Korean price histories, with a line on screen (#224, merged 2026-12-15;
Jack said yes on 2026-12-13 to his two lines, the test that pins the switch ON and the rollback plan; live from the first daily run
that publishes after the merge):** `fetch_data.py` `KR_PX_REPAIR_ON = True`. The stocks the table repairs
(on the 12-08 publish 10 stocks, 11 events: 110790's event has left the three-year window, and 009310 was carried on an earlier
close that day, so it is repaired when its own close comes back; list in the #182 paragraph below) leave `krSeries.jump`, so their beta, volatility, 52주 and the other series numbers come
back, built on the corrected history. Every repaired stock now carries a screen mark: data.json and corp.json `pxAdj` = [[first bar on
the new basis, kind]…] and `pxAdjF` = the fields whose window holds a repaired bar (`kr_px_adj_marks` · `mark_px_adj`, right after the
record, only for a series really repaired today). No repaired number ships without a mark (review S3): a stock whose mark can't be
built is not repaired (hidden with the pxBad line as before); if marking fails after the loop, every repaired stock is marked with
every field, and a stock still unmarkable has those numbers blanked, all with loud logs (`px_adj_mark_step`). Backup days (`kr_own_close_step`): a carried or reused stock keeps its marks, and its
`krSeries.adj.fix` entries are copied from the previous publish with `pxd` (the day they were computed on); entries of stocks no longer
published are dropped. **The line** (Jack's wording, 2026-12-13; `docs/tasks/v18.3-approved-in-chat.md` `co.pxAdj.share` · `co.pxAdj.bonus`):
share events "{date}에 주식 수가 바뀌어 그 전 주가는 지금 1주 기준으로 다시 계산했어요." and 무상증자 "{date}에 무상증자가 있어 그 전 주가는
지금 1주 기준으로 다시 계산했어요." ({date} as every past date: "8월 28일" this year, "2025년 3월 6일" before). One line per kind,
the latest date of that kind (012170's two 감자 → one line, 2026-08-28), two lines when a stock has both kinds. Where: 2.0's company
page header under the 52주 bar (`PxAdjNote`, all tabs) and 두 종목 비교 under 연 변동성 (or the beta band); 예전 뱁새's 기업분석 under
the β line, 기업 비교 (card and table) and the 종목 고르기 row under the 52주 block. Only when one of the stock's repaired numbers is
actually on that screen (`src/repair.js` `pxAdjShows`); Korean screens only. **Everywhere else the repaired numbers read "–"**, exactly
like a pxBad stock (review B1; `src/repair.js` `pxAdjHold` at load, `pxAdjFull` / `pxAdjRowFull` on the line screens). **Pin:** `tests/test_kr_px_repair.py::test_switch_is_on_with_jacks_two_lines` (replaces the OFF pin; Jack's yes, 2026-12-13)
checks the switch is ON and that both apps carry his two approved lines word for word (`src/copy/v2.js` `co.pxAdj`, the old app's
`FIX_PX_ADJ_*` in `src/fixnote.jsx`, the rows in `docs/tasks/v18.3-approved-in-chat.md`). **Gate:** the warn-only row
"국내 과거 주가 병합 보정 (krSeries.adj · 경고만)" now also checks the marks against the record and corp.json against data.json
(`px_adj_mark_problems`) and the `pxd` shape; no FAIL row changed. **Rollback (RUNBOOK "Repairing the broken histories" § Revert or fix forward; Jack, 2026-12-13: "fixing forward after the first
publish is fine, but only if the fix lands the same KST day. If the site shows wrong prices and you can't fix it that day, revert as
usual."):** until the first switched-on publish lands (the first daily run after the merge that publishes; data.json on `data` has no
`pxAdj` mark before it), a one-PR revert is the normal CLAUDE.md revert and is safe, once no daily run started from #224's code is
still in progress (such a run can publish switched-on data after the revert merges). A change reaches the site only at the next
successful publish: after merging a fix, a removal or a revert, the session starts a manual run (`dart=cache`). On a primary-source
day (`pxSrc.px` `listing`) that run publishes the same KST day. On a backup day (`daum+yahoo`) a same-date run publishes only if it
confirms more closes, which can't be counted on, so the wrong prices stay until the next new-date publish (normally the next
morning), whatever path is taken; Jack's same-day condition can't be met then, and he is told right away. One cap for every removal
from the table: **at most 7 − K stocks per successful publish** (`PX_BAD_NEW_FAIL` fails at 10 stocks new to `krSeries.jump`
against the last successful publish; 7 leaves room for a normal day's 0–2; a held or failed run doesn't move that baseline; a KST
day can have two publishes). K = removed stocks the last successful publish hasn't counted yet (still carried in `pxSrc.own`, or
left out after 5 trading days unconfirmed): each turns up as new when its own close comes back, maybe with the next batch. A dry
run shows the real margin only after merging `main` into the branch or with `prev_ref` = `data`. Fix forward only when it lands the
same KST day: a code fix, or taking the wrong stocks off the table inside the cap. If the site shows wrong prices and the fix can't
land that day, "revert as usual" is done without tripping a safety check: take the affected stocks off the table right away, inside
the cap. More wrong than the cap allows takes more than one publish, so that part of Jack's same-day condition can't be met; it goes
to Jack. They go back to blanked numbers with the existing pxBad line, with no code revert and no gate change, except a stock
carried or reused on a backup day (`PX_SRC_FB`, for up to 5 trading days), which keeps its repaired numbers and its line until its
own close comes back (likely: the KONEX stocks 227420 · 311060 · 331660 and 009310, carried on the 12-08 publish): after the
removal's publish, check `pxSrc.own` for the removed stocks and tell Jack. Tell Jack right away. The staged plan is the only way out
of the feature after the first publish: at most 7 − K off per successful publish until the table is empty, then wait for a
successful publish in which no stock in data.json on `data` carries `pxAdj`, and only then switch off and revert the code (app and
pipeline), because `main`'s app ignores `pxAdj` and `main`'s `KR_OWN_KEYS` lacks it. A one-step code revert after the first publish
would stop every publish (`PX_BAD_NEW_FAIL`, against the last successful publish) and meanwhile show the switched-on files' repaired
numbers with no line on `main`'s app. An app-only revert also shows the repaired numbers everywhere with no line, so it is Jack's
call. **The tests a removal changes: Jack said yes on 2026-12-15 (design chat, relayed by Jack): "Yes. Change only that stock's tests, and list each one by name under 안전 규칙 변경."** every removal fails `test_table_entries_are_well_formed` (the count line), the removed entry's
`test_each_table_entry_fits_the_real_naver_bars` case, `test_record_when_off` and `test_record_when_on_and_loud_skips`; some stocks
also fail `test_known_values`, `test_one_stocks_repair_error_rehides_only_that_stock`, `test_a_repair_whose_mark_cannot_be_made_is_not_done`
or `test_konex_limit_is_used` (which stock fails which: RUNBOOK); switching off fails `test_switch_is_on_with_jacks_two_lines`. The
question: "When a repaired stock shows wrong prices and comes off the repair table (or the switch goes off), may these test lines
change in the same PR, without asking you first: the removed entry's own fit and value checks, the table's entry and stock counts,
and the switch pin? The other tests that use these stocks keep every check by using their own copy of the original entries." Under a
yes, only those lines change (and the five other tests get a test-local copy of the original entries, passed as `table=`), each
named under 안전 규칙 변경; the tests are never restructured. On a no, every removal waits for Jack's yes, and the wrong prices stay
until he answers. 003060 and 007460 (two 에이프로젠 companies, the same 15:1 merge, re-listed 2026-05-08) likely come off together.
Tests: `tests/test_kr_px_repair.py` (new mark, carry and gate tests),
`tests/test_kr_px_repair_app.py` (new, both apps) and smoke_app `scene_px_adj` ("고친주가": a planted mark when the day's data has none,
no stock named). **Not covered (no approved wording), so the repaired numbers read "–" there:** 2.0 홈, 내 기준으로 찾기, 종목 순위, 포트폴리오 risk,
만들기 pick cards, the 추세 · 저변동 기준, 매수 계획; old-app 시장 지도, screener, collapsed 종목 고르기 rows, 내 포트폴리오 진단 σ · β; the
English 종목 고르기 row. Old-app 기업분석 and 기업 비교 in English mode keep the numbers with the Korean line (as for pxBad). **Next:** after the first
switched-on publish, check the run log's repair and mark lines and 012170 · 003060 on both apps (line, date, numbers), the same KST day.
**원/달러 day change (the 12-15 update's question 14; branch `claude/v2-fx-day`, 2026-12-14, #254, merged 2026-12-15 on Jack's
yes of 12-15; 2.0 screens + tests + docs, no new wording, no gate change; live once merged):** (a) the 원/달러 tile (시장
and 홈's 시장 한눈에) shows today's change like the index tiles: data.json `fx` ÷ macro.json `fxHist`'s previous row − 1, only when `fx` is
the history's last final row (same date and value) and no Korean trading day is missing between the two rows (fxday.js `fxTile`; 12-11:
1,327.7 ÷ 1,321.2 − 1 = +0.49%, shown "+0.5%"). Otherwise the level with #251's row-53 line "하루 변화 자료는 없어요." as 국고채 3년. (b) 홈's
오늘 counts dollar-priced holdings (before: any dollar holding left 오늘 out, with no line): shares × (today's $ close × today's rate −
the previous US close × that close's date's rate). Dates: today's close is `usPxDate`'s; the previous one is the previous US trading day's
(the basis of the US `d1`, worked back as price ÷ (1 + d1)); each close takes `fxHist`'s row of its date, or the last row before it when
only Korean holidays lie between (the app's rate rule, Part I.1); today's rate must be data.json `fx` (so 오늘 = value now − value at the
previous close). Records dated `usPxDate` count from their won cost; a dollar record on that date with no rate leaves 오늘 out (console
line). Fallbacks: the previous close's rate missing → no 오늘 and Jack's row-26 line "어제 환율 자료가 없어 오늘 변화는 계산하지 않았어요."
(home.js `dayWhy` "fx"); today's rate not the history's last final row, or the rate and the US prices on different days (`usdDay`
"date": the Bank of Korea's close not posted yet at publish, so the rate is a business day older, about 1 morning in 18
(`validate_data.fx_close_floor`'s 5%), all day since no run follows for a late rate; or a US-holiday morning, about 9 a year) → no 오늘
and no line, as on main (no approved line fits; the console says why). On a Korean holiday a mixed portfolio's 오늘 also adds the Korean
holdings' last move again, as main does for won-only ones (`fxHist` has rows on some KRX holidays: 2026's 07-17, 08-17, 09-24, 09-25,
10-05, 10-09; then the rate's move counts too). The 12-11 data, AAPL 10주 + 005930 10주: 오늘 −124,614원
(−1.95%), shown "오늘 −12만원 (−2.0%)". **Open for Jack:** the US rows under 가진 종목 still show the dollar % (AAPL −0.8%) while 오늘 now
includes the rate's move (no line says so; new wording would be needed); no line on the "date" days above (new wording needed). **Next:** after the merge, check 시장's 원/달러 tile and a
dollar portfolio's 오늘 on the live site (the edited tests are listed in the PR's 안전 규칙 변경).

**아이윈 090150's same-day 무상증자 + 주식배당 on the hold list (branch `claude/kr-hold-seed-aiwin`, 2026-12-14, #258; one line in
`data/kr_hold_seed.csv` + tests + RUNBOOK, no app code, wording or gate change; live from the next publish once merged; covered by Jack's
#232 yes):** found by #256's reviewer. On 2021-12-29 아이윈's 무상증자 (1 per share, 20211217000406, listed 2022-01-20) and 주식배당 (0.1 per
share, 20211206900457, corrected 20211224900781, listed 2022-04-26) went ex on the same day (base 10,200 → 4,960, the two together;
holders ×2.1). Neither had a row, a list entry or a seed line (12c left the 주식배당 out because the base drop is the pair's; the bonus
pairing never saw the 무상증자), so a 2.0 holding from before that day was hidden only by the later `wait` entry of the 2026-08-18 merge
and would have counted at about half its real number, with no line, once that merge is confirmed. Now one `bonus` line (date, shares
and receipt of the 무상증자 listing, price_date 2021-12-29) puts `[090150, 2021-12-29, odd]` on the hold list: holdings bought before
2021-12-29 are left out with #213's line, from that day they count. Today the merge's `wait` already leaves out holdings still held on
2026-08-18 by 2.0's reckoning, which adds buys and sales at the old count. So one case changes from the next publish: a holding bought
before 2021-12-29 whose recorded sales by 2026-08-18 reach its recorded buys (fully sold, or more than about half sold after the ×2.1)
counted and is now left out too (its buys and sales are in different share counts; #232's approved rule). The seed now has 149 lines in 128 stocks
(bonus 10). **Other candidates:** none. 12c looked at 298 주식배당 since 2016: its 280 seed lines and the 18 it left out. All 280 pass
the loader's price check (the 배당락 base drop matches the 주식배당 alone), and so do 16 of the 18 (15 in 12c's proof file; 앤디포스
2018 from its hold-seed line, 14,600 → 14,400 with x 0.015). The other two are 아이윈 (this line) and CJ 2018, paid in preferred shares
(common counts unchanged). The four whose 무상증자 falls between the 배당락 and the listing (동양고속 2017, HLB테라퓨틱스 2022, 제놀루션 2022,
에이치피오 2023) have that 무상증자 in a bonus seed (its own row or entry), and their 주식배당 part keeps the old count under 12a.
DART: 2 OpenDART calls.
**Next:** after the merge, the next publish should show the `odd` entry for 090150 2021-12-29 beside its `wait` 2026-08-18.

**기록 sheet: share-change ratio shown exactly (branch `claude/v2-rec-ratio-exact`, 2026-12-14, #257; `src/v2/splitline.js` + tests + docs,
no new wording, no gate change; live once merged):** the 기록 sheet's split, merge, 무상증자 (and later 주식배당) lines now write the ratio
exactly as the row holds it (`ratioText`: no trailing zeros, up to 10 decimals, float noise taken off first), not cut to two decimals
(three significant digits below 0.1 since #240). From Tuesday's DART-on publish, #240's small 무상증자 rows would otherwise have read
rounded: 10 of its 93 lines (e.g. 0.0209218 as "0.0209"), and a ×1.025 split row as "1.03". A merge still writes 1 / r (1:3 reads
"3", 2:3 reads "1.5"). Of the 433 rows published (the data branch and main's 20 publications back to 11-19; 45 distinct ratios), 429
read as before and four US merges change from a rounded number to the exact one: UL 2025 1.13 → 1.125 (9 shares into 8), WTW 2016 2.65 →
2.649, TRI 2018 1.1 → 1.1014428902 and TRI 2023 1.04 → 1.037390672 (1 / 0.9079 and 1 / 0.963957 do not end, so ten decimals).
**Next:** after the merge, open a 기록 sheet with a split line on the live site (any held stock bought before its split).

**Say-why lines, batch F (#252's round-2 notes; branch `claude/v2-saywhy-f`, 2026-12-14, #253; 2.0 company page + tests + docs, no
new wording, no gate change; live once merged):** (19) "사업보고서에서 순이익을 찾지 못해 이 계산은 빼 두었어요." now shows only when the whole
company's 순이익 (corp.json `ni[0]`, the 실적 tab's) and the start profit on EPS's basis (the owners' `nio3[0]` where EPS stands on it, otherwise `ni[0]` itself) are both blank, the guard rows 20
and 21 got in #252; with only one blank there is no card, as for any other missing input (company.js `dcfNoNiOf`; still 27 pages on the
12-11 data, 0 changed; no company has only one of the two blank today). If one turns up where the owners' share is blank but the 실적 tab
shows the whole company's 순이익, it joins the open question for Jack on rows 20 and 21 (should the line name 지배주주 순이익?). **Known limit (row 16):** the app can't tell "the latest quarter's equity was never read" from "read at 0 or below
with capital blank", because the pipeline writes no marker for it (corp.json `eq` is the 사업보고서's; BPS, `bpsIn`, debt ratio and ROE need
an equity above 0, the 자본잠식 check needs capital). Today at most one page could be affected: 조광피혁 (004700), where the line is almost
certainly true (years of profit). Fixing it needs a pipeline marker (a corp.json field for the quarter's equity), left for later.
**Open:** the "규칙이 {n}개" count (pfview.jsx `RulesHead`, home2.jsx `RulesHero`) still counts the 재무 경고 rule next to its 이자보상배율
and 자료 lines: e.g. 삼성전기 alone, or 삼성전기 + AAPL, shows "필요한 자료가 없어서 확인하지 못했어요." (if Jack says yes to #255, "필요한 자료가
없어 재무 경고 신호를 다 확인하지 못했어요.") and "자동으로 확인할 자료가 아직 없는 규칙이 1개 있어요" (#252 changed only the US/ETF-only case). **Next:** the rest of Jack's 12-13 order (above).

**Say-why lines, batch E (Jack's answers of 12-13, § 4, audit rows 6, 7, 14 to 21, 24 and 25; branch `claude/v2-saywhy-e`, 2026-12-14,
#252; 2.0 screens + copy + tests, Jack's approved wording only, no gate change; live once merged):** each
line only where it is true (company.js · pf.js), counts on the 12-11 data. (14) a 출렁임 tile with 자료가 없어요, and the 가치 tab where the
출렁임 card would be: "주가 기록이 모자라 계산하지 못했어요." (no beta and no 1-year figures: 61 pages) or "오차가 너무 커서 보여 드리지
않아요." (beta error above 0.5: 1); (15) "사업보고서에서 영업이익을 찾지 못했어요." on the 실적 tile, tab and 자세히 (26 Korean pages with a
report year); (16) "사업보고서 자료가 없어 PBR을 계산하지 못했어요." on the 가치 tile and tab (28: the pipeline read no equity figure at all,
from the 사업보고서 or the latest quarter); (17) "사업보고서에서 주당 배당을 찾지 못했어요." on the 배당 tile and tab (8); (18) 주가는 무엇으로
움직였나 says "3년 주가 기록이 없어 나눠 볼 수 없어요." (121) or "사업보고서 자료가 모자라 나눠 볼 수 없어요." (29) under 자료가 없어요; (19) 지금
가격이 가정하는 것 keeps its card with "사업보고서에서 순이익을 찾지 못해 이 계산은 빼 두었어요." (27); (20) "2년 전 순이익이 없거나 적자라 지난
2년과 비교하지 않았어요." in the 지난 2년 bar's place (167); (21) the 배당 tab says why there is no 배당성향 (138 blank or loss, 89 above 100%).
Rows 20 and 21 show only where the owners' share the ratio uses and the whole company's 순이익 on the 실적 tab tell the same story (#252
review S1; 31 pages where they disagree get no line). (24) "가장 최근 10건만 보여 드려요." under the 공시 list (56); (25) US pages: "재무 경고
신호와 공시는 미국 공시(SEC) 자료를 더한 뒤에 보여 드려요." where the 재무 경고 card would be and "지금 가격이 가정하는 것은 미국 공시(SEC)
자료를 더한 뒤에 보여 드려요." on the 가치 tab (768 each; still true: no SEC data in the app); (7) the 재무 경고 0개 tile (포트폴리오, 홈) says
"미국 종목과 ETF는 재무 경고를 아직 확인하지 않아요" when a holding is a US stock or an ETF (not the listed infrastructure funds or KRX 금현물,
which are not ETFs); when every unchecked holding is one, "규칙이 {n}개" no longer counts that rule too (#252 review S2). Already handled: 6
(`co.warn.noData` and `co.warn.uncheckedN`, Jack 11-14). Not shipped (spec ≠ code): 15 and 16 for US stocks (recorded under "Approved but
not shipped"). Known limit: row 15 names only 영업이익 where a whole year's column shows "–" (제너셈 2024). **Open for Jack:** row 6, swap to
his new words?; row 7 for the infrastructure funds and KRX 금현물; row 14 for the 4 stocks halted all year, and for 에임드바이오 (its line
would be true: 250 closes, one short of what the beta needs; left out as a single edge case); row 15 for 11 companies younger than three
reports; row 16 for 9 Korean companies with 자본잠식; rows 15 and 16 for US stocks (a pipeline mark for figures dropped as out of range, and
words for a negative book value); rows 20 and 21 where the owners' share and the whole company's 순이익 disagree (31 pages: should the line
say 지배주주 순이익, or should 배당성향 use the 순이익 shown?). **Next:** the rest of Jack's 12-13 order (above).

**Say-why lines, batch D (Jack's answers of 12-13, § 4, audit rows 41 to 60; branch `claude/v2-saywhy-d`, 2026-12-14, #251;
2.0 screens + copy + tests, Jack's approved wording only, no gate change; live once merged):** (43) a stock with a
price but no 52-week range (no low and high, or the two equal) says "52주 주가 기록이 모자라 범위를 그리지 않았어요." in the bar's place
(company.js `rangeShortOf`; 0 pages on the 12-11 data; not for a stock with no trade today); (47) a Korean 실적 tile that shows the
amount because the operating profit two years ago was a loss says "2년 전이 적자라 금액으로 보여 드려요." under it (228 pages); (49) the US
won line names the rate's date, "약 {won} · {md} 환율 {fx}원" (802 pages; with an unreadable `fxDate` the old line without a date, as on main); (51) 점검 says "회사마다 사업보고서 연도가 달라요." under its
date line when the Korean holdings' report years differ; (52) a 시장 tile with "–" says "자료를 받지 못했어요" under it, so `co.fit.dash`
does not show there under #242's rule; (53) 국고채 3년 says "하루 변화 자료는 없어요." in the change's place (시장 and 홈; macro.json has the 3-year rate only
as now and a year ago, no daily series); 원/달러 does not (macro.json `fxHist` has yesterday's rate: no line, no number, as on main; once the 원/달러 day change PR, `claude/v2-fx-day`, merges: its change from `fxHist`, and this line only when that cannot be worked out);
(54) each 준비 중 빼기 switch says "아직 자료가 없어 켤 수 없어요."; (55) the 배당 성장 card says "배당 증가율 자료가 아직 없어요."; (56) the
not-ready block of 포트폴리오 만들기 and 가진 종목 넣기 says "필요한 데이터가 아직 다 들어오지 않았어요."; (57) 가진 종목 넣기 says "오늘 가격이
없는 종목은 넣을 수 없어요." under a stock with no price; (59) the example page's Korean company page says "미리 보기에는 공시가 없어요.";
(60) 최근 본 종목 says "오늘 데이터에 없는 종목은 빼고 보여 드려요." when one left the data. Already handled: 41 (not in his table), 42 (Jack
11-14's "오늘 등락률은 받지 못했어요." and the "거래 없음" line), 44 · 46 · 48 (#242). No change (Jack): 45, 50, 58. **Open for Jack:** row 43
for the 33 Korean stocks halted all year (flat range, "거래 없음" line; "기록이 모자라" would not be true); row 49's old sentence
"원화는 {md} 환율 {fx}원으로 바꾼 값이에요." still shows on days the rate's date differs from the price date (now a repeat of the date);
the 주주환원 준비 중 card has no approved line; whether the 원/달러 tile should show its day change from `fxHist` (built in `claude/v2-fx-day`, waiting for his yes). **Next:** rows 6, 7 (US/ETF), 14–21, 24 and 25: batch E (above).

**Say-why lines, batch C (Jack's answers of 12-13, § 4, audit rows 26 to 40, the portfolio screens; branch `claude/v2-saywhy-c`,
2026-12-14, #248; 2.0 screens + copy + tests, Jack's approved wording only, no gate change; live once merged):** (26) 홈's portfolio
card says why "오늘" is missing in its place: "오늘 등락률이 없는 종목이 있어 오늘 변화는 계산하지 않았어요." with a holding that has no
change today or was added by name (home.js `dayWhy`; no line for records that cannot be placed). Jack's dollar line ("어제 환율 자료가
없어 …") is not shipped: macro.json `fxHist` has yesterday's rate, so it would not be true (fresh-eyes review B2); a dollar-priced holding
shows the card as before, and whether to compute 오늘 from fxHist is a question for Jack (built in `claude/v2-fx-day`, waiting for his yes: 오늘 from `fxHist`, and this line only when the previous close's rate is missing). A built portfolio now reads a holding's currency
from the data, so 379800 (won-priced, filed as US) no longer leaves 오늘 out; (27) a 가진 종목 portfolio without 원금 · 수익 because a holding has no 평균 단가 says so on
포트폴리오; (28) 포트폴리오 만들기 4단계's 준비 중 sentence now says 공개매수·합병 are not checked yet; (31) a row put in by amount says it was
turned into shares at that day's close, in its quantity's place; (32) 한 종목 · 한 업종 · 내 기준 tiles that read 확인하지 못했어요 say why (a
holding without today's price, no industry group, or a chosen 기준 no holding has a number on: pf.js `pfState` why; in the tile on
포트폴리오 and 점검, once under the tiles on 홈); (33) the 2022 line's partial note names beta and its error for Korean and US stocks without a usable beta; an ETF or fund
without a 2022 figure (SPY, QQQ …) keeps the line it had, with its own share (review B1; the yearly swing keeps its own); (35) 점검 says "자료가 없는 칸은 –로 표시했어요." once under each section that shows a "–" no line of
that section explains (#242's rule for 23: under 포트폴리오 전체로 보면 the 내 기준 tile's reason does;
one copy key with #242's line, `co.fit.dash`); (36) 내 포트폴리오 · 코스피 says "같은 기간
코스피 기록이 없어 비교하지 못했어요." when KOSPI's own record does not cover the dates (macro.json starts 2023-12-12 on the 12-11 data, so
a portfolio bought before that shows it); (38) when a held stock in today's data has no price, 홈's card stays and names it ("{names}의
오늘 가격이 없어 평가 금액을 계산하지 못했어요.", before: the card was left out), as 포트폴리오 does for both kinds; (40) the stale line
reads "…오늘은 점검도, 금액 계산도 하지 않았어요" where the amounts are hidden (홈, 포트폴리오, 내 수익); 연말에 확인할 숫자 still shows its
amounts, so on stale data from n = 2 its loss card now says the date line's stale words ("{n}일째 갱신이 멈췄어요", review S1;
before: the old today.stale line); n ≤ 1 and late data say what they said on main. "자동으로 확인할 자료가 아직 없는 규칙이 {n}개 있어요" on a 가진 종목
portfolio's tiles no longer counts a rule whose own reason line shows (review: a missing price made it say the rules had no data). Already handled: 29 (Jack's 11-14 wording), 34 and 37 (not in his table), 39 (the lot
maths is live). **Open for Jack:** row 30 is not built: the old sentence "{names} 가격은 {md} 종가예요." now shows only for a US stock
whose own latest bar is older without a carry (no `pxc`: a halt or no trade; 0 on the 12-11 data), which Jack decided on 11-20 to keep
"as before"; the carried stocks already use #159's wording. Row 32's price reason (홈, 포트폴리오, 점검) and row 38's line are not shown on an older close
(they speak of today). Also open for Jack: row 26's dollar line (not shipped, see above). **Next:** batch D (data and source rows 14–21, 25, 43, 49–57, 59, 60).

**3 more hand-confirmed Korean splits (#250, 2026-12-14; seventh batch after #227, #231, #233, #237, #245 and #246; pipeline table +
its test + RUNBOOK, no screen, wording or gate change; live from the next publish once merged; Jack 12-13: "old splits by hand: yes"):**
the 12-14 dry run 49164534390 judged three events that had been waiting for DART ("이 실행이 새로 판정 3건") and would put them in
`nofile` at the next publish: 흥국에프엔비 189980 2019-10-18 ×5 (액면분할 500원 → 100원; `gone`: DART no longer serves the
[기재정정] with the final listing date, read on its web viewer) and 헝셩그룹 900270 2026-03-20 ×1/10 and 2026-08-25 ×1/5 (two separate
주식병합 of a Hong Kong company whose no-par shares are listed directly, not as KDRs, so no DR ratio is involved; `unread`: the form's
'1주당 가액' is the capital per share in won, rounded, so its ratio is not clean; the filings say 10:1 and 5:1 and the share counts are
exact). All three changed every holder's shares by one ratio with nothing else on the day (900270's 제3자배정 issues and bond
conversions only add new holders' shares), so all three are `KR_SPLIT_OVERRIDES` rows with evidence. **Later events:** 189980's later
share changes are all bond conversions; DART lists no later 주요사항 decision (무상증자, 유상증자, 감자, 합병) and no split, merge or
stock-dividend exchange filing. 900270 decided a third merge (2:1) on 2026-12-09, listing 2027-02-04: not a row now; the daily run
will find it when it lists. **Users see:** a 2.0 holding of 189980 bought before 2019-10-18 is converted (10 → 50) and counted; one of
900270 bought before 03-20 becomes 0.2 and one bought before 08-25 becomes 2, counted instead of left out; 900270's numbers stay shown
(the next publish would have blanked them; Naver's adjusted series has both merges applied). Rebuilt offline from the 12-12 publish:
`splits` 441 → 444, `hold` 978 → 975, `wait` 297 → 294, `nofile` unchanged (5), no stock entry differs; gate: no new FAIL or warning.
`tests/test_kr_split_hand_checked.py` pins 40 rows. DART: 14 OpenDART calls. **Next:** any further event a DART-on run moves into
`nofile` gets the same hand check; 나노 187790 waits for Jack's wording.

**주식배당 converted by the filing's exact ratio (12c, branch `claude/kr-stock-dividend`, #243, merged 2026-12-14 with both switches OFF; `fetch_data.py`,
`validate_data.py`, new `data/kr_sdiv_seed.csv`, `src/v2/splitline.js` + `records.jsx`, tests, RUNBOOK; waits on Jack's Q1 and Q2):** about
280 주식배당 since 2016 (셀트리온 ×1.05 a year, DI동일, 메디톡스 …) were on no list, so 2.0 counted a holding bought before one at the old
share number with no line. Now each becomes a row r = 1 + x (x = 1주당 배당주식수 as filed) on its 배당락 day, with a receipt the gate
re-checks (filing numbers tie out, the 배당락 base drop = the filing's m, the new shares listed = the filing's count). Past events come from
the seed (280 events in 93 stocks, each filing read from DART once, no daily DART); new ones from the list files' base resets, asked on
DART inside the 무상증자 budget (at most 30 calls a run, only what the big 무상증자 and 12b's scan leave of the 100, same 600 s; a
trigger the budget can't reach waits in `splitsKr.sdiv.wq`, as the list files show it for only 19 trading days), converted once
their new shares list (about April for a December one). 18 events stay without a row (listed in the PR; 12a "no": not put on the hold list;
the exceptions are 영풍 2024 and 앤디포스 2018, already on it through #232's seed, and 아이윈 2021, added by #258 for its same-day 무상증자).
HLB 2022, 도이치모터스 2020 and 위즈코프 2017 leave the hold list and convert. **Waiting on Jack:** Q1 the line `rec.sdiv` (null until then,
so a converted 주식배당 shows no line: the split and 무상증자 lines never show for it) and Q2 (category 2) the splits gate row accepting
an exact 주식배당 ratio such as ×1.0644504 (177 of the 280 are not simple fractions). **Both switches (`KR_SDIV_ROWS_ON`,
`KR_SDIV_EXACT_ON`, in `validate_data.py`) ship OFF** (#243 review B1): merged as is, no 주식배당 row publishes and the daily output equals
main's except `splitsKr.sdiv` (the decisions keep being read and kept). Jack's yes to Q1 turns on `KR_SDIV_ROWS_ON` with the line, his
yes to Q2 `KR_SDIV_EXACT_ON`; without Q2 only simple ratios such as ×1.05 publish. Once rows have published, turning a switch off is not
a clean undo: 2.0 has stored them in users' portfolios; each needs a `SPLIT_OVERRIDES` None line (RUNBOOK '주식배당' → Switches). A new
split or 무상증자 inside a published 주식배당's 배당락 ~ listing window is held for a person (review S3; round 2's five NITs fixed). **Next:** the reader at the top of this section (#256: whole shares and the line, switches off), then the switch-on PR (`claude/kr-sdiv-switch-on`: both switches, on Jack's yes to question 8a and 8b of the 12-14 update, which he answered "8. Covered under 20").

**1 more hand-confirmed Korean split (#246, 2026-12-14; sixth batch after #227, #231, #233, #237 and #245; pipeline table + its test +
RUNBOOK, no screen, wording or gate change; live from the next publish once merged; Jack 12-13: "old splits by hand: yes"):** the 12-14
dry run 49152438277 judged one more event that had been waiting for DART ("이 실행이 새로 판정 1건") and would put it in `nofile` at the
next publish: 경남스틸 039240 2018-05-02 ×5 (액면분할 500원 → 100원, 5,000,000 → 25,000,000 shares; `gone`: DART no longer serves
either [기재정정], read on its web viewer; base 2,160 = 10,800 ÷ 5; Yahoo 5:1). It changed every holder's shares by one ratio with
nothing else on the day, so it is a `KR_SPLIT_OVERRIDES` row with evidence. **Later events:** the only later share change, 2022-01-25
25,000,000 → 26,979,604, is (주)포스코's 전환사채 conversion (holders' counts unchanged); DART lists no 주요사항보고서 since 2018-05-03
and no 2026 split, merge or stock-dividend filing. **Users see:** a 2.0 holding bought before 2018-05-02 is converted (10 → 50) and
counted instead of left out. Rebuilt offline from the 12-12 publish: `splits` 440 → 441, `hold` 979 → 978, `wait` 298 → 297, `nofile`
unchanged (5), no stock entry differs; gate: no new FAIL or warning. `tests/test_kr_split_hand_checked.py` pins 37 rows. DART: 11
OpenDART calls. **Next:** any further event a DART-on run moves into `nofile` gets the same hand check (12-14 dry run 49164534390 judged three more: 흥국에프엔비 189980 2019-10-18, 900270 2026-03-20 and 2026-08-25 → batch 7); 나노 187790 waits for Jack's
wording.

**Say-why lines, batch B (Jack's answers of 12-13, § 4, audit rows 23, 44, 46 and 48; branch `claude/v2-saywhy-b`, 2026-12-14,
#242; 2.0 company page + copy + tests, Jack's approved wording only, no gate change; live once merged):** (44) the 실적 tab of a Korean
company says "같은 업종에 비교할 회사가 5곳이 안 돼요." in the 업종 comparison card's place when fewer than 5 companies of its group have
growth on the same basis (company.js `growthVsIndFew`; 16 pages on the 12-11 data, all in groups of 12 or more, so "비교할" carries the
meaning); (46) 가치 자세히's 업종 지도 says "ROE가 같은 업종 회사들보다 너무 높거나 낮아 추세선과 비교하지 않았어요." in the sentence's
place when the company's ROE is outside its peers' range (`roePbrMap` pos "out", 246 pages); (23) 내 기준과 맞는 정도 says
"자료가 없는 칸은 –로 표시했어요." once under its rows, in the card and in its sheet, when a row reads "–" and none of that section's own
lines says why (company.jsx `fitDashShown`; 189 cards, 332 sheets); (48) the 8-card sheet says "같은 업종 회사가 5곳이 안 돼 업종 안 순위는
매기지 않았어요." in the 업종 안에서 switch's place when the stock's industry group has fewer than 5 companies (no page today; not for the
15 company pages with no industry group, where it would not be true). Rows 5, 22 and 29 already say the same thing in earlier
approved wording (kept; Jack can swap the words) and 23's 우선주 line is identical. **Open for Jack (spec ≠ code):** row 46's first
line ("같은 업종 회사가 5곳이 안 돼 지도를 그리지 않았어요.") fits no page: the map is left out on 42 pages, all in groups of 5 or more
companies counting the company itself, as the app counts them elsewhere ("업종 {n}개 회사 중 PBR 위치"): 17 have exactly 4 other
companies, 25 have 5 or more but fewer than 5 with a usable ROE and PBR. Rows 35 (점검 tables) and 52 (시장 tiles) of the "–" line go
with batches C and D.

**3 more hand-confirmed Korean splits (#245, 2026-12-14; fifth batch after #227, #231, #233 and #237; pipeline table + its test +
RUNBOOK, no screen, wording or gate change; live from the next publish once merged; Jack 12-13: "old splits by hand: yes"):** the 12-14
dry runs judged three events that had been waiting for DART ("이 실행이 새로 판정 3건") and would put them in `nofile` at Tuesday's
publish: 서울식품공업 004410 2017-10-25 ×25 and 대창솔루션 096350 2018-08-24 ×5 (액면분할; `gone`: DART no longer serves the last
correction, read on its web viewer) and 네오이뮨텍 950220 2026-06-10 ×1/5 (a 5:1 주식병합 of a US company listed as KDRs, with the
matching KDR 병합; `unread`: the par value is in US dollars). All three changed every holder's shares by one ratio with nothing else on
the day, so all three are `KR_SPLIT_OVERRIDES` rows with evidence (none left out; 2.0's line for each is true). **Users see:** a 2.0
holding bought before 950220's merge is converted (10 → 2) instead of left out, and its numbers stay shown (the live 12-12 publish never blanked them; without this row the next publish would have, through `spNo`); 004410 and
096350 holdings convert too, and count once their later events (2026-05-21 ×1/10, 2025-10-27 ×1/5, DART-confirmed in the dry runs)
publish. Rebuilt offline from the 12-12 publish: `splits` 437 → 440, `hold` 983 → 980, `wait` 301 → 298, `nofile` unchanged (5), no
stock entry differs; gate: no new FAIL or warning. `tests/test_kr_split_hand_checked.py` pins 36 rows. DART: 16 OpenDART calls.
**Next:** any further event a DART-on run moves into `nofile` gets the same hand check; 나노 187790 waits for Jack's wording.

**Say-why lines, batch A (Jack's answers of 12-13, § 4, audit rows 8 to 13; branch `claude/v2-saywhy-a`, 2026-12-14, #241; 2.0
screens + copy + tests, Jack's approved wording only, no gate change; live once merged):** the November audit was re-measured on
today's code and the 12-11 data first (rows already handled: 3, 4, 6 missing inputs, 23 (우선주), 42 and 49; rows 5, 22 and 29 have
lines in Jack's earlier wording, kept; the inventory is with the session lead). This batch: (8) the count of rules not checked now reads "자동으로 확인할 자료가 아직 없는 규칙이 {n}개 있어요" on
홈, 포트폴리오, 오늘 and 왜 움직였나; (9) a rule that is never checked says why under its name instead of "아직 자동으로 확인할 수
없어요": the three 공시 rules "이 공시는 아직 자동으로 읽지 못해요.", CET1 and 지급여력비율 "이 비율은 아직 데이터에 없어요.", and
배당 삭감 when a Korean holding's share count changed in this report's year or last year "주식 수가 바뀌어 작년 배당과 비교할 수
없어요." (포트폴리오, 다시 볼 조건, 왜 움직였나, 매수 계획; 48 stocks on the 12-11 data; an "nc" stock whose last two years compare,
such as HMM, 효성 or OCI, keeps the generic line); (10, 12) a Korean payer whose yield is hidden with no pipeline reason
line because its share count changed (6 stocks on the 12-11 data: 한화, 현대지에프홀딩스, 동아지질, 코메론, 토비스, 지구홀딩스) gets the short line in
the 요약 tile and the long one in the 배당 tab, 관심 종목, 두 종목 비교 and 후보 고르기's 근거 수치 (which now also shows the existing
`dvLine` lines in the 배당수익률 row's place); (11) a payer whose yield shows but whose years are not compared because its share count changed
(50 stocks) says so under 배당을 줘요; (13) 연 배당금 (매수 계획, 점검) names the stocks it left out for that reason on their own line
(15 stocks could be named), the others keep the old line. One rule decides "the share count changed" everywhere (engine.js
`divShareChanged`, #241 review): `divSt` "nc" with no pipeline mark or mark 1 · 2, and not a stock whose check failed or whose dividend
table was off (data.json divCheck proof.failT · proof.dataT · why.failT · raw); so mark 3 (엘앤씨바이오, 인터로조, 블랙야크아이앤씨: the
dividend table disagrees with the share counts), mark 4 (한텍) and 고려아연 (its check failed) never get these lines. **Open for Jack (spec ≠ code):** `divSt` "nd" (the pipeline could not derive the factor: missing capital or par
value, two candidate factors, an unread preferred class) is not proven to be a share-count change, so it gets none of these lines
(on the 12-11 data: 20 hidden yields, of which 19 already carry a pipeline line and 1, 성우테크론, has none; 10 payers whose years are
not compared; in 연 배당금 they keep the old line). The US source premise: the app has no SEC data yet (US PBR, growth and dividend come from Yahoo), so rows 15–16 (US) would
name 야후 파이낸스 and the SEC "coming later" lines stay true. **Next:** batch B (#242: rows 23, 44, 46,
48), then C (portfolio rows 26–40) and D (data and source rows 14–21, 25, 43, 49–57, 59, 60) after #241 and #242 are through review.
Follow-up (not in #241, done in `claude/v2-div-cut-zero`, above): a cut to 0 is a cut on any share basis (삼성SDI 1,000 → 0; 10 "nc" stocks got the row-9 line with this year at 0, 23 counting "nd"), and the cut check runs on any
two comparable years.

**Small 무상증자 become rows when DART has the filing (#240, branch `claude/kr-bonus-small`, 2026-12-14, Jack's answer 12b; `fetch_data.py`,
`validate_data.py` (the receipt rule and one warn-only note), `tools/kr_bonus_seed.py --small`, new `data/kr_bonus_seed_small.csv`,
`src/v2/splitline.js` (the number format of a small {x}), tests, RUNBOOK; no new wording; live from the first DART-on run after it merges):** a 무상증자 of 10% or less (유한양행's,
한미약품's, JW's yearly issues, 셀트리온 2025-06-09 ×1.04) never became a row, so 2.0 counted a holding bought before one at the old
share number with no line. Now a candidate that carries the receipt number of its own DART 무상증자 decision (`sm`) is judged with a
1.5% line instead of 10% in the record loader, DART's three checks and the gate's receipt rule (only for a receipt with a DART
receipt number); everything that sees no filing keeps 10%. The new seed has 108 events in 40 stocks (2016-02 to 2026-03); offline on
the 12-11 publish they give 93 rows and 15 `tau` holds (τ over 5%: 유한양행's eight, 삼일제약, 보령, 위즈코프 ×3, 프로텍, 하이로닉), 0 out;
every row passes the gate. The daily run finds new ones from DART's market-wide filing list (`kr_bonus_scan`, inside #228's
100-call budget: about 1–3 calls a normal run, up to 20 on a catch-up, at most a fifth of the budget on a day the DART day cap cuts it,
its time inside the 600-second cap; it skips decisions it would later drop) and builds them from Daum once they list. 2.0 wrote an {x}
below 0.1 with three significant digits (0.023, not 0.02), which still rounded 10 of the 93 lines (0.0209218 → 0.0209); since #257
every {x} reads exactly as the row holds it, and the conversion was always exact. While a small event
waits, or is confirmed but held for a person (`tau`), it is not put on the hold list (12a "no", the later and narrower answer for small
issues, wins over the 12-03 `bheld` rule here): those holdings keep the old count until a person checks them (유한양행's eight are the
main case); a big event's `tau` is still `bheld`. The first runs after the merge spend about
216 calls on the seed (about 3 runs). RUNBOOK 'Korean stock splits' → 무상증자 → **Small 무상증자**. **Next:** 12c (주식배당 by exact
ratio: the same scan can collect 주식배당결정 filings, and the filing-anchored builder fits them); 유한양행우's 8 issues cannot be
built (Daum's share count never moves); 348210's 12-07 filing gives a record date a year before its listing (a person should look);
review follow-ups: m is written with 6 decimals, so a receipt at the gate's τ floor can be refused (safe side; 291 of 2,000 in a
synthetic run), and a 10-day piece with more than 800 filings stops the scan at that piece every run.

**v17.6 Part 3b: the daily run saves data only to the `data` branch (#222, merged 2026-12-14 on Jack's yes of 12-13, question 3 a–d; branch `claude/v17.6-3b`, built 2026-12-09; pipeline, workflows and tests; Jack's queue item 4 of 12-08; live from the first daily run after the merge):** the daily run no longer commits the four data files to `main`, and `data.json`, `corp.json`, `disc.json` and `macro.json` are removed from `main` (their history stays; `.gitignore` keeps local copies out). Before it collects anything, the new step **직전 발행본 받기** (`tools/prev_data.sh`, no token) reads the `data` branch tip, puts its four files in the workspace and records the commit in `$RUNNER_TEMP/prev-data.sha`; that one commit is "the previous publish" for `fetch_data.py` (disclosure history, listing fallbacks, carried fields, same-day re-runs), the hold decision and the gate (both `--prev-ref` that commit, `--no-prev` only for a bootstrap run with no branch), and the publish. A missing `data` branch, a tip without all four files, an empty file or a remote that can't be read three times stops the run red before any download, unless `bootstrap=true` (manual, one time only); `fetch_data.prev_files_guard` stops a daily-workflow run whose workspace lacks the files the same way (the case of a run created before the merge, old workflow on the new `main`). The only publishing step is **data 브랜치에 올리기** (gate and screen receipts, then the token, then `tools/push_data_branch.sh`); "커밋 & 푸시" is gone. New check (category 2, waits for Jack's yes, asked in the plan): the push goes only on top of the commit the run compared with (the tip is checked at the start of the step and again right before the push); if the `data` tip moved during the run (a manual revert, say), it writes nothing and the run ends red ("data 브랜치에 올리지 않음"), and the next run compares with the new tip. Bad data on `data` is rolled back only with a revert commit, never a force push or reset (RUNBOOK "Roll back"). `already_published.py` reads only the `data` branch (no branch → not published → the run stops at 직전 발행본 받기). CI's checks job fetches the `data` tip with the same script right before pytest, so the tests that read the current publish keep running; the CI "committed page = source" check stays (removing it is Jack's call). DART cache keys and paths are unchanged, so the next scheduled run restores the cache as before. Deploy (push to `main`, success of 시세 데이터 갱신, manual) and the watchdog (follows the data run and Deploy) were already in place from 3a. Test edits listed in the PR under 안전 규칙 변경. RUNBOOK "How the pieces fit" › "The previous publish". **After merge:** merge only when no daily run is waiting or running (after the day's publish, before 03:47 KST); the 09:13 check needs no change (checked 12-08: it reads data.json from the live site and already looks for "data 브랜치에 올리기"); check the next scheduled run's 직전 발행본 받기 and publish steps, the deploy, the live site (005930, 현대차, every tab, dates), that `main` has no data files, and `disc.json` row counts over two runs (spec acceptance 3). **Next:** v17.6 Part 3c (lock `main`): Jack's clicks, exact, in `docs/tasks/v17.6-never-again.md` § 3c (Settings → Rules → Rulesets → New branch ruleset `protect-main`, Active, default branch; require a pull request with 0 approvals, require status check `ci`, block force pushes; bypass: Repository admin, for pull requests only).

**Nine Korean share events cleared from the left-out lists (#238, 2026-12-14; pipeline tables + tests + RUNBOOK, no screen, wording
or gate change; live from the next publish once merged; Jack 12-13: yes to the 12-09 question 7 and the 12-10 questions 13 and 14):**
each one is an event where every holder kept the same share count, so a 2.0 holding bought before it was left out by mistake. (1) The
seven KONEX→KOSDAQ moves with a public offering the 12-09 audit found still waiting for DART join `KR_HOLD_NO_EFFECT` (13 entries; each
checked by `kr_hold_no_effect_ok` against the seed's share counts): 063760 이엘피 2017-04-06, 123010 MSDI 2016-07-20, 186230 그린플러스
2019-08-07, 197140 디지캡 2018-09-07, 225220 제놀루션 2020-07-24, 277880 티에스아이 2020-07-22, 393210 토마토시스템 2023-04-27. (2)
005070 코스모신소재 2018-05-16 (one board's 5:1 주식병합 and 1:5 주식분할, both listed on 05-16), 156100 엘앤케이바이오 2016-11-30 (a
KONEX move with an offering; it was in `nofile`) and 197140 again are `SPLIT_OVERRIDES` rows with ratio `None` and the DART receipts in
the note: never asked of DART, never a row, out of `nofile` and the hold list (`fixed`). 197140 is in both tables because the review
found its seed line fits a clean 9/8 like 156100's, so a DART `nodoc` answer would have put it into `nofile` and 2.0 would leave its
holdings out again (`KR_HOLD_NO_EFFECT` fixes only the hold list); `tests/test_kr_hold_odd.py` now checks that every no-effect entry
with a clean seed ratio also has a `None` row. Rebuilt offline from the 12-12 publish (pxDate 12-11) on `main` (d2538279, with #229):
`hold` 991 → 983 (exactly 005070 and the seven), `nofile` 10 → 9 (156100), `wait` 308 → 305, `splits` unchanged, no stock entry
differs. **Users see:** through 2.0's modules, 10 shares of 005070 bought the day before its event now count (345,000원) instead of
the left-out line. **The seven KONEX stocks don't change on screen yet:** each has a later 무상증자 from #229's 2016 seed still waiting
for DART (`bwait`: 063760 2021-03-25, 123010 2022-09-01, 186230 2020-10-26, 197140 2018-11-19, 225220 2021-04-08 and 2023-04-19,
277880 2021-03-08, 393210 2023-06-27), and a holding bought before the move is also bought before it, so it stays left out (correctly)
until DART confirms that 무상증자. **Still left out:** 엘앤케이바이오 holdings bought before 2020-05-06, by #232's `odd` line `unclear`
for that day; DART shows that rise was converted preferred shares (holders' counts unchanged), so it is a false positive too, reported to
Jack. Tests: `tests/test_kr_split_hold.py` pins 13 no-effect entries (was 6, approved), uses 036630 세종텔레콤 2022-05-25 as its "stays
on the list" example instead of 005070 (approved) and checks the three `None` rows through the pipeline (and that without 197140's row
a `nodoc` answer puts it in `nofile`); `tests/test_kr_hold_odd.py` checks the seven and the clean-ratio rule;
`tests/test_kr_split_hand_checked.py` keeps four left-out events (156100 moved to `CLEARED`); `tests/test_v196a_fxhist_splits.py`'s
override pin lists the three new rows, and a new test checks every `SPLIT_OVERRIDES` note passes the gate's word check (they are
published in `splitsInfo.fixed`). **Next:** clear 156100 2020-05-06 if Jack says yes; the first publish after the merge warns once in
"공시로 확인하지 못한 분할 기록 이어짐 (경고만)" ("까닭 없이 사라진 줄 1: 156100 2016-11-30"; that row counts only `splits` rows as a
reason; offline gate on the rebuild: the same 2 offline-only FAILs as `main`, this one new WARN).

**4 more hand-confirmed Korean splits (#237, 2026-12-14; fourth batch after #227, #231 and #233; pipeline table + its test + RUNBOOK,
no screen, wording or gate change; live from the next publish once merged; Jack 12-13: "keep confirming them from the filings under the
11-27 procedure"):** the DART-on runs of the 12-11 (second) and 12-12 publishes moved five events that had been waiting for DART
(`splitsKr.hold` `wait`) into `nofile`. Read on 12-13 the same way (filing text on OpenDART or DART's web viewer, Daum's unadjusted lines =
the seed's, Yahoo): all five changed every holder's shares by the same ratio. Four are now rows in `KR_SPLIT_OVERRIDES` with evidence,
each passing the three checks: 중앙에너비스 000440 2018-12-06 ×5, 와이어블 065530 2018-05-08 ×10 and 보락 002760 2017-05-11 ×5
(액면분할; `gone`: the last [기재정정] is 014 on OpenDART), 페이퍼코리아 001020 2017-09-27 ×1/10 (10:1 무상감자 by 주식병합; the
largest holder went 36,716,270 → 3,671,627 주, the same ×0.1; `cr` was a misread of '10 대 1'). **나노 187790 2018-03-06 ×2/5:
confirmed by hand, held for wording (Jack asked 12-14).** A 5:1 주식병합 and a 1-for-1 무상증자 to every holder, both listed on 03-06
after one halt. As one row, 2.0's only line for it would read "주식 2.5주가 1주로 합쳐졌어요", which is not what happened, so the
fresh-eyes review took it out of the PR: it stays in `nofile` (a holding bought before it stays left out with #213's line) until Jack
approves wording; the evidence is in RUNBOOK 'Korean stock splits' (fourth batch). `LEFT_OUT` unchanged (the 5 from #227 and #231).
**Users see:** a 2.0 holding bought before any of the four is converted instead of left out with #213's line. Rebuilt offline from the
12-12 publish (pxDate 12-11) on `main` (d2538279, with #229): 4 more rows, `nofile` 10 → 6, `hold` unchanged (991), `wait` 308 → 304,
no stock entry differs; through 2.0's modules 10 shares bought the day before become 50 (000440), 100 (065530), 50 (002760) and 0.0667
(001020, with its published 2020 ×1/3 and 2026 ×1/5), and 187790 stays left out; gate: no new FAIL and no new warning (only the split
rows' counts change). `tests/test_kr_split_hand_checked.py` pins 33 rows and 5 left-out events; `tests/test_kr_split_seed_carry.py`
(#230) used 000440 as its example of an unconfirmed seed event and now uses 000050 (same properties). **Also checked (for Jack's Q14):**
엘앤케이바이오 156100 had no 무상증자, split, merge, 감자 or 주식배당 after 2016-11-30: DART's 주요사항보고서 list (type B) for 2016-11 →
2026-12 has only 유상증자 and CB decisions (no 감자 or 무상증자 decision); split, merge and stock-dividend decisions are exchange
disclosures, and the type-I list for 00918222 from 2016-11-01 to 2026-12-13 (236 filings, the fresh-eyes reviewer's check) has no
주식분할결정, 주식병합결정 or 주식배당결정; Yahoo: no split; Daum: no share-count drop and no base move besides the two below. Its
2020-05-06 share increase, which #232 seeded as an `unclear` `odd` line, is 1,426,531 common shares from converted preferred shares
(issued 2020-04-07), listed right after an 11-month halt (상장적격성 실질심사, 상장유지 2020-04-29; the base was reset on 05-04), so
holders' counts did not change; 2023-06-15 → 08-11 was a rights issue (주주배정후 실권주 일반공모, 6,524,000주). **Next:** 나노's
wording (Jack); the other 5 left in `nofile` (000880, 182400, 270660, 001290, 156100) as before (156100 and the KONEX moves are cleared
in #238); any event a later DART-on run moves into `nofile` gets the same hand check.

**2.0 dark-mode fixes (Jack's decisions of 12-13, section 3 of his answers; branch `claude/v2-dark-fixes`, 2026-12-13,
#234; 2.0 screens + colour tokens + tests + v19.6 Part D, no new wording, no gate change; live once merged):** one rule, Jack's:
in dark the thing the eye should land on (data, the selected item, the main button) is the brightest thing in its group, tracks and
unselected items stay dark, large areas top out at about `#AEBBCD`. Done: the 배당 payout ring's track is the dark 배당 chip `#362E1D`;
the treemap, the 종목 바꾸기 industry bars (and their legend swatches) and 홈's weight bars share Jack's ramp `#AEBBCD` → `#46566F` with
labels `#10151F` / `#E8ECF2` (black on `#6D7D96`, the one shade where neither reaches 4.5:1); the start card's 기준 카드 고르기 button is
`#E8ECF2` with navy text and arrow, and its fanned picture tiles keep their light faces (new `LIGHT_FACE`: the light tokens re-declared
inside); the 기준 cards' mini charts have dark tracks in the topic chip colour with the data in its topic colour; navy letter tiles
(종목 list, 홈, the company header's 삼) are `#46566F` with a white letter; 홈 rule tiles keep the light "!" badge; 종목's 한국/미국
switch shows the selected segment lighter (primary, white text). Light mode is pixel-identical on 12 of 13 checked spots; the one change
is the 100만원어치 card's dashed arrow, now at most 168px with one clean head, in both modes: on PC it no longer runs across the card;
on a 390px phone it is the same length as before, and on phones wider than about 392px it is shorter (1px at 393, about 38px at 430). The PC
company name was not clipped: the earlier screenshot was an element shot scrolled under the sticky top bar (at the top of the page the
whole header shows); the treemap's outer corners were already rounded in dark (the screenshot crop made them look square). Part D now
lists these values. `tests/test_v196d_dark.py` pins the ramp, labels and new tokens; `tests/visualcheck.py` accepts light icon colours
inside the start card's light face only (flagged for Jack under 안전 규칙 변경), and `test_light_face_only_on_the_start_card` fails if
a light face appears anywhere else in `src/`. Dark-only side effects: the company 가치 tab's 업종 compare bar (the last weight shade)
goes `#3D4B63` → `#46566F`; the lifted navy tile is within 1.04:1 of the letter-tile colour `#46536B`, so two of the ten tile colours
look alike in dark (question for Jack). **Open for Jack:** Jack's note gave the light badge as `#F5C342` with a navy
"!", but the light badge is `#FFE2A8` with a brown `#8A5A00` "!"; this keeps the real light badge (one token to change if he wants his
values); and the company 배당/실적 tabs' latest-year bar stays ink `#E8ECF2` (near-white) in dark, against his "large areas never
near-white" (question for Jack, not changed here). **Next:** the queue in Jack's answers above (say-why lines after this).

**Older 무상증자 back to 2016 (#229, merged 2026-12-13 right after #228 on Jack's yes of 12-13, question 10; a new seed file, a new
tool, a carry fix and a queue-order change in `fetch_data.py`, tests, RUNBOOK; no screen change, no gate change, no new wording; live
from the next publish):**
#223's end-to-end check found one holding still on the old count, 270660 에브리봇 bought before its 2022-09-06 ×2 무상증자, because the
bonus seed started on 2023-10-19. `tools/kr_bonus_seed.py` (new) runs the pipeline's own `kr_bonus_pairs` once on Daum's unadjusted
daily rows of every Korean stock in the publishes it is given (KONEX left out: not in Daum), and leaves out pairs more than 30 trading
days apart (loudly; 090370 2016-11-01 was one). Run on 2026-12-09 (KST) for the union of the 15 publishes from 11-21 to 12-09 (2,521
stocks, one request each, at most 2 a second) it found 438 events in 393 stocks with A from 2016-01-01 to 2023-10-18, now
`data/kr_bonus_seed_2016.csv`, read with the first seed by `load_kr_bonus_seeds` (the first file and its 144-line test are unchanged).
Checks: DART on 10 old events picked by hand (21 calls): 9 confirmed, 060250 held as `tau` (τ 6.0%); Yahoo's split records have 433
of the 438 on the same day (390 with the same ratio, 43 with Yahoo's holder ratio 2–10% above the market's, the treasury-share effect).
**About 40 of the 438 (9%) will be held, not confirmed:** Daum's share ratio against Yahoo's holder ratio implies a treasury share τ
above 5% (5.4–18.6%; e.g. 181710 NHN 2021-12-29 about 8%, 003690 코리안리 2022-12-12 about 15%, 052460 about 19%), so DART will
answer `tau` → `bheld`, cached, on the hold list until a person checks it and Jack approves the code and gate change that publishing
it needs (RUNBOOK N6, category 2); a holding bought before one of them stays left out under the screen's "공시로 확인하지 못한" line,
which is inaccurate for them. That is question 10. On a rebuild of the 12-09 publish (DART off): the hold list goes from 538 entries in
410 stocks (bwait 135) on main to 964 in 721 (bwait 561: the 426 new events of stocks in that publish); the gate gives no new FAIL
or WARN (only the hold row's counts change, PASS on both); through 2.0's own modules a 270660 holding bought 2022-09-05 is left out
with #213's line, one bought 2022-09-06 is unchanged. **DART order:** the first seed's events now all go before the 2016 seed's
(positions 0–134 of 561 on the 12-09 data; before, half sat after 243). **Carry fixes:** a 무상증자 seed file that cannot be read
carries the previous publish's bonus-side hold entries (`holdErr`, a loud line), and every carried bonus-side entry now drops only on
a row of its own day (on a carry day, 002900's carried 2023-05-31 무상증자 entry was dropped by its 2023-05-22 merge row). **Cost (DART pace):** the bonus loop gets
6–8 of the 50 calls a run while the split backlog lasts (385 waiting on 12-09), more after; the queue goes from 135 to 561, about 40
DART-on runs instead of about 18, unless #228's own budget lands. RUNBOOK 'Korean stock splits' → 무상증자 → **The 2016 seed**.
**Next (not in this PR):** the split seed failing to load still drops its `wait` entries from the hold list (same gap, split side);
200230 텔콘RF제약 2025-08-22 ×3 for the first seed; widen detection to spin-offs and to 무상증자 · 주식배당 under 10% (measured on
12-09: 113 무상증자 in 46 stocks that no list has, 108 of them inside the 10% band, such as 유한양행's, 한미약품's and JW's yearly
issues and 셀트리온 2025-06-09; the seed tool alone cannot take them, because the loader, DART's three checks and the gate's receipt
check all hold the 10% line: a category 2 question for Jack; RUNBOOK **The 2016 seed** → small 무상증자); KONEX and
pre-2016 events (need Jack's wording); whether the gate should fail on a missing or broken list (category 2, Jack).

**Korean share events on no list leave holdings out too (`odd`, #232, merged 2026-12-13 on Jack's answer 11 of 12-13; PR 1 of 2;
pipeline + seed + tool + tests + one new warn-only gate row + RUNBOOK, no screen, wording or gate-threshold change; live from the next
publish):** a read-only scan of Daum's unadjusted daily rows for every stock on the 12-09 publish (2016-01-01 to 2026-12-08) found 131
events that changed holders' share counts and were on no list (63 인적분할 such as LG 2021-05-27, 한화에어로스페이스 2024-09-27, 에코프로
2021-05-28; 37 회생 or workout 감자, often 차등감자 plus 출자전환; 24 감자 or merges with odd ratios or in stocks the split seed never read;
7 splits combined with another change), in 111 stocks; 24 are from 2026. A 2.0 holding bought before one counted at the old count with
no line (오리온홀딩스: −97%). `data/kr_hold_seed.csv` holds them, plus from the 12-09 review 4 events where the shares fell after a halt
but KRX left the base almost unchanged (`flat`: 롯데칠성 2017 분할합병, 대덕 2020 and 이지홀딩스 2020 인적분할, 세종텔레콤 2023 유상감자),
5 주식배당 (HLB 2022, 위즈코프 2017, 도이치모터스 2020, 앤디포스 2018, 영풍 2024), 4 무상증자 the bonus pairing missed (one is
에스와이 2020's 무상 part; the line first seeded for it was its rights 권리락, which leaves counts alone) and 4 events nobody could judge
(the safe side): 148 lines in 127 stocks (spin 66 · restructure 37 · reduce 17 · merge 8 · split 7 · bonus 9 · unclear 4), each with
Daum's numbers and the DART receipt where known; `load_kr_hold_odd` re-checks every line and refuses the whole file on one bad line.
Every run adds each line as a permanent `splitsKr.hold` entry with source `odd` for a stock in today's list (`kr_hold_odd_add`), on the
first day on the new count (for `bonus`, the 권리락/배당락 day). An entry drops only when a `splits` row, `nofile` entry, override or
`KR_HOLD_NO_EFFECT` entry falls exactly on one of its own days, never because of one a few days away (it may be another event), and
every dropped entry is named in a `!!` log line; today's entry with the same (code, day) from another source stays instead; a carried
list treats `odd` entries the same way. 2.0 leaves those holdings out with #213's line and the 포트폴리오에서 빼기 button, as for every
hold source. A seed that cannot be read carries the previous publish's `odd` entries with `holdErr` and a loud line; `holdErr` now has
its own warn-only gate row (`보유 종목 빼기 목록 · 오늘 만들지 못한 몫`; it cannot fail the publish), because the hold row warns every day
for 012450 한화에어로스페이스, a must-have stock with an `odd` entry. `tools/kr_hold_seed.py` reruns the scan with the pipeline's rule
(`fetch_data.kr_hold_odd_find`, the function PR 2 will run daily) and prints candidates no list has; `tools/kr_hold_seed_no.csv` keeps
64 judged not to be events (now with the 차등감자, related-party-only and treasury cancellations the `flat` rule finds: 진흥기업 2017,
케이에스피 2017, 시큐레터 2025 …). **What the rule catches and what needs a person:** it catches share-count moves of 3% or more right
after a trading halt when the KRX base moved 0.5% or more (same row, a base row within 5 rows, or a hidden base), and share-count drops
after a halt with no base move (`flat`). It cannot tell a real 감자 from a treasury-only one or a 차등감자 that cut only the largest
holder, so a person judges every candidate from the DART filing. It does not see events without a halt (most 주식배당 and 무상증자),
events whose two days are more than 5 rows apart (a 주식배당's December 배당락 and April listing), moves under 3%, events before a
stock's Daum rows begin (856 stocks), or events after 2026-12-08. **Known gap, not fixed here:** a DART keyword check of every
base-only drop on no list (1,202 rows in 699 stocks: base down 0.5% or more, listed shares unchanged) found 289 likely 주식배당 in 95
stocks (셀트리온, DI동일 …) and 113 likely 무상증자 in 46 stocks (mostly small yearly ones the bonus pairing does not take: 유한양행,
종근당, 한미약품, JW중외제약 …), plus 39 유상 · 무상 mixes; holdings bought before them still count at the old number with no line. On the
12-09 publish rebuilt offline (DART off): hold 518
entries in 397 stocks → 666 in 502 (+148 `odd`, none dropped, 105 stocks newly affected), nothing else in data.json changes; gate: the
hold row WARNs "필수 종목 1: 012450 한화에어로스페이스" (warn only), the holdErr row passes, no new FAIL; through 2.0's own modules 10 LG
shares bought 2021-05-26 are left out with the line and 10 bought 2021-05-27 count (영풍 2024-12-26 / 12-27, HLB, 에스와이, 오리온홀딩스
likewise). New `tests/test_kr_hold_odd.py` (fixtures `tests/fixtures/kr_hold_odd/`). **Not done, for Jack:** the 7 KONEX→KOSDAQ moves
still on the hold list as `wait` (063760 2017-04-06, 123010 2016-07-20, 186230 2019-08-07, 197140 2018-09-07, 225220 2020-07-24, 277880
2020-07-22, 393210 2023-04-27; holders' counts did not change, DART evidence gathered) need `KR_HOLD_NO_EFFECT` entries, but
`tests/test_kr_split_hold.py` pins that table to its six entries, so the change waits for a yes on editing that test; the screen line says
"공시로 확인하지 못한" although most `odd` events have a DART filing (as for `bheld`). **Next:** PR 2, the daily run finding new events with
`kr_hold_odd_find` (and stocks that enter the list later, which the seed never read); the 289 주식배당 and 113 무상증자 above (and the 16
possible 무상증자 the audit named), judged and written as `bonus` lines (a 주식배당 needs the hand pairing 영풍 has) or, better, a rule
the daily run applies to a base-only drop with a DART 주식배당결정 / 무상증자결정; the `odd` events that are clean splits or merges in stocks
the split seed did not read (list churn) could become rows through the split seed; #229 covers the 2016 무상증자.

**4 more hand-confirmed Korean splits (branch `claude/kr-split-hand-confirm-3`, 2026-12-09, #233; third batch after #227 and #231; pipeline
table + its test + RUNBOOK, no screen, wording or gate change; live from the next publish once merged):** #231's dry run (48185395292, DART
on) judged four events that were still waiting for DART on the 12-09 publish (pxDate 12-08; on `splitsKr.hold` as `wait`) and put them in
`nofile`. Read on 12-09 the same way (filing text on OpenDART or DART's web viewer, Daum's unadjusted lines = the seed's, Yahoo): all four
changed every holder's shares by the same ratio and are now rows in `KR_SPLIT_OVERRIDES` with evidence, each passing the three checks:
까뮤이앤씨 013700 2018-05-08 ×10, 한국가구 004590 2018-04-27 ×2, 셀루메드 049180 2016-03-04 ×5 (액면분할; `gone`: the last [기재정정],
which moved the listing date to the market's day, is 014 on OpenDART) and 오성첨단소재 052420 2018-02-27 ×1/7 (7:1 무상감자 by 주식병합,
대주주 and 소액주주 both 85.71% in the 감자완료; `cr` was a misread of '7대 1'; the same-day 회사분할 was a simple 물적분할, so holders'
counts were untouched). None left out; `LEFT_OUT` unchanged (the 5 from #227 and #231). The 12-09 publish's `nofile` (11) holds nothing
else unchecked. **Users see:** a holding bought before 까뮤이앤씨's split is converted instead of left out; for the other three, conversion
also needs a later event of the same stock (004590 2019-04-26 ×5, 049180 2017-05-25 ×1/10, 052420 2026-05-28 ×1/10, all on `hold`
as `wait`), which the dry run's DART check confirmed and a real run publishes when its DART budget reaches them; until then those
holdings stay left out with #213's line, as today. Rebuilt offline against `main`: from the 12-09 publish, 4 more rows, `hold` 518 → 514, `nofile`
5 as on `main`, `wait` 385 → 381; from the dry run's output, `nofile` 9 → 5; through 2.0's modules on the dry-run rebuild a holding bought
the day before each event is converted (013700 10 → 100주, 004590 10 → 100주, 049180 10 → 5주, 052420 10 → 0.1429주 across both
events of each stock); gate: no new FAIL or warning. `tests/test_kr_split_hand_checked.py` pins 29 rows and 5 left-out events.
**Next:** the 5 left in `nofile` still need Jack (as in #231's entry below); any event a later DART-on run moves into `nofile` gets the
same hand check.

**An unreadable split seed no longer empties the hold list (branch `claude/kr-split-seed-carry`, 2026-12-09, #230; pipeline + new test + RUNBOOK, no screen, wording or gate change; live from the next publish once merged):** found while planning #229. When `data/kr_splits_seed.csv` can't be read (one bad line rejects the whole file), `_kr_splits_fields` ran with no seed and `splitsKr.hold` silently lost every entry the seed produces (a rebuild of the 12-09 publish, pxDate 12-08, with a broken seed: 151 entries instead of 518, all 367 `wait` gone), so 2.0 counted those holdings at the old share count with no line; the gate only warned `시드를 읽지 못함`. Now `kr_hold_seed_carry` carries the previous publish's split-side entries (`KR_HOLD_SEED`: `wait`, `late`, `fail`, `held`, `out`) for stocks in today's list, one at a time through `kr_hold_rows` on the exact day (an event that became a row, a `nofile` entry, an override or a no-effect event on that day leaves and is logged by name; a row a few days away does not remove it, since it may be another event, e.g. 210120's split 2025-01-24 and 무상증자 2025-01-31; today's entry for the same day wins; if the comparison stops, the old entries are added unchecked), sets `holdErr` (already a warn-only gate row) and logs `이어 둠 N건`; same rebuild with the fix: the same 518 (code, date) pairs. With a readable seed the output is byte-identical to before. New `tests/test_kr_split_seed_carry.py`. **Next:** unchanged.

**6 more hand-confirmed Korean splits (branch `claude/kr-split-hand-confirm-2`, 2026-12-09, #231, merged 2026-12-09; second batch after #227; pipeline table + its
test + RUNBOOK, no screen, wording or gate change; live from the next publish once merged):** the 12-09 publish (pxDate 12-08) still had 11
`splitsKr.nofile` entries; the 8 #227 had not checked were read on 12-09 the same way (filing text, Daum's unadjusted lines, Yahoo). Six are
ordinary splits or equal merges and are now rows in `KR_SPLIT_OVERRIDES` with evidence, each passing the three checks: 오가닉티코스메틱
900300 2026-06-24 ×1/50 and 2024-12-04 ×1/10 (주식병합 of a Hong Kong no-par company), 차AI헬스케어 025620 2022-12-19 ×1/20 (equal
무상감자), 한국무브넥스 010100 2018-05-04 ×5, 화승코퍼레이션 013520 2017-05-18 ×10, 엠에스씨 009780 2016-05-18 ×10. Kept in `nofile`, with
the 3 from #227: 상상인증권 001290 2018-02-20 (강제유상소각 21.15% at 2,300원: holders kept ×0.788492 plus cash, not the list's 4/5) and
엘앤케이바이오 156100 2016-11-30 (KONEX→KOSDAQ move with an IPO: holders' counts unchanged; like 에브리봇, clearing it waits for Jack).
**Users see:** a holding bought before any of the six is converted instead of left out; 900300's own numbers (52주, beta, 3년 …), blanked
since its events sit inside the price series, come back (Naver's adjusted series checked across both merges). Rebuilt offline from the 12-09
publish: 6 new rows, `nofile` 11 → 5, `hold` unchanged, gate no new FAIL (one extra warning offline only: 900300's stale blank mark, which the real run clears). `tests/test_kr_split_hand_checked.py` pins 25 rows and
5 left-out events. **Next:** the 5 left in `nofile` (000880, 182400, 270660, 001290, 156100) need Jack (에브리봇 and 엘앤케이바이오 could be cleared:
holders' counts did not change; 상상인증권, like 세종텔레콤 2022 on the hold list, is a forced buy-back with cash, which no row can express today); 005070 코스모신소재 off the hold list, as below.

**무상증자 checks get their own DART budget (#228, merged 2026-12-13 on Jack's yes of 12-13, question 8; `fetch_data.py`, tests, RUNBOOK; pipeline only, no screen or gate change, no new wording; live from the next DART-on run once merged):** until now the 무상증자 (bonus-issue) DART lookups used only what the split loop left of its 50 calls a run (#205 review B1): 6–8 calls, 3–4 lookups a run, so the 132 waiting on the 12-09 publish (`bonus.wait`) needed about 33 DART-on runs (about 4 weeks at the 8 DART-on runs of 12-02 → 12-09), and each of them stays on #223's hold list at least until then. Now `KR_BONUS_DART_PER_RUN` = 100 new calls a run of its own, counted from 0 after the split loop has finished; the split loop is unchanged (same calls, same order, same stopping point; `KR_SPLIT_DART_PER_RUN` stays 50). Same run conditions as the splits (DART-on cache runs only, so never a full-DART run), the same stop on a DART daily-limit (020) or other fatal status or a lost connection, and a 무상증자 verdict still never enters `nofile` or `runNew`, so the FAIL row '한 실행에 새로 생긴 … (16건 이상이면 실패)' sees exactly what it saw. data.json `splitsKr.bonus.cap` (new, 100) reports the budget; the log prints both budgets and calls on one line (`· 한국 분할 · 무상증자 DART 새 호출 (두 한도는 따로 세요): 분할 40 / 한도 50회 · 무상증자 98 / 한도 100회 · 합 138 / 150회`, `!!` when DART stopped during the step). Offline run of main's and the branch's code on the 12-09 publish (fake DART at the 12-09 rate of 2 calls a lookup): the split loop's 40 calls identical in order, 무상증자 4 → 49 lookups a run (98 calls), so the 132 clear in about 3 DART-on runs instead of about 33. At most 150 new calls a run from the two loops (about 300 a day) against OpenDART's 20,000. Review round 1 (no blocker) added two limits: on a day this cache has already made more than 10,000 DART calls (`DART_LATE_DAY_STOP`, the count the late-filing window uses; a full-DART day uses about 16,000 before any cache run, and these lookups run before the disclosure step), the bonus loop gets only main's share, what the split loop left of its 50 (loud `!! 한국 무상증자: 오늘 DART 호출이 많아 …` line; `bonus.cap` shows it), so on such a day the bonus loop adds nothing over main and cannot be what pushes a later run into the daily limit (status 020 → nothing publishes that day); and the bonus loop stops asking after 600 seconds (`KR_BONUS_DART_MAX_SEC`; the rest waits, loud line). What it does not do: a checked 무상증자 leaves `splitsKr.hold` only if it becomes a row; one held for a person (`bheld`, τ above 5%: 3 of the 6 confirmed on 12-09) or not confirmed by the filings (`bout`, kept by `KR_HOLD_KEEP`) stays on it, so the hold list falls only by the new bonus rows, never empties, and the held-for-a-person checks pile up (no path yet to publish one after a check); users see no change from those (still left out with #213's line). Needs Jack's yes because the 50 is from his 11-23 brief and one existing test line (`test_run_one_runnew_pin_against_main`) that kept splits + 무상증자 within 50 now accepts up to 50 + 100 (category 2; listed in the PR). **Check after merge:** the next DART-on run's log line above and `splitsKr.bonus` (calls about 98, cap 100, wait about 83, or cap 10 or so with the busy-day line after a full-DART day); `splitsKr.hold` falls only by that run's new bonus rows, and `bonus.heldN` may grow. **Next:** Q2 (splits 50 → 75, a separate small PR), then extending the 무상증자 seed back to 2016 (plan B) once this has run 2–3 days.

**19 hand-confirmed Korean splits (branch `claude/kr-split-hand-confirm`, 2026-12-09; #227, merged 2026-12-09; pipeline table + new test + RUNBOOK, no screen,
wording or gate change; live from the next publish):** the 12-08 price-and-filing check (the price-jump screen behind Jack's
answer 3 of 12-08) found 19 of the 22 data.json `splitsKr.nofile` entries it checked (27 on the 12-09 publish, pxDate 12-08) were ordinary splits or equal 감자 the DART reader could not
confirm (14 `gone` 014 · 에스앤디 `nodoc` (KONEX, split in its 임시주주총회결과) · KBI메탈 `unread` · 아시아나항공, 버킷스튜디오, HMM `cr`
misread as unequal). By the RUNBOOK's standing procedure (under Jack's 11-27 answer 4: "yes, as long as the filing text is cross-checked against the change in share count and the price jump on the effective date") they are rows in `fetch_data.KR_SPLIT_OVERRIDES` with
`KR_SPLIT_OVERRIDE_EVIDENCE` (`doc: "copy"`, the filing's ratio and receipt number, the seed's market numbers), each passing the three
checks; 2.0 then converts a holding bought before them instead of leaving it out. HMM's row date is 2016-05-09, the first trading day after
the filing's 2016-05-06 (a temporary holiday). Kept in `nofile`: 한화 000880 (인적분할), 엔케이젠바이오텍코리아 182400 (회생 감자 + 출자전환),
에브리봇 270660 (이전상장 IPO). The 12-09 publish (pxDate 12-08) rebuilt offline on #223's code: 19 new rows, `nofile` 27 → 8, `splitsKr.hold` unchanged (538;
the 19 were off it as `nofile` and now are off it as override rows), nothing else changed; through 2.0's own modules a holding bought the day
before each event is converted (HMM 10 → 1.4286주, 아시아나항공 10 → 3.3333주, 한미반도체 10 → 50주 with the published 2022 ×2) and one
bought on the day is unchanged (on `main` all 19 are left out with #213's line); gate: no new FAIL, one new warning (new non-integer ratio
042700 ×2.5). New `tests/test_kr_split_hand_checked.py`. Not covered (report of 12-08, for Jack):
세종텔레콤 036630 2022-05-25 (×0.46617: 2:1 merge plus a forced buy-back; not on any list, so a holding from before it counts 2.1× too
many shares) and 무상증자 before 2023-10 (no rows). **Next:** two more `gone` entries still in `nofile` were not among the 22 checked (010100 한국무브넥스 2018-05-04 ×5, 009780 엠에스씨 2016-05-18 ×10; both stocks listed): the same hand check, then the same table (done: the second batch above); 005070 코스모신소재 2018-05-16 off the hold list (net ×1 on DART; waits for Jack's yes because an existing hold test uses it as its example); the evidence for these 19 is the filing numbers in each note, not committed filing text (unlike NAVER and 카카오 in `tests/fixtures/kr_splits`).

**Deploy catches up when the site is behind the `data` branch (branch `claude/deploy-site-behind`, 2026-12-09, #226; `deploy.yml`, `tools/deploy_check.py`, their tests, RUNBOOK; live once it merges; #225 review follow-up):** whenever a daily run uploaded nothing (a start that found the data already published, a dry, held, failed or cancelled run), "배포할지 정하기" now asks whether the site already has the `data` branch tip: it takes the newest successful Deploy run whose `build` job ran (actions API, up to 100 runs back), reads when its step "data 브랜치의 데이터 받기" started, and compares that with the tip commit's time (an anonymous shallow `git fetch` of `data`, no blobs). Fetched more than 30 seconds (`DEPLOY_CATCHUP_MARGIN`) after the tip commit → the site has it, no deploy (as before). Otherwise → a catch-up deploy with a loud warning ("배포 · 사이트가 data 브랜치보다 뒤처짐"), and the decide job's new output `catchup` reaches the build job as `DEPLOY_CATCHUP=1`, so `deploy_check.py need` always runs the pre-deploy screen checks (review blocker: `data_bound`'s time window also contains the publishing run's commit for a run that waited behind it, so without the flag a catch-up deploy could skip the checks). Can't tell → no deploy, as before, with a warning ("배포 판단 · 따라잡기 확인 못 함"); the watchdog's "사이트 data.json = 발행본" row still checks the site separately. The site's own data.json is not used: GitHub Pages' CDN ignores query strings (the reviewer saw `?t=` requests served from cache), so right after a deploy it can still hand out the old file. This closes #225's known gap: a no-op Deploy that cancels a publish's pending Deploy now deploys the new data itself, screen-checked. Also #225's round-2 nits (one log line per ask). If a deploy fails for a lasting reason, each later daily start now retries it (up to about 7 red Deploys a day, each adding to the one open alarm issue). Round 2 (no blocker): #225's "couldn't read the result" deploy now also forces the screen checks (same root cause as the round-1 blocker), the walk's `jq` filter is tested with real `jq` against the build job's and step's real names, and the walk has time limits (20 s a call, 60 s walking, 60 s fetching). **Check after merge:** the first no-op Deploy's log shows "…생긴 뒤(…)에 데이터를 받았어요". **Next:** the queue below; a follow-up could catch up code the same way (a merge's push Deploy cancelled while waiting leaves the site on old code until the next deploy; noticed by the after-merge check).

**Holdings bought before ANY unconfirmed Korean share event, not only an unconfirmed split (the hold list, branch `claude/kr-hold-unresolved`, 2026-12-08, #223, merged 2026-12-09; pipeline + 2.0 screens + one warn-only gate row, no new wording):** the 12-08 audit of every unresolved Korean share event found that 2.0 changes a holding's share count only from `splits` rows and leaves a holding out only for `splitsKr.nofile` (#213 · #219), so a holding bought before any other event the pipeline knows about but has not confirmed counted at the old share count with no line. On a rebuild of the 12-08 publish the list has 570 events in 432 stocks: 414 split candidates waiting for their DART turn (`wait`; data.json shows 10 of them), 136 무상증자 candidates waiting (`bonus.wait`, a count only), 6 left-out events whose share ratio is not clean (`out` not in `nofile`, e.g. 036630 세종텔레콤 2022-05-25 ×0.46617 and 207940 삼성바이오로직스 2025-11-24), 2 무상증자 held for review (003690 코리안리), 2 stocks whose share count moved and were not read yet (`dq`: 061040, 115160), and 10 events no list ever had (`KR_HOLD_MANUAL`, each checked by hand on Daum with its evidence in the code: 017670 SK텔레콤 2021-11-29 split + SK스퀘어 spin-off, 001230 동국홀딩스 2023-06-16 and 031980 피에스케이홀딩스 2019-05-10 spin-offs, 223310 2017-05-10 ×10 shares with the base ÷5, and the six other events the split seed's header removed on 11-27, also checked on DART: 007700 F&F홀딩스 2021-05-21 spin-off, 017650 대림제지 2020-07-08 and 900260 로스웰 2022-12-29 5:1 merges, 101140 인바이오젠 2023-10-23 20:1 merge, 036630 세종텔레콤 2025-04-04 and 2025-11-12 감자 with cash for the cancelled shares). Now `fetch_data.kr_hold_build` publishes them all every run as `splitsKr.hold` `[code, date, source]` from the pipeline's full lists, without the events already on a row, in `nofile` or in an override, and `src/v2/spheld.js` reads that list exactly like `nofile` (same lines `co.spNo` · `missing.spNo`, same 포트폴리오에서 빼기 button; a holding bought on or after the day counts). The stock's own numbers are not blanked (holdings only). Review round 1 fixes: a `dq` stock is listed only when its share count really moved (moved this run, a halted merge, or carried from such a run; `kr_splits_step` records where each queue entry came from); a stock only missing from the previous publish is not listed (3 of 12-08's 5 `dq` rows were that: 424760, 444530, 464500), because the KRX list-file candidates cover every code in today's list file; six KONEX-to-KOSDAQ moves with a public offering are left off (`KR_HOLD_NO_EFFECT`: 126340, 211050, 232680, 314130, 228760, 101360; DART 유상증자결정 일반공모, holders' counts unchanged); one malformed entry in the previous list no longer wipes the list. A build failure carries the previous list with `holdErr` and a loud line; the gate row **보유 종목 빼기 목록 (splitsKr.hold · 경고만)** shows counts and warns, never fails. Merged with #218 and #220 (2026-12-09): the last fallback carries #220's `nofile` and the previous `hold` together, and #218's last check before writing runs after the list is built (a new row it drops goes to `nofile` with code `rc`, so a holding bought before that event stays left out). End-to-end on the rebuilt 12-08 file through the app's own modules: a test portfolio of 11 holdings went from 1 left out (HMM) to 9, with only 270660 (a 2022 무상증자 before the bonus seed) still on the old count. **Known false positives still on the list:** 005070 코스모신소재 2018-05-16 (×1.1763; not a KONEX move, not checked against DART) and every 무상증자 held for the τ review (`bheld`: 003690 코리안리's two and, on the 12-09 publish, 192080 더블유게임즈 2024-01-17; DART confirmed them, so the line's "공시로 확인하지 못한" is inaccurate for them; reported to Jack). On a rebuild of the 12-09 publish the list has 538 events in 410 stocks (wait 385 · out 6 · bwait 132 · bheld 3 · dq 2 · manual 10). Review round 2: when the Daum step stops, its queue is kept (it used to be published empty, so from the next day those holdings counted at the old share count with no line, older than this PR), and a malformed line in the previous list makes every carried queue entry count as moved. **Known cost:** about 550 entries (`wait`, `bwait`) resolve on their own once DART answers (about 3–5 weeks), when a row converts the holding; until then the screen shows #213's line and the 포트폴리오에서 빼기 button, which deletes a holding that would have fixed itself. RUNBOOK 'Korean stock splits' → Holdings → **The hold list** (includes how to clear a false positive with evidence). **Next (not in this PR):** extend the 무상증자 seed back to 2016 (270660-type events); widen detection to spin-offs and to 무상증자 · 주식배당 under 10%; KONEX and pre-2016 events (need Jack's wording); a separate DART budget for 무상증자 (414 + 136 candidates wait on 50 calls a run); whether the gate should fail on a missing or broken list (category 2, Jack); a rights issue's 권리락 over 10% leaves holdings out up to 120 days as a possible 무상증자 (the safe side, documented); a returning stock that overflows the 30 Daum reads on a day its event's list file is also missing is never read (the audit's 6g, unchanged here).

**CI: pytest on two machines (branch `claude/ci-pytest-split`, 2026-12-07; #221, merged 2026-12-09; CI only, no site, pipeline or test change):** on 12-07 the one
`빌드 · pytest · 글자 점검` job took 12–19 minutes for the whole suite depending on the machine, and #218's run was cut off by the 20-minute limit
at 94% with no failure (rerun green). `tests/test_workflows.py` keeps every CI job at 20 minutes or less, so instead of raising the limit
(a test edit that would accept more), the job is a two-part matrix like `smoke_app` (Jack 11-11: "검사를 여러 기계(job)로 나눠 동시에 돌려요.
검사 내용은 그대로예요."): `tests/conftest.py` `--part N/M` keeps whole test files together, gives every file to exactly one part and logs the part's counts
with a split fingerprint. The split comes from the checked-out test files weighted by size (`part_files`), not from what each machine
collects, so a file that collects differently on one machine (a date- or env-dependent parametrize, a module skipped there) moves no other
file (review B1: a count-based split could leave a file in neither part with `ci` green); a test from a file outside the split stops the run.
Install, build, 글자 점검 and PR 규칙 run in both parts (minutes of machine time, in parallel). `ci` waits for both parts. **`main` has no
branch protection yet** (checked 12-07 via the API: not protected, no ruleset): v17.6 Part 3c comes after 3b (the daily run still commits
data to `main`), so only this session's merge checklist stops a merge with red CI (review S1). `tests/test_pytest_parts.py` (new) runs the
real hook on small folders: the parts together run every test exactly once, a file collected differently on one machine moves no other file,
an empty part fails (exit 5), and `ci.yml` lists 1/M … M/M. RUNBOOK "How the pieces fit". **Next:** unchanged.

**A price worker that crashes (#216, branch `claude/gate-crash-race`, 2026-12-08; `validate_data.py`, `fetch_data.py`, tests, RUNBOOK; merged 2026-12-09, live from the next daily run):** Jack 12-08 (verbatim): "#216: (a), with limits. A crash on one stock counts as that stock unconfirmed: it carries with its date and line, and the crash is logged loudly. The publish stops if more than 5 stocks crash in one run or a must-have stock crashes; the 97% floor still applies. Also fix the root cause of the random crash. Then merge #221." **Root cause:** `http_px_alt` (the gate's two-source check) and the pipeline's per-stock price phases ran their workers with `ex.map`, which cancels every stock not yet started when one worker raises; how many depends on thread timing, so `tests/test_gate_time_limit.py::test_review3_…worker_crashed…` failed at random in CI (`KeyError: 'tries'`, three times on 12-07). Python 3.11 numbers: on `main`'s code the flaky test failed in 2 of 200 pytest runs on its own and in 9 of 12 runs of the files #221's second CI machine runs before it (a try's per-stock record short of 206 stocks: the cancelled stocks were missing), and 2 of 600 calls in one process (300 per case); with this branch 0 of 200, 0 of 20 and 0 of 600. **Now** every stock is handed out and every result awaited (`http_px_alt`; `fetch_data.fb_run_all` for the Daum, Yahoo close, Yahoo re-read and KONEX Naver phases): a crash never cancels the others, and a crashed stock counts as not received in that phase, so on a backup day it is unconfirmed and goes down the existing carry path (last confirmed close, its date, Jack's line, `pxSrc.fb` `noDaum`/`noYahoo`, so the 97% floor counts it). The gate's check treats it as unconfirmed (`crash`, `crashMust`, `crashT`, `crashEx` on its record; error "코드: 오류" first in `err`), except that a stock whose two sources the worker had already seen disagree keeps that difference, so the price row 한국 가격 = 공식 종가 counts it as a different close exactly as without the crash (review SHOULD 1). Loud `!!` lines per crashed stock and a count per phase; the pipeline writes `pxSrc.crash` {v, n, t, must, ex}. New gate row **가격 확인 중 멈춘 종목** (after the pxSrc rows): the run's crashed stocks (pipeline record + the gate's own check, once each): FAIL on a must-have or more than 5 (`PX_CRASH_MAX`), WARN for 1–5, PASS none, FAIL on an unreadable record, SKIP on an old file with no gate check, WARN with a loud `!!` line when the publish or bootstrap gate ran its two-source check but `pxSrc.crash` is missing (the pipeline writes it in every run, so a missing one is a bug; only the gate's own check was counted; review NIT 3); `--live` counts only its own check. Crashes in a KRX-final day's Yahoo or KONEX Naver check count toward the row too ("in one run"; before they were warn-only). A source or network error is not a crash (unchanged). A `SystemExit` or `KeyboardInterrupt` in a worker is still raised once every stock has finished, now only after the other stocks' ordinary crashes are logged and recorded (review NIT 1). Fresh-eyes review (Opus 5.5 Extra high): no blockers; SHOULD 1 and NIT 1–3 fixed; SHOULD 2 kept as the literal reading of Jack's rule and reported to him (a crash in a KRX-final day's cross-check, where closes are KRX official, can stop the publish though a real disagreement there only warns; low risk, since fetch and parse per stock already sit in try/except). Tests: `tests/test_price_worker_crash.py` (37) and the branch's own `test_a_worker_crash_never_cancels…`; main's tests unchanged. RUNBOOK § "A price worker that crashes". **Next:** #221 (Jack: "Then merge #221."), then the queue below.

**Deploy waits for the daily run's upload result (#225, merged 2026-12-09; `deploy.yml` and its tests, RUNBOOK):** the 12-09 publish (run 48098518203, pxDate 2026-12-08) reached the `data` branch, but its Deploy asked seconds after the run ended (the watchdog, asking 40 seconds after, could not read it either), read no result for the step "data 브랜치에 올리기" (`first // "none"` turns a missing result into `none`), and skipped; the site kept the 12-07 data until the Deploy was rerun by hand at 01:32 KST. Now "배포할지 정하기" reads `none` at once when the whole `update` job was skipped (a start that found the data already published), and `pending` while the `update` job is missing or unfinished, has no steps though it was not skipped, lacks the step, or the step's result is null, or when the GitHub API call fails; it then asks again every 10 seconds, 12 times, and a final `pending` deploys with a loud warning (the `data` branch only holds checked files, and the deploy checks them again). `test_deploy_reads_the_real_jobs_answer_shapes` runs the real filter with jq on the answer shapes of a publish, a dry run and a skipped start. **Known gap, closed by #226:** the workflow-level `concurrency: pages` group keeps one pending Deploy, so a skipped start's no-op Deploy that queues behind a running one can cancel a publish's pending Deploy (seen 12-03; harmless that day because the running Deploy had fetched the new data). **Next:** the queue below.

**Rarer Korean split problems blank or drop the stock too; only the check itself failing stops the publish (#218, branch
`claude/kr-split-rare`, 2026-12-07, adjusted to Jack's answer 2 of 12-08; #211 follow-up; pipeline + gate, no screen change, no new
wording; merged 2026-12-09, live from the next publish):** Jack's answer 5 of 12-07 (verbatim): "Only the check itself failing stops the publish. A number left behind, a bad
row or a broken record: the check blanks or drops that stock, warns loudly, and stops only above 5 in one run or for a must-have."
Before data.json is written, a last check (`fetch_data.kr_split_last_rows`, in `main` just before #211's guard) drops a bad new
Korean row still in the file (no receipt, another ratio or a failing three-way check: its event goes to `nofile` code `rc` and the
stock is blanked; recorded `row`; a 무상증자 row is also written to `splitsKr.bonus` held `rc`, as #205 does; a row already
published is never taken out) and blanks the stock of an `rc` row whose event is missing from `nofile` (recorded `link`; always
kept in the record, review S2). A `splitsKr` without `nofile` (the salvage day of #205 review N2) gives the last check nothing to
do, like the guard, so a failed download still only warns (review B1). `kr_split_blank_rec` rewrites a malformed record entry as
`rec`. All of them count toward the same one-run total, and every step logs loudly with counts. Gate row **분할 검사로 비운 종목**
now counts, together with the record's stocks, every stock with a number left behind (data.json or corp.json), a bad new row in
the file, an `rc` row missing from `nofile` or a malformed record entry: FAIL for a must-have stock or more than 5, otherwise a loud
WARN. The check itself failing now stops the publish (the site check only warns): the record's `err` (handing over `_rc`, the last
check, the guard, or (a)'s re-check erroring on a row), the row stopping while it reads, or a record it cannot read at all
(Jack, 2026-12-08, answer 2). A single record row with no stock code is dropped with a loud warning and counted as one stock
toward the more-than-5 total (the record's `drop`). Unchanged: `splitsKr.src` `err` (the fetch step stopped and yesterday's rows were carried) stays a
warning; the blanking row, the `splitsKr` row and (c) stay warn-only; a file without `splitBlank` passes as before (its leftovers
warn in the blanking row only). On the 12-04 data both main's and this branch's gate pass the split rows and the last check
changes nothing. Rebased on #205. **Next:** the queue below.

**Unconfirmed Korean splits no longer leave the list by age (#219 review follow-up, branch `claude/kr-split-nofile-keep`, 2026-12-07; pipeline and one warning-only gate row, no screen change, no new wording; #220; merged 2026-12-09 after Jack's yes of 12-08, answer 3: "yes, but only after the price-jump screen"; the screen found the price jumped on the date for all 22 entries (한화 included: a real 인적분할), so none was cleared; review round 1; live from the next publish):** #219 leaves out of 2.0's totals a Korean holding bought before any split in data.json `splitsKr.nofile` (a split no DART filing confirms). Its review found the daily run kept an entry older than 3 years 40 days (`KR_SPLIT_NOFILE_KEEP_DAYS`, 1,135 days) only on a run that judged it again from the DART cache; a run that did not (the Korean split step stopped and carried the last publish, the run after a lost DART cache, a `KR_SPLIT_TAG` bump, the stock missing from that day's list) dropped it with no warning, and such a holding silently counted at the old share count again (HMM bought in 2015: 7 times the shares). 13 of the 15 entries on the 12-05 publish are that old. Now (`fetch_data.py`) an entry leaves only when the split is confirmed (a published row for it), the override table settles it, or a run judges it again with another answer: in `kr_splits_carry`, in `_kr_splits_fields` (entries not judged today, stocks missing from the day's list included) and in `kr_splits_step_carry`'s last fallback, which now also carries the last publish's list (`kr_splits_nofile_salvage`: shape-checked, its own try, loud count; only if that read fails too does the file go out without a list, loudly). Nothing new is blanked on a normal day: `mark_split_nofile` still blanks only splits inside the price series, except a stock with no price window (one shown at its last confirmed close), which any entry blanks whole as before; on a day that cannot re-judge (carry, DART off, lost cache, tag bump) such a stock with only an old entry is now blanked as it is on a normal day, where main showed it (review N3). Gate: the warning-only row 공시로 확인하지 못한 분할 기록 이어짐 (경고만) no longer accepts age as a reason, so an old entry that vanishes unconfirmed now warns (stricter, still warning-only; `KR_NOFILE_KEEP_DAYS` removed, nothing else used it). No FAIL row can newly fail: the kept entries are the last publish's (which passed the must-have row and the blanking guard) and never count as this run's new ones; on the last-fallback day the must-have row and the blanking guard now read that carried list where main had none (review N6). Real data (12-05 publish, pxDate 12-04, a simulated carry day 12-08): entries kept main 2 / 15, branch 15 / 15; the last fallback main no list, branch 15; the whole gate table on that publish is the same on main and the branch. Tests: `tests/test_kr_split_nofile_keep.py` (20; 13 fail on main); three existing tests that expected the age drop are updated (listed in the PR). RUNBOOK § "A split without a filing". **Next:** unchanged (the queue below).

**Holdings bought before ANY unconfirmed Korean split, not only a marked one (#213 follow-up, branch `claude/kr-split-old-holdings`, 2026-12-07; 2.0 screens only, no pipeline or gate change, no new wording; #219):** the fix reported to Jack on 12-07 as "the next PR after #213". #213 picked the holdings by the stock's `spNo` mark, but the pipeline (`fetch_data.py` `mark_split_nofile`) marks a stock only for an event inside its price series and only with the latest such day; every unconfirmed event is in data.json `splitsKr.nofile` `[code, date, ratio, why(, price day)]`. On the 12-05 publish (pxDate 12-04) 13 of its 15 entries had no mark (020560 2021-01-15 back to 018880 2016-02-16: HMM, 풀무원, 한온시스템, 한미반도체 2017 …), so a 2.0 record dated before one still counted at the old share count with no line (HMM bought in 2015: 7 times the shares). Now `src/v2/spheld.js` checks a holding against every day of that list as well as the mark's day (`spDays`), one day at a time (`spHeldDays`: records that held shares over ANY of them count; the latest day alone misses a holding sold out between two events, the earliest one bought between them); an entry's day is the one `mark_split_nofile` gives the mark (the price day of a two-day event when later, else the date). Everything after that is #213's code, unchanged: the screens read `spHeld` · `spSet` as before, and 팔았어요's result card (`records.jsx`) and the money shown beside the name (`track.js` `splCost`) read the same days (`spSaleOver`, `spHeldDays`). The list is set once per load like `fix.js` `setEpsBasis` (`load.js` `resolveLoad` and `keepGlobals`: `setNofile`). A file without a readable list (no `splitsKr` or no `nofile`: an old file, or a day the Korean split step stopped, could not carry the last publish's record, and (since #220) could not read its list either (`kr_splits_step_carry`'s second fallback then publishes `splitsKr {v, src: "err", rows}` with no `nofile`, or no `splitsKr`; the gate passes both and warns that day); or a `nofile` that is not a list, which the gate fails) falls back to the marks (#213 exactly), said in the console each time such a file is read (like `resolveLoad`'s own "fields not live yet" line; not again when `keepGlobals` puts the on-screen load back): with no list there is no stock to tie a blank to, and leaving every Korean holding out would put Jack's line on stocks that had no such event. An entry with a code but a day that cannot be read counts every holding of that stock, said in the console (#213's unreadable-mark rule); one with no code is skipped and counted in the console. **Known gap, closed by #220 (the pipeline PR right after this one):** an entry older than 3 years 40 days (`KR_SPLIT_NOFILE_KEEP_DAYS`, 1,135 days) stayed in the list only while each run judged it again from the DART cache; on a run that did not (the Korean split step stopped and carried, the run after a lost DART cache, a `KR_SPLIT_TAG` bump, the stock missing from that day's list) it dropped out, the gate's 이어짐 row counted that as an age reason (no warning), and the holding counted at the old share count again, with no line, until a later run brought the entry back. All 13 unmarked entries on 12-05 were that old. The no-list day above did the same to every unmarked entry at once (review S1). #220 keeps every entry whatever its age, also in the carry and on that day whenever the last publish's list can be read (see its paragraph above). Tests: `tests/test_kr_split_old_holdings.py` (13, made-up companies plus every entry of the repository's data.json; on main 10 fail on their assertions, 3 on the new helpers) and smoke_v2 `scene_sp_old` (320 · 390: 포트폴리오 both kinds and 홈, plus a file without the list; main 0 / 6). The old app is unchanged (byte-identical `baepsae.html`). RUNBOOK § "A split without a filing", **Holdings**. **Next:** unchanged (the queue below); the gaps above are closed by #220.

**Screen check: a `pxBad` mark on 삼성전자, and a `spNo` mark on a built-in that is not a must-have (#208, branch `claude/smoke-005930`,
2026-11-28; tests only; live once it merges):** the follow-up #200 named, under the same yes (Jack 11-27, answer 7: "Yes, under the standing rule"; 삼성전자 is a built-in). Scenes of `tests/smoke_app.py
--data` that hold 005930 as their ordinary stock and read its beta and volatility, or a number the app blanks for a marked
stock, failed on a copy of the 11-28 publish (pxDate 11-27) with 005930 marked the way the pipeline marks: main 134 / 171 (37 checks in 12
scenes; with a mark inside the last 252 trading days, 133 / 171: 다시 읽은 뒤 too). Now `pick_plain` keeps 005930 whenever `risk_ready` (the scene is then exactly as on main) and otherwise takes the next old-app built-in
Korean common stock by market cap that is `risk_ready`, outside the scene's other stocks and with the numbers the scene reads (the
주가 분해 checks: `decomp_numbers`, tied to `src/corp.jsx` by node), loudly (`!! 알림 [scene] …`, a warning, the step summary). Changed:
위험값 없음, 빠진 종목, 빠진 종목 전부, 베타→수익률, 없는 종목, 자동 설정, 미국 자기 날짜 (both runs), 한국 날짜, 파일 불러오기 (its first
stock: its export needs risk numbers for more than half the money), 주가기록 (its unmarked comparison stock), 국내 마지막 확인 종가 (the portfolio holding only), 고치는 중 안내 (the 주가 분해 check only) and 다시 읽은 뒤 (its
comparison company, which a 52주까지 mark hides). Every assertion is unchanged. Kept on 005930 (not its risk numbers): search, card and
company page (정상 · NaN · corp · 바로가기 · 늦음), the other file and saved-portfolio round trips (불러오기 · 데이터 읽기, 못 읽는
저장본), the being-fixed lines (고치는 중 안내), kr_own_picks' plain for the carry lines, and B안 (#200's own swap). The 3-built-in limit still counts a marked 005930.
Results (11-28 publish copies): with 005930 marked, 171 / 171 and 15 swap notes (both mark shapes, and with LG에너지솔루션 marked
too); with SK하이닉스 marked too (a gate-FAIL day), 170 / 171, only B안's 1/N check ("σ -0.0%p" drawn in the zero colour is not in
its zero list; main fails it the same way; changing it would accept more, so it is Jack's call); four marked: only the limit
fails; unmarked: 171 / 171 like main, no swap note. Known gap (CI covers it, tests/test_px_bad_app.py): no screen check reads the
risk numbers of a marked stock itself. **`spNo` (#186's unconfirmed-split mark) on a built-in that is not a must-have** (Jack 12-07, answer 4: "Yes
for built-in stocks that aren't must-haves", to the question whether the 11-27 yes also covers this mark): the old app treats a `spNo` built-in like a `pxBad` one (`mergeStocks`: no built-in values,
beta and volatility blank, no 예시 가격 notice), but `example_price_stocks` still expected the notice, so one such stock that is not a
must-have (the gate only warns on the mark) failed [정상] and [미국 자기 날짜] and held the publish: main 5d12ef1 164 / 171 on an 11-28
copy with 042700 한미반도체 marked by `fetch_data.mark_split_nofile` (2024-06-24, inside the series). Now `example_price_stocks`,
`risk_ready` (so `pick_plain` and B안's `pick_ready`) and `decomp_numbers` read `spNo` as the app does (node tests against
`mergeStocks` and `corp.jsx`); the limit of 3 still counts such a stock; the swap and limit notes name the mark. Branch on that copy:
171 / 171, with one loud note naming 042700 and its mark (no scene holds it, so nothing swaps). **Must-haves keep the 11-28 rule**
(Jack 12-07, answer 4: "Yes for built-in stocks that aren't must-haves. Must-haves keep the 11-28 rule: an unconfirmed split on
삼성전자, NAVER or 카카오 stops the publish."): the check imports the 11-28 rule's own list (`validate_data.KR_SPLIT_MUST`, also used
by the gate row 필수 종목의 공시로 확인하지 못한 분할 and the pipeline's `mark_split_nofile` · `kr_split_hide_guard`): eight stocks,
all old-app built-ins (삼성전자, NAVER, 카카오, SK하이닉스, 현대차, 한국전력, KB금융, 한화에어로스페이스). A new line before the scenes
(`check_must_split`, fixed and real data) fails when any of them carries `spNo`, naming the stock and its mark; `pick_plain` never
swaps a must-have away for `spNo` alone (only `pxBad` swaps 삼성전자); B안 still swaps such a stock out, loudly. The gate's stopping
rows read `splitsKr.nofile` and `splitBlank`, not `spNo`, so a must-have carrying `spNo` with no split record (which the pipeline
cannot produce) is stopped only by this line: a second guard. The results above predate this line, which adds one result: on the
12-05 publish (pxDate 12-04) the check gives 172 / 172, the fixed data 177 / 177; planted copies: 삼성전자 `spNo` 134 / 172 (main
133 / 171), 카카오 `spNo` 171 / 172, only the new line (main 164 / 171), 한미반도체 `spNo` 172 / 172 with its note. Open for Jack:
B안's 1/N check doesn't list "-0.0%p" as a zero value. RUNBOOK "screen check".

**차등배당 line under 내 기준과 맞는 정도 (#210 follow-up, branch `claude/small-yield-rank-line`, 2026-12-07; 2.0 only, Jack's line; #217):** #210 review S2: TPC로보틱스's 요약 shows its 소액주주 yield in the 배당 tile, but 내 기준과 맞는 정도 ranks 배당 by the all-holder yield (`dyt`), which it has none of, so its 배당 row read "–" with no line. Jack 12-07, answer 8 (verbatim): "Yes, ship now. Use "배당 순위는 모든 주주에게 똑같이 주는 배당으로 매겨요. 이 회사는 주주마다 배당금이 달라서 순위에 넣지 않았어요." in the follow-up." Copy key `co.fit.smallDiv` (approved row in `docs/tasks/v18.3-approved-in-chat.md`), shown once under the rows of that card and of its 기준 카드 8개 모두 보기 sheet (the same places as the fcur and 공시 단위 lines; `data-ui-v2="co-fit-small"`), only when that section's 배당 row is blank because the page shows the company's 소액주주 yield (`company.js smallRowsBlank`: a Korean stock the ranking counts, the row blank, `divSmallView` giving the yield, so the switch, dvLine 3 or none, `dytSmall` · `dpsSmall` that agree; a 우선주, which the ranking does not count, keeps only its own 우선주 line; `fixnote.jsx SmallFitNote` also needs `smallBasis` and `smallLine`, as the tile does). Data-based, no stock named (answer 7); the ranking itself is unchanged. Tests: `tests/test_small_fit_line.py` (TPC's rows as published 12-04 in `tests/fixtures/small_fit_048770.json`, a second made-up marked company, none on unmarked companies, a rank, a 우선주, US, other tabs, switch off; every marked company on the repository's data.json; and `tests/test_v196c_watch.py`'s real-data leak check run unchanged on a copy with a second marked company) and smoke_v2 `scene_small_fit` (390 · 320, light · dark: card, both sheet scopes, other companies). **Next:** unchanged (the queue below).

**무상증자 (#205, branch `claude/kr-bonus`, 2026-11-28, review rounds 1–2 fixed, round 2 had no blocker; switched on 2026-12-04 with
Jack's answers 3 and 8 of 12-03, merged with main's #211; Track 1, Jack 11-27 answer 11 "the next PR right after #186"; merged
12-07, live from the next publish):** a new Korean `splits` kind (`fetch_data.py` `kr_bonus_*`), switch `KR_BONUS_ROWS_ON = True`.
A bonus issue is two market days — the 권리락 day A (base = close ÷ m, shares flat) and the listing day B weeks later (shares × m) — paired
from the KRX lists, the Daum rows and the seed `data/kr_bonus_seed.csv` (144 events since 2023-10-19); unpaired resets and share jumps
are logged with counts (a near miss loudly). An event is confirmed only when DART's 무상증자결정 (`fricDecsn`, or the bonus part of a
유무상증자 `pifricDecsn`) agrees three ways (answer 4): the listing date is B and the 기준일 makes A its 권리락 day; A's base ratio = m ± 1%;
B's share ratio = m ± 1%. The checks confirm m (1 + new ÷ before, treasury shares included); the row's r = 1 + x is trusted from the
filing only when the implied treasury share is between 0 and 5% (else held `tau` for a person: 대한제강 24.4%, or a negative one). Row `[code, A, r]`, which can
only appear after B. All 15 real filings read pass the checks (19 DART calls); offline on the 11-28 data, 14 become rows (13 clean
ratios + 폰드그룹 ×1.780175) and 대한제강 stays `tau`. The split loop is exactly #186's (no reserve: run-1 `runNew` 26 as on main, pinned in a
test); bonus lookups take what it leaves. No filing → no row, logged loudly, never in `nofile` · `runNew` · the must-have row.
**Switch-on (Jack 12-03):** answer 8 approved the 기록 line `C.rec.bonus` "{date} 무상증자로 1주당 {x}주를 더 받았어요. 그 전 기록은
늘어난 주식 수에 맞춰 계산했어요." ({x} = r − 1); 2.0's 기록 sheet picks it by the row's receipt in `splitsKr.rows` (kind `bonus`,
`src/v2/splitline.js`) and keeps `rec.split` / `rec.merge` for splits. The old app never reads `splits` (no line, no adjustment, as for
every split). Answer 3 ("yes", category 2): the FAIL row **주식 분할 목록 (splits)** accepts a non-clean ratio only for a Korean row
whose one `splitsKr.rows` receipt is a bonus receipt passing `kr_bonus_receipt_ok` (τ ≤ 5%) with the same ratio
(`validate_data.kr_bonus_exact`); everything else fails as before. With #211 (Jack's yes of 12-07, answer 2: "2. Yes."): a bonus receipt is read by the bonus rule in the gate
(`kr_split_receipt_ok` → `kr_bonus_receipt_ok`) and in the pipeline's re-check (`kr_split_rc_pass` → `kr_bonus_rc_pass`) — before
that fix the merged branch refused every bonus row as `rc` and blanked the stock. First publish after merge: "새 줄 정수 아닌 배율"
on **주식 분할 목록 변화** is yellow (expected). To turn off: `KR_BONUS_ROWS_ON = False` (published rows stay; daily warning; RUNBOOK).
**Fresh-eyes review (12-04, no blocker) fixes:** the bonus loop now checks the rounded receipt it will publish with the gate's
line (`kr_bonus_rc_pass`) before an event becomes a row — a misfit is held `rc` (no row, not blanked, loud; non-seed candidates
stay queued), so nothing becomes a row the gate would refuse (N1); if #211's final re-check still refuses a bonus row (a guard
now), it is blanked as before and also written to `bonus.held` `rc`, dropped from `bonus.new` and re-queued in `bonus.pend` (S1);
a split row on the same code and day keeps its own receipt and the bonus event is held `dup` (N3); if the Korean step and its
carry both stop, `splitsKr` still carries the previous publish's receipts of today's rows (`src` err) so the 폰드그룹 row does not
stop the publish (N2; residual risk when the receipts cannot be read at all, RUNBOOK). No path yet to publish 대한제강 after a
person checks it (needs code + a category-2 gate change, RUNBOOK N6). Known limits recorded in the RUNBOOK: `cap` about 1/m low
between A and B, the weekly view's fake drop across A, bonus issues ≤ 10%, and the split line on a bonus row when `splitsKr` is
missing (N4). **Open:** Q8c the 2–4 weeks between 권리락 and listing, when a pre-권리락 holding reads the old count × the new price
with no line, and a holding typed between the two days. **Next:** after merge, check the first publish's new rows and the 기록
line on the phone; then Q8c.

**Approved test edits merge without asking (#215, branch `claude/approved-test-edits`, 2026-12-07; CLAUDE.md only; merged 12-07):** Jack's yes of 12-07 added to CLAUDE.md § GitHub process › Tests and checks, verbatim: "A test edit that only makes a test accept text or behaviour Jack has already approved, exactly where it was approved, is not loosening. List it under 안전 규칙 변경 and merge without asking." Why: #212 (a test made to accept #181's approved line exactly where #181 draws it) waited four days for a yes and held every pull request's CI. Anything a test edit would accept beyond the approved text or behaviour, or in another place, is still loosening (category 2).

**Holdings bought before an unconfirmed Korean split (#213, #186 follow-up B, branch `claude/kr-split-holdings`, 2026-12-04; 2.0 screens
only, no pipeline or gate change; merged 12-07, live once deployed):** Jack's answer 9 of 12-03 (verbatim): "yes, without the comma: "주식 수가
크게 바뀌었는데 공시로 확인하지 못한 종목 {n}개({종목명})는 빼고 계산했어요." Drop the comma in the matching 비워 두었어요 line too."
A Korean stock marked `spNo` (a split no DART filing confirms) has no `splits` row, so 2.0's records keep the old share count: a
holding whose records held shares over that day (`src/v2/spheld.js`) now has its value and gain blanked: "–" in that number's place
with `co.spNo` (no comma now) under it (#213 review). It is left out of every total that holds it (내 수익: the whole stock, every set
of its records), named with the new `missing.spNo` line where the missing-stock line goes (홈,
오늘, 포트폴리오, 내 수익; 이번 주 정리 with its own left-out line); its weights wait as for a missing stock, and its row on 포트폴리오
(both kinds) carries the missing row's 포트폴리오에서 빼기 button, the same removal (Jack, 2026-12-07, answer 3: "Keep the pause only if
the same PR adds the remove button to that row; the screen already promises it."); after that tap (or 종목 바꾸기's 빼기) a sale kept in
history stays out of 포트폴리오's 내 포트폴리오 · 코스피 as it does on 내 수익 (one rule, `spheld.js` `spStocks`), and the `missing.spNo`
line keeps naming the stock while the comparison shows (#213 review, 12-07); that sale is not a flow for #214's line either. A holding bought only on or after that day counts
as before (rare case, RUNBOOK: sold after the day, taken out, bought again: the totals count it, the comparison, 내 수익 and the line don't). Follow-up Jack asked for on 12-07 (a later PR, not built): let the user type the shares held now ("지금 갖고 있는 주식
수"), which brings the stock back and ends the pause. The old app is unchanged. RUNBOOK § "A split without a filing", **Holdings**. **Next:**
무상증자 (#205, as below).

**코스피 line under the money-weighted comparisons (branch `claude/kospi-flow-line`, 2026-12-04; 2.0 screens only, Jack's line; #214; review no blocker; merged 12-07):** Jack's answer 10 of 12-03 (verbatim): "add \"코스피 수익률은 내 돈이 들어가고 나간 날짜에 맞춰 계산했어요.\" under the comparison, here and in 내 수익." Two copy keys with that one line: `weekly.kospiFlow` (이번 주 정리, right under the tiles, `data-ui-v2="weekly-kospi-flow"`, only when the 내 포트폴리오 tile shows 코스피 and weekly.js kospiWeek counted it with the week's buys and sales: `flows` above 0) and `deck.vsFlow` (포트폴리오, right under the 내 포트폴리오 / 코스피 boxes, before `deck.vsSold` / `deck.vsNoDiv`, `data-ui-v2="vs-flow"`, only when the boxes show and track.indexSince `flows` is above 0: every sale, plus every 샀어요 record of a stock still in the portfolio dated after the first purchase of a stock still in it (a stock taken out without a sale counts for neither); lots.kospiMirror counts them only when asked, `withFlows`, so its numbers and default result are unchanged). Tests: `tests/test_kospi_flow_line.py` (against a frozen copy of main's four files, `tests/fixtures/kospi_flow_before_a01740d/`) and the smoke_v2 scene `scene_kospi_flow` (390, 320, dark). No number changes; the old app is unchanged. **Next:** NIT 6, "판 금액까지 넣어서 비교했어요" when the only sale is a missing stock's (a later PR).

**CI fix for #181's line (#212, branch `claude/watch-test-fcur`, 2026-12-04; tests only; merged 12-07):** the 12-04 publish is the first with #181's `fcurTot`, and `tests/test_watch_small_yield.py` (`[repo]`) failed on it for every PR: its frozen copy of main (5d12ef1, before #206) can't draw #181's converted-currency line. The test now runs twice: on the published file the frozen copy's 홈 rows get #181's line (its own `FcurTotLine`) exactly where #181 draws it, right after the hit line of a PBR condition on a converted PBR (31 rows today), and then everything is compared; on a copy with #181's numbers stripped as the old app strips them (`repair.js fcurTotStrip`) nothing is added. The test's sheets are drawn without `load` and its screens hold no US stock, so #181's sheet and screen lines are not compared there (#181's own tests cover them). Category 2 (it accepts a line it used to reject): Jack's yes of 12-07 ("1. Yes."); merged 12-07. **Next:** #180 (dry run 3), #205 무상증자 switch-on, #186 follow-up B, then the 코스피 line (answer 10).

**소액주주 yield switched on (#210, branch `claude/small-yield-on`, 2026-12-03; app only; merged 12-07):** Jack 12-03, answer 7 (verbatim): "label
"소액주주 기준"; line "이 회사는 소액주주에게 배당을 더 줘요(차등배당). 소액주주가 받는 1주당 배당금으로 계산했어요."" (his edit: "1주 배당" →
"1주당 배당금"). `src/v2/smallcfg.js` `SMALL_YIELD.on` is true and `C.co.div.smallBasis` · `smallLine` carry the two lines (approved rows in
`docs/tasks/v18.3-approved-in-chat.md`). From the deploy, a 차등배당 company whose all-holder yield is hidden (TPC로보틱스, 048770, on the
12-03 publish) shows its 소액주주 yield labelled "소액주주 기준" with the line: the company page's 배당 tile and 배당 tab, 두 종목 비교, and
관심 종목's 배당수익률 condition (#206). 예전 뱁새, 종목 순위, 내 기준으로 찾기 and plans are unchanged. Four checks that pinned the
switch off (three #183 tests and #206's smoke_v2 `scene_watch_small`) now pin it on with the approved words and one sets it off itself; `tests/test_v196c_watch.py`'s real-data leak check excepts
exactly the labelled value as the chip shows it, for any stock the data marks as a 차등배당 payer (`dytSmall`; no stock named), planned in #206; a loosening, listed under 안전 규칙 변경: Jack 12-07, answer 7 (verbatim): "No name-based exception. Accept the labelled 소액주주 yield for any company the data marks as a differential-dividend payer, so a second such company can never hold the publish." TPC's 요약 now shows its 소액주주 yield in the 배당 tile, but 내 기준과 맞는 정도 below
still ranks 배당 by the all-holder yield and shows "배당 –" with no line (#210 review S2). Jack 12-07, answer 8: "Yes, ship now. Use "배당 순위는 모든 주주에게 똑같이 주는 배당으로 매겨요. 이 회사는 주주마다 배당금이 달라서 순위에 넣지 않았어요." in the follow-up." **Next:** that follow-up PR (the line under TPC's 내 기준과 맞는 정도, plus a test that a second marked company passes the leak check). smoke_v2 `scene_watch_small` now checks the shipped build (on) and a throwaway build with the
switch off.

**DART quarter retry (#180, branch `claude/dart-quarter-retry`, 2026-11-24; reviews done, three dry runs green, the last on 12-04; merged 12-07, live from the next publish):** the 11-21 corp.json had every Korean TTM
on 2026.2Q (2,244 companies, 3Q none) five days after the 3Q deadline: "not filed yet" answers from the deadline days (11-14 was a
Saturday, legal deadline 11-16; DART's statement API lags filings) waited 7 days, so the top 100 never reached 70%. Now deadlines
roll to the next KRX trading day, and still-missing statement entries are asked again daily to rolled deadline + 21 days, also
after the quarter is in use, only the ones a run really asks; the old 7-day rule keeps its own date (`at`; late asks write `lt`).
At most 300 extra calls a run, plus up to 2,500 (one per company) while the quarter in use is in its window (dry runs: 300 only),
counted per call, oldest-asked first; off for the run once that KST day's DART calls in the cache pass 10,000; cache runs only (not
a full-DART run). Offline, no company switches later than on `main`, except one known case
after rolled deadline + 21 (RUNBOOK). corp.json gets `qPick` (the quarter choice; the app doesn't read it) and a warning-only gate
row `분기 판단 (corp.json qPick · 경고만)` warns when this year's 1Q–3Q in use is still an older quarter more than 10 days after its
rolled deadline. Round-3 review fixes in. The 11-24 publish moved to 3Q under the old rule (data branch 11-28: 2,265 companies on
2026.3Q, 45 still on 2Q, 4 on 1Q), so this is for the next deadlines; 3Q's window stays open to 12-07. **Next:** the first live run after the merge re-asks still-missing statements only inside a deadline's window; the next window opens after the
4Q/annual deadline. RUNBOOK "DART: asking
again after a filing deadline".

**Korean split problems blank the stock themselves (#211, branch `claude/kr-split-blank`, 2026-12-03; pipeline + gate, no screen
change, no new wording; live once it merges, from the next publish):** Jack's answer 4 of 12-03 (verbatim): "(a) and (b): the check
blanks that stock itself and warns. Stop the publish only for a must-have stock or more than 5 in one run. (c) warns." Before
data.json is written, the run now re-checks (a) today's new Korean split rows against the gate's three checks (`kr_split_rc_pass`:
a failing row is not published, its event goes to `nofile` with code `rc`, so the stock's numbers are blanked) and (b) every stock
the gate's blanking row would call a leftover (`kr_split_hide_guard`: marked and blanked in place). Both go into a new record
`splitBlank` and a loud log line `!! 분할 검사로 비운 종목: n — …`. New gate row **분할 검사로 비운 종목** warns from one stock and
stops the publish only for Jack's two: a must-have stock, or more than 5 stocks in this run (the site check only warns). A number
left behind (the blanking row, unchanged), a bad new row left in the file, an `rc` row missing from `nofile`, a malformed record, a
stopped step (`err`) or a row that stops reading only warned here; Jack decided on 12-07 (answer 5, top of this section): the
first four are blanked or dropped and counted with the rest (a record that cannot be read at all counts as the check failing),
and the last two stop the publish.
Files without `splitBlank` (the site's file until the first publish after merge) pass the new row, so the deploy and watchdog
checks are unchanged. (c) still only warns;
answer 5 (the DART reader row) stays a warning. 한화's 12-03 rule (a share change without a price jump is never a split) was already
how the code works; a new test pins it end to end. 한화 itself did jump on 8/25 (last close before the halt 83,800원, base
100,600원; a company split with 감자), so its numbers stay blank (RUNBOOK § Korean stock splits). Today's published data (12-02) would blank nothing new. **Next:** 무상증자, as below.

**Usage rules (#209, Jack 2026-12-03; CLAUDE.md rule 7):** Opus 5.5 Extra high for building and every review; no Fable for anything until Jack says so (he runs one Fable check near the end). One reviewer per PR; a second round only on the fixes, only after a blocker. At most 2 helpers at once, no polling, scheduled check-ins only around the daily publish, one update to Jack a day. Jack says when to stop for the week. This replaces the older usage limits further down in § 0 (helpers, updates a day, Fable). Resumed 12-03 after the 11-28 pause; the 12-01, 12-02 and 12-03 publishes all passed the gate on their own.

**Docs wording (#207, 2026-11-28):** the docs call the session that runs the builds, reviews and merges "the build session" (approval notes: "relayed by the build session"). A few source comments and test docstrings still use the older word; they change with the next code PR that touches them.

**Now (2026-11-23):** merged and deployed 11-22: #166 (old-app English carry lines), #167 (div reason lines), #168 (v19.6b 오늘 볼 것
page), #169 (new US tickers wait), #170 (v19.6e data: `c1w` · `wkFrom` · `usWkFrom` · `c1wv` · `c1wSrc`), #171 (v19.6e
screens: 이번 주 정리 card, ON with Jack's lines of 11-22; first card possible from Saturday 11-28's publish), #172 (Korean
last-week closes from our own publishes, Jack 11-22). Their data effects reach the site with the first publish after them, Tuesday 11-24's morning run (none since 11-21 06:41). Expect in its
log: the `새로 들어온 미국 종목` line, the `c1w` lines and the gate rows `미국 새 종목 확인 종가 기다림` and `이번 주 시작 종가`; Monday 11-23
had a final KRX list (unless it turns out to be a backup-source day), so #172 reads no old publishes: expect `c1wSrc.pub` = 0 and the log
line `c1w 지난 발행본: 읽지 않아요 …` — a 0 there is correct, not a failure, and #172's real-data proof is its dry run below. The
v19.6b switch-on is its own paragraph below (#196). **Open questions to Jack:** the capped footnote
`weekly.nvNoteMore` ("{names} 외 {n}종목의 지난주 종가는 다른 자료로 확인한 값이에요. 이번 주 움직임이 실제와 조금 다를 수
있어요."; until then more than 5 Naver-checked stocks are left out and named), "건" on the older chips (유상증자 {n} · 지분 변동
{n} · 실적 발표 {n}) (one decimal on 지분 변동 amounts: answered 11-23, in the switch-on PR). Design chat has (sent 11-22): the say-why audit, the 10 dark-mode pairs,
the approved 유상증자 card sentences with proposals for 유무상증자 and 기타주식. **Next in the queue:** v19.3 Part L is skipped (Jack,
11-27: "Yes, skip Part L"; the v19.3 spec's Status line says what covered each item), so Track 1's data follow-ups and Jack's
other 11-27 answers come next. Also queued: the old app's loads (`baepsae.html`: `src/detail.jsx` `loadLiveData`, `src/data.js`,
`src/corp.jsx`, `src/macro.jsx`, `src/disc.jsx`) have no time limit, the gap #202 closed in 2.0. On hold: v19.4, v19.6g, v19.6h.

**이번 주 정리: 코스피 over the same money (#204, branch `claude/weekly-kospi-flows`, 2026-11-28; app only, no new words; merged and deployed 12-03; its test edits have Jack's yes, 12-03 answer 1):** Track 2 audit 4.1, Jack's 11-27 answer 13 ("Yes, same money flows"). The 내 포트폴리오 tile's "코스피 {pct}" was 코스피's plain week (close of `wkFrom` to close of `pxDate`) next to a portfolio % that counts the week's buys and sales. Now `weekly.js` `weekMoney` keeps, per counted record set, its start value and share units and its counted buys and sales with their won amounts and held.js units (`money.legs`), and `kospiWeek` runs 내 수익's rule (v19.6a A.5 [Q4], `lots.kospiMirror`) on them: the start value is a lot bought at `wkFrom`'s close; a buy's won amount buys 코스피 at `kospiBefore`'s close; a sale sells the same fraction of that stock's 코스피 units as of its shares, so the 코스피 side never goes below zero and a sale never hides 코스피. `kospiBefore` is `track.closeBefore`'s rule (the close strictly before the record's date: a record saved with the price left empty carries that close), never before `wkFrom`'s row nor after `pxDate`'s, and a Korean trading day without its row in between is a missing close (why `flow`, never a neighbour's close). The gain is over the portfolio's own denominator (start + buys); dividends stay out of both; no flows gives exactly the old number. For a portfolio made this week the card and 내 수익 now agree (11-27 data: −3.2% · 코스피 +0.9% on both). `flow`, `sum` and `units` (guards) leave 코스피 out like today's misses, console only. Round 1 (two reviewers) found two blockers, both fixed: the record's own close (on-or-before) put 코스피 a day off the portfolio, and the won-out sale rule hid 코스피 (`over`) when a user sold most of a portfolio after beating it. Test edits with Jack's yes (12-03, answer 1; PR's 안전 규칙 변경): `tests/test_v196e_weekly.py` hand-worked week (WORKED gains 코스피 rows 11-17/18/19 on a copy; 2.0 → 1.584, "코스피 +2.0%" → "+1.6%"), `tests/smoke_v2.py` `scene_v196e` (its data gains the week's daily 코스피 rows on a copy; "코스피 +2.5%" → "+2.7%") and `scene_v196e_states` (the same rows on its 11-09-week copies, so it renders 코스피 as before). New `tests/test_weekly_kospi_flows.py` and scene `scene_v196e_kospi`. **Follow-ups, not in #204:** `flow` hides 코스피 without a screen line and the gate checks only the 코스피 row count (Opus S1: a warn-only gate row or a line for Jack); `tradedays.js` ends 2027-12-31 (after that a holiday reads as a missing close; the RUNBOOK's December update). **After it merges:** the 11-23 week's card is live until Tuesday 12-01's publish; a seeded test portfolio with a mid-week buy should show 코스피 at the same-money value.

**관심 종목 and the 소액주주 yield (#206, branch `claude/watch-small-yield`, merged 2026-12-03; app only, behind #183's switch, on with #210):**
Jack 11-27, answer 14: "Yes, use the 소액주주 yield where it exists (관심 종목 배당수익률 condition), labelled as such." Built behind
`src/v2/smallcfg.js` `SMALL_YIELD.on` and `C.co.div.smallBasis` · `smallLine` (Jack's label and line of 12-03, answer 7, set by #210). With both set: `watch.js` `watchValue(s, "dyAtLeast")` reads `dytSmall` for a Korean stock
whose all-holder yield (`dytOf`) is blank and whose 소액주주 yield the company page shows (`divSmallView`; `watchSmall`), never beside an
all-holder yield, rounded as the chip shows it; met / not, the `hitAt` mark and 홈's 관심 종목 조건 row use that value (stale data or an
earlier close: shown, never judged, like any yield; no exact data: blank). The chip, the condition sheet and 홈's row say
"{y} · 소액주주 기준" (홈: "… 지금 0.2% · 소액주주 기준이에요.", the label only: a one-line notice whose tap opens the card); the card shows
the line once where its reason lines go, instead of the dataHidden line, and the sheet once under the 배당수익률 field (#206 review S2);
the console names those stocks. Off or either line null: identical to main for every stock
(`tests/test_watch_small_yield.py` against main's watch.js · watch.jsx, fixture `watch_before_small_5d12ef1`; smoke_v2
`scene_watch_small` 390 · 1280, a throwaway build with the switch on and the proposed lines, and the shipped build; since #210 the shipped build has it on and the throwaway build has it off). One existing test
edited in its own commit, **Jack's yes 12-03 (answer 2)**: `tests/test_smallholder_app.py` (#183) expected 관심 종목 to keep the dataHidden line
with the switch on; it now expects the label and the line (answer 14). **For the switch-on PR, on purpose:**
`tests/test_v196c_watch.py::test_on_todays_real_data_every_value_is_a_shown_number_or_blank_and_pipeline_blanks_stay_blank` counts a
Korean stock with `dyt` blank and a dividend value as a leak, so with the switch on it fails on real data for every `divSmall.on` company
(TPC로보틱스 on the 11-28 publish) until it learns the labelled 소액주주 value (an existing-test edit for Jack then). 종목 순위, 내 기준으로
찾기 and plans keep `dyt`. RUNBOOK "소액주주 yield for differential dividends".

**ETF and fund PBR (#203, branch `claude/fund-pbr`, 2026-11-28; pipeline + both apps + one warning-only gate row; live once it merges and deploys, the data part from the next publish):** Jack, 11-27 (answer 12, verbatim): "Yes, hide them: "ETF는 회사가 아니어서 PBR과 가치 점수를 계산하지 않아요."" A fund (`etf` true or `fund`: `validate_data.factor_fund`, `src/repair.js` `fundRow`) has no book value like a company, so Yahoo's fund-level PBR and the 가치 score `vz` made from it (#189 placed it against the companies) mean nothing. The daily run blanks both on every fund row right before the factor scores (`fetch_data.fund_book_blank`, all lists; corp.json copies the blank; record data.json `fundPb` {v, n, t}; log `· 펀드의 PBR · 가치 점수 비움 …`); 11-28 publish: 23 US ETFs (DIA, GLD, IAU, IEF, IVE, IVV, IWM, QQQ, SHY, SLV, SOXX, SPY, TLT, VBR, VOO, VTI, XLE, XLF, XLI, XLK, XLP, XLV, XLY). Funds simply have no 가치 score; company scores and ranks are unchanged (funds left the ranking in #189), and the #189 gate row still re-scores the file to the cell. New gate row "펀드에 PBR · 가치 점수 없음 (data.json · corp.json · 경고만)" (`check_fund_book`): warns naming any fund cell left, never fails (Jack approved no more); until the first publish after the merge, the deploy and watchdog checks warn on the file already on the site (46 cells; the 12th of 21 warnings on the 11-28 file, so it only raises the "외 N개 더" count). Both apps also drop the two fields from fund rows when they load a file (2.0 `load.js` → `fcur.fundBookOff`, console names them; the old app `src/data.js` `mergeStocks`, which marks the merged row `fundNoBook`), so that file shows no fund PBR either. Jack's line shows where a **US** fund's PBR stood (`cls` "us", 379800 included; copy `co.fundPbr`, approved row in `docs/tasks/v18.3-approved-in-chat.md`), once per section: 2.0 두 종목 비교 (a held US ETF's PBR cell "–" and the line; the finder never offers a fund as the candidate, `oneFundLine` keeps it to one if both were), 2.0 관심 종목 (a PBR condition on a US ETF reads 정보 없음, the line under the card; its condition sheet: the PBR field reads 정보 없음, the line under it); the old app (`src/fixnote.jsx` `FIX_FUND_PBR`, Korean screen only, as the pxBad lines: the English screens show "–" only) 종목 고르기 (an opened US ETF's "PER / PBR" reads "… / –", the line under the tiles) and ③ 진단's 내 포트폴리오의 성향 (a held US ETF leaves the 가치 average because it has no 가치 score, the line under the bars, `fundVzOut`: a PBR the user typed does not hide it). Korean funds keep their display: they never had a PBR (KRX, DART), and "ETF는" would be untrue for the listed infrastructure funds (088980 · 415640 · 094800) and KRX 금현물. The old app's built-in example rows (VOO · QQQ · SCHD · 379800 · 069500, three gold and silver rows) carry no PBR either; the four US ones are marked `fundNoBook`, so they show the line. Not changed: a PBR the user types into the old app's 종목 데이터 수정 (종목 고르기 shows it, no line beside a number), fund PER. With funds left out, the old app's 가치 bar and "가장 두드러진 성향" come from the companies only (11-28: SPY 60% + AAPL 40% gives 가치 −48 from AAPL alone), as 규모 and 퀄리티 already do for ETFs. Works with #186: `mark_split_nofile` runs earlier and blanks other fields, so a fund marked `spNo` gets both blanks. Tests: `tests/test_fund_pbr.py` (pipeline, gate), `tests/test_fund_pbr_app.py` (both apps), smoke_v2 `scene_fund_pbr` (390 · 1280). RUNBOOK "ETF and fund PBR".

**First-load time limit (#202, branch `claude/load-limit`, 2026-11-28; app only, no new words; live once it merges and deploys):** found by the #201 review. 2.0's first load (`load.js` `loadAll`, called through `main.jsx`) had no time limit, so a connection that never answered and never failed kept every screen on the loading state (관심 종목, 연말에 확인할 숫자 …: titles only, no cards, no message) for as long as the browser kept the request open; disc.json already gave up after 60 s. Now `main.jsx` loads through `load.js` `loadFirst`: `loadAll` with one 60 s budget for data.json, corp.json and macro.json (`FIRST_LOAD_TIMEOUT_MS` = `REFETCH_TIMEOUT_MS`, the limit of disc.json and of a return's fetch). At the limit every request still out is stopped (AbortController), so a late answer can never overwrite the failure: data.json or corp.json stopped → the existing load-failure message (`app.loadFail`) on every screen, word for word as a 404, the console line `[v2] load failed: data.json: not finished in 60 s` (no answer yet, or one still arriving), and the existing one more try on a return to view (`returnWatch`); a return made while the first load was still out (the return watch starts only after it) gets that one fetch as soon as the load fails in view (`app.jsx` `returnedWhileLoading`, review S1: a phone that froze the page fires the return first and the overdue limit after; the limit never pauses while hidden); macro.json stopped alone → the data goes on without it, as when it fails. Loads inside the limit are unchanged (the timer is cleared). The service worker is unchanged (network first; a request the page stops does not reach its offline copy) and needs no new version (it caches nothing by app version). Tests: `tests/test_load_limit.py` (Node: the limit, the stop, macro alone, a slow load under the limit, the shipped 60 s) and smoke_v2 `scene_load_limit` (a test build with a 5 s limit: a 9 s stall → the message on 관심 종목 · every tab · 연말에 확인할 숫자, the same text as a 404, then the retry; a 3.5 s answer → loads as usual; hidden and shown during the load → the stop, one owed fetch, loaded). Known, not fixed here: the old app has the same gap (queued above); a connection slower than about 180 kbit/s (data.json + corp.json are about 1.3 MB compressed) now gets the failure message after 60 s instead of a very late load. `tests/test_stale_refetch.py`: its docstring and one comment now say the first load has the 60 s limit (comment-only; its assertion, `loadAll` alone sends no signal, is unchanged).
**Korean stock splits (#186, merged 2026-11-28 as 8a08510 after a green dry run with real DART calls; first live publish Tue 12-01; Track 1, spec v19.6 A.6):**
`data.json` `splits` gets Korean 액면분할 · 주식병합 rows (same shape and meaning as the US rows; the app reads them unchanged), dated the
first trading day on the new count (신주권상장예정일). A row needs three checks to agree (answer 4): the DART decision (document's par
values and listing date, or a 감자결정 by merging shares read as the holder's ratio), that day's listed-share change (split ± 10%,
merge exact) and that day's base-price jump (split close ÷ ratio ± 1%; merge, set by auction, ½–2× of it and a real move); a halted
merge pairs its share day with a base reset up to 5 trading days later (`kr_split_pairs`; the filing's date must be one of the two);
the receipt `splitsKr.rows` names the checks `{dl, shr, px, rule}` (+ `dShr · dPx · dlOn` for a pair). Seed `data/kr_splits_seed.csv`
586 (7 paired lines). Fixed rows with typed evidence (`KR_SPLIT_OVERRIDE_EVIDENCE`, same three checks): 삼성전자 · 우 2018 (DART list
only), NAVER 2018 · 카카오 2021 (numbers from the documents DART served on 11-23). DART errors, timeouts and throttling are never a
"no" (pending). **Split without a filing** (answer 11; `splitsKr.nofile`, carried whatever its age (since #220; until then 3 years 40 days) even while a stock is out of
the list): must-have stock → FAIL row; 16+ that this run judged itself (`splitsKr.runNew`, never cached verdicts: a run that
does not publish still saves the DART cache) → FAIL row (threshold from a backfill simulation; RUNBOOK has the way out); any other stock →
`mark_split_nofile` blanks the numbers computed across it (same fields and windows as `pxBad`) and marks `spNo` · `spNoF`; 2.0 shows
Jack's line "주식 수가 크게 바뀌었는데 공시로 확인하지 못해서 이 숫자는 비워 두었어요." (no comma since his answer 9 of 12-03) where the
price-history lines go, and in place of the value and gain of a holding bought before the day (#186 follow-up B); old app "–".
**Fractions** (answer 11): merges and 5:2 splits publish; 팔았어요 takes a part of a share in 1/10,000 where a split left one
(`held.js` `fracHeld`, exact per-record units; a Korean holding's shown count is the exact holding rounded once, so 1+1+1
through a 1:3 merge shows and sells 1주). A halted merge whose two days fall in two runs stays in `splitsKr.dq`; a carried row's
Daum window starts at its `pxd`, and a stock back in the list is read too (round 3). Re-asks of unreadable filings use only budget
left after never-asked events and keep the cached verdict when they fail; `runNew` counts only events with no earlier verdict.
Warning rows: `splitsKr`, the blanking check, this run's count, records carried, and (round 3) "most of this run's fresh DART
lookups did not confirm a split" (8+ lookups, 80%+, with a loud log line and a GitHub warning; a broken document reader is not
stopped by the 16 row — whether this row should stop the publish is Jack's call).
**Open (asked Jack 11-28):** a holding bought before an unconfirmed split still shows its value at the old count — blanking it needs
a new totals line (draft in the PR). Answered 12-03 (answer 4): a failed receipt check on a new row and a stock not blanked are
blanked by the run itself and warn (the publish stops for a must-have stock or more than 5 in a run); a vanished `nofile` record
warns (#211). Answered 12-07 (answer 5, top of this section): a number left behind, a bad row left in the file or a broken
record is blanked or dropped and counted toward the same limits; only the check itself failing stops the publish. **Next: 무상증자 (Jack, 11-27: "the next PR right after #186")**; RUNBOOK § Korean stock splits says where
it plugs in.

**Screen check and `pxBad` built-ins (#200, branch `claude/smoke-pxbad`, 2026-11-28; tests only):** Track 2 audit 5.1, Jack's
11-27 answer 7 ("Yes, under the standing rule"). `tests/smoke_app.py --data` (the third pre-publish screen check) counted a
built-in stock with a blank beta or volatility as an "example price" and expected the 예시 가격 notice, but since #128 the app shows
none for a stock marked `pxBad` with today's price: one such mark on any of the 42 Korean built-ins other than 삼성전자 would have
held everyone's publish (none so far: on the 11-28 publish, pxDate 11-27, 18 stocks carry a mark, the first at rank 629 by market
cap; the Korean built-ins rank up to 216). `example_price_stocks` now follows `mergeStocks` exactly (proved against the app's code
by node in `tests/test_screen_check.py`); the limit of 3 built-ins with blank values keeps main's count (`example_cap_stocks`:
marked ones count, so 4 or more at once still stop the publish), and 1–3 marked ones are named in the run (`!! 알림`). The B안 scene
swaps any of its four stocks the app can't use today (`pick_ready`: never looser than the app's rule, next Korean common stock by
market cap, 3+ sectors, `!! 알림`) and notes loudly, never failing, when its premise is not met that day (portfolio volatility on
screen not above the profile's 24% ceiling). A mark on 005930 itself: covered by the follow-up below.

**v19.6b switch-on (#196, branch `claude/v19.6b-switch-on`, 2026-11-28; live once it merges and deploys):** the parts #168 shipped off.
공시 보기 on every 확인 필요 card (`routes.dartFilingUrl`: that one filing in DART's viewer by its exact receipt number, else no button;
new tab, noopener; nothing fetched). The 임원 · 주요주주 지분 변동 cards on 오늘 볼 것: held and watched stocks, filed in the last 7
days, |q| × today's official close ≥ 1억원, none for a stock shown at its last confirmed close (`pxd`, named in the console); on 홈 a
held stock's reports stay the v19.3e 공시 row and only a watched stock's card gets a row. Titles by `role` (`look.js` `ROLE_OF`, the
one read #145's role test allows): 임원 / 주요주주 / `look.insBoth` "임원·주요주주 지분 변동" for both or blank. Amounts with one
decimal under 10억원, whole 억원 from 10억원, 조원 with one decimal (`look.insiderWon`; Jack 11-23); other screens keep `cofmt.bigWon`.
#171's 이번 주 정리 counts what 오늘 볼 것 shows, so its 공시 tile now also counts the week's 지분 변동 reports (approved chip "지분 변동
{n}"). Test edits: Jack's yes of 11-22 (the DART-link test, the role test) and of 11-27 (#168's and #171's own "still off" checks
now expect "on": `tests/test_v196b_cards.py`, `tests/test_v196b_answers.py` (a rename), `tests/smoke_v2.py` scene_v196b ·
scene_v196b_states · scene_v196e, `tests/test_v196e_weekly.py`; expected values, the amount format and labels; nothing loosened;
one word left a must-not-show list, "전무가", from the both-role card that now shows (scene_v196b_on pins its exact sentence);
listed in the PR's 안전 규칙 변경). Still off: corrections of old decisions (`OLD_CORRECTIONS` false) and 유무상증자 · 기타주식 · two-class rows ·
rights issues by other methods (wording from the design chat). Spec Acceptance 2 on the 11-27 data: a test portfolio's 13 cards
(6 확인 필요, 7 지분 변동) matched their DART filings one by one, and the 2 old corrections left out are real corrections (table in
#196). Known gap, for the design chat's say-why list: a 지분 변동 card left out because its stock is shown at an older close is named
only in the console, and 이번 주 정리's 공시 tile skips it without a line (a screen line needs new wording).

**Korean dividend tables that contradict themselves (#179, merged 2026-11-28; updated 2026-11-27 with Jack's yes;
dry run green 11-28, run 46077160421):** audit of the 11-21 publish. (A) Korean payers showed "배당을 주지 않았어요" (dps 0,
ranked last) although the same DART table gives a cash total: a year whose common 주당 배당 is 0 ('-') next to a total above 0 is now
unknown (blank), unless the preferred shares explain the whole total (±15%); never a figure made up from the total. DART tables read
11-23: 현대코퍼레이션, 한텍, 에코프로머티, 솔루스첨단소재 really file "-" in their only common row (line 4 is true); 티에스아이 is
preferred-only and stays 0; 케이프 files its common 700원 under a 우선주 label (stays unknown; a parser follow-up could take it). (B) a
per-share cell more than 1,000 × off the total (와이엔텍) is blanked; DART's `dy` more than 3 × off today's per-share dividend over the
52-week range (4 × outside that window) is blanked, and so is a `dy` 0 next to a blanked year. 2.0: A shows 자료가 없어요 + line 4 in its
four places (배당 tile, 배당 tab, 관심 종목, 두 종목 비교); 와이엔텍 keeps 배당을 줘요 + line 3 + its 배당성향 ring. The old app gets no line:
its 배당수익률 is DART's own `dy` ("—" where blanked), and its company card shows its existing "3년 추이 데이터 없음" instead of the
per-share bars and 감소 (현대코퍼레이션's "600 · 700 · 0", the other 16 and 와이엔텍). **Jack, 2026-11-27:** "#179: yes. The dividend shows as unknown with the existing line "회사 공시에
배당 계산에 필요한 자료가 빠져 있어서 배당수익률은 비워 두었어요." Block only if many appear in one run." So the gate accepts line 4 for the new
case `nodps` (only while dps is blank, `divCheck.raw.contra` lists the year and corp `cash3[0]` > 0), and a new FAIL row "DART 배당 표로
새로 모름이 된 종목 수 (20종목 이상이면 실패)" stops the publish when 20 or more stocks become unknown in one run (1–19 warn with names);
"new" means not already unknown, or 0 with a total, in the previous publish (its record, or its rows when it has no record — review
round 3, so one recordless publish can't make every later run fail).
The existing FAIL row "주당 배당금·배당수익률 맞음" keeps its full strength (21, 0.8% on 11-21, as on `main`). On the 11-27 copy (pxDate
11-26): 17 this-year unknowns (line 4) + 와이엔텍 (line 3), 18 `dy` values blanked, 삼성전자 · 현대차 · the 10 largest payers unchanged.
**After it merges:** the first publish should read "새로 0종목" (the previous publish shows the 17 as 0 with a total; 11-27 copies:
0); check 현대코퍼레이션 (011760) → 배당 shows 자료가 없어요 + line 4. Known limit (told to Jack in the PR): many line-3 blanks of 와이엔텍's
kind would only warn. RUNBOOK "Korean dividend tables that contradict themselves".

**US dates in 2.0 and temporary rates (#191, merging now; audit 2.1 and 2.2, Jack's answer of 11-27; live once it merges and deploys):** a dollar record (샀어요 · 팔았어요 ·

**Publish gate time limit (#198, 2026-11-27; Jack's yes 11-27, answer 8: "Yes, with one immediate retry inside the same run before giving up."):** the daily gate's own Daum × Yahoo spot check (backup days only: `pxSrc.px` = `daum+yahoo` and no volunteer final file for pxDate; 7 must-haves + 200 sample, `http_px_alt`) had no overall limit in publish · bootstrap mode; a branch dry run on 11-24 hung 46 minutes there with no output (rerun 52 s). Now `validate_data.px_alt_publish_gate` gives the whole check 600 s (`PX_ALT_GATE_BUDGET_S`, `PX_ALT_GATE_TRIES` = 2; no switch): after 600 s no new request, in-flight requests end under their own 20 s + 20 s, every worker thread ends before the gate goes on. Over the limit (any stock left, `cut` > 0, whatever its last error: review round 1, both reviewers found the first version counted a stock whose re-ask the limit stopped after a non-network error, such as a non-JSON reply or a Yahoo 404, as "no close", so the check looked finished and could pass what `main` stops or fail after one try; now a check with nothing left was asked exactly as `main` asks it): loud `!!` lines (대상 · 끝까지 물은 · 남은 · 걸린 시간) and the whole check again at once, every stock asked again. Retry finishes → the two tries are merged stock by stock (review round 2, Fable: the first version let a clean retry replace the first try, so a wrong 005930 close seen in the first 10 minutes was forgotten and the run passed where `main` fails; `px_alt_gate_merge` / `px_alt_gate_fold`): a stock the first try asked to the end without confirming stays unconfirmed with its reason, and a different close either try saw always counts; a first-try close counts only if the retry confirms the same close (otherwise a different close, or, if the retry got no close, unconfirmed but still compared in the price rows as `main` would); stocks the first try never finished take the retry's answer; if any try's per-stock record lacks a stock (a crashed worker), nothing is merged and the check is refused, loudly and in the date row (review round 3). Up to the limit the first try asks exactly what `main` asks, so for every stock it finished the merged check is never kinder than `main`. The gate names them ("!! … 첫 확인에서 다르거나 받지 못한 종목 n: … — 다시 물은 확인에서도 그대로 세요"), then judges the merged record by the old rows and thresholds, and "pxDate = 최종본 날짜" WARNs "첫 확인이 시간 한도 600초를 넘겨 처음부터 다시 물었어요 …" with those counts. Retry over too → that row (or "최종본 날짜 계산") FAILs "… 시간 한도 600초를 두 번 넘김 (Jack 2026-11-27) …", no publish this run, the next scheduled start tries again. A timed-out check never passes or skips in the publish gate, even with enough closes (`px_alt_confirms`). The limit reaches `http_px_alt` through a context variable (`_PX_ALT_GATE_S`), not an argument, so main's call and every direct call stay as they were (existing tests pin both). Deploy (600 s skip with warning, #157/#164) and watchdog (no limit) unchanged. Worst case about 21 more minutes in the gate step (job limit 300). Tests: `tests/test_gate_time_limit.py` (new only; 54, including a randomized "whenever the gate passes, `main` in the same time-dependent world passes too"). RUNBOOK § "Publish gate: spot-check time limit". Not touched: `deploy.yml`'s comment above its gate step still says the daily gate has no limit (comment only).

**US dates in 2.0 and temporary rates (#191, merged 2026-11-28 a97f26a and live; audit 2.1 and 2.2, Jack's answer of 11-27):** a dollar record (샀어요 · 팔았어요 ·
배당 받았어요 · 팔고 빼기 · 매수 계획's 샀어요 with a blank date, by currency: `pf.usdOf` / `records.recordCcy`, never cls) opens on the US
trade date of now (`format.usTradeDay`: New York's date, rolled over at 20:00 New York when the overnight session books the next day;
it differs from Korea's date only from 00:00 to 10:00 KST in winter, 09:00 in summer). Jack, 11-27: "not at today's rate. Save it right
away at the latest available rate, marked temporary, and replace it with that date's official rate automatically when the morning
data arrives." A dollar record dated "today" (that date or Korea's) the history does not have yet is saved at data.json fx with
`rateTemp: true` (from 10:00 to 24:00 KST that is every new US record, until the next morning); `records.withOfficialRates` (app.jsx,
on load and on every change, console counts) puts that date's fxHist row in and drops the mark (a weekend or Korean holiday: the last
row before it, once a later row shows it gets none; a Sunday record waits until Tuesday morning). Until then every screen that counts
it says "지금은 최근 환율로 저장했어요. 이 날짜의 환율이 들어오면 자동으로 바꿔요." once (`rec.rateTemp`, Jack 11-27): the record sheet,
팔았어요's form (산 가격보다), the sheet after a full sale, 매수 계획's 기록했어요, 내 수익, 홈, 포트폴리오, 연말에 확인할 숫자, 종목 바꾸기; not the CSV export (known limit).
Stale data still refuses; other dates after the history keep `rec.rateNotYet`; records saved before are untouched. store.js: `rateTemp`
checked; a history entry is the same entry when its records carry the same ids, and `withoutTwinEntries` makes one of the two entries a
build before #191 can leave after a two-tab merge (else the sale counts twice). A revert of #191 leaves marked records at their
temporary rate, read as ordinary rates, until #191 is redeployed. 오늘 볼 것 · 다가오는 일정 keeps a US date until New York's midnight.
Follow-ups: a dollar record's 코스피 comparison (lots.js `closeBefore`); undated 가진 종목 넣기 rows count splits from `createdAt`; 이번 주
정리's 다음 주 starts at Korea's date (an existing test pins it). Tests: `tests/test_v2_us_dates.py`, `test_v2_us_dates_screens.py`,
`test_v2_rate_temp.py`, `test_v2_rate_temp_screens.py`, smoke_v2 `scene_v191_rate_temp`. RUNBOOK "Temporary rates".

**S&P 500 list fallback (#199, branch `claude/sp500-fallback`, 2026-11-28; pipeline + one warning-only gate row; live once it merges):**
the 11-28 00:35 run on `main` (46026291142) held its publish because Wikipedia refused FinanceDataReader's S&P 500 list request (429,
"please respect our robot policy"): 465 tickers, gate "미국 종목 수 458" and "800 → 458". We respect the policy (no User-Agent
tricks, no proxies). Now `us_tickers` waits 5 s and asks once more; if that fails too it uses the last publish's
`usListSym.spTickers` as the S&P 500 part (plausible: Yahoo form, ≤ 550, overlap ≥ 400 with that publish's US list), logs `!! S&P
500 목록을 읽지 못해 (1차: … · 2차: …) 지난 발행본의 목록(… 읽음 · N종목 · N일 전)을 썼어요` (head `읽었지만 쓸 수 없어` when the list came
back unusable, with rows received, unconvertible rows and their first three values) and records `usListSym.spCarried` = {from:
first-read day (KST), why: both reads' reasons}. A carried list carried again keeps its first-read day; one first read more than 7
calendar days ago is not used (the US count then holds the publish, as before). Downstream treats it as that day's list (`spGone`,
#133's country rule via the same overlap check, BF-B); `read` keeps its meaning. New row "미국 S&P 500 목록 이어 씀
(usListSym.spCarried · 경고만)": PASS on a normal day, WARN naming the list's date and the reasons, and on a publish also checking
that date against the previous publish (later → "날짜가 새로 매겨졌을 수 있어요"); `spCarried: null` warns as malformed; never FAIL;
no existing gate row changed (live data 11-27: 171 rows, only the new one added, PASS). Review round 1 (Opus, Fable): no blocker.
Because the gate's annotations stop at 10 warnings a step, the data step prints its own `::warning title=S&P 500 목록 이어 씀 (지난
발행본)::…` (or `S&P 500 목록 없음 (이어 쓰지 못함)`) for the 09:13 check. No screen change. If it warns several days running, tell
Jack before day 7 (a second S&P list source would be an outside-service decision). RUNBOOK "When the S&P 500 list can't be read".

**Smoke timing flakes (#201, branch `claude/smoke-flakes`, 2026-11-28; `tests/smoke_v2.py` only, nothing users see):** three
smoke_v2 checks failed once each under load and passed alone, because they read the screen before the event they check. 관심
종목 (`scene_div_lines`) opens straight at #stocks/watch, whose cards come only with the data: it now waits for every seeded
card (`watch_cards_shown`). 연말에 확인할 숫자 (`scene_v196f_states` div-nofx; kr-div and `scene_v196f_gaps` have the same race) opens from a link
that shows before the data: it now waits for the footer line, drawn with the cards once the data is in (`tax_data_in`). 안내
밖 단계 이동 (`scene_v193c_offstep`): leaving the guide's step removes the bubble one render before app.jsx's effect writes
'본 적 있음': it now waits for that write (`seen_saved`), as `scene_v193c` already did for the phone's back, and
first checks the flag is not there before each off-step click (added, stricter). Each wait is bounded
(WAIT, 15 s) and fails naming what never came; every existing assertion is unchanged. The races are not app bugs (data loads after the
first paint; the flag is written a few ms after the bubble goes). Follow-up, its own PR (review round 1): 2.0's first data
load has no time limit (`src/v2/load.js:28` `loadAll`; disc.json has 60 s), so a stalled connection never shows the
load-failure message. CI runs smoke_v2 on every PR; the daily run does not, so the
publish is unaffected.

**홈's US close line (#190, 2026-11-24; same class as #187's 포트폴리오 fix, minor):** app only, no new words. 홈 (`home2.jsx`) and the
old 홈 behind the HOME2 switch (`today.jsx` Home) decided "a US stock is held" by `cls`. A holding of 379800 KODEX 미국S&P500 (cls "us",
a KRX listing priced in won at the Korean close) saved with cls "us" or none (an older save or a restored backup; today's 포트폴리오
만들기 can't add it, 종목 바꾸기 saves it as "kr") would show "미국 종목은 현지 기준 {md} 종가예요." after a US holiday. Defensive. Now by `pf.usdOf` (the data's currency), as
`usHeld` and #187's 포트폴리오 line; 홈 still counts only shares held (`x.qty !== 0`). The one pinned string in
`tests/test_v196a_approved.py::test_home_counts_only_shares_held` follows the new code; `tests/test_v2_home_usd.py` renders both 홈s.
**Split cross-check (#188, 2026-11-24; live data fix):** the 11-24 publish showed SNDK (8:1 split 11-20) with PER 0.1 — Yahoo's trailing EPS read 923.70, about 54× the company's own figure (net income ÷ shares ≈ 17.06); market cap ÷ net income is 5.14. US companies with a split in the last 30 days (up to the run day) now go through the foreign companies' comparison (`us_split_step` / `us_split_check`, same kinds and switch, no extra Yahoo requests) with a band sized to the split: a number is blanked only when it is off by more than max(1.5, √ratio) (#176's gate-row function; the foreign check keeps its 1.10 · 1.35 · 1.10). 2.0 shows an approved line under each blank (`co.fgnCut` for a mismatch; `co.fgnNoCmp` for can't-compare and, on a split company, for `currency` / `norecord`; `co.fgnStopped`). After the 30 days, every field blanked in the previous publish stays checked (`held`) until a run compares it and it agrees; can't-compare, a crash or missing details keep it blank, and the gate row warns while anything is held (an Up-C company like IBKR could stay blanked for good; RUNBOOK). A crash in the step no longer stops `fetch_us` (`us_split_guard`). Mark `splCut`, record `usSplitChk`, warning-only gate row `미국 분할 뒤 주당 숫자`; the foreign row is unchanged. Simulated on the 11-24 file with Yahoo's current details: only SNDK's PER is blanked (PBR 1.30×, 0% yield stay); MTUM, QUAL and SOXX are ETFs, skipped by name. It runs after #176's rescale (merged 11-24) on the same cache entry; the two never handle a number twice (#176 records `usSrc.split`, this check blanks with `splCut`). RUNBOOK § "Recently split US companies".

**Factor scores, companies only (#189, 2026-11-24; found on the 11-24 publish):** `add_percentiles` ranked 33 US ETFs (23 with Yahoo's
`priceToBook`, meaningless for a fund: SPY 1.76, really about 5) and 3 Korean listed infrastructure funds together with companies, so
547 US companies' 가치 (`vz`) were off by up to 3 points (mean 1.2). After it merges, the next publish ranks companies only in each market
(`validate_data.factor_fund`: `etf` true or `fund`, the 2.0 `isStockLike` rule): US companies' `vz` · `mz` · `lz` move by up to 3, Korean
`pz` · `mz` · `lz` by at most 1. Funds keep their scores (review S1 · S2: nothing may disappear from the old app's 성향 card or 기업분석
strip without a line), placed against their market's companies without joining the ranking (`fetch_data.fund_percentile`: the tied
companies' average rank when a company has the same value, else the companies below it, ÷ n × 100; 규모 · 가치 · 저변동 100 minus that);
they move by up to 3 (SPY `lz` 97 → 99, QQQ `vz` 77 → 79, 088980 unchanged). Expect the log lines `· 팩터 점수 (국내): 회사 주식 2,508종목 (우선주 62 포함)끼리 순위 …` and `· 팩터 점수 (미국): 회사 주식
767종목끼리 순위 … 펀드 33곳은 순위에 넣지 않고 회사 분포에 견줘 매김 (점수 있는 펀드 33)` and the new warning-only gate row
`팩터 점수: 회사끼리 순위 · 펀드는 회사 분포에 견줌 (다시 매겨 맞춰 봄 · 경고만)` as PASS `모두 같음 (…)` (the deploy gate on a file published before
it warns: about 2,000 cells differ). No screen text. **Answered by Jack 11-27 (answer 12) and built in #203 (paragraph "ETF and fund PBR" above):** a US fund's 가치 score
came from Yahoo's meaningless fund PBR (SOXX · TLT 100, used by the old app's 성향 card), and its PBR reached the old app's 종목 고르기 card
and 2.0's 두 종목 비교; both are now blank for every fund, with Jack's line. RUNBOOK § Factor scores.
**#182 (Korean price-history repair, Track 1 item 4), 2026-11-24 — built, switch OFF (switched on by #224 on Jack's yes of 2026-12-13: paragraph at the top of § 0):** `fetch_data.py` `KR_PX_REPAIRS` · `kr_px_repair`
rescale the bars before 13 old share events Naver never rescaled (12 of the 20 stocks in `krSeries.jump` on the 11-21 publish: 001465,
003060, 007460, 009310, 012170 ×2, 012210, 110790, 227420, 311060, 331660, 425040, 472850), each factor confirmed by two sources
(listed shares or the KRX 기준가, and Yahoo's split record). Repaired stocks leave `krSeries.jump`, so #128 stops blanking them. Every
run re-checks each entry against the downloaded series and skips it if Naver has rescaled it (never twice) or if it no longer fits.
`KR_PX_REPAIR_ON` is **False**: the numbers would be built on a history 뱁새 corrected, and the say-why line is not approved, so the run
only logs and records what it would repair (`krSeries.adj`, new warning-only gate row "국내 과거 주가 병합 보정 (krSeries.adj ·
경고만)"); nothing users see changes. **Waiting for Jack:** the two screen lines (drafts in the PR: share-count events, and 무상증자
ex-dates for 311060 · 425040 · 472850), then a screens PR shows them and flips the switch (a test pins it OFF). That PR needs a rollback
plan agreed with Jack: once ON, switching OFF re-hides all 12 at once and `PX_BAD_NEW_FAIL` (10) stops the publish (RUNBOOK). Still hidden either way: 007610, 107640, 121890, 206950, 210120, 229500, 250030 (real moves, transfer listings, one bad Naver
bar, one source only) and 304840 (Naver rescaled it on 11-23; it should drop out by itself). RUNBOOK "Repairing the broken histories".
**Track 2 audit, money display (#187, 2026-11-24; audit 1.2 · 1.5 · 1.6, minor):** app only, no new words. (1.2) 포트폴리오's held
row writes US fractional shares with up to 4 decimals (`pfview.qtyText`, as the records already did): 7.5주 / 0.4주 instead of "8주" /
"0주"; whole shares unchanged. (1.5) 연말에 확인할 숫자: an estimate under 1,000원 is shown to the 원 (`tax.js shownEstimate` /
`taxShown`), still in the approved "약" wording (estimates; v19.6 Part F): the dividend card "약 427원" for a 361원 dividend (was "약
0원"), the above line "세금은 약 361원이에요" (was 약 0원; a tax under 0.5원, a gain 1–2원 over the deduction, still reads 약 0원, which
is that tax to the 원); from 1,000원 up unchanged. `taxState` / `yearDivs` values unchanged. (1.6) 내 수익's date
line uses `usPxDate` when every held stock counted (in the data, priced, with 평균 단가 and rate) is a US stock, i.e. priced in dollars
(`pf.usdOf`, never `cls`: 379800 KODEX 미국S&P500 is cls "us" but a KRX listing in won) (after the 11-26 US
holiday: 11월 25일, as the tax screen's loss card); a Korean stock among them, or none held, keeps the Korean date; no `usPxDate` → no
date line, said in the console. Mixed Korean + US holdings keep the Korean date and, when the US date differs, show the approved
`app.usClose` ("미국 종목은 현지 기준 {md} 종가예요.") under the portfolio name, on 포트폴리오's condition (an approved line in a new
place; my decision under the rules, 2026-11-24, as is keeping 약 in the tax line and on the dividend card). Pre-existing bug fixed with it: 포트폴리오
decided "a US stock is held" by `cls` and showed `app.usClose` for a portfolio holding only 379800; now by `pf.usdOf`, as `usHeld`.
Same class, not fixed here: 홈 (`home2.jsx:405`, pinned word for word by `tests/test_v196a_approved.py::test_home_counts_only_shares_held`,
and `today.jsx:358`).
**Today's rate = the official close (#192, 2026-11-24; Track 2 audit 3.8, minor):** pipeline and gate; the only screen change is
one approved line on 데이터 출처. `data.json` `fx` is now `fxHist`'s last row (ECOS 15:30 close) and `fxDate` its date whenever the run read ECOS and
that row is not stale by the gate's holiday table (`validate_data.fx_close_floor`: at most one Korean business day behind the
expected day; 14 days outside the table) (`fetch_data.fx_official`; the US step builds the history first, `main` puts the same one
in `macro.json`, ECOS asked once a run). Before: Yahoo's bar, still open at 06:40, under a past date (11-21: 1,345.7 under 11-20,
close 1,336.2; 11-24: 1,340.7 under 11-23, close 1,345.9). Otherwise Yahoo as before, said in `fxSrc` (`src` yahoo, `why` noHist ·
kept · old · err) and a `!!` log line; an unfinished bar is dated the run's own day. On a Korean holiday the rate stays at the last
Seoul close with its date (추석 2025: 1.5% over 8 days). Gate: the existing 환율 이력 (fxHist) 10% row now also compares the last row
with `fxSrc.yahoo.fx` when `fx` is that row (same strength; files without `fxSrc` judged as before); new warning-only row "환율 출처
(fx · 경고만)": PASS when `fx` = the `fxHist` row of `fxDate`, warns on Yahoo, a gap over 2% to Yahoo, an unfinished value or a
stale ECOS date; expect WARN on the live site until the first publish after merge (the 11-24 file has no `fxSrc`), then PASS.
데이터 출처 (`src/info.jsx`, also 2.0's ☰ 데이터 출처) now lists "환율: 한국은행 경제통계시스템(ECOS)" (Jack, 2026-11-27) as a row
`한국은행 경제통계시스템(ECOS) · 환율`, and 환율 is out of the FinanceDataReader row (baepsae.html rebuilt; app.html unchanged).
RUNBOOK "Today's rate". Next in the queue unchanged (v19.3 Part L).

**Clean error text (#178, branch `claude/clean-error-text`, for 11-24; pipeline only, the gate unchanged):** the gate's frozen word row
("글자에 nan·None·null·undefined 없음") failed on text the pipeline wrote itself, so one caught error (`pxSrc.own.err`, `usSrc.own.err`),
one dropped own-check row (`ownDrop` reason "d null") or one record reason (`usForeign.cut` "financialCurrency None", a `d1Base.ex` name
"nan", the "마지막 확인 종가(None)" reason) stopped the whole publish (audits aud5 and #178 rounds 1–2, reproduced). Now our error and
reason text writes those words as "빈 값" and hides the DART / ECOS key values (in the run log too), URL query strings and key-like values
as "…", cut to 300 characters. A final `pub_sweep` before each write cleans our own record fields, skipping what the app reads
(`own.aged`, `splitsInfo.fixed`), capped at Jack's N: up to 5 per file cleaned with `!!` lines and counted in `ownDrop.sweep`; above 5
nothing changes and the word row fails as before. A Yahoo summary (`de`) or DART position (`pos`) with such a word is blanked and counted
in `ownDrop.srcText` (same cap; insider names are left to the gate). `splitsInfo.err` is log-only. Live data 11-20 (data branch, fetched
11-23): 0 matches before and after, all 190 gate rows unchanged. RUNBOOK "Our own text and the gate's word row".
**Split rounding (#184, 2026-11-24; Track 2 audit 1.1, serious but rare, and 1.4):** 47 of data.json's 150 splits have a ratio
that isn't a whole number (DD 1:3, UL 8:9, HON and AZN 1:2, AMCR 1:5, SNEX 3:2 …). Records dated before one broke when they didn't give
whole 1/10,000 shares (for 11 of the 47, one share already doesn't; for the rest, a 0.0001-share sale or a 금액으로 넣기 row):
`held.js` rounded each record on its own and `lots.js` didn't round, so the app's automatic save of the split was refused and
retried hundreds of times a second with "날짜·수량·가격을 다시 확인해 주세요" on every screen, a valid sale of the old shares was
refused, and a full sale left a sliver (a −5원 '손실' on the tax screen with nothing held). Now one count everywhere (`held.js`
`count()`, read by the ledger, the store's check, 팔고 빼기 and 금액으로 넣기 sales), position by position: a sale that takes either
the per-record count (what main showed) or the running exact total to exactly 0 closes the position, and the next record starts
from 0; an open position shows main's per-record count while it stays at or above 0; a reading that goes below 0 falls back to
the running count over the whole history, then main's. Records saved by main read as main read them. Records with no split or a whole-unit ratio count bit-identically to main (`tests/test_v2_split_round.py`, main's code
frozen in `tests/fixtures/count_before_split_round_511fd6f`). `app.jsx` stores a data.json split stock by stock, only when main's
count reads the records too, tries each once per visit and says "stored" once it is in the records. A 금액으로 넣은 holding sold
with a date before a split sells every share on that date's basis (it sold a fifth after AMCR's 1:5). **Don't plain-revert #184**
(RUNBOOK § Roll back): records only #184's count reads (a sale only it accepts, or any record saved for a stock whose earlier
records main reads only without the split, which then stores the split) set that portfolio aside on main's code until the fix
is back. No new Korean text.

**홈 오늘 counts only what was held (#177, 2026-11-24; audit 4.2; Jack 12-03: "ship now"; live once it merges and deploys):** the portfolio card's "오늘 {amount} ({pct})" applied the last close-to-close change to every share held now, so shares recorded on Sat 11-21 at the 11-20 close showed "오늘 −17만원 (−4.3%)" above "산 가격보다 0원 (0.0%)". Now (`src/v2/dayshare.js` `dayShare` · `dayParts` · `dayTotal`, over the open lots of `lots.js` `ledger`; in their own module since 12-03 so `tests/test_v2_split_round.py` can still bundle today's modules beside main's old `lots.js`): a 가진 종목 row (its date is a valuation close, not a purchase) and a 샀어요 record dated before `pxDate` count the whole d1; one dated on `pxDate` counts from its own price to the close; one dated after counts 0. The % = that amount ÷ (held shares at the previous close + cost of the shares bought on `pxDate`); shares bought after are in neither (round-1 review S1), and all bought after → 0원 (0.0%). Shares sold (on `pxDate` or after) are no longer held, so they are in neither the value nor 오늘 (their result is in 내 수익); the remaining shares keep each lot's share (moving average). Known limit: a buy and a sale of one stock on the same date carry no time of day; the ledger's buys-before-sales order decides. A holding with only shares held over the change takes exactly the old arithmetic (review S2: no rounding tie moves, e.g. 휴스틸 −3.95% stays "−3.9%"). Both kinds of portfolio: `home.js` `homeMoney` (가진 종목, via `dayMove`'s new `day`) and `track.js` `deckDayMove` (built; `deckDayChange(de)` without the deck is unchanged, and the HOME2-off `DeckStrip` passes the deck too). Unchanged: Korean only (a US holding still blanks 오늘), a row added by name (frozen) still blanks it, a stock without d1 (carried `pxd`, `d1Why`) still blanks it, no-trade stocks still use `ntD1`. A record that can't be placed blanks 오늘 with a console line naming the reason (`dayshare.DAY_WHY`). `home2.jsx` and `tracking.jsx` `signedWon` and `pfview.jsx`'s money line never write "+0원" (round-2 N1). The 포트폴리오 tab shows no portfolio-level 오늘 (only each stock's own d1). Jack 12-03 (answer 11): "ship now."; a reason line when the card's 오늘 differs from the rows (new wording) comes later. Tests: `tests/test_home_day_after.py` (new), `tests/smoke_v2.py` `scene_home_day_after` (390 · 1280; fails on the old build with "오늘 −5만원 (−1.6%)"). No new wording.

**CI checks the two PR rules (#175, 2026-11-23; Jack: "Automate the rules you missed"):** the last step of `ci.yml`'s `checks`
job runs `tools/pr_rules.py`, so the required `ci` check goes red when either rule is missed. Run it yourself before pushing:
`python tools/pr_rules.py --body-file BODY.md --base $(git merge-base origin/main HEAD) --head HEAD` (CI compares
with GitHub's merge commit, which this approximates). (1) A PR that changes what the site serves (deploy's
own file list `assemble_site.site_files`, `src/`, the build inputs incl. `build-styleguide.sh` and `deploy.yml`, the `tools/` files
they call and import, e.g. `build_tag.py` and `logos/logo_index.py`, and the three real-data screen checks with the `tests/`
helpers they import) needs `real_data_check.py` (with or without `--data`; it has no other mode), `smoke_launch.py --data` and
`smoke_app.py --data` in its description, each with an all-pass `N / N` and no non-passing `N / M` in the same sentence or table
cell after any check name (HTML comments are not read), and the data's date (a real YYYY-MM-DD, today KST or up to 14 days
before) on a result line or up to 3 non-blank lines above the first one (table `|---|` lines don't count). Example line:
`- Real data (data branch copy, pxDate 2026-11-20): real_data_check.py --data 3 / 3 · smoke_launch.py --data 14 / 14 ·
smoke_app.py --data 171 / 171`. (2) A PR that changes `src/`, anything under rule 1, or the pipeline (`fetch_data.py`,
`validate_data.py`, `already_published.py`, `watchdog.py`, `requirements*.txt`, `data/`, `tests/fonts/install.sh`, the
update-data / deploy / watchdog / logo-dev workflows and the `tools/` files they call, `tools/logos/`, `push_logos_branch.sh`,
`ci.yml` and `pr_rules.py`) needs this § 0 changed beyond whitespace. Files are classified in both the PR's tree and `main`'s, so
deleting a helper still counts. It compares the PR's merge commit with its first parent (the PR's own changes only) and stops if
HEAD isn't GitHub's merge commit for the PR. The description is the one in the event that started the run (CI holds no token,
`tests/test_screen_check.py`): after editing only the description, push the next commit — a re-run still sees the old one. A
push or manual run on a branch fails on purpose (its green would cover the PR's red); only `main` passes without a PR. Anything it
can't read (event file, git) fails with a message. Replayed on past merges it flags #170, #171 and #172 (the misses of 11-22) and
passes #173.

**#181 (non-dollar filers from company totals), 2026-11-24, switch-on built 2026-11-27, switched ON 2026-12-03 with Jack's line (live
from the first publish after the merge):** Jack's 11-13 "Next, within days" for the `fcur` companies (38: the 27 plus 11 of the 11-14 additions). The daily run computes
PER = market value ÷ TTM net income and PBR = market value ÷ latest-quarter common equity (Yahoo statements, both converted at the Yahoo
hourly rate at the US close, confirmed within 2% by ECOS's next Korean-morning row) and checks Yahoo's yield against dividends actually
paid (published: Yahoo's figure, within 10%), writing everything to data.json `usFcurTot` with a reason for every blank; a warning-only
gate row names disagreements once. Jack, 11-27: "#181: yes" (the #114 gate row, three tests and the app) and "Sony case: PER stays blank
with "자료의 숫자가 회사 전체 재무제표와 맞지 않아서 비워 두었어요."". Built on the branch: the #114 row accepts, only with the switch on,
numbers exactly equal to the record (`validate_data.us_fcur_tot_ok`, plus `vz` from an accepted PBR); `tests/test_us_fcur.py`'s three
tests now cover the switch on too; the pipeline marks restored fields (`fcurTot`) and Sony-type PERs (`fcurNi`, any `niUnconfirmed`:
Sony, Unilever); 2.0 handles each number on its own (`src/v2/fcur.js` `fcurBlankOf`): converted PER · PBR with the converted line once
per section in the #114 places, Sony's PER "–" with `co.fcurNi`, other blanks with #114's line; 예전 뱁새 keeps #114's "–"
(`src/repair.js` `fcurTotStrip`). Review round 1 of the switch-on (11-28, Opus + Fable): blocker fixed — the totals step now uses #176's split factor (a 4:1 split had left PER and PBR at a quarter, unnoticed); the switched-on gate row checks more (date, stale closes, currency, inputs, recomputed PER/PBR, market value = `cap`); FX on early-close days uses the 13:00 bar; Futu and H World checked against their filings. Round 2 (11-28, Fable): blocker fixed — with the switch on, a day without a confirmed rate (ECOS down, no FX bar, statements missing, `mc`/`cap` off, unknown currency) would have failed the whole publish because the gate asked rate, `mc` and `cap` of the yield too; now only PER/PBR marks need them (the yield keeps every other check). Also: ranges checked on the rounded value with the gate's own bounds (edge cases blank as `range`), an unknown split ratio (`sp_left`, splits unreadable) blanks as `split` with a loud count line, the list for Jack corrected (SAN, VOD, BZ get their yield back). Round 3 (11-28, Fable): no blocker, so the rounds stop; fixed: error texts in the record go through `pub_err` and `usFcurTot` is swept (one "KeyError: None …" could have stopped every publish, switch off too); a missing split column or a dropped split event after the details' anchor day also blanks as `split`; the step checks what it publishes with the gate's own `us_fcur_tot_ok` first (`selfChk`). Lists (종목 순위 가치, 주의할 점) show a converted PBR without the line, added to Jack's question. **Switched on 2026-12-03:** Jack approved the converted line (answer 6, verbatim): "재무제표가 {통화} 기준이라 {날짜} 환율을 적용해 미국
달러로 바꿔 계산했어요." ("미국 달러", so it can't be confused with 대만·홍콩·캐나다 달러). It is `co.fcurTot` ("…{currency}…{md}…",
e.g. "재무제표가 대만 달러 기준이라 12월 2일 환율을 적용해 미국 달러로 바꿔 계산했어요.") and `US_FCUR_TOT_ON = True`, in the same commit;
two tests pin the shipped pair (both on, the line exactly Jack's). The switch-on's test edits (the 8 in the #181 test files that pinned the old "off": the off
path now set explicitly, the shipped state tested both ways; the #181 gate rows say "스위치 켬 / 끔", not "켜짐", so the deploy
gate's Daum data-deploy test, whose bare "켜짐" check would have met them, stays exactly as it was) are listed in the PR under 안전 규칙 변경. Files published
before the merge carry no `usFcurTot` (made without this step), so the screens change from the first publish after it: what that
publish should show is in the RUNBOOK ("First publish after switching on"). Still to do before the merge: the switch-on's fresh-eyes
review and a `dry_run` on the branch. Open: the lists (종목 순위 가치, 주의할 점) show a converted PBR without the line; the relayed
answer gives the line's words only, so they stay as built.
Sample against SEC filings (11-25 close): Yahoo's totals equal the companies' own (13 of 14 to 0%), our method on their own totals
matches their per-share figures within 3% for most (Toyota −10%: buyback; Alibaba +7%: share count, not verified), Enbridge (quarterly
10-Qs) equal to the million. RUNBOOK "US companies not reporting in dollars: PER · PBR · yield from company totals".
**US minimum sizes (#185, 2026-11-24; Jack 11-13: "v19.5b's US minimum sizes (25억원 of quarterly revenue, 100억원 of equity, at
the day's rate) need a small data PR first"):**
- **Data:** the daily run adds, for each US company with statements in dollars, the latest quarter's revenue and common equity
  in whole dollars with their quarter-end dates (`qrev` · `qrevD` · `qeq` · `qeqD`), plus a `usSize` record. Non-dollar filers
  stay blank.
- **When it runs:** last in `main()`, inside `ph.run("미국 회사 크기")`, after every Yahoo request the publish depends on and
  after data · corp · macro.json are written; data.json is then written again with the fields.
- **How it fetches:** one Yahoo request per company, at most 300 per run, 180 s, stopping at the first 429.
  - Order: nothing cached or failed, largest first; then entries older than 7 days; then companies with 3 failed tries, once a
    week.
  - 3 empty answers in a row stop it too, but only counting companies that had not failed before, so always-empty companies
    can't stall it.
  - The cache (`.dart-cache/us-size-v1.json.gz`) is complete after three runs (300 · 300 · 128), then refreshes in weekly lumps.
- **`usSize.pending`:** companies still to learn — nothing cached, or no answer yet with fewer than 3 tries; a refused new
  listing counts.
- **App:** 2.0 applies the US 수익성 minimum and its approved line "· 자본 100억원 이상" only when `pending` is 0. The first two
  publishes after the merge (pending 428, then 128) look like today; the third switches it on.
- **Review decision of 11-24** (Fable S3; the build session decided, Jack is told and can reverse it): when on, a company leaves the
  US list if its equity is known and under 100억원 at `fx`, or unknown. Unknown means another currency, unknown currency,
  half-yearly, a quarter over 200 days old, or 3 failed tries. This matches the Korean list's rule under the same line. The
  console names every company dropped, with its reason.
- **On 11-20's data with a full cache:** 707 → 664.
  - 6 leave for negative equity: Gartner #2, Halozyme #6, Las Vegas Sands #8, DaVita, Coca-Cola Consolidated, FDXF.
  - 37 leave as other-currency filers: Ascendis #16, ASML, NVO, TSM …
  - Follow-up: #181's non-dollar company totals could give those `qeq` in dollars.
- **US 성장 minimum** (`qrev × fx` ≥ 25억원): built OFF here; Jack approved its line "분기 매출 25억원 이상" (`rank.p.floorGrowthUs`)
  on 2026-12-13 and the switch-on PR (#236, branch `claude/us-growth-min`) turns `ranks.US_MIN_GROWTH_ON` on.
- **Expect in the first publish's log:** `미국 회사 크기 … 달러 약 728곳 (보관본에 있음 300) … 요청 300`, the `wait` lines,
  `usSize.pending): 아직 차례가 남은 달러 회사 428곳`, `⏱ 미국 회사 크기`, and the warning-only gate row
  `미국 회사 크기 (qrev · qeq · 경고만)` passing.
- **Expect in the third publish's log:** `pending): 0`. That publish is the first with the minimum on screen.
- RUNBOOK "US company sizes for 종목 순위".
**#183 (소액주주 yield for 차등배당 payers), 2026-11-24 — data on, screens off until Jack approves two lines:** Jack 11-19 Q6 ("labelled
as the 소액주주 rate"), 11-23 Track 1 item 4. Of the payers hidden as `data` / `div` (dvLine 3; **16** on the 11-21 publish), the daily run
reads each December-year-end 사업보고서's "배당에 관한 사항" once (cached, ≤ 30 reports a run, 2 DART calls each; about 32 calls on the first
run) and keeps the table's own dividend per share as `dpsSmall` (+ `dytSmall` at today's close, data.json and corp.json, record `divSmall`
with the sentence relied on, `q`) only when one sentence or note says 차등배당 (not negated, no earlier year) and ties exactly that figure
to the 소액주주 / 기타주주 / 일반주주, and today's share count is on that year-end basis (rules tightened after round 1 of the review: both
reviewers fooled the first parser with crafted notes; all of them are tests now). Read by hand on 11-23 (10 read-only DART calls):
교보증권 550원 and TPC로보틱스 10원 qualify; 엘앤씨바이오 and 블랙야크아이앤씨 say nothing of 차등배당. **The other 12 candidates have not been
read by anyone, so the first run may publish more; before the switch PR, read each `divSmall.on` company's `q` against its filing.**
남성 and 대동기어, named as examples in the 11-23 brief, are not differential (those were Jack's 11-19 Q4 and Q5 on other topics).
`dps` · `dyt` · `dz` · `dvLine` unchanged: the dividend ranking keeps `dyt`. New gate row "소액주주 배당수익률 (… · 경고만)" (never fails;
warns when a company joins that the previous publish lacked, listing its sentence). Expect in the first publish after it: the log line
`소액주주 배당(차등배당 · dpsSmall · dytSmall)` with one "근거" line per company published (교보증권 and TPC로보틱스 at least, unless their
basis check stops them) and that row WARN once, "새로 실은 회사". 예전 뱁새 gets no label (round 1: its yield is the report's own, never
checked to be the 소액주주 rate). **Approved and switched on 12-03** (answer 7): the label "소액주주 기준" and the line "이 회사는 소액주주에게
배당을 더 줘요(차등배당). 소액주주가 받는 1주당 배당금으로 계산했어요." (`src/v2/smallcfg.js` + `C.co.div.smallBasis` · `smallLine`). Whether 관심 종목 conditions
should use the 소액주주 yield: Jack 11-27, answer 14, yes, labelled (built behind the switch, paragraph above). RUNBOOK "소액주주 yield
for differential dividends".
**#176 (US details after a stock split; audit 2026-11-23, SNDK 8:1 on 11-20):** after it merges, the daily run's US details step
puts a Yahoo details copy (cached up to 3 days, 14 when Yahoo refuses) taken before a split on today's share count: today's price ×
the split ratios ÷ the copy's price, for PER, PBR, 시가총액, 배당수익률 and 거래대금 (`fetch_data.us_info_split_view`; splits from today's
download, the previous publish's `splits` and `SPLIT_OVERRIDES`, up to today KST; a split dated after `usPxDate` counts only if Yahoo's
series already shows it). Such a copy is not fetched again just for the split: a normal refresh compares Yahoo's fresh numbers with
copy × ratio: when PER, PBR or volume look pre-split (within 1.25× of the copy without the ratio, at least 1.5× from copy × ratio) while
시가총액 agrees, it keeps the copy (`diff`: Yahoo's per-share numbers can still be pre-split); when 시가총액 itself looks pre-split, the
ratio was wrong and the fresh details win (`unfit`). Every multiplied copy is logged `!!` and warned (`fit`). It does
fetch again when the ratio can't be trusted (`odd`) and when a copy's price moved more than 2× with no split known (`jump`, a split
Yahoo reported late). Every path that can leave a number off by the ratio goes into `data.json usSrc.split` (only when there is
something to say) and the new warning-only gate row `미국 분할 뒤 상세 숫자 (PBR ↔ PER × ROE · usSrc.split · 경고만)` names it, along
with any US company split in the last 30 days whose PBR disagrees with PER × ROE beyond √ratio (at least 1.5). **SNDK itself stays
wrong until Yahoo corrects it:** its 11-21 PBR 0.63 (really about 5, so 가치 99) came from a fresh Yahoo fetch after the split, with no
older copy to compare, so this change does not fix it; the gate row names SNDK on every publish until then (expected, not a failure).
Blanking such a number on screen needs a new say-why line, so it is Jack's call (not asked yet). RUNBOOK § US stock splits.

**#172 (published closes), 2026-11-22:** in a week with days lacking a final KRX list, the daily run reads our earlier publishes
from the `data` branch (throw-away partial clone, no token, https, minimal env, 180 s total, process-group kill, gc off) and
confirms each Korean `c1w` day by day against KRX's base; a day with no publish is pinned by the next day's published `d1`;
no-trade rows confirm links only; rolled-back publishes are skipped; a published close that disagrees with a final list blanks
(`pubDiff`). Naver only for stocks we didn't publish (`c1wv` "nv", footnoted on the card). Stocks missing from the publish of the day before the
price date stay blank (`pxLink`: Naver may lag on the newest day). Dry run 45029231034 (week 11-16): 2,405 / 2,474 (2,363 exact,
42 Naver). RUNBOOK §이번 주 정리.

**#171 (이번 주 정리 card), 2026-11-22:** `src/v2/weekly.js` / `weekly.jsx` / `weekcfg.js` (`WEEKLY_ON` true, `WEEK_NV` "note").
Final when no KR or US trading day remains after pxDate / usPxDate up to Sunday and the publish (KST) is after pxDate (covers
Friday-holiday weeks, which get no Saturday publish); hidden on late data; US at ECOS `fxHist` at both ends. Left-out stocks are
named with Jack's lines; more than 5 Naver-checked stocks fall back to "out" until `nvNoteMore` is approved.

**#170 (v19.6e data), 2026-11-22:** `c1w` per stock (actual close before the week, price-only in both markets: US ex-dividend
weeks undone), `wkFrom` / `usWkFrom`, `c1wSrc`, `c1wv`; blank wherever a weekly move could be wrong; warn-only gate row
`이번 주 시작 종가 (c1w · wkFrom · usWkFrom · 경고만)`.


**#169 (US new tickers wait), 2026-11-22:** Jack (verbatim): "2. No relaxation. Instead, a stock newly added to the S&P (or NASDAQ) list joins our list only once it has a confirmed close; until then it isn't added. Nobody can hold it in the app before it joins, so nothing is lost, and the check stays as it is." A US ticker that is in neither the previous publish's US rows nor its `usSrc.own.aged`, and has no Yahoo close for the US date, is left out of today's file (`fetch_data.us_new_wait_step`, log `!! 새로 들어온 미국 종목 …`, `data.json usSrc.newWait`, reason in `usExtraMissing` / `usListSym`) and joins on the first run with a confirmed close; tickers the previous publish left out on purpose (`usLeftOut`) and a run without a previous publish keep today's behaviour. No existing gate row changed (`미국 d1 채움` N = 5 stays); a new warning-only row `미국 새 종목 확인 종가 기다림 (usSrc.newWait · 경고만)` names waiting tickers (and those waiting two publishes or more) and never fails. Closes the 11-21 risk (trial run 44849045557: 796 carried + LGND, MKTX, SNDK, VRNS missing; 6+ new tickers on a full Yahoo blank would have stopped the whole publish). RUNBOOK "US stocks at their last confirmed close" → "New tickers wait for a confirmed close".

**v19.6b screens (#168, merged 2026-11-22; the held parts are switched on by branch `claude/v19.6b-switch-on`):** Part B.2 on #145's data: the 오늘 볼 것 page
(`#home/today`, `src/v2/todaylook.jsx`; pure rules in `src/v2/look.js`) and 홈's new compact rows (home2.jsx `Look`, today.jsx
`WatchLook` on a first visit). Cards in Part B's order: 확인 필요 (held stocks' 유상증자 · CB · BW decisions filed in the last 30 days;
확인했어요 writes the new store part `seen`, matched by stock, kind and numbers on the same filing or board date, so a correction with
other numbers shows again; marks older than 120 days pruned on the next mark), 관심 종목 조건, 국민연금 (7 days, one decimal),
다가오는 일정 (US `ed` · `xd`, today to +7 days, 5 rows). 지분 변동 cards (held + watched, 7 days, |q| × today's close ≥ 1억원)
were built off; **switched on** (branch `claude/v19.6b-switch-on`; Jack's "1–5: all yes" of 11-22 and his 11-23 answers): `look.js` `ROLE_OF` reads
`role` (the only read #145's role test allows), titles 임원 / 주요주주 / `look.insBoth` "임원·주요주주 지분 변동" (both or blank), no card
for a stock shown at its last confirmed close (`pxd`), amounts with one decimal under 10억원 (`look.insiderWon`; other screens keep
`cofmt.bigWon`), and 공시 보기 on every 확인 필요 card (`routes.dartFilingUrl`, new tab, noopener; the DART-link test allows this one
place besides the 공시 tab). 홈 now
loads disc.json when a Korean stock is held or watched. Still left out and named in the console until the design chat words them:
cards for 유무상증자 (`bonus`), 기타주식 (`cls` other) and two-class (`n2` · `p2`) rows and rights issues by other methods; #145's open
question 3 (old decisions corrected recently), answered by Jack on 11-22 (keep them off): a correction filed 30 or more days after its
board date, or one with no readable board date, is left out and named in the console (`look.js` `OLD_CORRECTIONS` false; 48 of
the 116 rows of the last 30 days on the 11-21 file, e.g. MSDI's 2026-05-12 decision filed again on 11-20).

**#162 (hand-added US stocks), 2026-11-21:** Jack's 11-21 answer 2 ("Yes, warn."), applied under his standing rule for checks on our own processing (11-19; N = 5, 11-20). A hand-added US stock (`EXTRA_US`, 67) that Yahoo doesn't send already only warned: the run writes a reason for every one it leaves out (`us_extra_missing`), and #149's drop step never drops them. What changes is only a hand-added stock missing from data.json with no reason in `usExtraMissing` (our own code losing it after `fetch_us`; no such path today): 1 to 5 now warn, named ("이유 없이 빠짐 n: …"); more than 5 still fail (`US_EXTRA_QUIET_MAX`, new; the 11 publishes with the record, 11-14 to 11-20, had 0). Still failing as before: a listed row with no price (or not a US stock row) and no reason, and a reason that is not text. RUNBOOK "US stocks added by hand (EXTRA_US)".

**Merged 2026-11-21:** **#154** (CLAUDE.md "decide, then report": Jack's rule of 11-20 with his 11-21 tweaks).

**#164 (deploy Daum refusal), 2026-11-21:** Jack's answer 3 ("3. Yes."): on code deploys only (own switch `BAEPSAE_DAUM_REFUSE_SKIP`, 1 on push and by hand, 0 on the deploy after a data publish; needs #157's limit too), when Daum refuses outright (HTTP 401/403/451, or three tries all refused/reset/far-end TLS cut or alert/429, for every stock settled so far, all 7 must-haves included, at least 21 of them), the deploy's Daum spot check stops and "pxDate 최종본 여부" turns WARN; the deploy continues on the other checks. Watchdog, daily publish gate and the deploy after a data publish unchanged; partial refusal, a must-have Daum answers with no close, and wrong closes fail as before. Still blocks code deploys: a fast 5xx outage, a non-JSON block page, a DNS failure, our own client's TLS failure (RUNBOOK, "Deploy gate: Daum spot-check time limit and refusal").
**Open 2026-11-21: #163** (Korean `d1` on the first volunteer-final day after backup days). Dry run 44783218618 (02:33 KST) failed
"필수 종목 d1": the volunteer list had a final 11-20 file but its 11-17/18/19 files were intraday (11-19 last commit 14:52, CSAT
close 16:30), so every Korean `d1` was blank and nothing would publish (main had the same code: the 11-21 morning runs would fail
too; the site stays on 11-19 data, dated). Fix: on a day with no usable previous-day file, `d1` comes from KRX's base price in
today's final file (Close − Changes) only where it equals, to the won, the previous publish's close for that day (its pxDate must
be the previous trading day; carried `pxd` and no-trade rows do not count); other stocks stay blank with the reason in the log and
data.json `d1Base`. Real 11-20 files: 2,371 / 2,500 confirmed, 0 differ, all must-haves get `d1`. RUNBOOK "Backup days and the
first volunteer-final day after them".

**Merged 2026-11-20:** #151 (second-source time limit, below), #146 (KR industry words from DART, below), **#152** (the Deploy and Watchdog logs print as they go, `PYTHONUNBUFFERED`; a deploy hung 19 minutes in the live gate at 09:03 with no output, cancelled, site unaffected), **#155** (v19.7b: 내 기준으로 찾기 and 두 종목 비교; live-checked 16:0x KST), **#156** (예전 뱁새: a US close-date line in the data box, shown only when the US date differs from the Korean one), **#149** (Jack's standing rule for the #139/#142 own-processing checks: more than 5 bad rows in one run stop the publish, fewer are dropped and named; a missing BF-B now warns), **#157** (the deploy's Daum spot check stops after 10 minutes with a loud warning and the deploy goes on; deploy only, the watchdog still checks every price; first deploy 206/206 in 44 s), **#145** (v19.6b data half: `disc.json` `issue` for 유상증자 · CB · BW decisions, insider `role`, US `ed` · `xd`; four own-processing checks under the standing rule; no screens yet; the first publish after it warns once on the 주요사항 공시 row while ~75 lookups wait), **#158** (KONEX closes from Yahoo .KQ × Naver, published only when the two agree to the won and Naver's price on the last final day still matches KRX's final file). Each merge: deploy green and live-checked (삼성전자, 현대차, every tab, both apps, 0 page errors).

**Jack, 2026-11-21 (~01:20 KST), verbatim:** "Hold v19.4 accounts and v19.6g until Jack says otherwise (lowest priority; v19.6h waits with v19.4). Queue: v19.7b, v19.6b screens, v19.6e, v19.3 Part L. Answers: 1. Yes to #154, with two tweaks: * New scenes in the pre-publish screen checks need no yes only if they don't depend on specific stocks or a particular day's data (the 두산밥캣 lesson). Otherwise they're category 2. * Anything that uses Jack's personal accounts or signs him up for something never goes ahead on the 12-hour rule. 2. Yes, warn. 3. Yes. 4. Not all-or-nothing. Leave that one stock out with the approved line ("며칠째 종가를 확인하지 못해서 이 종목은 잠시 빼 두었어요.") and check the rest. 5. (c), with no new timer for Jack. KRX's final file has been stuck since 11-16, so treat Daum × Yahoo as the normal path. Publish at 06:40 with what's confirmed (carries with their date line). Later runs update that day's data when more closes are confirmed. Hold only if confirmed coverage is below a floor; set it from last week's 06:40 coverage and show the number in the PR. 6. Yes, with a cap. If more than about half of US stocks would carry, the US side shows one line: "미국 종목은 오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요." Set the exact cap from history. 7. Yes. 8. Yes as written for up to 5 names plus "외 n종목"; above the Q6 cap, the market-wide line instead. Also: send the design chat the say-why audit file and the 10 dark-mode screenshots in your next update."
- What the numbers refer to (questions sent 11-21 01:12 KST): 1 = this rule's added lines (#154); 2 = the 67 hand-added US stocks (EXTRA_US) warn instead of stopping; 3 = skip the deploy's Daum check when Daum refuses outright (code deploys only); 4 = the late-data check with a carried close over 5 trading days; 5 = the backup-day early hold (#161); 6 = US carry's two frozen rows (98% d1, AAPL/MSFT/NVDA); 7 = the test edits in #160, US carry and #161; 8 = the shortened carried-stocks line.
- Order now: v19.7b (done, #155), v19.6b screens, v19.6e, v19.3 Part L. **On hold until Jack says otherwise:** v19.4 accounts, v19.6g, v19.6h (lowest priority).

**Jack, 2026-11-20 (~13:40 KST), verbatim answers:** "1. Yes to “more than 5 rows” as the default for the standing rule. Brown-Forman B: no, it becomes a warning; one stock missing from a source never holds the publish. 2. a) Yes. After 5 trading days, show "며칠째 종가를 확인하지 못해서 이 종목은 잠시 빼 두었어요." instead of "데이터를 찾지 못했어요". b) Yes. c) Yes. d) Yes to the first. Second: drop a carry with a broken date and warn; block only above 5. e) Yes. f) Yes. 3. Yes. 4. Yes. 5. Yes. 6. Yes, but “left out” means carried with its own date and the line, like any other unconfirmed close. 7. Yes. Comment-only test edits never need asking. 8. a) Yes. b) Yes. c) Yes. 9. No, agreed. 10. Yes to 10 minutes, but a timeout skips the Daum spot-check with a loud warning; the deploy continues on the other checks. An outside site must never block a code fix."
- Also (verbatim): "US stocks carry like Korean ones. A US stock with no close from Yahoo carries its last confirmed close with its own date and the same line. Block only if many are missing (set the number from history), so a Yahoo gap never stops the Korean data again."
- Also (verbatim): "Order after these merge: v19.7b, then v19.6b screens, v19.6e and v19.3 Part L."
- What the numbers refer to: 1 = #149 / #145 standing-rule N and the BF-B row; 2 = the last-confirmed-close change (a 5-trading-day limit, b list line "{names}: 오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요.", c English "We couldn't confirm today's close, so this shows the {date} close.", d gate changes, e the screen-test edit, f the late-data check capped at 5 trading days in total); 3 = 25 power-equipment makers (KSIC 281) → 전기전자 in the old app; 4 = v19.7b keeps the raise choice on screen; 5 = backup days: before 08:00 KST publish only at ≥97% of the last publish's confirmed count; 6 = KONEX normal-day mismatch → carry; 7 = KONEX test comment; 8 = old-app US date line ("US stocks: priced at the {md} close (US time)."); 9 = no older-publish look-back; 10 = a 10-minute limit on the deploy's Daum spot check.

**Open, 2026-11-20 (evening):** #159 (last confirmed close for Korean stocks, all of Jack's 11-20 answers; dry run passed) merges after the 11-21 06:40 publish, the first with #145, #149 and #158, is live and checked. Built and in review: US carry (Jack's "also"; on top of #159), the power-equipment move (old app, KSIC 281/283/284/289 makers → 전자·전기장비), the backup-day early-publish hold (waits for Jack's timing answer: GitHub's scheduled morning runs start late, 08:53–11:06 on the last five weekdays). Then v19.6b screens, v19.6e, v19.3 Part L.

**Old-app English carry lines (#166), 2026-11-22 (Jack: "Yes, with "these show" when several stocks are listed"):** the old app's English lists for stocks at their last confirmed close follow the Korean rules of #159/#165: "{codes}: we couldn't confirm today's close, so these show the {date} close." ("this shows" for one stock); English 종목 고르기 cuts to five names "… and {n} more: …" and, above the US cap, "US stocks: we couldn't confirm today's close, so these show the {date} close."; the single-stock card sentence is unchanged. App only.

**US carry (#165), 2026-11-20 (Jack: "US stocks carry like Korean ones … so a Yahoo gap never stops the Korean data again"):** a US stock with no Yahoo close for the US date is published at its last confirmed close from the previous publish (`pxc`, its own `pxd`, Jack's line in both apps), up to 5 NYSE trading days, then left out with the aged line (`usSrc.own.aged`). A second publish with the same US date keeps that publish's close and change. The gate's `미국 d1 채움` fails only above 5 US stocks with no close and no carry; carried stocks only warn. RUNBOOK "US stocks at their last confirmed close".

**Live, 2026-11-19 07:13 KST:** the first publish with #137 (pxDate 11-18, Korean closes from Daum × Yahoo) passed the gate and is live; checked on the site. **#139** (US share-class tickers: Brown-Forman B joins the US list) is merging next, then one publish of its own. Remaining order: the dividend follow-up, v19.7b, v19.6f, v19.6c, v19.6b data.

**v19.6f (#140), 2026-11-19:** 연말에 확인할 숫자 merges (Nov 1–Dec 31, TAX_YEAR 2026 lock; Jack's M1–M5 lines). Next in the queue: the dividend follow-up, v19.7b (waits on Jack's question 8), v19.6c (question 1), v19.6b data.

**#142 (dividend follow-up), 2026-11-19:** exact bonus ratios with the three guards (Jack's yes, a loosening recorded in the PR), the rights / data / missing-data lines (dvLine 2 · 3 · 4). One publish of its own after the merge. Next: the DART company-record industry mapping for new listings (Jack, 11-19), then v19.7b, v19.6c, v19.6b data, the late-data check.

**Jack, 2026-11-19 (~09:30 KST), verbatim answers:** "1. Yes: "주가 {x}원 이하", "주가 ${x} 이하", "PBR {x}배 이하". 2. Yes. 3. Don't hide it; use "{date} 종가 기준으로는 할 일이 없어요." while the check runs on an old close. 4. Yes. 5. Yes, both lines. 6. Yes, with one nuance: in an emergency, use only already-approved wording, and ask about new wording after the fix is live. 7. a) Include 유무상증자, marked as such. b) Same-class basis: new shares against existing shares of the same kind (20.58% for 육일씨엔에쓰). c) "임원·주요주주". d) Yes. 8. a) Yes. b) Keep the 10% line, but replace "더 올릴 수 없어요" with "이 포트폴리오는 한 종목 최대 비중이 {x}%예요." The next screen offers raising it."
- Also (verbatim): "146 new listings without an industry: move the DART company-record industry mapping up, right after the dividend follow-up." and "For KONEX, find a second source to check Daum against."
- The 06:40 KST run (Tue–Sat KST, Mon–Fri UTC) is Jack's outside timer: a workflow_dispatch from his account at 21:40 UTC, every such day since 11-04.
- On second-source days, a Korean stock without a confirmed close is shown at its last confirmed close from the previous publish, with its own date (`pxd`) and Jack's line (#159, see below); a stock with nothing to carry, or past 5 KRX trading days, is left out ("이 종목의 데이터를 찾지 못했어요." / "며칠째 종가를 확인하지 못해서 이 종목은 잠시 빼 두었어요."). Never an old price under today's date.

**#143 (v19.6c 관심 종목), 2026-11-19:** watch list with 이하/이상 conditions (Jack's 11-19 lines), 홈 rows, the side key `baepsae2.v1.watch`. App only.

**#145 (v19.6b data), 2026-11-19:** 오늘 볼 것 data (issue section, insider role, US ed/xd); first publish leaves ~75 pairs pend (gate warns) until the second run. Cards (B.2) next; B.2 must handle `bonus` and `cls`/`n2`/`p2` rows and question 3 (old decisions corrected recently). Its four own-processing checks follow Jack's standing rule (11-19): bad rows are dropped or blanked before writing, recorded in `ownDrop` (issueShape · issueBd · insiderRole in disc.json, usDates in data.json), and the gate fails only above N = 5 or when a remaining value would show a wrong number.
**#146 (KR industry words from DART), 2026-11-19:** reworked per Jack's 17:45 answers. DART industry codes fill a common stock's words only when the code maps cleanly to our existing groups (`data/ksic_map_kr.csv`, 110 / 234 codes ok; `indSrc.mapSha` records the rule version: names, table and pairings); preferred shares copy the common's words, sector and 2.0 group but stay out of old-app peers and medians; standing rule for the gate row (pipeline reverts bad fills, records `ownDrop.indFill`, gate fails above `IND_FILL_MAX` = 5 or on a remaining wrong-group value); 데이터 출처 credit line.

**#144 (late-data check), 2026-11-19:** when data is late the portfolio check runs on the last official close for up to 5 trading days (from the close date), dated "{date} 종가로 점검했어요"; nothing labelled 오늘 on an old close; "{date} 종가 기준으로는 할 일이 없어요." (Jack, 11-19).

**#147 (watchdog retry), 2026-11-19:** the Watchdog asks the site once more, 20 s later, after a 5xx before raising an alarm (Jack, 11-19, Q10); once a retry has failed, later 5xx answers fail at once (30-minute job limit). Log and run summary: "5xx 다시 물음". No gate or threshold change.

**#148 (왜 움직였나 US date), 2026-11-19:** a US stock's close on 왜 움직였나 is never labelled with the Korean date (no usPxDate → no date, said in the console), and the late-data date line follows the stock's own market (cofmt.lineDate; review of #144). Open: 예전 뱁새 "가격은 {md} 공식 종가예요." labels US holdings with the Korean date (needs Jack's wording decision).

**#159 (Korean last confirmed close), 2026-11-21:** on backup-price days a Korean stock whose close the two sources could not confirm is shown at its last confirmed close from the previous publish, with its own date (`pxd`) and Jack's line "오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요." (lists: "{names}: …"; old app English "We couldn't confirm today's close, so this shows the {date} close."), for at most 5 KRX trading days; after that it is left out with "며칠째 종가를 확인하지 못해서 이 종목은 잠시 빼 두었어요." (`pxSrc.own.aged`). KONEX stocks #158 confirmed are never carried. Gate: only clean carries are exempt from the pxDate price rows; the "국내 종목 수" rows count only stocks priced at pxDate; more than 5 carries dropped by one check in a run fail. Late data (#144, Jack 11-20 f and 11-21 answer 4): a carried stock whose own close is more than 5 trading days old in total is left out of that day's check with the same aged line; every other stock and portfolio is still checked. RUNBOOK "Korean stocks at their last confirmed close".

**#158 (KONEX two sources), 2026-11-20:** Jack's 11-19 answer 5 ("Naver for KONEX only, always with Yahoo, published only when they agree to the won; daily KONEX checking too"; CLAUDE.md Naver line updated to say exactly that). Second-source days: KONEX closes from Yahoo `.KQ` × Naver daily close, confirmed only when equal to the won (live check 11-20: 87–93 of 107 a day, every one equal to the KRX final file; the 11 KONEX stocks Yahoo lacks, e.g. 본시스템즈, always drop out), and only those a normal day would publish go in (market cap ≥ the 2,500th in the last final list: 23 of 91 on 11-19), so the "국내 종목 수" floor protects as before (review M1); those ~23 displace about as many of the smallest KOSPI/KOSDAQ stocks near the cut-off, as on a normal day. Anchor check (second review M1): a KONEX close counts only if Naver's close on the last final day (px0) also equals that final file's official close, so a split or 무상증자 after px0 that both sources have already back-adjusted can't be published as the day's close (left out loudly, `pxSrc.fb.knx.adj` / `noAnchor`, gate WARN). Volunteer-file days: every published KONEX close checked against Naver (107/107 on 11-10 … 11-16), WARN only. New WARN row "코넥스 종가 두 출처 (경고만)"; `pxSrc.knx`, `pxSrc.fb.knx`; `pxSrc.fb.conf` now includes the KONEX stocks put into the file. KOSPI/KOSDAQ prices, sources and checks unchanged; Naver never used for them. Open for Jack: what to do on a volunteer-day mismatch (drop the stock / stop the publish / warn only); whether the gate should re-fetch a KONEX sample itself on backup days. (The stale comment "코넥스는 두 출처 모두 없음" in tests/test_kr_two_source.py is fixed: comment only, under Jack's 11-20 rule.) RUNBOOK "KONEX closes: Yahoo × Naver".
**Standing rule for own-processing checks (Jack, 2026-11-19):** "Standing rule for checks on our own processing: a single bad row is dropped or blanked with a loud warning and the rest publishes. Block only when many rows fail in one run (set the number from recent runs and show it in the PR) or when a value would show a wrong number. Apply this to #145's four, #146's one, and the checks you added in #139 and #142. Adding any check that stops the publish still needs Jack's yes first." #149 applies it to #139 and #142: the rule that picks the bad rows lives once in `validate_data.py`; the daily run drops the US share-class rows and blanks the hidden-yield reason lines (`dvLine` 2 · 3 · 4) it finds, logs them and records them in `data.json` `ownDrop`; the gate fails only above N = 5 rows (the last 25 publishes: 0; Jack, 2026-11-20: "Yes to “more than 5 rows” as the default for the standing rule.") or when a bad value is still in the file, and warns otherwise. Checks on what a source sends stay as they are, except #139's "BF-B in the data or named with a reason": Jack, 2026-11-20, verbatim: "Brown-Forman B: no, it becomes a warning; one stock missing from a source never holds the publish." — BF-B missing now only warns (named, with its reason or "이유 없이 빠짐"); the row still fails when BF-B's row is in the list without a price, and a published `BFB` still fails the next row. Files without `ownDrop` keep the old rule. #145 and #146 are not in this PR. RUNBOOK "Checks on our own processing".

**#151 (second-source time limit), 2026-11-20:** night dry runs hung 61–74 min on the Daum × Yahoo per-stock checks (sources throttled; no overall limit). Each of the three per-stock steps now stops after 600 s (must-haves first, then the last final listing's market cap); Yahoo closes come from one chart per stock (same values as the batch); KOSPI read has a timeout; WARN row "가격 확인 시간 한도". Open for Jack: a publish-stopping check when the cut exceeds ~50 on a blank-close night, and holding backup-day publishes until most closes are confirmed.

**#161 (backup days: coverage floor and same-day updates), 2026-11-21:** Jack's "(c)" (11-21): Daum × Yahoo is the normal path. `tools/publish_hold.py` (step id `hold`, before the gate, any time; "the last publish" = the site's file, the `data` branch's `data.json` via `already_published.read_published`, main `HEAD` only for the same-day check when that can't be read (on a Korean-holiday morning with a newer US date it is compared with instead) and to spot a half-finished publish — when `HEAD` is the newer publish, a "same" run publishes to repair the data branch): no publish when the KR or US date is older than that file; hold below `COVERAGE_FLOOR_PCT` 97 (11-19 98.99% · 11-20 98.88%; the build session's call under Jack's rule); a same-KR-date run publishes only if it loses nothing (`lost_stocks`: no stock; on the same US date no US close back to an older date; no d1 lost on an unchanged Korean close) and has more `kr_px_count` (or a newer US date). Same-KR-date runs after a backup publish keep that publish's Korean stocks beyond the top-2,500 cut (`kr_same_day_keep`; list slightly above 2,500 until the next new date; gate count rows have no upper bound); the run that switches to the volunteer final file on the same date keeps the morning d1 where the close is unchanged (`kr_d1_same_day`, `d1Base.same`; #163 unchanged). Same-day updates fill Korean closes only: US carries (`pxc`) never cause a re-run and wait for the next new US date (decided in the second review). Third review: a newer US date ignores US stocks (not fund rows) leaving the list; a coverage record that doesn't add up skips only the floor (the same-day rule still runs); a crashed decision or unreadable data branch on a same-day run is kind `stop` (hold, exit 3, the step fails, red run, alarm); quiet runs only while the live file is < 11 h old (gate's 12 h `publishedAt` row); re-used d1 must match the KRX base (`d1Base.krx`); a single-source close that differs from the published close is not re-used (`clash1`, `pxSrc._one` in memory only); DART `no_call` only when the cache's `meta.dartAt` ≥ the live `publishedAt` (`dart_cache_covers` / `dart_cache_mark`, never written by dry runs), an empty cache on a same-day run stops before any DART call. `already_published.open_closes` counts only re-askable open closes (`fb.open` + `fb.knx.open`; Yahoo "no data" answers only — failures stay open). Re-runs: `kr_fb_cache_pick` (trusted only for closes the live file has), `kr_same_day_reuse` (KOSPI/KOSDAQ only), no DART calls when the KR date equals the live file's (`DartClient.no_call`; live `disc.json` only from the same publish and same US date), 3-hour quiet period (record in `.dart-cache/kr-rerun-v1.json`, live runs only, trusted only if that run ended green per GitHub's public run record; quiet runs are neutral). Watchdog: marker step "발행 판단 표시 (감시에 중립인 보류)" → neutral; "same, not better" → healthy. Not done: re-using the Naver price series on re-runs. The 09:13 prompt is updated after merge. RUNBOOK "Backup days: coverage floor and same-day updates".
**#160 (예전 뱁새 power-equipment makers), 2026-11-20:** Jack's "3. Yes" (11-20): the old app's sector rule (`fetch_data.map_sector_kr`, KRX industry text + main products → keyword rules) put 27 power-equipment and cable makers in 전기·가스·환경 (utility) because "발전기" in KSIC 281's name and "전력선" in two cable makers' products hit utility keywords; they showed "요금은 정부가 정해요…". Now the four KSIC names 2.0 groups as 전력기기·전선 (281 · 283 · 284 · 289, `SECTOR_ELEC_NOT_UTILITY`) give 전자·전기장비 (elec) where the rules would give utility; companies whose products hit an earlier key (반도체 · 2차전지 · 기계 …) and real utilities are unchanged. 2.0 groups were already right (power_eq) and are unchanged. `data/ksic_map_kr.csv` row 281 now says elec but stays not filled from DART (ambiguous; open question for Jack). Not moved, reported: 16 KSIC 251 metal-structure makers ("증기발생기" in the name) and 19 other companies whose products mention 발전 · 환경 · 전력 (plant builders and servicers such as 한전KPS · 한전기술, builders, 코웨이, LS, 니어스랩 …) are still in utility; 14 real utilities stay. Also (review): disc.json insider and 국민연금 rows carried from earlier runs take today's sector (`disc_rows_sector_now`; on 11-20 data 1,070 of 3,300 insider rows change: 17 utility → elec, 809 기타 → a real sector, 244 between other sectors from rows written in Aug–Oct, e.g. 66 기계 → 반도체; a row keeps its sector when today's is 기타, logged "!!"); the run logs the moved count and "!!" for any power_eq company left in utility (`power_eq_sector_report`); the name match ignores spaces and middle-dot variants (`sector_name_key`). Pipeline change: dry run before merge.

**Incident, 2026-11-18/19.** No data published after 11-17 06:40 KST (the site said "2일째 갱신이 멈췄어요").
- **Cause:** the volunteer copy of the KRX list stopped saving its after-close file after 11-16, and KRX's company list now needs a login, so industries came back empty. The gate rightly blocked every run.
- **Fixes:** #134 (a test that failed only because of the date) merged 01:25 KST. #137 merged 03:59 KST: Daum's official daily prices, kept only where Yahoo `.KS`/`.KQ` agrees to the won; industries carried forward.
- **Trial run:** 44368441532 passed the gate on pxDate 11-18.
- **Still to do:** the first real publish with #137 waits for GitHub's late scheduled runs. If none has published by 08:30 KST, start one by hand. Then check the live site and close issue #136.

**Jack, 2026-11-19 (~01:15 KST), verbatim:**
- "Emergency first. Restoring live data comes before everything else."
- "2. The price fix: cross-check Naver's closes against a source that is still working, such as Yahoo's .KS closes, not only the volunteer source's next-day file, which may be gone. Merge as soon as the two-day proof and a trial run pass, then publish right away. Don't wait for Jack."
  - Naver's daily close turned out not to be the official close (it includes after-hours trades), so #137 uses Daum × Yahoo instead. Jack was told.
- "3. Permanent two-source rule: official closes always come from two independent sources. If the primary is late or not final, the second one is used automatically after a cross-check. The publish stops only when neither can be confirmed."
  - Not yet in CLAUDE.md: that waits for Jack's yes.
- "4. Emergency rule for CLAUDE.md (Jack's yes)": now in CLAUDE.md under "The two disasters" (#138).
- "5. Product change (Jack's yes): when data is late, still run the portfolio check on the last official close, with its date ("11월 16일 종가로 점검했어요."), for up to 5 trading days. Skip it only after that."
- **Answers to the 11-19 questions:**
  - KRX industry carry-forward: yes. Later, new listings take their industry from DART's company records.
  - The 7 dividend blanks: "no blank without a reason; use "회사 공시에 배당 계산에 필요한 자료가 빠져 있어서 배당수익률은 비워 두었어요.""
  - 대동기어 and 남성: yes. The small-holder yield: a later PR, "labelled as the 소액주주 rate".
  - v19.7b lines a–d: yes. For e: "use the 이/가 helper, and add why only 10% (the per-stock cap)". Grey verdict box: yes.
  - Halt list and watchdog retry: yes.
  - v19.6f lines: yes. The 환헤지 line "only with the official source for the 2026 deduction cited in the PR". Known limits and the 2026 lock: yes.
  - v19.6c labels and error: yes. Hint: "주가와 PBR은 넣은 값 이하가 되면, 배당수익률은 넣은 값 이상이 되면 알려 드려요. 비워 두면 그 조건은 쓰지 않아요." (price and PBR alert at or below). The 홈 notice while the close shows: yes. NOT_NUMBERS exact form: yes.
  - v19.6b data: board date read from the filing's document, DART's own replacement record, cancelled 유상증자 kept, and insider words: all yes.
- "After the data is live again, merge the six waiting branches in your planned order."
- **Queue:** after the first publish,
  1. the six waiting branches: US share classes, the dividend follow-up, v19.7b, v19.6f, v19.6c, v19.6b data;
  2. the late-data portfolio check (item 5);
  3. follow-ups: a primary-day two-source FAIL with a coverage floor, the halt list, the watchdog retry, industries for new listings from DART, and the 소액주주 yield;
  4. after that, unchanged: v19.6b screens, v19.6e, v19.6g → v19.4 → v19.6h. v19.6f must merge by Dec 10.

**Jack, 2026-11-15 (morning): answers** to the 11-15 morning update (verbatim where quoted).
- 1, 3, 4: yes. (#129: merge with the 종목 순위 / 업종별 등락 side effects; switch on row 29
  "우선주·ETF처럼 기준 점수가 없는 종목 {n}개({names})는 비중에만 넣었어요." with the one smoke_v2 assertion edit;
  keep #91's row-5 wording.)
- 2: "yes, but with two labels: "거래정지" for halted stocks and "거래 없음" for stocks with no trades that day;
  "등락률 없음" for other blanks." (종목 순위 change spot.)
- 5, 6, 7: yes. (Old app: drop "(파이프라인이 사업보고서를 못 찾은 종목이에요)" on the 60 우선주 pages and the 24 KONEX
  filers, with the test_reread_lines control edit; third sentence "이익 없이 움직인 가격은 기대와 수급이 만든 거예요."
  only when both ends are losses, with the test_oldapp_dcf_wording edit.)
- 8: "use this line now, not a bare "–": "회사 전체 숫자와 비교할 수 없어서 이 숫자는 비워 두었어요.""
- 9: yes (keep checking the 4 US-style filers based abroad).
- 10: "yes, but the line on a crash day is "오늘은 이 숫자를 확인하지 못해서 비워 두었어요.", not "자료가 없어요"."
- 11: "yes, with "유상증자로 주가 기준이 바뀌어서, 배당수익률은 다시 계산하는 동안 비워 두었어요.""
- 12: "Jack's explicit yes to accepting exact non-whole bonus ratios from the filing when the share counts confirm them,
  with the reviewer's three guards. Record it under 안전 규칙 변경." (Guards: every event is a fric/pifric bonus with
  r = 1 + x read from the API; the product equals dpsF to 1e-6; the dvProof checks pass.)
- 13: "yes, but with a line: "회사가 공시한 배당 자료와 주식 수가 서로 맞지 않아서 배당수익률은 비워 두었어요.""
- US list: "fix Brown-Forman B, then check every share-class ticker in the S&P 500 and NASDAQ sources (dots, missing
  separators, A/B classes) and add any others missing for the same reason. List them in the PR."
- Order: "merge #129, the old-app lines and the wider foreign check; then v19.7b; then v19.6f before Dec 1."
- **Queue now (2026-11-15; replaces the "Then screens" line of the 11-13 block below):**
  - Jack's order: #129, the old-app lines (this PR) and the wider foreign check; then v19.7b; then v19.6f before Dec 1;
    after that, unchanged from the 11-13 queue: v19.6c, v19.6b, v19.6e, v19.6g → v19.4 → v19.6h.
  - Data work beside the screens (Jack asked for both on 11-15; their place in the order is the build session's, data and
    screen work run side by side per his 11-14 evening order): a dividend follow-up (the rights line, non-whole ratios
    with the three guards, the data line) and US share-class tickers (Brown-Forman B …).

**Jack, 2026-11-14 (later evening): answers and approved lines.**
- Q1–Q5 yes: #fin-warn's three PR #68 test edits; the Unilever row in `test_override_table_pins`; the
  `test_reread_lines` edit for the 40 KONEX/new listings (old app → "재무제표 데이터가 아직 없어요."); BHP/RIO without an
  업종 group and EPD/ET/BNS left out; widening the US foreign check (TSM, ASML, BABA, NVO, SHOP) comes right after the
  dividend-yield bug.
- Approved lines: US numbers blanked because they don't match company totals "자료의 숫자가 회사 전체 재무제표와 맞지
  않아서 비워 두었어요."; 재무 경고, some checks couldn't run "4가지 중 {k}가지는 필요한 자료가 없어서 확인하지 못했어요.";
  재무 경고, none could run "필요한 자료가 없어서 확인하지 못했어요."; companies with no statements yet (2.0) "공시된
  재무제표가 아직 없어서 계산할 수 없어요." (the old app keeps "재무제표 데이터가 아직 없어요.").
- Broken price history: a must-have stock with a broken day warns; two or more must-haves, or many stocks newly
  breaking in one run, block the publish. Hide only the numbers whose calculation window includes the bad day; where
  only some are hidden, each uses "과거 주가 기록 일부에 오류가 있어서 이 숫자는 비워 두었어요."; the full line stays
  where all are hidden.
- The 57 old-app 주가 분해 cards stay hidden (the old app is being retired).

**Jack, 2026-11-14 (evening) — supersedes the budget rules below:**
- **Model:** Opus 5.5 Extra high for the main session and every helper, reviews included. No Fable until Jack says so
  (he is saving it for a full-app audit later).
- **Budget mode is over.** Build continuously until Jack says stop (he stops new work at 90% weekly usage). Limits: at
  most three PRs being built at once and at most four helpers running at any moment; no polling; two updates a day
  (morning and evening) with all questions in them. Every CLAUDE.md merge rule stays.
- **Answers:** Q1 yes (#122's `tests/test_v196d_dark.py` edit). Q2 (a), this week: for the 18 Korean stocks whose
  price history is broken (#125's WARN row), hide every number built on it: the 52-week range, 출렁임, 위험, beta,
  1-year and other period returns, and the % labels on their charts; take them out of the 추세 list on 홈 and any
  출렁임-based list or rule. Line (approved): "과거 주가 기록 일부에 오류가 있어서 52주 범위와 출렁임·위험 숫자는 비워
  두었어요." Repairing the history is a later PR. Q3 yes: 예전 뱁새's false "적자 구간이 있어서…" line → the existing
  "재무제표 데이터가 아직 없어요"; the "11월 10일" notice: if it is the approved 7-day EPS/ROE notice, keep it until
  11-17 wherever it is true and remove it only where it is wrong (e.g. 우선주 pages); if it is something else, remove it.
- **Order:** (1) merge #122; (2) the Q2 hide, plus the 재무 경고 bug (when one check has no data, show the warnings
  that were checked and count the unchecked ones, using the closest approved line until the design chat sends
  wording) — first, because users now see no warning where there may be one; (3) missing US stocks; (4) the 우선주 /
  trading-halt / no-trade lines; (5) the dividend-yield bug (72 payers with no yield after a share-count change: fix
  the calculation); (6) v19.7b; (7) v19.6f (in review before Dec 1); (8) then v19.6c, v19.6b, v19.6e, v19.6g. Data
  work and screen work run side by side. Keep watching Monday's and Tuesday's publishes for the Q3 reports (#118's
  FAIL-20 row). After Wednesday 22:00 the design chat sends the batch of reason lines and the dark-mode fixes: have
  the six dark-mode screenshots (dark and light side by side) ready.

**2026-11-14:** #119 (v19.6a) merged (bf33f12); #125 (52-week fix) merged (9b6b5c9) and published 14:57; #122
(v19.7a: 종목 바꾸기) merges with Jack's yes on the `tests/test_v196d_dark.py` edit (the script goes to node on stdin).

**Jack, 2026-11-14:**
- "Yes, fix the wrong 52-week numbers first." #125 (Korean price series never pinned on an old share basis: 에쎈테크,
  인지디스플레, STX and 15 more) goes ahead of the missing US stocks. Queue after it: #122 (v19.7a) →
  missing US stocks → the 우선주 / suspended / no-trade lines → v19.7b → v19.6f.
- The 우선주, suspended-stock and no-trade lines were approved in the design chat: use the lines in `docs/design-chat/`
  on branch `docs/say-why-audit` (2026-11-08-say-why-audit.md, 2026-11-08-dart-gaps.md §9) exactly; propose new
  wording only for cases they don't cover. Build them right after the missing US stocks.
- A sold-out stock still in the plan that isn't suggested for buy-back shows which of its rules it fails, plus "다 판
  종목이에요. 다시 살 계획이 없으면 계획에서 빼 주세요." It must never look blank (built in #119).
- The next update lists every number from the say-why audit that is still hidden or adjusted without a reason line
  (screen, number, why); the design chat writes all the missing lines in one batch after Wednesday 11-18.
- Open, waiting for Jack: (1) the 18 Korean stocks whose Naver history still has a move beyond the ±30% limit (#125's
  WARN row; e.g. 에이프로젠 after an unrescaled 감자) keep artefact numbers until he approves a reason line to blank
  them; (2) #122 needs his yes to change `tests/test_v196d_dark.py` to pass its script on stdin (the bundle passed to
  `node -e` is over Linux's 131,072-byte argument limit; nothing loosened).


**Standing instruction (Jack, 2026-11-13): speed up what users can see.** Safety work stays as careful as it is; it
just stops blocking screen work.
- Correction in the same message (Jack): "Correction to the last message: v19.5b doesn't wait for the currency fix. J4
  keeps the wrong PBRs off the 홈 list, so merge v19.5b as soon as its own checks are green." So PR #120 (v19.5b)
  does not wait for #114: it merges after #107 (Jack, 2026-11-12: "Do it before v19.5b"), once its own checks are
  green. Its own 가치 guards (PBR ≤ 0, a Korean PBR that rounds to 0.00, the US 4× rule; built in its third round)
  also keep those rows out of 내 기준.
- Two tracks side by side. **Track A, data and pipeline** (the currency fix, the token fix, the gate rows, the item 4
  report): these merge one per real publish, as already agreed. **Track B, screens:** start now and keep it moving
  while Track A waits for publishes. Order: v19.5b, then v19.7 (portfolio editing: add and remove stocks, record
  sales, find stocks, which Jack asked for on 11-07), then v19.6a, then the rest of v19.6 as its dependencies allow,
  with dark mode as soon as it can go. (Final order: his second message, below. The merged v19.7 spec makes v19.7a
  wait for v19.6a's store v2 and sales, so v19.6a is built first; told Jack 11-13.) A safety fix jumps ahead of
  screen work only when users are seeing wrong numbers right now or the site could break. Otherwise screens go first.
- Keep Track B fast: (1) ask Korean wording questions before you build, not during — at the start of each version
  send every new line from the spec and boards, plus every small string you'll need, in one 「새 문구」 table with
  proposed wording, and build while the answer comes back; (2) follow the boards; for details neither the spec nor
  the board covers (spacing, order, small states), match the approved screens already live and list them in the PR
  under "Choices I made"; ask only when a choice changes what a user can do or read; (3) don't sit idle: while a PR
  waits for CI, review or an answer, prepare the next one on its own branch; (4) note unrelated problems in the
  update instead of fixing them, unless they're wrong numbers users see or something that could break the site;
  (5) target: at least one change users can see goes live every day.
- After each screen merge: besides the live check, tell Jack exactly where to look on his phone (tab, what to tap,
  what he should see).
- Updates, short, in this shape: 1. Problems (if any). 2. Live since last update: what users see now. 3. In progress,
  one line per PR. 4. Questions, with the recommended answer first, all in one place. 5. Once a day: a table of every
  approved board (v19.3, v19.5, v19.6, v19.7) marked live, partly live or not started.
- **Jack's answers, 2026-11-13 (second message):**
  - Track B order. Jack: "Both yes: v19.6a before v19.7a, and v19.6f right after v19.7a. If v19.6f isn't in
    review by Dec 1, it jumps the queue." The rest is Claude's list from the 00:06 KST update, sent under his "don't
    wait for an answer to the list": v19.5b → v19.6a → v19.7a → v19.6f → v19.7b; v19.6d (dark) as soon as v19.5b
    is in; then v19.6c, v19.6b, v19.6e, v19.6g, and v19.6h last (needs v19.4). v19.6f must merge by Dec 10, 2026,
    or it waits for Nov 2027 (the v19.6 spec's build order). Each spec's Status line says what is live and what is
    next (Jack: "Fix the Status lines … so a fresh session never starts from the wrong task").
  - New screens use the shared colour tokens only, never fixed colours, so dark mode covers them.
  - The Korean PBRs under 0.1 are wrong numbers users see now, so they are Track A, beside the currency fix: scan every
    Korean company for the DART unit error (any PBR under 0.1, or assets ≠ liabilities + equity), check SG&G and
    앱토크롬 against their filings, hide every number built on faulty amounts with "공시 자료의 단위를 확인하고 있어서
    이 숫자를 잠시 비워 두었어요.", then repair the reading. v19.5b gets its own Korean 가치 guard (a PBR that rounds
    to 0.00 is never real) so it doesn't wait for that fix.
  - Only the currency fix and the token fix need a real publish of their own. #107, #111 and #115 (the deploy check)
    merge as soon as their test runs and reviews are green, after the first real publish of 11-13.
- **Jack's answers, 2026-11-13 (third message), on the currency fix (#114) and more:**
  - Currency names approved, with 일본 엔화, 중국 위안화 and 남아공 랜드. #114 ships hiding PER, PBR and the yield
    for the 27 non-dollar filers.
  - **Next, within days:** bring all three back for them, all 27 PBRs included, from whole-company totals: market value
    ÷ equity (PBR) and ÷ net income (PER), with equity and income converted at that day's rate. That fixes currencies,
    share classes and ADR ratios together. Prove it against today's correct figures before showing anything.
  - 0% yield only where the source clearly shows no dividends in the last 12 months; a blank field stays hidden.
  - A US PBR that rounds to 0.00 (BRK-B: share classes) is blank, with its own line: "자료상 PBR이 0에 가깝게 나와서
    확인하는 동안 비워 두었어요."
  - The 17 가치 verdicts that change when the 27 PBRs leave the industry medians are corrections. Industry comparisons
    use the median, with the company count in the receipt ("업종 {n}개 회사와 비교"); keep it that way.
  - v19.5b's one existing-test edit (the 아이폰 기록 옮기기 scene waits for 홈 to load) is approved, provided its wait
    has a time limit that fails the test.
  - Split the daily run into a read-only job and a publishing job, after the currency fix, the Korean unit fix and
    the token fix.
- **Jack's answers, 2026-11-13 (fourth and fifth messages): limits for this week, and his answers to the open list.**
  - **Model and budget (until Jack says otherwise).** Jack switched the session to Fable 5.2 (High). Until he says
    he has pressed his Fable reset, use Fable for everything, the session and every helper, no Opus (this week's Fable
    use is refunded; Opus use is not). Helpers that write or judge still run at Extra high, set explicitly (rule 7).
    If Fable refuses because its limit is reached, stop and tell Jack it is time to press the reset. When he says the
    reset is pressed: back to Opus 5.5 Extra high, and "finish what's reviewed, start nothing new" until Wednesday
    2026-11-18 22:00 KST.
  - Always: at most two helpers at once. No polling (look once after a run finishes). One update a day, under 15
    lines, with all questions in it: one question message a day. At most two builds open at once. A review after
    fixes is one reviewer, one round.
  - Work order: finish the reviewed PRs first (the #114 publish, #113, #118, #116, #117, #115, #121, #119, #122),
    then continue the queue on Fable: v19.6f next, then v19.7b.
  - Data and gate: the exchange rate for a US buy dated D is the Bank of Korea 15:30 close of D (`ecos_close`).
    Yahoo's split data unreadable for 6 days is a loud warning, never a held publish ("A minor source outage must
    never hold back everyone's data"). Korean splits: their own PR after v19.6a. #118: its two FAIL rows yes; FAIL
    when 20 or more Korean companies are newly hidden in one publish; `PBR_LOW_CHECKED` (SG&G, 앱토크롬) yes; the
    old app's 미니 점검 shows "—" for a blank ROE or 부채비율. #115: when the code being deployed is exactly the live
    code, a failing check reruns once and then the publish goes ahead (it never blocks itself); its extras later.
    The extra 2-point warning for #111: no.
  - Wording: v19.6a's open lines yes with the reviewers' versions, except the date hint, which is "미국 주식은 미국
    현지 날짜로 적어 주세요."; v19.7a's five lines yes (나가기; "{name} 목표 비중 줄이기 / 늘리기"; 바꾼 기록 at the
    bottom of 종목 바꾸기; "바꾼 내용을 저장하지 못했어요. 화면을 다시 열어 확인해 주세요."); #116's line "공시에
    단위가 잘못 적혀 있어서 바로잡아 계산했어요." in 가치 자세히 only; #118's hiding line also on the 홈/포트폴리오
    warning tile; v19.5b's US 성장 line becomes "전년 동기 대비 분기 매출 증가율 높은 순" (a small PR, not built yet).
  - Screens: v19.6a amounts are always exact, and a sold-out holding counts as 0 shares (spec A.1). v19.7a stores
    each stock's planned weight (untouched stocks' bands never move), and shows the "can't reach 100%" line only when
    the targets really can't (holdings already above the cap count at their own %). v19.7b: imported portfolios (rows
    with records read-only), planned-but-not-bought stocks on 포트폴리오 with their 기록 button. v19.5b's US minimum
    sizes (25억원 of quarterly revenue, 100억원 of equity, at the day's rate) need a small data PR first. Dark mode
    ships as built; its six odd-looking spots (payout ring track, the biggest treemap block, the 처음부터 만들기
    button on the navy card, 준비 중 cards, faint 업종 bars, navy letter tiles) are a follow-up.
  - Process: a revert still passes the other merge checks (CI green plus the real-data checks; its review comes
    after). The CLAUDE.md line for "Choices I made": yes (a small docs PR, not written yet). v19.4 (accounts) goes
    after v19.7b and before v19.6h. Jack, 11-11, still stands: ask before changing any test beyond what was approved.
- **Jack, 2026-11-13 (sixth and seventh messages): back on Opus; his answers.**
  - The weekly Fable limit was reached; Jack pressed the reset and switched the session to Opus 5.5 Extra high. Until
    Wednesday 2026-11-18 22:00 KST: finish what's reviewed, start nothing new; helpers on Opus at Extra high; at most
    two at once; one reviewer after fixes. **Then, after #119 and #122 merge:** build one screen version at a time on
    Opus with one reviewer: v19.6f first (Dec 10 deadline), then v19.7b. Stop new work when Jack says his usage has
    reached 70%.
  - A sold-out stock kept in the plan (#119): "own" (it reads 먼저 사요 on its own band; every other holding reads as
    before), with the approved line under it: "다 판 종목이에요. 다시 살 계획이 없으면 계획에서 빼 주세요." Once #122
    is live, the line opens 빼기. The two edits of tests on `main` for this (test_v2_d2, test_v2_pf): Jack's yes.
  - A US record dated a day whose exchange rate isn't published yet stays a known limit, with its own approved line:
    "이 날짜의 환율이 아직 없어요. 보통 다음 날 아침에 들어오니, 그때 다시 저장해 주세요." (keep what was typed, if cheap).
  - Dark mode's six odd-looking spots: after Wednesday; send the design chat side-by-side dark/light screenshots of all
    six in one go.
  - **Visual priority (Jack, 11-13):** after #119 and #122: **missing US stocks** next, then **v19.7b**, then **v19.6f**
    (still in review before Dec 1). Missing US stocks: no separate report; add BTI, ADC and NNN, plus the US stocks
    Korean investors hold most (예탁결제원 SEIBro, if reachable) or else about 30 widely held NYSE dividend names, and
    New York-listed foreign companies (Shell, BP, Unilever, Toyota, Sony …; #114 hides their PER, PBR and yield with
    the approved line). List every added stock in the PR; one Opus reviewer and a branch dry run.
  - Next update to Jack: a table of every visible change he has asked for since 11-07, each live / ready / not started,
    with where to look on the phone. Found 11-13: only the 우선주 count line under 내 점수 is live; the per-stock lines
    for 우선주 without figures, suspended and no-trade stocks were left as "later" on 11-08 and never built.
- **Queue now (2026-11-13 17:29 KST; every merging PR updates this):**
  - Live: #107, #111 (gate rows), #120 v19.5b (홈 종목 순위), #121 v19.6d dark mode (☰ → 화면 모드), #115 (the deploy
    check: every code deploy runs the daily run's three real-data checks before it uploads; RUNBOOK "The deploy
    check"). After #115's merge: its own deploy and the first deploy after a daily publish are watched; if a deploy
    goes red for something that is not a real regression, #115 is reverted at once.
  - #114 (currency fix) is published and live (run 43368392513, 11-13 13:53 KST, once Yahoo had the 11-12 prices
    back): the 27 non-dollar filers show "–" for PER and PBR with the reason line; BRK-B has its own line.
  - #113 (token fix) is merged; its own publish (a manual `dart=cache` run right after the merge, 11-13 afternoon)
    is watched to the end and #113 is reverted at once if the push fails (Jack, 11-12).
  - #118 (Korean unit guard) is merged: 진코스텍 and 디와이에이 are blanked with Jack's line; the gate fails when 20
    or more companies are newly flagged in one publish (RUNBOOK). Watch the first publishes on 2026 Q3 reports
    (deadline 11-16).
  - #116 (the repair) is merged and published (11-13 evening): those two companies' reports are read ÷1,000 when every
    statement proves it, and 가치 자세히 says so in Jack's line.
  - #117 (fxHist and US splits; this PR) is merged: macro.json carries the won-per-dollar rate for every day since
    2016 (Bank of Korea 15:30 close, Jack's choice) and data.json every US split since 2016. Nothing users see changes
    until #119. Yahoo's split column unread for 6+ days is a loud warning, never a held publish (Jack, 11-13).
  - A branch dry run restores its own branch's newest cache first: a branch whose last run was before #114 has US
    details without the currency field, refetches about 777 of them, and can fail #114's currency row when Yahoo
    refuses some. Rerun once (the saved cache is then fresh). Follow-up after Wednesday: carry the currency over from
    the previous publish in that case.
  - Then screens (the part up to v19.6f is superseded by the 2026-11-15 queue at the top of § 0; the tail after v19.6f
    still stands): #119 v19.6a (after #117 is live) → #122
    v19.7a → missing US stocks → v19.7b → v19.6f (in review by Dec 1, merged by Dec 10) → v19.6c, v19.6b, v19.6e,
    v19.6g → v19.4 → v19.6h.
  - Small follow-ups, none started: the CLAUDE.md "Choices I made" line; v19.5b's US 성장 line and US minimum sizes;
    dark mode's six spots; PER, PBR and yield back for the 27 non-dollar filers from whole-company totals (built behind a switch, #181, 11-24); Korean
    splits; the daily run split into a read-only job and a publishing job; the item 4 report and the
    dates-and-time-zones audit; the 3-year USD/KRW series' one-day lag; the 11-19 special-session row's source text
    (KRX confirmed 10:00–16:30 on 11-05).
  - Practice (Claude's, not a `CLAUDE.md` rule): a PR that finishes or starts a part of a spec also updates that
    spec's Status line in the same PR.

**Working cadence (Jack, 2026-11-07 evening — replaces the "work lean" note below where they differ). Since 11-13:
its two lanes and its app order are replaced by the 11-13 block above; its open-PR limit and question limit are
replaced by Jack's tighter ones of 11-13 (one question message a day; at most two builds open at once; above); the
test-exception bullet stands.**
Ship faster; Jack is fine with more of his plan being used.
- Two lanes in parallel. **Data lane:** B7, 자본금, unlisted preferred, the full re-read — DART-limited, as planned.
  **App lane:** v19.3b first, in a separate worktree (helpers' models and effort: `CLAUDE.md` rule 7); it never waits
  for the data lane.
- At most two app PRs open at once, each with its own fresh-eyes review, CI and live check.
- App order: v19.3b, then v19.6a + v19.7a if v19.3 Part F.1's imported-holdings shape folds into the same store
  version (one migration); otherwise v19.3c → v19.3d first and v19.6a + v19.7a right after. Then the rest in this
  order, skipping any already done: v19.3c, v19.3d, v19.3e, v19.5b, v19.6b/c, v19.7b, v19.6d, v19.4, v19.6e–h.
  Only a fix for wrong data or a broken site jumps the queue.
- Questions: batched, at most two question messages a day unless something blocks; each item yes/no with the
  recommended answer. While waiting, work the other lane.
- CLAUDE.md's 2026-11-07 test exception covers tests and test checks. Claude still asks before tightening a
  `validate_data.py` threshold or the must-have stock list, because a stricter gate can stop the daily publish.
- Every evening: one short list — what users can see now that they couldn't this morning, and the next three items
  with rough dates.

Jack is near his weekly usage limit (2026-11-04): work lean. Fresh-eyes reviewers and rounds: `CLAUDE.md` rule 7 (Jack,
2026-11-12; it replaced "One fresh-eyes review per PR (a second only for pipeline or safety-rule changes)"), with
Jack's answers on the details in the same rule. Fix every blocker and real bug the reviewers find (CLAUDE.md); small
points (style, nice-to-have, unreachable edge cases) go into the PR as follow-ups instead of another fix round (Jack,
2026-11-04). Decide engineering details yourself and list them in the PR; bring Jack only Korean wording and real
product decisions. (Replaced since 2026-11-13 by the update shape at the top of § 0: "in one short message per PR"
and "Reports 5–10 lines".) Push every branch after each step. Update this section before stopping.

**`baepsae.html` is permanent (Jack, 2026-11-05; CLAUDE.md product rules):** the address is on Jack's CV and recruiters
have it. Never delete or rename it. Since PR #42 a plain visit (no `?from=app` marker, no `#`) goes straight to 2.0
(`template.html`'s first script: `location.replace`, one separate GoatCounter count at `/baepsae/baepsae.html→app`);
every 2.0 link into the old app carries the marker (`src/links.js` `OLD_APP`), and old shared links with a `#` still
open the old app. When the old app retires, `baepsae.html` stays as a permanent redirect to 2.0 — and the old app
retires only once every tool worth keeping lives in 2.0 and old-app portfolios can be carried into 2.0 first.

**History (2026-11-04 – 11-08), kept for its details.** From here to the end of § 0, anything that says "not
merged", "waits for", "no PR yet" or "Next" is out of date: what merged is in `docs/CHANGELOG.md`, and the queue is
the newest "Queue now" at the top of § 0 (2026-11-15). Still current reference: the morning-run fallback, the outside
timer and the scheduled tasks.

**v19.1b (data for the app, branch `claude/v19.1b-data`, PR #50, not merged — Jack's top priority 2026-11-05).** Split-safe
Korean dividends, β error band, `flRan`, DART cache v2. New fields:
- data.json KR stocks: `dps3a` (dps3 on today's share basis), `dpsF` (factor per year = today's shares ÷ that year's
  basis), `divSt` (`same` · `adj` · `nc` not comparable · `nd` not derivable · `zero`), `dyt` (today's-close yield =
  dps3a[0] ÷ price, blank when unverified), `dz` (KR dividend percentile, from `dyt` only); top-level `divCheck` (counts;
  its presence switches on the new gate rows). KR and US stocks: `betaSE`, `betaN`.
- v19.1c (PR after #67): data.json US stocks `pxd` (that stock's own price date, only when its last bar is not
  `usPxDate`; its `d1` is then blank); top-level `nextPub` (the next morning new data is due) and `staleAfter` (that
  day's 14:47 KST start + 2 h), from `data/market_holidays.csv` (RUNBOOK).
- corp.json: the same dividend fields plus `cash3` (현금배당금총액, 억원), `eps3r` (company-reported EPS), `epsNi3` (the
  net income on the same basis, 억원), `epsB` (연결/별도), `flRan` (warning checks that ran), `flNa` (not applicable,
  financial companies). The existing `eps` (today's shares) is unchanged. **Visible on the first v2 publish:** 2.0's
  company page already reads `flRan` (#36), so "재무 경고 신호는 없어요" (approved text) starts showing where all four
  checks ran and none fired. Nothing else users see changes until the app PR.
- v19.1d (B7 pipeline PR): 유동비율 and 이자보상배율 run for every company whose statements have the lines, except
  financial companies (banks, insurers, brokers and financial holding companies by industry group → `flNa`).
  corp.json `flWhy` = `{"icr": "ie" | "op" | "neg" | "off"}` says why 이자보상배율 didn't run for a non-financial company: no
  interest line found, no operating profit, a negative figure, or switched off (`ICR_OFF`, Jack 2026-11-07, held until the
  v19.1f interest re-read: every non-financial company gets "off" and the app says nothing).
- v19.1f (interest re-read, DART cache v3): 이자보상배율 uses the income statement's 이자비용, or else the sum of the
  cash-flow statement's interest-paid lines (`ifrs-full_InterestPaidClassifiedAs…`, as positive amounts; never interest
  received; 신종자본증권 distributions left out while `HYBRID_INTEREST` is False). 금융비용/금융원가 are no longer read as
  interest. corp.json `flSrc` = `{"icr": "is" | "cf"}` when the check ran; `ICR_OFF` is False again, and flWhy "ie" now
  means neither line exists. Cache v2 → v3 means an empty cache: the branch dry run is one day's full-DART run and
  main's first run after the merge is the next day's.
- v19.1f income lines (2026-11-08 audit: 261 companies missing a line DART has): 매출 · 영업이익 · 순이익 · 지배주주 순이익
  are matched on income-statement rows (IS/CIS) by DART's standard code first (`ifrs-full_Revenue`,
  `dart_OperatingIncomeLoss` then `ifrs-full_ProfitLossFromOperatingActivities`, `ifrs-full_ProfitLoss`,
  `ifrs-full_ProfitLossAttributableToOwnersOfParent`), then by cleaned names (numbering, spaces, note refs removed; 매출,
  영업손익, 영업손실, 당기순손익, 연결반기순이익 …). IS beats CIS; several coded rows with different values → the one named like a
  total, else none (logged). A loss-only name with a positive figure is dropped. Owners' equity uses
  `ifrs-full_EquityAttributableToOwnersOfParent`. A statement without income lines keeps its balance-sheet values.
  Quarters use the same statement kind (CFS/OFS) as the annual report. Financial companies have no revenue line:
  corp.json `incNa: ["rev"]`.
- v19.1f EPS/BPS: EPS = owners' net income (TTM, else the annual figure; separate statements use their whole profit) ÷
  (common + listed preferred shares, `PER_SHARE_WITH_PREF`); BPS = owners' equity ÷ the same shares. EV and P/CF use the
  company market cap (common + listed preferreds, `COMPANY_CAP_WITH_PREF`). corp.json receipts `epsIn {ni, b, p, sh}`,
  `bpsIn {eq, b, sh}`, `nio3` (owners' net income, 3 years); `ni` stays the statement's total net income. data.json and
  corp.json carry `epsBasis: "owners"` (the app's temporary "PER과 EPS는 계산 방법을 고치는 중" line hides when it appears) and
  data.json `incCheck`. New gate rows (add-only): incCheck/epsBasis present, top-200 income-line coverage (WARN; FAIL floor
  `INC_TOP_FLOOR` to set from the dry run), must-haves have all three lines (FAIL), statements without income lines
  (WARN, named), receipts consistent (FAIL), must-have EPS on owners' profit with matching sign (FAIL), EPS basis
  differences (WARN), incCheck counts = receipts (FAIL).
- v19.1f owners' profit rules (after the 2026-11-08 branch dry run: 160 consolidated companies fell back to total
  profit, 93.2% owners/separate): owners' profit is read in order `code` (ProfitLossAttributableToOwnersOfParent) ·
  `alt` (…OrdinaryEquityHoldersOfParentEntity) · `cont` (continuing + discontinued owners' lines; continuing alone only
  without discontinued operations) · `sum` (an uncoded 지배… line that + the NCI profit line, or 0, equals total profit
  within ±1,000원) · `minus` (total − NCI profit) · `nci0` (no NCI line in the balance sheet or income statement, or
  exactly 0, and owners' equity absent or equal to total equity → owners = total). Evidence `nciBs`/`nciPl` is stored
  for annual and quarterly reports; `epsIn.how` / `bpsIn.how` say how each figure was read (`ofs` for separate
  statements, `total` when it stays on total profit). Total profit with no ProfitLoss row = owners' + NCI lines. A
  `dart=cache` run re-reads once only the consolidated entries saved before these rules without owners' or total profit
  (`OWN_REDO_TAG`, inside the per-run cap). 이자보상배율 below 1 is rounded down to one decimal (never "1.0").
- v19.1f review fixes (2026-11-08): '…손실(이익)' names with a positive figure are dropped like '…손실'; uncoded
  interest-paid lines need '이자(의) 지급·지출·납부' (not 지급이자 · 미지급이자) and are used only when no coded
  interest-paid line exists; pykrx PER/PBR/EPS/BPS are never used for Korean stocks (every EPS carries `epsIn`);
  `epsBasis` is "owners" only when every Korean must-have and ≥ 95% of EPS companies use owners'/separate profit,
  else "mixed" (gate FAIL); the v3 cache starts with the v2 cache's industry codes (`|company`) and corp map
  (`read_carry` / `adopt_carry`, ~2,400 calls saved); EV adds minority interest (`EV_WITH_NCI`) and takes listed
  preferred caps from the full listing (`kr_pref_caps`); 이자보상배율 pairs operating profit and interest from the same
  period (TTM with TTM, else annual with annual · `icr_inputs`); a new WARN-only gate row counts ICR warnings and
  interest sources.
- v19.1f review 2 (2026-11-08, review of 2d8d8fa + Jack's answers): ROE = owners' profit ÷ owners' equity of the same
  사업보고서 (`roe_source`, receipt `roeIn {ni, eq, b, p:"fy"}`; always annual because the app labels ROE with the report
  year and 2.0's ROE-floor rule compares by `fy`; consolidated companies without owners' lines keep the old total ÷ total
  and are named in the log and a WARN row). Statements filed in another currency (DART row `currency`, e.g. 두산밥캣 USD)
  are blanked like foreign issuers (`blank_non_won`, build_corp) and marked corp.json `stmtCur` (ISO code; the companion app
  PR claude/reread-lines reads it); dividends stay (the dividend table is in 원). 신종자본증권: owners' distributions in the 자본변동표
  (`dart_DividendToHybridBond` / `dart_InterestExpenseForHybridBond` at the owners' level) come off EPS/ROE profit and the
  `dart_HybridBonds` balance off BPS/ROE equity (KB금융 2025: 58,331.6 − 2,023.9 → 15,410원 = the filed basic EPS); when the
  statements don't say whose hybrid it is, EPS/BPS stay on the total basis (`how: "hybrid"`), never guessed. Receipts
  `epsFy` (annual EPS on today's shares) and `epsRep` (the statement's basic EPS). Interest paid coded
  `ifrs-full_FinanceCostsPaid…` counts when named 이자(의) 지급 (LG에너지솔루션). No minority interest → total profit =
  owners' profit (GMI벤처, 라이온켐텍; '비지배지분부채' is a liability, not NCI). 이자보상배율 warns only when interest was
  actually paid (이자비용 or 이자 지급액 > 0); zero interest → no warning, `flSrc.int0 = true`. A cache holding only
  carried industry codes is an empty cache (`dart_core_entries`; the workflow guard calls `dart_cache_core`), and the
  v2 file is deleted only after the financial fetch finished without a DART stop (`fetch_done`). Top-200 coverage block:
  98% approved by Jack 2026-11-08 on condition of an April back-test; no April data exists (first corp.json
  2026-08-15); off (WARN only) until Jack decides (`INC_TOP_FLOOR` None, `INC_TOP_FLOOR_APPROVED` 98; latest filed
  사업보고서, financial companies left out of 매출). 아남전자 also files in USD (2025 revenue 151M dollars). New gate rows (add-only):
  owners' share recounted from corp.json (≥ 95), data.json = corp.json for EPS·BPS·PER·PBR·ROE, PER/PBR = price ÷
  receipts, epsIn.sh = bpsIn.sh, stmtCur amounts blank (in the receipt-shape row), ROE receipts; WARN rows for PBR >
  100 (PER > 2,000 dropped: tiny-profit companies fired daily), annual EPS vs the statement's basic EPS (sign, or
  outside 0.67–1.5×), EPS owners but ROE old.
- v19.1f review 3 (delta review of 67750e2): corp.json `nio3` for hybrid companies is the owners' profit after
  신종자본증권 payouts (`hybrid_net_series`, receipt `nio3Hyb` = [당기, 전기, 전전기] payouts from the 자본변동표; a year whose
  자본변동표 column is absent is null → 자료가 없어요), so src/repair.js epsBase is on the EPS basis for "o"; for "s"
  (separate statements with hybrid) the same net series is written to `nio3`, and the app must read it instead of `ni`
  (or show {bad:true}) — companion app PR. Separate statements (or consolidated without NCI and without an owners
  split in the 자본변동표) treat the hybrid as owners' and take the payout from the top 자본변동표 column. Owners' equity
  = equity − NCI when the owners' line is missing (`_owners_eq` how `minus`). BPS takes the latest balance sheet that
  gives owners' equity exactly (code → minus → nci0 per balance sheet; the quarter first). Currency codes are
  normalised (`norm_currency`: 원/KRW → none, names → ISO, unknown → "XXX"); `stmtCur` companies carry no `fl`,
  `flRan`, `flSrc`, `flWhy`, and no `roe` / `qz` in either file (review 4: the app says it doesn't show their numbers
  yet; gate-checked). For "s" companies the app reads the netted `nio3` only when `nio3Hyb` is a list. Interest-paid `int0`: corp.json `flSrc.int0 = true`.
- How the factor is found (exact data only): shares that got the dividend = 현금배당금총액 ÷ 주당 배당금 (preferred
  shares counted from the KRX listing); issued-share ceiling = 자본금 ÷ 액면가. Today's factor must be the only clean
  candidate (1, 2, 2.5, 3, 4, 5, 10, 20, 25, 50, 100 or inverse) between those two bounds; earlier years compare the
  ceilings inside the same report (a clean change with unchanged par counts only if 자본잉여금 didn't grow, i.e. a bonus
  issue, not a rights issue). Live check 2026-11-05 (31 DART calls): all must-haves `same`; 대한제분 10:1 after the
  report → [400, 350, 250]; 리노공업 5:1 in 2025 → [800, 600, 600]; 엠앤씨솔루션 bonus ×3 → adjusted; 하이비젼시스템's
  real cut stays a cut; 한화에어로스페이스 `nc` (2024 spin-off + 2025 rights issue) but its yield ranks.
- **Jack's yes (2026-11-05):** cache-name test lines; "재무 경고 신호는 없어요"; the 12 gate rows with three changes —
  row 4 (dyt coverage) FAIL below the dry run's observed share − 10 points, WARN up to the observed share (both numbers
  in `DYT_COVER_BANDS`, placeholders 95 / 85 until Friday); row 6 FAIL only when two or more must-haves miss the
  dividend rank, one = WARN naming stock and reason; row 8's betaN floor = the pipeline's real beta minimum
  (`MIN_DAYS` 250), so new listings publish without a beta. Thresholds are confirmed against Friday's dry run before
  Saturday's merge.
- **Two-day plan (DART rule: one full-DART run per KST day; never start one 03:40–08:30 KST):** Friday = the branch dry
  run (`dry_run=true`, `dart=cache` on an empty v2 cache = that day's full-DART run, ~15,500 calls estimated, logged at
  the start; the workflow restores the v1 folder only to keep the US Yahoo-info cache). Set `DYT_COVER_BANDS` from that
  run's row 4 share and confirm every threshold with its numbers. Saturday:
  merge only after that morning's timer run has published (it still uses the v1 cache), then start one manual
  `dart=full` run on `main` the same day (not 03:40–08:30, not while a scheduled or timer run is waiting). It publishes
  the new fields and saves the first v2 cache on `main`; the next morning's timer run uses it. Until that run publishes,
  the site's data has no `divCheck`: the gate's `--live` check (Deploy, watchdog) shows one WARN row, not a failure.
- Follow-up app PR (separate): Korean dividend trend on with `dps3a` (`KR_DIV_TREND`), the exact check (`dyt`, `divSt`)
  instead of the 1.8× guard and the 1/3–3× `dpsAgrees` cross-check, 배당 감소 re-enabled for Korea on `dps3a`, the
  배당 card ranking Korean stocks on `dyt`, β with its band (Korean wording needs Jack), "재무 경고 신호는 없어요" only
  when every check is in `flRan` (or `flNa`).

**Merged 2026-11-04:** #21 v17.5.4 (KRX close + 30 min, CSAT 11/19 → 17:00; gate WARN/FAIL rows also GitHub
annotations), #22/#26 docs, #23 v19.0b visual pass, #24 v18.4.1 JSON import, #25 v18.5 missing holdings (old app),
and v19.0c (four tabs, phone) — see CHANGELOG. All checked on the live site.

**Morning data run — GitHub's timer failed on 2026-11-04:** none of the six scheduled starts fired by 07:30 KST.
Claude started one `dart=cache` run on main by hand (41731600516, published 07:43, gate PASS 94/0/0). If no scheduled
run has published by ~07:30 KST, start one `dart=cache` run on main (never a second full-DART run in a KST day; not
while a scheduled run is waiting or queued).
**2026-11-05:** GitHub's scheduled starts failed again (none of 03:47, 05:13, 06:43 had started by 07:10 KST). The
outside timer's run (41918230816, started 06:40) committed at 07:07 (data.json `publishedAt` shows the run start,
06:40): pxDate and usPxDate 2026-11-04, gate PASS with no warnings. With the timer working, the by-hand run above is
needed only when the timer's run also failed or didn't start (cron-job.org emails Jack when its call fails).

**Outside timer (v17.5.5, set up by Jack 2026-11-04):** cron-job.org (Jack's account) job "뱁새 morning data run"
sends `POST https://api.github.com/repos/jacksungjinlee/baepsae/actions/workflows/update-data.yml/dispatches` Tue–Sat
at 06:40, time zone Asia/Tokyo (same clock as Seoul, no summer time), body `{"ref":"main","inputs":{"timer":"true"}}`,
headers `Accept`, `Authorization`, `X-GitHub-Api-Version` and `Content-Type: application/json`, and emails Jack when
it fails. Test run 2026-11-04 23:54 KST: GitHub answered 204 and run 41852250682 stopped early as intended. A timer run
follows the scheduled-run rules: it stops early when today's data is already published, waits for the US close,
checks out the latest main, stops on an empty DART cache, and accepts only main + `dart=cache`. The token is Jack's
fine-grained token "baepsae morning timer": only the baepsae repo, only Actions (read and write), no expiry. It lives
only in cron-job.org (never in a chat, the repo or a log).
- To revoke at any time: GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens →
  the token → Delete.
- The token can start *any* run (like Jack's Run-workflow button, e.g. a manual `dart=full`), cancel runs or delete
  caches — the workflow can't tell the holder apart from Jack. That's why it stays only in cron-job.org.
- Timer runs share the live concurrency group with scheduled and manual runs (1 running + 1 pending; a newer queued
  run cancels the older pending one). Don't queue a manual run while a scheduled **or timer** run is waiting or queued.

**v17.6 (started 2026-11-05 01:30 KST): PR #34, parts 1 (watchdog), 2 (CI), 3a (deploy + `data` branch), 4
(`docs/RUNBOOK.md`). Waits for Jack's "merge".** New: `.github/workflows/ci.yml` (job `ci`), `deploy.yml` ("Deploy"),
`watchdog.yml` ("Watchdog") + `watchdog.py`; `tools/push_data_branch.sh` (the daily run's new last step
`data 브랜치에 올리기`: the same four files to the `data` branch, only with the gate's sha256 receipt (and, since
2026-11-12, the screen check's receipt — the browser check between the gate and the commit, `docs/RUNBOOK.md`), never forced; the
first live run after the merge creates the branch), `tools/assemble_site.py`, `tools/build_tag.py` (build tag only when
Deploy builds). `already_published.py` reads the `data` branch (falls back to `main` only while it doesn't exist). The
daily run still commits to `main` as before (3a). Deploy's automatic triggers act only once Pages → Source is "GitHub
Actions" (Jack's click, after the `data` branch exists and one manual Deploy was green); a deliberate deviation from the
spec's "manual only", explained in the PR. `ci` is green on the PR (run 41875398590, 6 min 42 s) and went red on the
deliberately broken test PR #35 (closed; its branch `claude/v17.6-ci-proof` still needs deleting — the session's git proxy
refused). Branch dry run 41872130591 (`dart=off`): only the DART rows failed, as expected. One existing test changed and
needs Jack's OK: `tests/smoke_v2.py` waits up to 3 s for the PC search box to empty (a CI timing race). Fresh-eyes
review done (no blocker; five fixes: daily watchdog for healthchecks.io, live `data.json` = published copy, no-op
deploys skipped in the run check, exact `refs/heads/data`, `/fail` ping before the issue and a stripped ping URL).
Branch dry run 41935114973 (`dart=cache`, 2026-11-05 08:37 KST): gate PASS 95/0/0, cache hit, 816 DART calls.
**Jack, 2026-11-05: yes to the test changes and the deviations; his chat reviewed it (no blocker); "fix the conflict,
then merge".** Before he switches the Pages setting: one manual Deploy must prove it works. Alerts must reach him by
email or phone through healthchecks.io — he doesn't read GitHub, so the issue alone is not enough. Planned follow-ups:
(a) a PR that stops committing data to `main` after the switch (3b); (b) before price history lands, the `data` branch
keeps only recent versions — rewriting the `data` branch's history is fine (Jack), only `main`'s is protected.
After the merge: the steps in PR #34 (first live run creates `data`, watchdog selftest, manual Deploy, Jack's
healthchecks.io + Pages clicks), then 3b, then 3c. The 09:13 check needs no change until 3b (it keys on the step
`커밋 & 푸시`, unchanged).

**Next, in Jack's order (2026-11-04): 자동 settings fix (v18.6, with the 타임머신 line stopping at the low point) → v19.0d (PC) → v17.6:**
1. **09:13 check reports gate warnings:** done 2026-11-04 (Jack allowed the change).
2. **Outside timer:** workflow change merged (v17.5.5); Jack set up cron-job.org 2026-11-04 (above). Check that the
   next morning's run came from the timer (event workflow_dispatch, ~06:40 KST).
3. **v19.0d (PC layout):** PR #30 (left menu, top search with "/", two columns on 홈 and 시장). After it: **v17.6**.
   Open for Jack: a "내 포트폴리오" list in the left menu (heading not approved yet).
4. **Old app, 자동 settings:** done in v18.6 (#29). Jack decided 2026-11-04: 새로 시작하기 (and a file with no readable
   settings) starts from defaults + today's values, not the previous portfolio's settings — v18.6.1.
5. **Old app, saved portfolio that can't be read (v18.6.2):** it no longer opens (first screen stays, the stored text is
   kept, console warning with the slot id and reason) and an alert says so in the current language — Jack approved his
   wording 2026-11-05: "이 포트폴리오를 열지 못했어요. 저장된 내용은 지우지 않고 그대로 두었어요." / "We couldn't open this
   portfolio. Its saved data has been left as it is." (`T_SLOT_FAIL` in `src/detail.jsx`, `SLOT_FAIL` in
   `tests/smoke_app.py`).
6. **Company pages (Korea and US) for 2.0:** spec merged as #33 (`docs/tasks/v19.1-company-page.md`). **v19.1a is PR
   #36** (branch `claude/v19.1a-company`), built overnight 2026-11-05 and **not merged**: it waits for Jack's yes on
   179 proposed lines (`docs/tasks/v18.3-new-strings-pending.md` § v19.1a on that branch; each is `null` until approved),
   its test and CLAUDE.md changes, and the decisions listed in the PR (β band: single stocks have none, so no β number
   until the pipeline saves the standard error or the return count; logo provider; per-stock rule toggles; ⓘ → old
   용어 사전; the Won-first CLAUDE.md wording; `flRan` in corp.json so "재무 경고 신호는 없어요" can show).
7. **Logo test (v19.1 Part L):** prepared on branch `claude/v19.1-logo-test` (`tools/logo_test/`, steps for Jack in
   `KEYS.md`). Needs Jack's free publishable keys (Brandfetch client ID, logo.dev `pk_…`); never accept a secret
   (`sk_…`) key. **Both providers' terms forbid scripted fetching of their logo images** (README § Provider terms), so
   a full automated run is a grey area: Jack chooses between a small sample viewed in a normal browser, asking the
   providers for a coverage check, or logo.dev alone. Don't run anything that works around a provider's block.
8. **Price history (1 year of daily closes, report only):** proposal sent to Jack 2026-11-05 — one file per stock
   (~2 KB, ~5 MB total), only in v17.6's deployed copy (not in git), split-adjusted only, gate checks; after v17.6.
9. **v17.6 is PR #34** (branch `claude/v17.6-never-again`): CI on every PR, deploy from main + `data` branch, watchdog.
   `ci` green; the `dart=off` dry run failed at the gate as it should (no company data → PER/PBR/ROE 0%); the
   `dry_run=true dart=cache` run 41935114973 (2026-11-05 08:37 KST) passed: gate PASS 95/0/0, cache hit, 816 DART
   calls (comment "Dry run with saved DART data" on the PR). Jack said yes and "merge" on 2026-11-05 (see the v17.6
   paragraph above for his conditions). Jack must also create the
   healthchecks.io check and the `HC_PING_URL` secret, and later switch Pages to GitHub Actions and add the
   protect-main ruleset (steps in the PR). The leftover branch `claude/v17.6-ci-proof` (test PR #35) couldn't be
   deleted from the session (git proxy); delete it when possible.

**v19.1a (company page, Korea + US):** branch `claude/v19.1a-company`, no PR yet. Status: built and tested (pytest,
all smokes, proposal-filled smoke run too); waiting for Jack's 「새 문구」 (every company-page string is a proposal:
`docs/tasks/v18.3-new-strings-pending.md` § v19.1a) and his answers on the beta band, the US dividend/growth wording and
logos (Part L). Until the strings are approved the page shows only approved words (no tab bar, few tiles). Then: fill
the values, open the PR (fresh-eyes review), merge.

**타임머신 (old app):** Jack decided 2026-11-04 — stop the chart line at the low point (part of v18.6).

**v19.0c follow-ups (from its review):** dead first back press after reloading with the menu open; the screen
behind 소개 isn't kept mounted for build / 왜 움직였나 (typed RecordSheet input would be lost); 포트폴리오에서 빼기
has no undo; 시장 tile change uses the last two idxHist rows (a gap would show a multi-day change); the per-tab error
boundary isn't smoke-tested; `styleguide.html` mockup examples still say 내 덱 (needs a CSV-backed test change).

**Scheduled tasks:** 09:13 KST Tue–Sat read-only data check (`trig_01BGc9nmRuJcg6dsL1wNZX5E`; until 11/11 it reports
the publish time). 2026-11-13 10:17 KST: check KRX's CSAT-day hours and fix the 11-19 row before 11/18
(`trig_01JyjjakbFVQ4GPSanbsqESX`). Yearly: add next year's CSAT row before 1 September (gate blocks from 1 November).

**Later:** the 08:30 "latest close isn't in yet" line (holiday-aware; propose wording); old-app: 기업분석 "X% 보유"
counts missing holdings; page ② is 445 px wide on a 390 px phone; CSV order sheet doesn't quote names with commas;
stock edits don't travel in the backup.

---

## 1. Product

**Purpose.** An honest, non-speculative investing tool for Korean retail investors. It helps them see what they own,
how their holdings move together, and what today's prices assume — without telling them what to buy.

**Target user (single persona, decided):** 1–3년차 실전 투자자 — people who already invest real money,
know basic terms, and get burned by concentration, hype and not knowing what they hold.

**How Jack works.** Design and decisions in claude.ai chat (the Claude desktop app). Engineering in Claude Code
Cloud sessions from the desktop app's Code tab. No local dev setup on his PC, and **he does not open GitHub**.

**Who runs GitHub (standing rule since 2026-10-31).** Claude Code owns the whole GitHub process: branches, pull
requests, merging, starting and watching workflow runs, and rollbacks. It merges on its own only when build, `pytest`,
the phone-size smoke test (and, after v17.6, the `ci` check) pass, the fresh-eyes review is done and fixed, pipeline
changes have a green `dry_run` with the validation summary in the PR, and no safety rule is loosened. Since
2026-11-20 it decides anything the rules and approved specs already cover and lists those decisions under **Choices I
made** in the PR. It asks Jack, with a short yes/no question in the chat, only about new Korean wording (showing the
「새 문구」 table), loosening a safety check or adding one that can stop the publish, changes to what users can do, and
money, accounts or outside services, with a few clarifications (details in `CLAUDE.md`, including the 12-hour
go-ahead). (Until 11-20 it also asked about every `CLAUDE.md`, threshold or `tests/` change; v17.5 and v17.6 also waited
for his claude.ai chat.) After every merge it
watches the next run, checks the live site, reverts at once if something is wrong, and sends Jack a 3–6 line summary.
`docs/CHANGELOG.md` has one line per merge. The full rule, including what is never allowed, is in `CLAUDE.md`
§ GitHub process.

**Status.** Not launched. Shared with a handful of friends. The link is on Jack's CV, and an English demo mode exists
for job interviews outside Korea. Real usage numbers are too small to drive decisions yet.

**Brand** (Jack, 2026-11-03). Live since v19.0a (PR #18): name 뱁새 (the vinous-throated parrotbill, from the proverb
뱁새가 황새 따라가다 가랑이 찢어진다); descriptor "내 기준으로 만드는 포트폴리오"; catchphrase "철새처럼 옮겨 다니지 않는
투자", which replaced "황새 말고, 내 걸음으로" everywhere; the maker's credit lives on the 소개 page and footers show only the
disclaimer and a 소개 link. The disclaimer (Jack, 2026-11-08) is
"뱁새의 정보는 투자 자문이나 투자 권유가 아닙니다. 모든 투자 판단과 책임은 본인에게 있습니다." (old app in English: "Not investment
advice or a solicitation to invest. All investment decisions and responsibility are yours."). The product never calls 뱁새
"교육용" (share card, 소개 and link preview included); `tests/test_footer.py` fails if the word comes back. The design
references in `docs/design/*/reference/` still show the earlier footer: ignore it, CLAUDE.md's line wins. Mascot 뱁이
(Jack's own art; where it may appear: CLAUDE.md — the old app keeps its existing 뱁이 pictures until each tool moves to
2.0). Colours: ink `#1C2B45`; page background `#F5F3EF` in 2.0 (`src/ui/tokens.js`)
and `#FAF8F5` in the old app (`src/tokens.js`). Status colours are `watch` (amber `#8A5A00` on `#FFF3D6`) and `broken`
(white on navy) — never red or blue, which mean price direction in Korea (v18.1). **v19.0b targets, not live yet:**
apricot `#C97757` marks data only (target-weight line, rank numbers, factor dots, "my portfolio" in charts) — not alerts,
buttons, icons, selection or the focus ring (today 2.0 still uses apricot on the alert hero and the focus outline);
selection states use `#F2F0EB` with a 3 px navy edge; icons become Phosphor duotone in navy with a slate fill (vendored,
MIT). Until then 2.0 uses the v18.1 icon set in `src/ui/icons.jsx`, and the old app keeps its own stroke icons in
`src/icons.jsx`. **Zero emoji anywhere**, always.

**Repo/URL history.** GitHub username was renamed `pewpewmfer` → `jacksungjinlee` in v15.2. All URLs in code were
migrated. The old Pages URL is dead.

## 2. What the app does (by tab)

Bottom tabs on mobile (<880px), top tabs on desktop: 포트폴리오 · 기업분석 · 공시·수급 · 금리·원자재 · 정보.

**포트폴리오 (`shell.jsx` gate → `simple.jsx` / `detail.jsx`)**
- Gate ("hook ladder"): "내 종목, 괜찮은 걸까요?" search → 5-second ScoreCard (PER vs industry median, price-vs-earnings
  gap line, financial flags, "사실의 요약일 뿐" footer) → CTA into full diagnosis → three doors:
  30초 진단 (quick, balanced default profile), 성향 테스트로 시작 (`simple.jsx`), 차근차근 만들기 (`detail.jsx`).
- Detail studio: 11-question risk profile, holdings across blocks (KR stocks, US stocks, 금·은, bond ETFs), a
  **block-correlation engine** (correlations and vols per block come from the pipeline's `settings`), health score,
  concentration, tax layer (incl. 15.4% on bond-ETF distributions), stress tests, factor-tilt card, saved slots,
  share card (PNG + link `?ref=card`).
- `BASE_STOCKS` in `detail.jsx` is an **embedded fallback list with 2025-era prices** (삼성전자 78,000원). It is used
  silently when `data.json` fails to load. See § 6 — this must become visible.

**기업분석 (`corp.jsx`, `guides.jsx`)** — Korean-listed only (DART-based; intentional).
- Sub-views: 시장 지도 (cap-weighted treemap, sector distributions) · 기업 찾기 · 조건 검색 · 산업 읽는 법.
- Company page: 01 투자지표 (TTM multiples vs industry quartiles + 5-factor strip) · 02 3개년 실적 · 03 업종 내 위치 ·
  04 주가는 무엇으로 움직였나 (3-year price return = EPS change × PER change, with receipts in 원 and 배) ·
  05 reverse DCF. Compare up to 4 companies.
- 조건 검색: 20 selectable columns (가치/수익성/성과/위험/팩터 groups), sector and cap filters, factor chips
  (전체 / 상위 50% / 30% / 10%, AND-combined), sortable, presets saved to localStorage (max 12), mobile card view with
  sort selector.
- Factors (percentile 0–100; **bug until v17.5: KR and US are ranked together with mixed units**): 가치 `vz` (PBR 낮은 순), 퀄리티 `qz` (ROE 높은 순), 모멘텀 `mz`
  (12개월 수익률 순), 규모 `pz` (시가총액 작은 순), 저변동 `lz` (변동성 낮은 순). Baepsae never ships preset combos.
- 산업 읽는 법: 8 guides (semi, bank, bio, ship, defense, battery, platform, media). Anatomy: 세 줄 요약 → 성격 태그 →
  수익 방정식 (+movers, operating-leverage note) → 판의 구조 (value chain) → 스위치 cards → 사이클 strip (semi/ship/battery) →
  본문 → 지표 → 함정 → 사기 전에 물을 세 가지. Batch 2 (12 more sectors) waits on Jack's approval of this template.

**공시·수급 (`disc.jsx`)** — insider trades (DART 임원·주요주주 소유보고, last 90 days) and 국민연금 holdings changes.

**금리·원자재 (`macro.jsx`)** — 기본: 국고채 수익률 곡선 (now vs 1y ago), 장단기 금리차 (KR/US), 금·은·WTI, duration
playground. 심화 「채권·환율 연구실」: 주요국 10년물 (KR/US/JP/DE), 만기별 한·미 금리 1/3/5/10y + 환헤지 비용,
신용 스프레드 (회사채 AA− − 국고 3년, 3-year gauge). The duration card and the 심화 hedge-cost and credit cards end with a
「그래서 나는?」 box (`MyBox`) that links the data to the user's own decision.
The Brazil-bond case was deliberately deleted.

**정보 (`info.jsx`)** — about (+ recruiter-facing English paragraph), 용어 사전 (70 terms, searchable), Tally feedback
form, terms. `SUPPORT_EMAIL_HERE` is still a placeholder (Jack deferred).

**English demo mode.** EN/한국어 toggle in the masthead (localStorage `baepsae_lang`). Gate, ScoreCard, tab names and
the whole portfolio studio are bilingual. Analysis tabs show a "Korean-only for now" banner. Scope is interview demos —
full bilingual is parked.

**Navigation.** Tab, mode, sub-view and overlay changes push browser history (`NAV`, `navPush`, `navInstall` in
`tokens.js`), so back buttons and the iOS edge swipe work. In installed (standalone) mode a "뒤로" button appears.

**Install.** "홈 화면에 추가" button: Android uses `beforeinstallprompt`. iOS gets a 2-step sheet, because Apple doesn't
allow web pages to install themselves. KakaoTalk's in-app browser is told to open another browser first.

**Analytics.** GoatCounter, site code `baepsae`. Custom events: `gate-score`, `gate-diag`, `gate-quick`, `gate-test`,
`gate-detail`, `gate-corp`, `pwa-install`, `lang-ko/en`. `?dev=1` excludes the current browser (`?dev=0` undoes).

**localStorage keys.** `baepsae_lang`, `baepsae_pwa_hint`, `baepsae_screens`, `baepsae_v9_seen`, `baepsae_v10_slots`,
`baepsae_v11_simple`, `baepsae_v12_dcf`. Don't rename existing keys — users would lose saved work.

## 3. Data pipeline (`fetch_data.py`)

Scheduled runs (v17.5.3, PR #19, merged 2026-11-03 22:24 KST; first morning 2026-11-04): GitHub started the old single
06:30 KST run 2¼–5½ hours late all October (never before 08:44 KST; see § 5 for what late runs once caused). Now the run
is triggered seven times — 03:47, 05:13, 06:43, 08:17 KST (Tue–Sat) and 10:53, 13:37, 14:47 KST (Mon–Sat; 14:47 added
in v19.1c after two Yahoo gaps around 10:00–10:40 KST) — and a first job
(`already_published.py`, scheduled runs only; manual runs skip it) decides:
- a run that starts in the hours before a US trading day's close is final (New York 12:00–16:30; the close is final at
  16:30 New York = 06:30 KST in winter, 05:30 in summer) waits until 16:33 New York and then re-checks. If the close is
  more than 170 minutes away it doesn't wait at all: it ends as skipped and a later trigger does the work. No waiting on
  US holidays;
- a run ends before any download or DART call when main's `data.json` already holds the last KRX trading day before
  today and the last US trading day whose close is final (trading calendars from the gate's own sources: Naver KOSPI and
  Yahoo ^KS11, Yahoo ^GSPC). If the calendars can't be read it falls back to weekdays and says so loudly; if only one
  KOSPI source answers it never skips. (Since v17.6 / PR #34 it reads the `data` branch, and `main` only while that branch doesn't exist yet.)
Runs share one queue (`concurrency`), so two never publish at once. A scheduled run never starts DART from an empty,
unreadable or old-format cache: it stops loudly, and the day's one full-DART run is started by hand. The cache holds
parsed values, so a parse fix normally means a full re-read; v19.1e instead re-reads once only the annual statements saved
without a capital line (`DART_REDO_PER_RUN` = 800 per run, marked `rp: cap1`; a "not found" answer keeps the old entry and waits `DART_RETRY_DAYS`; logged as "자본금 다시 읽기 대상 N건" at the start and "남은 N건" at the end). v19.1g fetches DART's share-count report (`stockTotqySttus`, tag STK) only for companies
whose dividend table shows more paid preferred classes than listed preferreds (about 30, one cached call each). Before starting a
manual live run, check the run list: don't start one while a scheduled run is in progress, waiting or queued (a newer
trigger cancels a queued manual run), and confirm it actually started. Don't merge pipeline PRs while a scheduled run is
waiting. A daily scheduled check at 09:13 KST (Tue–Sat) confirms the live site has the last trading day and tells Jack
if not; it has no GitHub write access, so if a run is needed it tells Jack to ask Claude. Python 3.11. Secrets
`DART_API_KEY` (OpenDART, ~20,000 calls/day quota) and `ECOS_API_KEY` (한국은행 ECOS). The workflow commits the four
JSON files to `main` as `baepsae-bot`, with `git pull --rebase` before push (avoids a race with manual uploads).

`main()` order:
1. `fetch_rf` — risk-free rate.
2. `fetch_korea` — since v17.4.1/v17.5: the latest **final** listing file before today (KST) from `fdr_krx_data_cache`
   (≥ 90% market caps filled, last commit at or after **that day's KRX close + 30 min** — 16:00 KST on a normal day;
   later on special sessions listed in `data/krx_special_sessions.csv`, e.g. 17:00 on CSAT day (v17.5.4))
   → top 2,500 by market cap (`MAX_KR`) → sector
   descriptions (`KRX-DESC`) → KOSPI index → per-stock prices `fdr.DataReader(code)` (8 threads), every series cut at
   `pxDate` with the `pxDate` bar set to the **official close = `Marcap ÷ Stocks`** → `enrich_with_dart` (annual,
   dividends, quarterly → TTM; cached in `.dart-cache`; 5 threads) → `fill_multiples`. (Before v17.4.1 it used
   `fdr.StockListing("KRX")`, which read the pre-market file — see § 5.)
   - **Yearly chore:** add next year's CSAT row (date and hours from KRX's notice, with the source) to
     `data/krx_special_sessions.csv` before 1 September. The gate warns from 1 September and **blocks every publish
     from 1 November** while it is missing (Jack, 2026-11-04). Its `--live` mode runs the same row, so v17.6's live
     check will fail too. Gate warnings and failures are also GitHub annotations, which the 09:13 KST daily check reads.
3. `fetch_us` — S&P 500 (Wikipedia) + NASDAQ (Naver listing, first 400) + `EXTRA_US`; yfinance prices (10 threads);
   auto Korean descriptions via `us_desc()`. If the S&P 500 list can't be read or used, the run asks once more after 5 s, then
   uses the last publish's list (`usListSym.spCarried`, at most 7 days after it was first read; #199, RUNBOOK "When the S&P 500
   list can't be read").
4. `fetch_bonds` — 8 bond ETFs configured (`153130 114260 148070 439870 273130 305080 453850 304660`), verified by
   name keywords and vol < 30%. **Only 7 have ever been published:** 304660's real name fails its keyword check.
5. Block correlations/vols → `settings`. `add_percentiles` (factors). → **`data.json`**
6. `build_corp` → **`corp.json`** (companies, sector quartiles, market summary).
7. `fetch_macro` (ECOS 817Y002 items resolved dynamically incl. 회사채 AA−; FRED via FDR: DGS1/3/5/10/2, JP/DE 10y,
   WTI; yfinance gold/silver) → **`macro.json`**.
8. `fetch_disclosures` (DART elestock, 90 days, ≤1,200 detail calls per run) + NPS → **`disc.json`**.

TTM method: TTM = last annual + this year's YTD − last year's same-period YTD (flows). Balance sheet uses the latest
quarter. The current quarter is probed once via 삼성전자 (11014 → 11012 → 11013). The log line
`· TTM 합성 성공: N / M 기업` reports coverage.

Units in JSON (from v17.5): `cap` in 조원 for **both** markets (US converted at the run's `fx`), `val` in 억원,
`price` in 원 (KR, = `Marcap ÷ Stocks`, the official KRX close) or USD (US), percentages as numbers. Top-level `pxDate`
(KR price date = official close date), `ksDate`, `usPxDate`, `publishedAt` (KST run timestamp), `units`.

**`g3` means different things per market until v19.2 makes them the same** (Jack, 2026-11-05). Korea: revenue growth from the latest 사업보고서, the **2-year average a year** ((당기 ÷ 전전기)^0.5 − 1) when this year's and the year before last's revenue are both positive, otherwise **1 year** (당기 ÷ 전기 − 1) when this year's is non-zero and last year's is positive, e.g. when the year before last is missing (`parse_dart_list`; corp.json `rev` lets the apps tell which: 2.0 `engine.growthBasis`, old app `data.js krGrowthBasis`). US: Yahoo's `revenueGrowth`, the **latest quarter vs the same quarter a year before**. Never call either "3년"/"3y", never compare the two, and label each by how it was calculated: 2.0 "매출 증가율 (최근 2년 연평균)" / "(최근 1년)" / "최근 분기 매출, 1년 전보다"; old app "매출성장(최근 2년 연평균)" / "매출성장(최근 1년)" / "매출성장(최근 분기, 1년 전 대비)". The sector growth in corp.json (`sectors[].g`) is the 2-year average of summed revenue.

**The listing file's `Close` column is not the official close** in the evening versions: after ~16:00 it is replaced by
an after-hours (Nextrade) price, while `Marcap` stays at the official close × listed shares. Verified on 2026-10-27~30:
the next day's file (and Naver) measure the day's change from `Marcap ÷ Stocks`, not from `Close`. In the 19:58 version
of 10/29 only 27.5% of `Close` values match `Marcap ÷ Stocks` within 0.1%.

## 4. Frontend build

`npm install && bash build.sh` → esbuild bundles `src/main.jsx` (minified, React 18) → injected into `template.html`
→ `baepsae.html` (~640 KB). On 2026-10-30, a rebuild from `src/` produced a 637 KB file vs the deployed 688 KB, with
all v17.4 features present. The difference is most likely tool versions. First job of v17.5: pin versions and confirm
behavior with the smoke test.

Data is fetched with `fetch("./x.json", {cache: "no-store"})` in `shell.jsx` (gate), `detail.jsx`, `corp.jsx`,
`disc.jsx`, `macro.jsx`. Each loader currently **swallows errors** and returns empty data.

## 5. Incident report — data silently broken since 2026-09-29 (diagnosed 2026-10-30)

**Symptoms Jack saw:** first-screen search finds nothing; prices and betas "not updating for months".

**Findings (all verified):**
1. **Root cause — reading the pre-market file.** `fdr.StockListing("KRX")` asks KRX for the latest workday, then
   downloads `FinanceData/fdr_krx_data_cache/.../listing/krx/{date}.csv`. That volunteer project now writes each day's
   file three times: ~05:00 KST (**pre-market, all `Marcap`/`Amount`/`Close` blank**), ~13:00 (intraday), ~19:00
   (final). Our job runs ~06:30 KST, after KRX already reports "today", so it reads the blank pre-market file. Verified
   on `2026-10-29.csv`: 05:44 version has 0 / 2,872 market caps; the 13:19 and 19:58 versions have all 2,872.
   (Correction 2026-10-31: in the evening versions `Close` is an after-hours price; the official close is
   `Marcap ÷ Stocks` — see § 3. The final commit also lands before 18:00 on about 1 trading day in 5 — 29 of 138 since
   April, between 16:13 and 17:59 — so v17.5 treats a file as final from 16:00 KST. v17.5.4: from the day's close + 30 min,
   read from `data/krx_special_sessions.csv` — the CSAT day closes at 16:30, so it needs 17:00.)
2. **Consequences:**
   - `cap = float(row["Marcap"] or 0)` stays NaN (NaN is truthy), and the same happens to `val` → NaN written to
     JSON → browsers' `JSON.parse` rejects the entire file → the gate and 기업분석 show nothing.
   - Sorting by blank caps leaves the file's alphabetical order, so `MAX_KR` kept the **first 2,500 names
     alphabetically**. Everything after "파트론" is missing, including 현대차, 한국전력, 하나금융지주,
     한화에어로스페이스, 하이브 and 한화오션. `popular` is alphabetical too.
   - `pz` (규모 factor) is missing.
   - Days that came out clean (10/9, 10/10, 10/17) were holidays or days when "latest workday" pointed at a finished
     day. (Separately, the 10/9–10/10 runs lacked DART fields — worth checking in logs.)
3. **Silent fallback in the app.** The portfolio studio falls back to `BASE_STOCKS` (2025 prices) without any notice.
   The gate shows "찾지 못했어요" instead of "couldn't load".
4. **Time-outs.** Runs take ~43 min or ~2h20m (bimodal); `timeout-minutes: 150` cancelled 5 of the last ~19 runs
   (10/15, 10/21, 10/22, 10/23, 10/29). Likely the DART calls (≈2,500 companies × several calls daily).
   (Confirmed 2026-10-31: over 40 runs since 9/5, 15 were cancelled at 150 min. The long runs are slow DART: on 10/28
   the DART phase alone took 2h03m, against 33 min on 10/30. Real start times were 08:09–11:39 KST.)
5. **Stale service worker on old devices.** The v10 `sw.js` (still in the repo, no longer registered by the page)
   serves non-`data.json` JSON **cache-first forever** (`corp.json`, `macro.json`, `disc.json`). Devices that visited in
   July–August keep a frozen copy until a changed `sw.js` replaces it.
6. **No alarm.** The workflow went green while publishing unusable data. Nobody noticed for a month.

Found in the second-pass review (each one checked against git history and the source data):

7. **Korean prices are not closing prices.** Runs start during market hours, and the Naver price series includes the
   forming day and after-hours trades. The 10/28 run published 삼성전자 at 234,000원, while the official closes were
   **222,000원 (10/27) and 242,000원 (10/28)**. Only **15.8%** of KR prices published that day equal an official close of
   either day. Beta, vol and returns are computed on the same mixed-day series.
   (Correction 2026-10-31: an earlier version of this report gave the official closes as 222,500원 and 244,000원 and
   the match rate as ~10%. Those two prices are the listing file's evening `Close` column, which is an after-hours
   price; the official close is `Marcap ÷ Stocks` (§ 3). Naver's daily close is also the after-hours price: on 10/30
   it differed from the official close for 2,131 of 2,500 stocks.)
8. **US prices often one session stale.** yfinance's `end` is exclusive and the code passes `date.today()` (UTC).
9. **Risk-free rate stuck.** `settings.rf` = 3.0 = `RF_FALLBACK` in every snapshot since August. It feeds Sharpe,
   alpha and the user's default. (Cause: Yahoo returns 404 for `KR10YT=RR`. v17.5 reads 국고채 10년 from ECOS.)
10. **Rates tab never worked.** `macro.json` curve/tenor/credit = null in every snapshot since August, despite the ECOS
    key. The tab tells users to go to GitHub Settings. (Cause: a code bug, not the key — `sorted()` over a list mixing
    the "corp" key with maturity numbers crashed every run: `'<' not supported between instances of 'str' and 'int'`.)
11. **Unit and market mixing.** US `cap` is USD/1e12 vs KR 조원; factors are ranked over KR + US together.
12. **Embedded prices leak.** `mergeStocks` appends unmatched `BASE_STOCKS` entries. 금현물 (04020000), 069500, 379800,
    132030 and 144600 are never in `data.json`, so they always show 2025-era prices, unlabeled.
13. **Dead last-resort fallback.** `OUT_DATA` is undefined (fetch_data.py:1094); that path would crash.
14. **Bonds.** 7 published, not 8 (see § 3).
15. **Due 2026-11-16:** the 3Q TTM switch is probed only on 삼성전자 and applied to all companies, with no per-company
    fallback. Late filers would lose TTM.

Fix plan: `docs/tasks/v17.5-pipeline-safety.md` (correctness and gate), then `docs/tasks/v17.6-never-again.md`
(monitoring, tests on every change, protected `main`).

## 6. Known debts (not urgent unless a task says so)

- `BASE_STOCKS` embedded snapshot — v17.5 labels every non-live item and adds the missing codes to the pipeline.
  Removing it entirely is a later decision.
- Repo growth from daily ~3.6 MB data commits on `main` → fixed by the data/code split in v17.6.
- GitHub disables scheduled workflows after 60 days without repo activity → v17.6 verifies and adds a keep-alive if needed; the watchdog alerts if updates stop.
- US fundamentals (PER, dividend) are best-effort. Prices, risk stats and descriptions are reliable.
- Bundle size ~640 KB single file. Revisit in the v18 design pass.
- `SUPPORT_EMAIL_HERE` placeholder in `info.jsx`.
- Legacy Korean copy written before the voice guide (v16.2) hasn't been fully re-audited.
- `sample_corp.json` (render-test fixture from the old chat sandbox) is not in the repo. Build new fixtures in `tests/`.

## 7. Locked decisions (do not reopen without Jack)

- Single persona: 1–3년차 실전 투자자.
- Honest framing: no 추천/목표주가/수익률 약속. "가격에 담긴 가정" language.
- Long-only. No leverage, shorting or options features.
- Verdict-first cards. Receipts for computed numbers. 「그래서 나는?」 (`MyBox`) is the standard way to link a data card
  to the user's own decision. Use it on new macro or data cards.
- Voice guide `docs/BAEPSAE_VOICE.md` (persona 숫자에 밝은 친한 선배; banned words 몸통·잣대·항등식·빌려온 열광).
  Every release lists new copy verbatim for Jack's veto.
- Factor labels: formal name + basis line (B안). Plain verbs (싸다/잘 번다) were rejected as unprofessional.
- 기업분석 is KR-only. US names get an explicit notice pointing to the portfolio tab.
- Brazil-bond case deleted. 심화 is a sub-tab of 금리·원자재, not a 6th top tab (the mobile bar holds 5).
- Mascot art is Jack's own; never redraw. 9 poses mapped in `BAEPI_POSES`
  (happy 1, search/worried 2, data 3, think 4, cheer 5, grow 6, work 7, care 8, sleep 9).
- Mobile and web stay one responsive codebase. A native app was considered and rejected (2026-10-30): it doesn't
  fix the data pipeline, adds store costs and review, and kills the shareable link.

## 8. Roadmap

1. **v17.5 stop the damage** (now) — `docs/tasks/v17.5-pipeline-safety.md`. Correct listing, publication gate, loud app
   failures, service-worker eviction.
2. **v17.6 never again** (after v19.0c and its PC part v19.0d, Jack 2026-11-04) — `docs/tasks/v17.6-never-again.md`. Independent watchdog on the live site, CI on
   every PR, data/code split with a protected `main`, DART cache, runbook.
3. **Jack's redesign ideas** from building his own "Anti-AI" portfolio. Background: user feedback said 뱁새 is hard
   and complex, and that adding every stock by hand is tedious. The direction under discussion is to keep it
   rule-based, let users start from an investment thesis or theme, design the portfolio from that, and explain risks
   and opportunities simply. **Not specified yet** — it will arrive as a spec from claude.ai chat. Don't start it on
   your own.
4. Content freeze → "다 요리됐나" audit (every card: conclusion first? context attached? linked to my money?).
5. v18 design/UX pass (navigation logic, hierarchy, spacing, color, empty/loading states, bundle size, accessibility).
6. v19 launch-readiness discussion (약관 legal review, for-profit vs non-profit, organic vs small campaign).

Parked: bonds deep-dive extras (international bond ETFs, FX simulator, 60/40 walk), 추적 + DCA retention loop,
배당 연구실, full English bilingual, batch-2/3 industry guides.

## 9. Domain grounding

Jack's INSEAD course knowledge packs (Investment & Asset Management, Financial Markets Valuation, UDJ statistics,
Hedge Funds) live in his claude.ai Project, not in this repo. Ask him for excerpts if a task needs them.
