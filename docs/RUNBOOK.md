# 뱁새 runbook — when something goes wrong

One page for Jack. Claude Code does every step below for you; this page says what each alarm means and what to ask for.

## What watches the site

| What | When | What it tells you |
|---|---|---|
| **Watchdog** (GitHub Actions, `watchdog.yml`) | Every day at 16:37 KST (weekends too), and 10 minutes after every data run or deploy | Opens one GitHub issue named **뱁새 데이터 경보** (label `data-alert`) and mentions you, so GitHub emails you. It comments on the same issue while the problem lasts and closes it with **정상화됐어요** when the site is healthy again. |
| **healthchecks.io** (outside GitHub) | Expects a "still alive" ping from the watchdog at least once a day (6 hours grace) | Emails you if the pings stop, which means GitHub Actions itself stopped running and nothing else could warn you. It also emails when the watchdog reports a problem. |
| **09:13 KST check** (Claude scheduled task, Tue–Sat) | Every morning | Says whether the morning data is in and lists any warnings from the publication gate. |

What the watchdog checks, on the files users actually download: the four data files pass `validate_data.py --live`; after
15:30 KST, the Korean price date is the last finished trading day (checked against KRX's final listing and Yahoo's KOSPI,
both separate from our pipeline); the last daily run and the last deploy succeeded (a daily run that held its publish on a backup
morning, dates going back or a lost stock is skipped, so the run before it counts; a same-day run that passed the gate and the
screen check but was not better counts as healthy: "Backup days: coverage floor and same-day updates"); the daily run is still
switched on;
the pages users get are the current build, the site's `data.json` is exactly the published copy, and the site does not
serve the `docs/` folder (two of its files must answer "not found").
A server error from GitHub Pages (HTTP 5xx) on a data file or page is asked again once, 20 seconds later, before it
counts (Jack, 2026-11-19): a second 5xx or any other failed answer is a problem as before, and once one retry has failed
the alarm is certain, so later 5xx answers in that check fail at once without waiting (the run cannot overrun its
30-minute limit and end with no alarm). A "not found"-type answer (4xx) is never asked again. Every line about it in the
run log starts "5xx 다시 물음", and the count ("· 5xx 다시 물음: N곳") ends the log and, when N > 0, the run's summary page.

## What an alert means

- **Users still see the last good data, with its date.** The publication gate refuses to publish anything that fails
  its checks, so a failed run leaves yesterday's numbers in place, labelled with yesterday's date. The app itself shows a
  warning ("N일째 갱신이 멈췄어요") once publishing has stopped for more than 4 days.
- **The screen check (since 2026-11-12).** After the gate passes and before anything is published, the daily run opens
  the apps in a real browser on today's data:
  - `tests/real_data_check.py`: the four files read cleanly, today's data has every field 2.0 needs, and the two apps
    agree on the growth basis for every Korean stock;
  - `tests/smoke_launch.py --data .`: 2.0 on the four files exactly as they will be published (first visit, the
    portfolio builder, a Korean company page, a saved portfolio, the way into the old app);
  - all of `tests/smoke_app.py --data .`: the old app's checks on today's stocks and numbers. These scenes first set
    the publish time and due dates to "just now" (and fill in a missing price date or built-in fund row), so they do
    not check the dates users will see; the gate checks those.

  If any of the three fails, the run ends red and publishes nothing, exactly like a gate failure: yesterday's data stays
  up. Nothing retries inside the run; the next scheduled start is the retry. The run's summary page has a "발행 전 화면
  검사" section with the three results. Each step has a time limit (10, 10 and 30 minutes); running over is a failure.
  A normal check takes about 3 minutes.
  - The check comes after the DART cache is saved, so a held publish never turns the next start into a full-DART run.
  - The browser comes from GitHub's cache (`playwright-v1-ubuntu-24.04-…`), never from Ubuntu's package server. A run
    that finds no cache downloads it from Playwright's server and saves it before the check starts. The Korean font
    the tests need is a file in the repo (`tests/fonts`). If the browser cannot start, the publish is held.
  - If the cached browser itself is broken (no scene can open a page although the install step passed): raise `v1`
    to `v2` in the cache key, in all seven places (`update-data.yml` twice, `ci.yml` four times, `deploy.yml` once; a
    small PR), so a fresh copy is downloaded. The tests accept any version number as long as every place uses the same
    one, so no test edit is needed. If the step "브라우저 · 한글 글꼴 준비" fails on the font line instead, the runner's
    font setup changed: fix `tests/fonts/install.sh` in a PR.
  - A company leaving the market must never hold the data back (Jack, 11-12), so `smoke_app` on real data
    (`--data`) follows the day's data in three places:
    - Two scenes need a kind of company and pick it by rule: any company the data marks as reporting in a currency
      other than won (`stmtCur`), and foreign companies with a 9xxxxx code (one for the "외화로…" line, a second one
      with a currency mark for the currency line). If today's data has none, the scene counts as passed and the run
      says so: `!! 확인 못 함` in the log, a warning on the run page, a paragraph in the step summary.
    - **If the `stmtCur` line appears although yesterday's data had such companies, suspect the pipeline, not the
      market:** DART's currency reading was probably lost, and then a company that files in dollars (두산밥캣,
      아남전자) is published with its dollar amounts read as won. Since 2026-11-12 the gate compares the marks with
      the previous publication (row "원화가 아닌 재무제표 표시가 직전 발행보다 사라지지 않음"):
      - **It fails** when a Korean company (code not starting with 9) had the mark in the previous publication, lost it
        today, and has amounts filled — the exact case where dollar amounts would be shown as won (Jack, 2026-11-12;
        judged against the previous publication, not a list of names). If a company really switched to reporting in
        won, add it to `STMT_WON_SWITCH` in `validate_data.py` (one line, with Jack's yes); it then only warns. It also fails when, of the marked companies still listed, at
        least 3 remain and more than half lost the mark (the "DART's currency reading was lost" day), and when the
        previous `corp.json` cannot be read or was not given. A failure is sticky: the comparison stays with the last good publication, so every later run fails
        until the pipeline is fixed. `--bootstrap` is not the fix (it skips the comparison and makes the bad day the
        new baseline).
      - **It warns**, naming the companies (domestic ones with amounts first), when any marked company lost its mark,
        or when more than half of the marked companies are gone from today's list. **The warning appears on that one
        run only:** once it publishes, the next run compares with a file that no longer has the mark. The same holds
        when a Korean marked company is missing from the day's list (also a warning, "오늘 목록에 없는 국내 회사"): check
        that company again after the next publish, because a day later its amounts could come back without the mark. So act on it the
        same morning: open the named companies on the site, and if dollar amounts show as won, revert or fix the
        pipeline and start a run by hand.
      - Branch dry runs with DART off fail this row too, like the other DART rows (expected).
      - Since v17.6 3b the gate's "previous publication" is the `data` branch commit the run received at its start
        (`--prev-ref` that commit; "The previous publish" under "How the pieces fit"). That commit always has
        `corp.json`: a tip without all four files stops the run before it collects anything.
    - The old app has 75 built-in stocks (`src/detail.jsx` `BASE_STOCKS`); the gate guarantees that 17 of them are in
      the data, and guarantees a beta and volatility for none of the US ones one by one. Since 2026-11-13 the gate
      fails when fewer than 95% of all US stocks have a beta, or a volatility, and warns below 97% (rows "미국 beta 채움"
      and "미국 vol 채움", the Korean rule; their change rows mirror the Korean ones and never fail before the floor
      does). Below 97% the row's value names the first 10 blank stocks (so the 09:13 check sees them) and the
      log and step summary list them all ("미국 beta 빈 종목"). Read the names: if they are new listings (less than 250
      trading days of prices, so the pipeline leaves beta and volatility blank by design), tell Jack before the share
      reaches 95%; do not lower the floor. If they are long-listed names, suspect the pipeline, with one standing
      exception: ABVX has a beta but no volatility (its volatility is above the pipeline's 300% cap). A Yahoo outage
      drops tickers from the list rather than blanking them, so these rows don't see it; "미국 종목 수 변화" catches
      it only when more than 15% of US stocks go missing, and a smaller outage shows in no gate row. When a built-in stock is missing from
      the day's data, or has a blank price, beta or volatility, or when the gold price is an estimate, the old app
      correctly shows its "예시 가격" or "금현물은 … 추정치예요" notice. The check then requires exactly that notice
      (not "no notice") and says so: `!! 알림` in the log, a warning, the step summary. A built-in stock marked for a
      broken price history (`pxBad`, since #128) with today's price is not an example price, whatever its blank beta and
      volatility: the app leaves them out of the risk numbers and shows no notice, so the check expects none (since #200,
      Jack 11-27 answer 7; `smoke_app.example_price_stocks` follows `mergeStocks`, and `tests/test_screen_check.py` runs
      the app's own code to prove it). It still counts toward the limit of 3 below, as before (`example_cap_stocks`), and
      the run names it: `!! 알림` "과거 주가 기록 오류 표시(pxBad)가 붙은 내장 종목 …", a warning, the step summary. On
      the gate side, 10 new marks in one run fail (row "새로 생긴 과거 주가 기록 오류 종목 수") and two marked must-have
      stocks fail; the gate checks marks against the pipeline's own `krSeries.jump` list, not against fresh prices.
      **Up to 3 such stocks; with more the check fails and nothing is published** (one clear line at the top of the
      result: "내장 종목 N개가 …"), because many at once is the pipeline (for example every US beta blank), not the
      market. The number counts every built-in stock that is missing today, not only new ones, so:
      - when a built-in company has left the market for good (delisted, merged), remove it from `BASE_STOCKS` in a
        small PR (an old-app change: rebuild, Jack's yes). Until then it shows as `!! 알림` every morning and uses up
        one of the three;
      - if the check fails, first look at the names: long-gone companies mean the list needs that PR; several fresh
        blanks at once mean the pipeline. Do not raise the number.
    - One scene (B안) holds four Korean stocks, normally 000660, 005930, 005380 and 105560, and needs their beta and
      volatility. Since #200 (Jack 11-27, answer 7) any of them the app can't use for the risk numbers today (a `pxBad`
      mark, a blank beta or volatility, missing from the data, or a blank 3-year drawdown or alpha, which the scene
      reads) is swapped for the next Korean common stock by market cap that it can use, keeping three or more
      sectors; the run says so (`!! 알림 [B안] …`, a warning, the step summary). It also looks at its own premise: if the
      portfolio volatility on screen is not above the profile's 24% ceiling, it says so the same way (a note, never a
      failure: market volatility is the day's data). The scene also needs three of them to
      have a dividend yield; the gate lets one must-have stock without dividend data through with a warning (Jack,
      11-05), so the scene fills a blank one in its own copy and says so in the log.
    - **005930 too (since #208, the same yes).** Other scenes hold 삼성전자 as their ordinary stock and read its beta and
      volatility, or another number the app blanks for a marked stock (위험값 없음, 빠진 종목, 빠진 종목 전부, 베타→수익률, 없는 종목,
      자동 설정, 미국 자기 날짜, 한국 날짜, 파일 불러오기's first stock, 국내 마지막 확인 종가's portfolio, 주가기록's unmarked comparison
      stock, 고치는 중 안내's 주가 분해 check, 다시 읽은 뒤's comparison company). Each uses 005930 whenever `risk_ready` says the app uses its price,
      beta and volatility (then the scene is exactly as before), else the next old-app built-in Korean common stock by market
      cap that is `risk_ready` and also has the numbers that scene reads (`smoke_app.pick_plain`; the 주가 분해 picks also need
      `decomp_numbers`, checked against `src/corp.jsx` by node), and says so the same three ways as B안 (`!! 알림 [scene] …
      바꿔 담아 …`, a warning, the step summary). GitHub shows at most 10 warnings per step, so on a day 005930 itself is marked
      (about 16 warnings) some swaps appear only in the step summary and the log, which always list every one (#208 review S2).
      The checks themselves are unchanged. Scenes that look at 삼성전자 for
      another reason (search, its name, its company page and card, the being-fixed lines, file and saved-portfolio round
      trips) stay on it. A marked 005930 still counts toward the limit of 3. On a day with that note, read the reason it gives: a `pxBad` mark means the gate's mark
      rows apply (a second marked must-have fails the gate); a blank beta or volatility on 005930 without a mark is the
      pipeline, not the market.
    - **An unconfirmed-split mark (`spNo`, #186) on a built-in that is not a must-have (since #208; Jack 12-07, answer 4:
      "Yes for built-in stocks that aren't must-haves").** The old app treats it like
      `pxBad`: no built-in values, beta and volatility left out, no 예시 가격 notice (`src/data.js` `mergeStocks`). The check
      follows it: `example_price_stocks` expects no notice for such a stock while its price is today's, `risk_ready` never
      picks it (so B안 and `pick_plain` swap it out, the note saying "공시로 확인하지 못한 분할 표시(spNo)"), and
      `decomp_numbers` skips such a company as `src/corp.jsx` does. The limit of 3 counts it like a `pxBad` built-in, and the
      run's note names each mark (warning title "발행 전 화면 검사 · 공시로 확인하지 못한 분할 내장 종목"). The gate only warns on
      the mark (row 공시로 확인하지 못한 분할의 숫자 비움); the pipeline never marks a must-have stock.
      **Must-have stocks keep the 11-28 rule** (Jack 12-07, answer 4: "Yes for built-in stocks that aren't must-haves.
      Must-haves keep the 11-28 rule: an unconfirmed split on 삼성전자, NAVER or 카카오 stops the publish."). The must-haves
      are the 11-28 rule's own list, `validate_data.KR_SPLIT_MUST`, which the check imports (never typed out): Jack's three
      plus the gate's `MUST`, eight stocks today, all old-app built-ins: 005930 삼성전자, 035420 NAVER, 035720 카카오,
      000660 SK하이닉스, 005380 현대차, 015760 한국전력, 105560 KB금융, 012450 한화에어로스페이스. It is the list of the gate row
      필수 종목의 공시로 확인하지 못한 분할 and of the pipeline's `mark_split_nofile` and `kr_split_hide_guard`, which never mark
      those stocks. Before the scenes, on fixed and real data alike, the check line `[필수 종목] 공시로 확인하지 못한 분할
      표시(spNo)가 붙은 필수 종목이 없어요 …` fails if any of them carries `spNo` (`check_must_split`: `!! 필수 종목 분할 …` in
      the log and a GitHub error naming the stock and its mark date), so the publish stops. The gate's stopping rows read
      other records: 필수 종목의 공시로 확인하지 못한 분할 reads `splitsKr.nofile`, 분할 검사로 비운 종목 reads `splitBlank`; neither
      reads `spNo` (the warning-only row 공시로 확인하지 못한 분할의 숫자 비움 does, and names it "필수 종목인데 spNo", but only
      warns). So one shape is stopped only by this line: a must-have carrying `spNo`, its numbers kept, with no
      `splitsKr.nofile` row: no gate row stops it, and main's check can pass it (#208 review: 카카오 marked that way, main
      171 / 171, this check 171 / 172 on this line alone). The pipeline cannot make it, since it never marks a
      must-have, so this is a second guard behind the gate. `pick_plain` never swaps a must-have away for `spNo` alone:
      삼성전자's ordinary-stock scenes keep 삼성전자 and fail as on main. Only `pxBad` swaps it (Jack 11-27, answer 7); with both
      marks the swap happens and the must-have line still fails. B안 (`pick_ready`, #200) still swaps a must-have carrying `spNo`
      out of its four stocks (all four are must-haves), loudly; that day fails on the must-have line anyway. A failure here means something
      marked a must-have even though the pipeline never does: find out what before anything else. If the split is real,
      confirm the filing and add it to `KR_SPLIT_OVERRIDES` with its evidence, or fix the filing reader (see "Korean stock
      splits" below).
    - `!! 확인 못 함` and `!! 알림` lines are on a green run, where nobody looks by default. The 09:13 morning check
      must report them to Jack: its instructions are extended for the warnings titled "발행 전 화면 검사 …" as an
      after-merge step of #106 (until that is done, nothing reads them).
    - Without `--data` (CI) none of this applies: a missing company or any such notice is a failure, as before.
    - Never skip the check itself to get the data out.
- **CI runs on fixed data (since #104).** A pull request's checks no longer read the day's files: `smoke_app` uses a
  trimmed copy of the 2026-11-11 publish (`tests/fixtures/snapshot`, about 395 KB; its seven insider-trade rows are made up except for company and date), `smoke_v2` and `smoke_launch` use the
  2.0 test data (`tests/fixtures/v2`), and `smoke_app` and `smoke_v2` run on a test clock that starts at 07:00 KST on a
  fixed day (`tests/testclock.py`). So a pull request's code meets today's real data in the daily run above, in the
  deploy check below (since #115, every deploy that changes code runs the same three checks before publishing), or when
  the three commands are run by hand: `python tests/real_data_check.py --data DIR`, `python tests/smoke_launch.py --data DIR`
  and `python tests/smoke_app.py --data DIR`. To run them by hand (to look into a blocked deploy, or whenever `CLAUDE.md`
  asks for it before a merge): put a fresh copy of
  the four files the site serves in a folder outside the checkout (`git fetch origin data`, then
  `git show origin/data:data.json > DIR/data.json` and so on for corp, disc and macro; never copy them over the
  checkout's own files), run the three commands and paste their result lines and the data's date (`pxDate`) into the
  PR. If one fails, run the same three on `main`'s code with the same folder: if `main` fails too it is not the PR;
  tell Jack. The served files already passed these checks when they were published, so look first at what differs
  from that run: the hour (one old-app scene, "늦음 시각 · 주말 뒤", fails if it happens to run in the last seconds
  before midnight KST; run it again), the machine (fonts, node), or code merged since.
  To refresh the snapshot from a newer publish (only when a new field or a new kind of stock must be in it; the
  script refuses a day on which a built-in stock of the old app is missing or blank, or gold is an estimate): run
  `python3 tests/fixtures/snapshot/make_snapshot.py` in a checkout that has that day's four files, then run all of
  `tests/smoke_app.py` and `pytest tests/test_snapshot.py`, in a PR.
- **The deploy check (since #115, Jack 2026-11-12).** Every deploy that changes code (a merge to `main`, or Actions →
  Deploy → Run workflow) runs the daily run's three checks before anything is uploaded: on the four data files it is
  about to publish, exactly as they are in the folder it uploads, with the code it has just built (steps "배포 전 화면
  검사 …" in Deploy, `tools/deploy_check.py`). The same `--data` rules as the daily run apply (`!! 확인 못 함` and
  `!! 알림` lines pass and are listed in the run's summary and as yellow warnings).
  - **The deploy after a daily publish** skips the checks only when both of these hold: every commit between the commit
    that daily run checked and the commit being deployed changed nothing but the four data files (a file renamed into
    one of them counts as code), and the four files it uploads are exactly the ones in the `data` commit that run made
    (by `baepsae-bot`, during that run). That run already checked those files with that code just before publishing.
    If either can't be shown, it runs the checks like a code deploy.
  - **All three pass:** it publishes as before. A code deploy takes about 3 to 4 minutes longer than before (the daily
    run's same check takes about 3 minutes, almost all of it `smoke_app`).
  - **One fails:** it finds the code the site serves now (the build mark `baepsae-build` in the live pages), fetches
    that commit into a separate scratch repository (never into the checkout), builds it in a separate folder without
    running any package install scripts, and the rebuilt pages must match the live ones byte for byte. Then it runs
    the failed checks again with that code on the same files. This takes up to about 3 more minutes (less when
    `smoke_app` passed), so about 7 minutes in all. Then it compares **line by line** (a "check" is one result line,
    about 162 of them across the three scripts):

    | New code | Live code, same files | Result |
    |---|---|---|
    | passes | (not run) | publish |
    | fails a line | passes that line, or passes the whole script | **blocked** |
    | fails some lines | fails every one of them too | **published, Jack told** |
    | stops before its result line | runs to its result line | **blocked** |
    | fails | can't be found, fetched, built or matched, or stops before its result line, or its lines can't be read | **blocked** (unknown) |

    The lines a block is about (the ones only the new code fails) come first in the red line and the summary.
    `smoke_launch` stopping on purpose because the data lacks a field 2.0 needs counts as one failing line on both
    sides, not as a stop, so a fix for that data can still go live.
    **Same code:** when every file except the four data files is the same in the live commit and the new one (a manual
    deploy, or a data deploy that had to run the checks), a difference can only be a flaky scene or the clock. The
    deploy then runs the blocked script once more with the new code: if it passes, it publishes; if it fails again, it
    publishes and tells Jack, saying exactly that ("같은 코드인데 두 번 실패", with the lines; not "the live code fails
    too"). It never blocks the same code against itself, so a flaky scene can't hold the morning data.
    Each script has its own 20-minute limit inside the step; one that hangs is stopped and counts as stopping before its
    result line.
    - **Blocked deploy:** the Deploy run ends red before anything is uploaded, so users keep the site exactly as it was.
      The run page shows a red line "배포 막음 · 배포 전 화면 검사" naming the script, both results and the lines only the
      new code fails (for example `smoke_app: 새 코드 141 / 145 통과 · 지금 사이트 코드 145 / 145 통과`), and its
      summary says "뱁새 배포 전 화면 검사 — 막음". Lines that the live code fails too are shown as yellow warnings
      "배포 · 지금 사이트 코드도 실패하는 줄" in the same run. The watchdog opens (or comments on) the 뱁새 데이터 경보
      issue about 10 minutes later, because the last deploy failed.
      **What to do after a merge:** `main` is now ahead of the site, and the next daily run checks its new data with
      `main`'s code, so it will probably hold that morning's publish too. If the failing line looks like a one-off (a
      single timing scene), start Actions → Deploy → Run workflow once; if it fails again, revert the merge at once (a
      revert PR, merged), then fix forward in a new PR.
      **What to do when the blocked deploy came after a daily publish** (the code changed during that run, or its files
      couldn't be matched, so the checks ran): that day's new data is on the `data` branch but not on the site, so users
      see yesterday's numbers with yesterday's date. Revert or fix forward fast, then start Actions → Deploy → Run
      workflow to put the data out.
      **The revert's own deploy can be blocked too** (the old code fails a line the code being reverted passes). Start
      Actions → Deploy → Run workflow once more; if it is blocked again, fix forward in a new PR instead of reverting
      further.
      Never skip or loosen a check to get a deploy out.
    - **"Live fails too":** the new code fails only lines the code the site serves now also fails on the same files.
      That is not the new code's doing (usually the data, the clock or the machine), so the deploy goes ahead (a fix for
      a data problem must be able to go live) and Jack is told: before the upload, the 뱁새 데이터 경보 issue gets the
      label `deploy-check` and a post whose first line is **[배포 화면 검사]**, saying the new code is being put up and
      listing each failing line once (a new issue if none is open). The run shows a yellow warning "배포 · 지금 사이트
      코드도 실패" and no red lines. If the upload then fails, the site stays as it was and the watchdog reports the
      failed deploy; the label stays right either way, because the live code fails those lines too.
      The watchdog does not close an issue that has the `deploy-check` label (it doesn't run these browser checks, so
      it can't say they are fixed). The label comes off by itself when a later deploy passes all three: a code deploy,
      or the deploy after the next daily publish (that run checked its files with the same code). The watchdog then
      closes the issue at its next check. If the issue can't be opened (GitHub trouble), nothing is uploaded: a deploy
      over a failing check always tells Jack. Start Actions → Deploy → Run workflow again later.
      This is also what happens when the data is so broken that neither code can load it (both fail the same lines):
      Jack's rule publishes and tells him. The gate (`validate_data.py --live`) still runs first and blocks data that
      fails it.
      **What to do:** as for any alert (paste the issue into a Claude Code session).
    - **Live code unknown:** blocked, with the reason after "지금 사이트의 코드를 알 수 없어요" (the live site was
      unreachable, a page had no build mark, the commit couldn't be fetched, the rebuild differed, or the live run
      stopped early). This is not the new code's fault and needs no revert: once the live site answers again, start
      Actions → Deploy → Run workflow. If it stays unknown, look at the reason in the run log.
    - **The check machinery itself is down** (for example the browser can't be downloaded or started): every script
      stops before its result line with both codes, so every code deploy is blocked, reverts included. Fix the
      machinery first (the cache key, `tests/fonts/install.sh`, a pinned version; see the screen check above), then
      start Actions → Deploy → Run workflow. Data deploys that can skip the checks are not affected.
  - Always start a new run with **Actions → Deploy → Run workflow**. "Re-run" on an old run uses that run's old
    workflow file, which may not have this check at all.
  - Both runs use this deploy's Python tools, browser and font; only the app code and the check scripts differ.
  - The deploy's checkout keeps no token in the working folder. Only the three steps that call the GitHub API (the gate,
    "필요한지", "결과") get the token; the three checks, their tools and the browser never see it. npm packages are
    installed without their install scripts, for the site build and the live rebuild alike (the built pages are the
    same byte for byte).
- **US companies whose financial statements are not in dollars (since #114).** The daily run marks them `fcur` (Yahoo's
  financialCurrency, 27 on 2026-11-12) and blanks their PER, PBR and dividend yield (a 0% stays only when Yahoo clearly
  shows no dividend in the last 12 months). When Yahoo answers with only part of a company's details (no currency, sector
  or description), the run keeps the last known values from the US info cache (only from the same company, or from an
  entry at most 14 days old) and **the next run asks again**: such an answer is never kept as fresh for 3 days. Five
  gate rows:
  - "미국 재무제표 통화가 달러가 아닌 회사: … 빈 칸" and "미국 PBR 0 근처라 비운 종목: …" fail if a blanked number is back:
    a pipeline bug, never the market. Fix the code; never loosen the row.
  - "미국 재무제표 통화를 모르는 회사 (경고만)" names companies whose currency Yahoo did not give (FISV on 11-12). They are
    not blanked; the next run asks Yahoo again. Look at their PBR on the site if the same name stays for days. Since 2026-12-17 an
    S&P 500 member without a currency is counted as dollar statements by the foreign-company check's S&P 500 rule and is not on
    this row (log line "… S&P 500 회사라 달러 재무제표로 본 회사 n곳", data.json `usFill.cur`); FISV comes back here only on a day the
    S&P 500 list can't be trusted or the previous publish could not be read ("!! 지난 발행본(data.json)을 읽지 못했거나 종목 목록이 없어 …"). A company the
    previous publish had with non-dollar statements (`fcur`) is never counted as dollar this way ("!! S&P 500 회사인데 … 지난 발행본에는
    달러가 아닌 재무제표 통화(fcur)가 있던 회사 n곳"), so "어제 재무제표 통화가 있던 미국 종목이 오늘 통화 없음" fails as before. The
    same step (`us_fill_step`) fills Yahoo's missing revenue growth from the quarterly revenue and a missing yield with 0 under Jack's
    11-13 rule, both only for a company whose Yahoo record has no financials at all (growth only when both quarters' revenue is above 0;
    the yield only when the 365-day price download has a dividend value, not a blank, on every day it has a row and none above 0), and
    logs what it could not fill with the reason ("!! … 채우지 못한 회사 n곳"): a name there is a blank on the site, as before, never a
    wrong number.
  - "미국 상세 정보가 일부만 온 종목 (예전 값으로 채움 · 경고만)" names the stocks whose details were filled from the cache
    today, with their share of all US stocks. The "미국 설명 채움" row cannot see a bad Yahoo day any more (the cache fills
    the gaps), so this row is where it shows. A few names: nothing to do, the next run asks again. Many (more than about
    10%, or the same names day after day): Yahoo is answering badly; tell Jack before the cached details grow old.
  - "어제 재무제표 통화가 있던 미국 종목이 오늘 통화 없음": **fails** only when such a company has no currency information
    today and its PER, PBR or yield is back. The run keeps the last known currency when Yahoo leaves it out, so a failure
    means something broke. What to check, in the run log: did the US info cache come back ("미국 상세 정보 보관본 N곳" near
    the usual ~770; "보관본 없음" means the cache was lost), and the lines "야후 응답에 재무제표 통화가 없어 예전 값을 그대로 씀"
    and "일부만 온 야후 응답 … 다음 실행에서 다시 물어봐요". If the cache was lost, Yahoo left the currency out on a day with
    nothing to fall back on: the next scheduled run asks again, and it usually publishes. If the cache is there and the
    row still fails, the merge is broken: fix the code in a PR. Never get around it with a bootstrap run (`--bootstrap`
    skips the comparison with yesterday and would publish the wrong numbers) or by loosening the row.
    It **warns** with "야후가 이제 달러 재무제표라고 함 — 숫자를 확인하세요" when Yahoo now says the company reports in dollars
    (numbers or not; the publish goes out): open the company on the site and compare its PBR and PER with the company's
    own report; if they look wrong, tell Jack. It also warns when a company has neither a currency nor numbers.
- The issue's first line says which case it is. If it says the files **on the site** failed the checks
  ("검사를 통과하지 못했어요"), users may be seeing wrong numbers: treat that one as urgent.
- An issue whose first line starts with **[시험]** is a test that Claude ran on purpose. The site is fine.
- An issue (or comment) whose first line starts with **[배포 화면 검사]** comes from a deploy: new code was put up although
  real-data check lines fail, because the code the site served before fails the same lines on the same files ("The
  deploy check" above). Users may see what the check caught: look at it soon.
- The same test also sends healthchecks.io one failure signal, so Jack gets a "down" email, then rechecks the real site
  and, if it is fine, sends the normal signal ("up" email, usually within a minute) and closes the [시험] issue. A "down"
  email with no "up" email after it means the recheck found a real problem.

## What to do

Open a new Claude Code Cloud session and paste (replace N with the issue number, which is also written in the issue):

> 뱁새 데이터 경보 이슈 #N 이 떴어. 로그를 보고 원인을 찾아서 CLAUDE.md 규칙대로 고치고 PR 열어줘.

Claude reads the run logs, fixes the cause by the CLAUDE.md rules (fix the data or the code, never loosen a check), and
tells you what happened in plain words.

## Checks on our own processing: drop or blank, then publish (Jack's standing rule, since #149)

Jack, 2026-11-19: "Standing rule for checks on our own processing: a single bad row is dropped or blanked with a loud warning and
the rest publishes. Block only when many rows fail in one run (set the number from recent runs and show it in the PR) or when a
value would show a wrong number."

"Own processing" means a check that catches a mistake in how our pipeline read, mapped or derived something (shape, consistency,
mapping). Checks on what a source sends (freshness, coverage, two-source agreement, must-have stocks) are not covered and keep
their rules. One exception, by Jack's own answer (2026-11-20, verbatim): "Brown-Forman B: no, it becomes a warning; one stock missing
from a source never holds the publish." So "주식 종류 티커로 들어온 미국 종목 (BF-B)" only warns when BF-B is missing, with or without a
reason (see "US share-class tickers" below). The same answer now covers the hand-added US stocks (#162, Jack 2026-11-21: "Yes,
warn."): one missing with no reason warns; more than 5 still fails (see "US stocks added by hand (EXTRA_US)" below).

**How it works.** The rule that picks the bad rows lives once, in `validate_data.py`. The daily run calls the same function on its
in-memory data, drops or blanks those rows, logs them and records them in `data.json` `ownDrop`; the gate then checks the file.

| Check (PR) | Function | What the run does with a bad row | Recorded as | N |
|---|---|---|---|---|
| US share-class tickers (#139): an S&P 500 joined form (`BRKB`, `BFB`) published unmapped; such a form when the record can't tell where it came from; a ticker mapped differently from the gate's table | `us_class_bad_rows` | **drops the US row** right after the US list is built (before industries, ranks, splits, the popular list and counts), together with that ticker's entries in the run's own US records (split rows from the price download, `usForeign`, `usInfoPartial`, `usFcurUnknown`, `usInfo`): its price, market cap and scores may be another security's, so blanking one value would leave wrong numbers | `ownDrop.usClass` | 5 |
| Hidden-yield reason lines (#142): a `dvLine` 2, 3 or 4 that `divCheck.proofSub` does not back (another line, a case with no line, a record that is missing or malformed, a preferred share, a stock whose yield shows, a restored stock) | `div_line_bad_rows` | **blanks that stock's `dvLine`** just before the files are written: the yield stays blank as it was and the app shows no reason line instead of one that may be wrong. A stock whose record calls for a line it does not carry is counted too (nothing to blank; it shows a blank with no reason) | `ownDrop.divLine` | 5 |

`ownDrop` is `{"usClass": {"n": rows, "rows": [[key, reason], …first 30]}, "divLine": {…}}`, written on every run (0 on a clean run).
Run log: `!! {check}: {n}건 빼고 발행` (US) or `!! {check}: {n}건 비움` (lines), with the first 30 keys and reasons, or a `· … 0건` line.

**Gate.** For each of these checks the publish fails only when (1) more than N rows were dropped or blanked in the run, or (2) a
bad value is still in the file and would show a wrong number or a wrong reason line (the drop step itself broke). 1 to N rows:
warning, naming them (detail lists "파이프라인이 뺀 미국 종목" and "파이프라인이 비운 숨긴 배당수익률의 줄"). Record problems that
show users nothing are warnings: a malformed `proofSub` (its lines are blanked and counted), a mapping that differs from the table with
no published row left, a line the record asks for but the stock lacks, and a malformed `usListSym` field the joined-form and mapping
checks don't depend on. One record problem still fails the publish, as it did before: any malformed `usListSym.mapped` row (`mapped`
only ever holds the joined-form rows, so with a bad row the gate can't tell where a joined form was mapped and can't rule out a wrong
company in the list; the site checks warn). The rows that are well formed are still read one by one, so a wrongly mapped row is still
dropped. For the lines, the count is the number of distinct stocks that lose their reason line in the run: lines blanked today, lines
still wrong in the file, and lines 2 · 3 · 4 of the previous publish that today's `proofSub` can't back because that part is missing or
malformed (the record and the lines vanishing together blank nothing, but those stocks still lose their line). These are usually
different stocks, so they are added up, not compared. The run log counts the same stocks (it reads the previous publish).
On the site checks (`--live`: deploy and watchdog) "more than N" warns instead of failing, and the US rows keep #139's live behaviour.
A file without `ownDrop` (published before #149) keeps the old rule for that row, so the live gate and the watchdog are not blocked by
it; a malformed `ownDrop` (the whole object or one entry) also keeps the old rule and adds a warning.

**N** = max(5, 3 × the highest count seen). Replayed over the last 25 publishes on the `data` branch (2026-11-06 to 11-19): 0 for
both checks every time, so N = 5 (`US_CLASS_DROP_MAX`, `DIV_LINE_BLANK_MAX`; the table is in PR #149). Jack, 2026-11-20: "Yes to “more
than 5 rows” as the default for the standing rule." For scale: the 11-19 file has
800 US stocks and 30 lines 2·3·4, so a broken record that blanks all 30 lines (or loses them with the record) fails the gate, as it should.
**The US count cannot realistically pass 5:** its rows come only from the two table forms (`BRKB`, `BFB`), at most one joined row and one
wrongly mapped row each, so about 4 a run (only a hand-made, malformed record could list more). N = 5 is the rule's floor; what protects
this check is the other fail: a row that should have been dropped is still in the file.

**When the gate warns** (rows dropped or blanked, 1 to N): the publish went out without those rows. Read the reasons in the gate's
detail list and the run log. A US row: the mapping table (`fetch_data.US_CLASS_JOINED` vs `validate_data.US_CLASS_JOINED_SET`) or
Yahoo answering a joined form; fix with the recipe in "US share-class tickers" below. A line: the pipeline's `prove_line` and
`proof_sub` disagree, or the record broke; fix the code in `DivWhy.prove`. The rows stay out until the fix ships; nothing else waits.

**When the gate fails**: "뺀 행이 기준 5 을 넘음" or "줄을 잃은 종목이 기준 5 을 넘음" means many rows broke at once: our reading is
probably broken for everyone, so nothing is published (users keep the last good data). "빼야 할 티커가 남아 실림" or "기록과 맞지 않는
줄이 남음" means the drop step did not run or did not work: fix the pipeline. "mapped 에 모양이 틀린 줄이 있어 …" means `us_tickers`
wrote a broken mapping record: fix the record code. Never raise N or skip the row to get a publish out;
a different N needs Jack's yes with new evidence.

**Our own text and the gate's word row (2026-11-24, #178).** The row "글자에 nan·None·null·undefined 없음" (`validate_data.BAD_WORD`,
frozen) reads every string in the four files. The pipeline used to write those words itself: a "never stop the publish" step stored its
error text (`pxSrc.own.err`, `usSrc.own.err`, the `ownDrop.krOwn` and `usExtraMissing` reasons), the records above stored the bad value
in the reason (`"칸 없음 d; d null"`, `role "None"`), and other record reasons printed a missing value (`usForeign.cut` "야후
financialCurrency None", a `d1Base.ex` name "nan", "마지막 확인 종가(None)"), so one caught error or one bad row stopped the whole
publish. What is true now:
- The guards and the own-check records clean their text where they write it (`fetch_data.pub_text` / `pub_err` / `own_drop_pub`). The
  `ownDrop` rows are cleaned without a cap: each record already has its own N in its own gate row.
- Right before data.json is written, `pub_sweep` runs the same cleaning over the strings in the pipeline's own record fields
  (`PUB_SWEEP_KEYS`: `pxSrc`, `usSrc`, `splitsInfo`, `usForeign`, `usExtraMissing`, `usListSym`, `d1Base`, `ownDrop`; disc.json:
  `ownDrop`). It skips what the app reads: `pxSrc.own.aged` / `usSrc.own.aged` (`nk` is shown as the stock's name, `src/data.js`) and
  `splitsInfo.fixed` (`src/v2/lots.js`). Stock, company and filing rows are not touched. The reason builders are unchanged.
- **The cap (Jack's standing rule, N = 5 per file):** up to 5 changed strings in a file are cleaned, each one logged on its own
  `  !! … 우리 기록 글 {path}: … — 원문: …` line, and counted in that file's `ownDrop.sweep` (`{n, paths}`, first 30 paths; 0 on a
  clean run). Above 5, nothing in that file is changed: every path is logged with `  !!` ("그대로 둬요"), the count is recorded, and the
  word row fails as before, because many at once means our processing broke. If the step itself crashes, `pub_safe` logs `  !!` and the
  file is written as it was (the gate decides).
- The cleaning: first the literal values of the DART and ECOS keys (and `GITHUB_TOKEN`) from the environment become "…", then the text is
  cut (300 characters for error fields), then anything after `?` in a URL, a URL's user part, the ECOS key in its URL path, and
  key-like values become "…" (`key=`, `crtfc_key: …`, `('crtfc_key', '…')`, `X-Api-Key:`, `Bearer`, `Authorization`, `Cookie`, and names
  that continue after the key word such as `private_key_id=`, `key1=`, `token_type=`, `keyId=`; not exception names like `KeyError`), and
  each whole-word match of the gate's own pattern (imported) becomes "빈 값". A second pass can only hide more. Only words change, so
  reason prefixes the gate and `us_fgn_kind` read (`US_FOREIGN_CUR_WHY`) stay intact.
- The raw text goes to the run log only, with the environment's key values hidden there too (`pub_raw`, first 4,000 characters). The
  app never reads the cleaned fields. `splitsInfo.err` goes to the run log only (data.json carries `noCol`).
- Source text is not rewritten: when a Yahoo summary (`de`) or a DART filer's position (`pos`) contains such a word, `own_src_text` blanks
  that one field right before the write (log: `!! 출처 글자의 관문 낱말 …: {file} n칸 비움 — {stock} {field} …`) and counts it in that
  file's `ownDrop.srcText`. More than 5 fields in one file (`SRC_TEXT_MAX`, Jack's default N; every past publish has 0 because the row
  passed): nothing is blanked, the log says so, and the word row itself fails, so no new gate row exists. disc.json is rebuilt daily
  from the whole 90-day insider window, so its count covers that window, not only the day's new filings. Insider names (`nm`: the screens
  show `{nm} · {pos}`, so a blank name would leave numbers with no name and no reason), stock names and `dk` (the field of the 2026-10
  column-shift incident) are left to the row as before.

## Checked low-PBR companies (gate warning "PBR 0.1 미만 국내 회사")

The daily gate (`validate_data.py`) warns, by name, about every Korean company with a PBR under 0.1 that the unit check
(`fetch_data.py` `unit_guard`, corp.json `unitChk`) did not flag: a PBR that low can mean a filing read in the wrong unit
(진코스텍 and 디와이에이, 2026-11-13). The 09:13 check reports every warning, so a company a person has already checked goes
on the list `PBR_LOW_CHECKED` in `validate_data.py` and is not named again. It stays quiet only while its owners' equity
(corp.json `bpsIn.eq`, 억원) is within ±20% (`PBR_LOW_BAND`) of the value written there and it has no `unitChk`; if the
equity moves further (a new report, a capital change), the warning names it again, with the old and new equity, so
someone looks again. The row's value always says how many were passed over quietly ("확인된 회사 N곳 조용히 넘김"), and the
gate's summary lists them.

To add a company (each entry, and the list itself, needs Jack's yes first: an entry exempts one company from a warning,
so it is a safety-rule change under CLAUDE.md; the list and its two entries, SG&G and 앱토크롬: Jack's yes, 2026-11-13):
1. Claude opens the company's latest filed statements on DART (the report the pipeline used, corp.json `bq`, and the
   latest 사업보고서) and checks that the unit printed over the statements is the unit of the numbers, that total assets =
   liabilities + equity, and that the report's previous year-end column equals the 사업보고서's figures.
2. Claude asks Jack in one line, with that evidence: "Quiet the low-PBR warning for {name}? (filings {rcept}: …)".
3. On his yes, one entry: the stock code → `date` (the KST day of the check), `eq` (today's corp.json `bpsIn.eq`), `why`
   (the name, why the PBR is low, and the filings' receipt numbers as `rcept` followed by the 14 digits) and `yes` ("Jack's
   yes, " and the KST day he said it). Then a PR as usual (tests, fresh-eyes review, his yes recorded under **안전 규칙
   변경**). `tests/test_unit_guard.py` checks every entry names a filing and carries his yes.

The list only quiets that warning: every FAIL row is unchanged, the unit check still blanks a flagged company's numbers
whatever the list says, and a listed company whose equity moves by more than 20% is named again. Remove an entry when the
company's PBR is back above 0.1 for good, or if a later check finds its filing wrong. The PER warning ("PER 0.1 미만 국내
회사") has no such list.

## Known-wrong owners' profit, by name (손으로 확인한 틀린 지배주주 순이익 · `data/nio_known_wrong.csv`, since 2026-12-16)

The owners' profit check (#262, `fetch_data.py` `nio_guard`, corp.json `nioChk`) blanks a year of 지배주주 순이익 (corp.json `nio3`)
that disagrees with the same 사업보고서's other figures. Some wrong years pass it (no minority-profit line to add up, a same-sign
error, or no 3-year evidence yet). Jack, 12-16 (answer A1): figures we know are wrong come off the screen, not just into a log. So a
person-checked year goes on the list `data/nio_known_wrong.csv`, and the daily run treats it as a failed year: the same path,
the same lines (this year: E1 where the minority part is under 2%, else PER·EPS·ROE blank; an older year: that year only, E2 where a
card needs it; a company on separate statements is not blanked, as in #262, so its rows are not listed: 2.0 already shows its whole
profit there, and a listed row would only add a daily gate warning, #268 review S3).

Each row: `code`, `name`, `year` (the figure's fiscal year), `field` (`nio3`, the only one for now), `shown` (the published wrong
value, 억원, one decimal), `right` (the right value from the same filing, 억원, blank when the filing does not allow one), `cause`
and `report` (the 사업보고서 receipt number, 14 digits). Lines starting with `#` are notes. The file is read as UTF-8 with or without a
BOM (re-saved from Excel).

What the run does (`nio_hand_mark` before `nio_guard`, `nio_hand_report` after it; both inside try, so nothing here stops the publish):
- A row is used only when today's figure for that year still equals `shown` (±0.05억). Otherwise it is skipped and named with `!!`:
  company not in today's list, no statements, not in won, no fiscal year, year outside the report's 3, already blank, or a different
  value (the company corrected its filing, or a newer report). An unreadable file or row is skipped the same way.
- Listed years do not count toward the 25-company cap (`NIO_CHK_MAX`) and are blanked even in a capped run. Must-have stocks keep
  this year, as in #262 (named as "비우지 못한 줄").
- The list's companies with a this-year row are read again once from DART for the 3-year evidence (re-read tag `nio2`, inside
  `DART_REDO_PER_RUN`), so E1 or the blank line is decided on the minority evidence, not on its absence.
- Every run logs one line, e.g. (the emulated first publish on the 12-15 data) `· 손으로 확인한 틀린 지배주주 순이익
  (data/nio_known_wrong.csv): 목록 22줄 → 비움 22건 (E1 3 · 비움 2 · E2 17) · 그중 검사가 스스로 잡은 줄 9 · 별도 재무제표라 비우지 않은 줄 0 ·
  비우지 못한 줄 0 · 목록에 있지만 오늘 데이터에 없는 줄 0 · 읽지 못한 줄 0`. It starts with `!!` instead of `·` only when a row needs a
  look: skipped (no longer matching), unreadable, on separate statements, or not blanked. A row the check also catches by itself is
  still blanked and only named on a `·` line (「… 검사가 스스로도 잡은 줄 n (목록에 그대로 둬요 …)」), never a warning, so a real problem
  doesn't drown in a line that would otherwise be yellow every day. data.json `nioChk.hand` keeps the names. The gate row 「지배주주
  순이익 검사 (nioChk · 경고만)」 adds the counts and warns about skipped, unreadable or not-blanked rows. It never fails.

Keeping it: add a row only for a year checked against the company's own filing (receipt in `report`), in a PR as usual. Jack's plan
was that once the wider check landed (#274), it replaces the list and only the rows it still misses stay: after the first live publish
with the wider check (12-18) showed all 18 rows it catches as `self`, with the same years and lines, #278 took them off. 4 rows stay
(모두투어 2023–2025, 알체라 2023: minority shareholders, which the wider check never sees). On 12-18 (#283) 5 rows were added for three
companies whose saved filings lack the evidence lines and look fine on cached values, so neither check sees them (멕아이씨에스 2023–2025,
뉴로메카 2024, 코셈 2023: the owners' profit line holds total comprehensive income); 멕아이씨에스's this-year row gets its report read again
(`nio2`), after which #262's sum check catches its three years itself. A row the log names as no longer matching does
nothing any more; read the filing again, then correct or remove the row. Removing a row that still matches puts a known-wrong figure
back on screen, so it needs a reason in the PR. `tests/test_nio_hand.py` checks that every row is well-formed and that, where the
published corp.json (the `data` branch, which CI reads) still has that year's figure, it equals `shown`. When the data has moved away
from a row, the test skips and names the row instead of failing, so unrelated PRs' CI isn't blocked (#260's lesson); the run log's
`!!` line and the gate warning are what flag the drift, every day. After the first publish every listed year is blank in corp.json, so
the test then only acts on a stale row. It does not pin the rows, so adding one needs no test edit. `tests/test_nio_wide.py` checks
that the 4 rows above stay listed and that the 18 removed ones are blanked by the checks alone, the same way.

## Owners' profit check: the new-catch limit (지배주주 순이익 검사의 한도 · `NIO_CHK_MAX` · `NIO_WIDE_MAX`, since #302)

The owners' profit check (`nio_guard`) has two limits, both safety rules (Jack decides any change): more than `NIO_CHK_MAX` = 25
companies newly caught by #262's rules (sum, EPS sign) in one run, or more than `NIO_WIDE_MAX` = 25 companies newly caught only by the
wider check (#274). "Newly" means not in the last good record: the last publish's record (data.json `nioChk`). So many new catches at
once more likely means our reading broke than that 25 companies misfiled, so the run holds those back instead of blanking them.

The limit (25) and the rule (count companies not in the last good record) are unchanged by #302. What changed is that a capped or errored
day no longer wipes that record: the day after one counts against the list from before it (for an error, only within 5 trading days).
The limit therefore no longer stays tripped by itself while such a list exists (when none does, see the end of this section). On a
capped day, every year blanked beyond the hand list's was already known. One part is looser than before #302 (it needed Jack's yes):
after a capped or errored day, up to 25 new catches (counted against that earlier list) are blanked the usual way. Before, the next day
counted every old catch as new, so it capped again and held back every new catch until someone changed the code.

What a capped day does (since #302; before it, a capped run blanked only the hand list's years and put every company blanked the day
before back on screen with its wrong figure):
- Years the last record already knew were wrong are blanked as on any day: this year E1 where the minority part is under 2%, else
  PER·EPS·ROE blank; an older year that year only; must-have stocks keep this year (`kept`); separate statements are not blanked
  (`noBlank`). The hand list's years too, as before.
- Only the new catches are held back. #262's limit: every new year. The wider check's limit: only its own new years (`wide.held`);
  #262's and the hand list's years are blanked as usual. Held years still count as new in the next run, so a fault in the check stays
  held back instead of reaching the screen a day later.
- The log has the cap line as before (「새로 걸린 곳이 n곳으로 한도(25)를 넘었어요 — … 새로 걸린 해는 비우지 않았어요 … — 오류 없이
  검사한 마지막 발행본까지 걸린 해와 손 목록(data/nio_known_wrong.csv)의 해는 비웠어요: …」 or 「이 검사로만 새로 걸린 곳이 …」) and, every
  capped or wide-capped run, one summary line: `!! 한도에 걸려 새로 걸린 n곳(code name years, … at most 20 named)은 비우지 않았고, 이미 걸려
  있던 m곳은 계속 비웠어요 (code years, …) — #262 의 한도 · 더 넓은 검사의 한도`. n is what stays on screen unchecked today. m counts the
  companies blanked today for years already caught in the last good record (caught, not necessarily blanked there); it should be close
  to the previous publish's blanked companies (data.json `nioChk.bad`) that are still caught. When #262's limit trips but nothing new is held back (every new year is on separate statements, a
  must-have stock's this year, or on the hand list), the line reads `!! 한도에 걸려 비우지 않고 남긴 새로 걸린 해는 없고 (별도 재무제표 ·
  필수 종목의 올해 · 손 목록의 해뿐이에요), 이미 걸려 있던 m곳은 계속 비웠어요 …` instead. "오류 없이 검사한 마지막 발행본" (the last publish
  whose check finished) is yesterday's publish on most days; after one or more errored runs, it is the last publish before them.
- The record says `capped: true` (or `wide.capped`), `bad` = what was blanked (known years and the hand list), and `knownCarry
  {v: 1, known: {code: [years]}}` = what the next run counts as already caught: today's still-caught known years (separate statements and
  must-have years included) plus what it blanked, minus held years. The gate row 「지배주주 순이익 검사 (nioChk · 경고만)」 warns but never
  fails, on the same records as before; since #302 its two cap warnings read 「새로 걸린 회사가 한도(25)를 넘어 검사가 새로 잡은 해는
  비우지 않았어요 (오류 없이 검사한 마지막 발행본까지 걸린 해 · 손 목록의 해만 비웠어요)」 (the bracket only when something was blanked) and
  「더 넓은 검사로만 새로 걸린 회사가 한도(25)를 넘어 그 검사로만 새로 잡은 해는 비우지 않았어요 (오류 없이 검사한 마지막 발행본까지 걸린 해는
  비웠어요 · 틀린 값이 나갈 수 있어요 · n곳)」 (n = companies with held years; the 「… 비웠어요 ·」 part only when blanking is on). Before #302
  they said 「검사가 잡은 해는 비우지 않았어요 (손 목록의 해만 비웠어요)」 and 「그 검사로만 잡은 해는 비우지 않았어요 (틀린 값이 나갈 수 있어요 ·
  n곳)」.

An errored day: if `nio_guard` stops on an error, nothing is blanked (as before, loud, gate warning) and the record is
`{v: 1, err: …}`. Since #302 the run also copies the last record's 'already caught' set into it (`knownCarry {v, d, hops, known}`: `d`
is the pxDate of the publish it came from, `hops` how many errored runs it has crossed), with one `!!` line saying how many companies and
how old. The next run uses it to count new catches (its log says so, with the age in KR trading days) if `d` is at most
`NIO_CARRY_MAX_DAYS` = 5 trading days before today's pxDate (weekends and the holiday table excluded); otherwise it counts everything as
new, as with no record, and says why in a `!!` line. A record from before #302 (no `knownCarry`) is read as before. When the carried list
is used, the run's first line says 「새로 걸린 곳 n · 오류 없이 검사한 마지막 발행본(d)까지 걸린 곳 m」 instead of 「… 지난 발행본에도 걸린 곳 m」.

What to do on a capped day: read the summary line. If the n new companies share one reason or one kind of filing, the check or the
data broke: fix that in a PR (with tests) and the next run, with today's held years still counted as new, catches up. If they are real
filing errors, tell Jack with the list; never raise the limit without him. Nothing already blanked comes back on screen meanwhile.

The limit can still stay tripped by itself when there is no usable earlier list: no record at all (data.json has no `nioChk`), an
errored record with no `knownCarry` (written before #302, or an error whose own earlier list was missing or too old), or a carried list
older than 5 trading days. Then every catch counts as new, and with more than 25 of them every day caps and holds back all new catches
until someone acts. The log says which: 「지난 발행본에 검사 기록이 없어 모두 새로 걸린 것으로 세요」, or a `!!` line from the check saying
why the carried list was not used (and, on the errored day itself, 「… 이어 갈 '이미 걸림' 목록이 없어요 …」). Recovery is Jack's decision:
tell him with the list and the reason, and after his yes make a code change or a one-off change in a PR. One way that needs no change to
the limit: add the checked companies' caught years to the hand list `data/nio_known_wrong.csv`. Hand-list years are blanked on capped
days too, and the next day they count as already caught.

## Unit-check gate rows (공시 단위 확인)

The pipeline (`fetch_data.py` `unit_guard`) blanks every number built on a Korean company's statements when they look read
in the wrong unit, and marks the company `unitChk` (data.json and corp.json). The run log names each one on its own line
("!! 공시 단위: {code} {name} [reasons — evidence] 비운 값: …"). Four gate rows watch it; Jack said yes to the three FAIL rows
on 2026-11-13:

- **WARN "공시 단위 확인 회사 바뀜 (unitChk · 경고만)"**: a company is newly flagged (its numbers are now blank) or cleared
  since the previous publish (20 or more newly flagged also fails the next row). For a newly named company, Claude opens
  the filing the pipeline used (corp.json `bq`, or the latest 사업보고서) on DART and checks the unit printed over the
  statements against the numbers, and the report's previous year-end column against the 사업보고서. If the filing is wrong,
  nothing to do: the company stays blank until it refiles, and the line on its page says why. If the filing is right and
  the check is wrong, the reasons in the log line say which check fired; the fix is in the code or the data (a PR, with
  tests), never a looser threshold (a safety rule: ask Jack). There is no list that clears a company by hand. A cleared
  company needs nothing unless the reason is surprising (DART down clears everyone: other rows fail that run anyway).
- **FAIL "공시 단위 확인에 새로 걸린 회사 수 (20곳 이상이면 실패)"** (Jack, 2026-11-13): 20 or more Korean companies newly
  flagged in one publish, compared with the previous publish (cleared companies don't count; no previous publish, no
  FAIL). Real filing mistakes come one or two at a time, so this means our reading probably broke (a parser change, a
  change in DART's amounts or units, a bad cache), not 20 companies misfiling at once. The site keeps yesterday's data.
  First read the run's "!! 공시 단위:" lines: if they share one reason or one kind of report, fix that in the code (a PR,
  with tests) and run again. Never raise the number of 20 without Jack.
  It keeps failing until it is fixed: a failed run publishes nothing, so the next run compares with the same previous
  publish and counts the same companies as new. There is no way to wave it through; if the 20 turn out to be real,
  unrelated filing mistakes (never seen: the whole flagged population was 2 on 2026-11-13), tell Jack with the list.
  The first publish after #118 counts every flagged company as new (the previous file has no flags). Watch the
  first runs on a new reporting quarter (2026 Q3 reports: deadline 2026-11-16), when the income, cash-flow and
  quarter-EPS checks first see about 2,200 new reports in one publish.
- **FAIL "공시 단위 확인 기록 (unitChkCover)"**: the previous publish had the check's record and this run's data.json does
  not (or it is not version 1). The pipeline writes it on every run whatever DART or the cache does, so this means the
  code that runs the check or writes the record is missing: first check which commit the run used and that
  `fetch_data.py` `main` still calls `unit_guard` and writes `"unitChkCover"`. When the record's shape changes on purpose,
  bump `v` and change `validate_data.py` `check_unit_ran` in the same PR (the gate accepts only the version it knows, so
  an unchecked shape never passes).
- **FAIL "unitChkCover.hit = unitChk 종목 수"**: the number of companies the check flagged differs from the stocks marked
  in data.json, so something after the check added, dropped or changed stocks or marks. First compare the run log's
  "공시 단위 확인: N곳 비움" with the marked stocks, then look at what `main` does between `unit_guard` and writing
  data.json.

## Companies read with a corrected unit (gate warning "공시 단위를 고쳐 읽은 회사")

When a Korean company files a quarterly report with the wrong unit printed over the numbers (천원 over numbers in 원, so
every amount is 1,000 times too big), the pipeline (`fetch_data.py` `unit_fix_quarter`) divides that report only if it
can prove the factor for each statement separately: the balance sheet by the report's own previous year-end column against
the 사업보고서, the income statement and the cash-flow statement by the report's own previous-year column against last
year's same-quarter report. Then every statement must agree with a figure the unit cannot touch, including a statement
"proven" at 1 (last year's report can be wrong in the same statement): the income statement through profit ÷ the
report's own basic EPS, the balance sheet through 자본금 ÷ 액면가 (or the income statement's anchor at the same factor),
the cash-flow statement only at the factor of an anchored statement — each within 1/8 to 8 times today's share count. Any
anchor that can be computed and disagrees stops the repair. It never divides when last year's report or the 사업보고서 is
the odd one out, nor statements not in won (no anchor there). Anything it cannot prove is left as filed, and the unit check
(`unit_guard`) blanks the company's numbers as before. In a divided report the hybrid-securities distribution (자본변동표)
cannot be proven, so it is blanked and EPS and BPS use the "hybrid not placed" basis, as for any such company. A divided
company carries corp.json `unitFix` (the report and the factor per statement).

The gate fails a malformed `unitFix` (not a list, factors other than 1,000 or 1,000,000, a bad report name, a report other
than the company's `bq`, or `unitFix` together with
`unitChk`), and warns by name about every company read with a corrected unit, every day, so a person opens that filing on
DART. A company goes on the list `UNIT_FIX_CHECKED` in `validate_data.py` only with Jack's yes (same steps as the low-PBR
list above: Claude checks the filing, asks Jack in one line with the evidence, and on his yes adds the stock code →
`unitFix` (exactly the record in corp.json), `date` and `why` with the filing's `rcept`). An entry stays quiet only while
the record is the same; a new report divided, or a different factor, is named again. The list is empty today.

Known limit: the pipeline only ever divides this year's latest quarterly report. If a company never refiles the faulty
report (for example 진코스텍's 2026 반기보고서), a year later (2027.2Q as the latest quarter) that report becomes "last
year's same quarter", nothing divides it, and the unit check blanks the company again until the next quarter is the latest;
the gate's "공시 단위 확인 회사 바뀜" warning names it when that happens.

## A dated being-fixed line left after the re-read (gate warning "다시 읽은 뒤 '고치는 중' 줄이 남을 국내 회사")

Until the DART re-read, both apps showed "PER과 EPS는 계산 방법을 고치는 중이라 11월 10일에 바뀔 수 있어요." wherever a Korean PER, EPS or
ROE appeared. Since the re-read (corp.json `epsBasis` "owners") the apps drop it for every company whose `epsIn.b` is o, s or t
(`src/repair.js` `epsFixNeeded`), and the old app's 04 card shows it only with an EPS (Jack Q3, 2026-11-14). A company with a PER,
EPS or ROE but no valid `epsIn` (not a foreign issuer, not statements in another currency, not the unit check) would show that
line again with a past date. The gate warns by name (`check_eps_line_left`; 0 on 11-14). An EPS without a receipt already fails
"EPS·BPS 영수증 모양"; this row also names a company with only a ROE. It only warns, because one outdated note should not hold
back a whole publish. What to do: look at that company's `epsIn` in the run log and fix the pipeline's reading of it.

## Korean price series gate rows (국내 시계열 점검)

Each Korean stock's price series comes from Naver (FinanceDataReader), which is an adjusted series: after a split,
consolidation (병합), capital reduction (감자) or bonus/rights issue (권리락), Naver rescales every earlier bar to the new
basis. The pipeline then replaces the last ~19 sessions' bars with that day's official close (listing file 시가총액 ÷
상장주식수), because Naver's bar is the last trade including Nextrade after-hours. Until 2026-11-14 it did so on every
day, also on days before such an event, where the official close is on the old basis: 에쎈테크 and 인지디스플레 (5:1
consolidation) showed a 52-week low of 591 and 726원, STX (capital reduction during a halt, reference price 3,530 →
18,360) 3,530원, and 15 other stocks (CMG제약, 엘앤씨바이오, 코나아이 …) had the same kind of wrong low, high, drawdown,
volatility and beta.

Now (`fetch_data.py` `kr_ref_links` and `pin_why_not`) the pipeline first reads KRX's reference price (기준가) from each
listing file: Close − Changes. On an ordinary day it equals the previous file's official close; on a split, consolidation,
capital reduction, ex-rights day or a re-listing after a halt KRX sets a new one. A day's bar is replaced only when:
- no reference-price change happened between that day and today, and the official close is within 5% of Naver's bar
  (`PIN_PX_TOL`), or within 30% (`PIN_REF_TOL`, a big after-hours day) when the share count is within 2% of today's
  (`PIN_SHR_TOL`); or
- the reference price cannot be checked for that stretch (a row missing where the files around it have one, the Changes
  value missing, or a trading day without a final listing file in between): only when the share count is within 2% of
  today's **and** the close within 5% of Naver's. The share count alone is not enough: with a bonus issue the price
  changes on the ex-date and the new shares list weeks later (코나아이, 11-13).

A stock listed during the 19 sessions has no row in the files before its listing; those links are counted as "new
listing", not "unchecked" (there is no official close to copy before the listing anyway, and the same both-checks rule
applies). Before any of this, each Naver series is cleaned (`naver_clean`): a date that appears twice with different
values is left out (neither value is trusted), a date twice with the same value is kept once, and a zero, negative or
infinite value is left out. The run log says so loudly with the stock, date and values ("!! 네이버 시계열 같은 날짜 두
번"); on 2026-11-13 there were none in 2,474 series.

On 2026-11-13 the reference prices showed 18 stocks with a new basis in the 19 sessions (13 consolidations or capital
reductions, 5 ex-rights days), 14 new listings and none unchecked. The rule kept 165 of 39,778 bars as Naver's, in 23
stocks: 157 bars before a basis change in the 18 stocks, and 8 bars in 5 stocks more than 5% apart on a day the share
count had changed by more than 2%. After the replacement, `pin_audit` re-checks the finished series against Naver's own:
every bar that differs must be that day's official close and allowed by the rule. data.json `krSeries` carries the counts
(`ref.breakStocks`, `ref.unknownStocks`, `ref.newStocks`, `kept`, `bad`) and the moves below. The run log has one line per
step ("네이버 시계열 점검", "KRX 기준가 연결", "고치지 않고 네이버 봉 그대로 둔 봉", "공식 종가 고정 자기 점검", "한국 시계열 하루
±30%"). "KRX 기준가 연결" is loud when more than 100 stocks show a new reference price (the Changes column may have changed
meaning: fewer bars get replaced, none wrongly) or when any stock could not be checked; new listings alone don't make it loud.
Two gate rows read `krSeries`:

- **FAIL "국내 시계열 공식 종가 고정 자기 점검 (krSeries.bad)"**: a bar differs from Naver's series without being an allowed
  replacement, or `krSeries` is malformed, or it is missing while the previous publish had it. It only fires on an error in
  our own code: an outside source problem (Naver, a listing file) only means fewer bars are replaced, and a duplicate or
  broken Naver date is cleaned before the check. But not every error of ours fires it: the check reuses the pipeline's own
  rule and reference-price chain, so it catches a later step that changes bars (for example a new step that writes
  official closes into older days) or a drift between the pinning and the rule, while a bug in the chain itself is guarded
  by the tests (`tests/test_kr_pin_basis.py`, real 11-13 files). The run log's line "!! 공식 종가 고정 자기 점검"
  names the stocks, dates and reasons (`basis` a different basis · `far` too far from Naver's bar · `shr` share count
  unknown · `notOfficial` not that day's official close · `added` · `dropped`). Fix the code (a PR, with tests); never widen
  the 2%, 5% or 30% without Jack (a safety rule). The site keeps yesterday's data until then.
- **WARN "국내 시계열 하루 가격 제한폭 넘는 움직임 (경고만)"**: a stock's series (the three years the numbers use) has a day
  that moves more than the daily limit (±30%; KONEX ±15%), beyond what one Nextrade bar can add (5%: +36.8% / −33.3%).
  Its 52-week range, volatility, beta, drawdown or returns include that move. The row names each stock with the date, the
  move and a cause: `우리 고정이 만든 움직임` (Naver's own series has no such move there, so a replaced bar made it: usually
  an official close next to a big after-hours Naver bar just outside the 19 sessions, which is fine; if the stock is also
  named by the FAIL row, fix the code), `거래정지 뒤 재개` (after 3 or more unchanged bars or a gap: usually a 감자 Naver did not rescale, e.g.
  에이프로젠 +1,446% on 2026-05-08), `하루만 튄 봉` (one bad Naver bar that comes straight back, e.g. 티이엠씨 2023-12-28)
  or `그 밖`. On 2026-11-14 it named 18 stocks, all Naver's own; it is expected to warn every day until those days leave the
  three-year window or Naver corrects them. A newly named stock: compare Naver's chart with the KRX listing (상장주식수,
  기준가 = Close − Changes) for that date. Since 2026-11-14 every named stock's numbers are blanked (next paragraph).
  본시스템즈 (KONEX, 17,500 → 1,176,000원 since its 2025-09 listing, in +15% steps on rare trades) is real and not named.

**Stocks with a broken price history (2026-11-14, Jack: "Q2: (a), this week"; evening: "hide only the numbers whose
calculation window includes the bad day").** Whatever stocks the day's run names in `krSeries.jump` (18 on 2026-11-14:
에이프로젠, BYC우, 아센디오, 폰드그룹 …; the list changes day to day, nothing is hard-coded) are marked by `fetch_data.py`
`mark_px_bad`, right after the series check. For each, it blanks the numbers whose calculation window contains one of its
move dates, reading each window from the calculation itself (`validate_data.PX_BAD_WIN`):
- the whole series (about three years plus 40 days, `YEARS = 3`), always, because the moves are found in that series: 변동성,
  베타 with its 표준오차 and day count, 알파, 3년 수익률, 샤프, 최대 낙폭, 상승 월 비율 and the 저변동 (lz) score;
- the last 252 bars (`px.tail(252)`, `px.iloc[-252]`): 52주 최고 · 최저, 1년 수익률 (mom) and the 추세 (mz) score;
- the last 64 bars: 3개월 수익률 (r3); the last 22 bars: 1개월 수익률 (r1).

The stock carries `pxBad` (the date of its latest such move) and `pxBadF` (the blanked fields), in data.json and corp.json;
`krSeries.hidden` lists the codes. Scores and lists are made without the blanked numbers only: a stock with only old bad days
keeps its 52주 range, short returns and 추세 score (it stays in 홈's 추세 list) but leaves 낮은 변동성, the 2022 estimate and the
yearly swing. On 2026-11-14, 9 of the 18 have their 52주 range blanked (a move in the last 252 bars: 003060, 007460, 007610,
009310, 012170, 210120, 250030, 331660, 472850) and 9 keep it (only older moves: 001465, 012210, 107640, 110790, 121890, 227420,
229500, 311060, 425040). Lines: where the 52주 range is blanked, "과거 주가 기록 일부에 오류가 있어서 52주 범위와 출렁임·위험
숫자는 비워 두었어요." once per screen (2.0 company page header; 예전 뱁새 기업분석, 기업 비교, 종목 고르기); otherwise "과거 주가
기록 일부에 오류가 있어서 이 숫자는 비워 두었어요." in each blanked number's place. The run log says "!! 과거 주가 기록 오류(…)로
숫자를 비운 국내 종목: N (52주까지 a · 52주는 보임 b) — …" with the fields blanked, and "추세(mz) · 저변동(lz) … 필수 종목 …".

How long a mark lasts: while a bad bar is inside the series window (not 252 days). It clears by itself, and the numbers come
back, when Naver fixes the bar or the bar ages out: 110790 크리스에프앤씨 (2023-10-20) around 11-28 and 121890 에스디시스템
(2023-10-23) around 12-01, which takes the count from 18 to 16. A stock moves from "52주까지" to "52주는 보임" by itself about a
year after its last bad day. Repairing the history: "Repairing the broken histories" below (#182; switch ON since the switch-on PR, with Jack's screen
line). Gate rows:

- **FAIL "과거 주가 기록 오류 종목의 숫자 비움 (pxBad)"**: a published stock named in `krSeries.jump` still has one of its
  `pxBadF` numbers (data.json or corp.json), or its 52주 range is missing although not in `pxBadF`; or `pxBadF` breaks the window
  rules (the whole-series fields missing, part of a window, a short window without the longer one, or a move within 340 calendar
  days of `pxDate` with the 52주 window not blanked: 252 bars can't be shorter than 351 days; 85 days for 3개월, 28 for 1개월); or
  the lists disagree (`jump` codes, `krSeries.hidden`, the marks), a mark is not the latest move date, or corp.json differs. It
  only fires on an error in our code: fix the code in a PR. A file without `krSeries.hidden` (the format before 2026-11-14) is
  only a warning, unless the previous publish had it or a stock carries a mark. The site keeps yesterday's data until then.
- **FAIL "새로 생긴 과거 주가 기록 오류 종목 수 (10종목 이상이면 실패)"** (`PX_BAD_NEW_FAIL`, Jack 2026-11-14: "block the publish
  … when many stocks newly break in one run"): stocks in today's `krSeries.jump` that were not in the previous publish's. The
  2026-11-14 list's 21 moves fall on 20 dates over three years, at most 2 stocks on one day (2026-05-08, two 에이프로젠 group
  stocks after one 감자), so a daily run names 0–2 new stocks. 10 or more means Naver's adjusted series or our pinning broke
  for many stocks at once (2026-11-13's pinning bug hit 18 at once): read the run log's jump line and the newly named stocks
  in the summary before anything else. Without a previous publish (live checks) it is not compared.
- **The three must-have rows** (005930, 000660, 005380, 015760, 105560, 035420, 012450; Jack 2026-11-14: "warn when one is
  affected; block the publish when two or more must-haves are affected"):
  - "필수 종목 추세 · 저변동 순위 (mz · lz)" (new): a score missing without a correct mark fails, with the reason.
  - "필수 종목 52주 최고·최저 (야후)" and "필수 종목 새 칸" (existing; changed with Jack's yes, 2026-11-14): a 52주 range or beta
    error blanked by a correct mark (in `krSeries.hidden`, consistent per `px_bad_problems`) is passed as a warning naming the
    stock.
  - One correctly marked must-have: each row that has something blanked for it warns (the 52주 row only when its bad day is
    inside the last 252 bars; a must-have with only old bad days keeps its 52주 range, so that row just passes). Two or more:
    every such row fails. So if both must-haves have only old bad days, "52주 (야후)" passes and the mz·lz and 새 칸 rows block
    the publish (저변동 and beta are whole-series numbers, always blanked). A blank without a correct mark fails as before. On 2026-11-14 none of the 296 Korean stocks worth 1조원 or more had an unexplained move (the largest named stock
    was worth 0.39조원). If it happens, look at its Naver chart and the KRX listing for that date first; never loosen a row.

Standing daily warnings until the repair PR: "국내 시계열 하루 가격 제한폭 넘는 움직임 (경고만)" (the 18 names), and "국내
beta 채움" and "국내 vol 채움" at 96.8% (floor 95%, warning under 97%; 2,395 of 2,473: volatility and beta are whole-series,
so every marked stock blanks them). 45 more marked stocks are still a pass; the 46th would fail both rows.

### Repairing the broken histories (과거 주가 병합 보정 · `KR_PX_REPAIRS` · since #182, switch ON)

Jack's Track 1 item 4 (2026-11-24): "repair the broken price history for the 18 stocks (old share consolidations)". Most of the
named moves are a share event Naver did not rescale. `fetch_data.py` `kr_px_repair` multiplies the bars before such an event by
the event's factor, right after `naver_clean` and before everything else in `one()` (official-close pinning, `pin_audit`, the
`c1w` Naver pick, `kr_jumps`, every number). A repaired stock simply leaves `krSeries.jump`, so `mark_px_bad` no longer blanks it
and its numbers come back. No gate rule changed: the pxBad FAIL row, `PX_BAD_NEW_FAIL` and the must-have rows are as before.

**Switch `KR_PX_REPAIR_ON` (True since the switch-on PR, with Jack's line).** A number built on a history 뱁새 itself corrected
says so on screen (CLAUDE.md say-why). `tests/test_kr_px_repair.py::test_switch_is_on_with_jacks_two_lines` pins the switch ON
together with Jack's two approved lines (`co.pxAdj.share`, `co.pxAdj.bonus` in `docs/tasks/v18.3-approved-in-chat.md`, the same
text in `src/copy/v2.js` and the old app's `src/fixnote.jsx`).

**What users see.** One line per kind of event, under the numbers that rest on a repaired history, on the screens that showed the
pxBad line before:
- share event (병합 · 감자 · 분할, `k` merge · split): "{date}에 주식 수가 바뀌어 그 전 주가는 지금 1주 기준으로 다시
  계산했어요." (Jack, 2026-12-13, his wording)
- 무상증자 권리락 (`k` bonus): "{date}에 무상증자가 있어 그 전 주가는 지금 1주 기준으로 다시 계산했어요." (Jack, 2026-12-13, his
  wording)
- `{date}` is the event's first bar on the new basis, written like every other past date in the app ("8월 28일" this year, "2025년
  3월 6일" before). Two events of one kind on one stock (012170: 2025-03-06 and 2026-08-28) give one line with the later date; a
  share event and a 무상증자 on one stock give two lines, oldest first.
- 2.0: the company page header, under the 52주 bar (all tabs); 두 종목 비교 under 연 변동성 (or under the beta band when volatility is
  not shown). 예전 뱁새: 기업분석 under the β line, 기업 비교 (card and table), and the 종목 고르기 row's open detail under the 52주
  block. Korean screens only.
- **A repaired number never shows without its line (#224 review B1).** Every other screen reads the stock's `pxAdjF` fields blank
  ("–"), exactly as for a pxBad stock, and the stock drops out of any list or rule that needs them. Not covered (no line, numbers
  blank): 2.0 홈, 내 기준으로 찾기, 종목 순위 (stocks/today), 포트폴리오 risk, 만들기 pick cards, the 추세 · 저변동 기준 (engine `mz` ·
  `lz`), 매수 계획; 예전 뱁새 시장 지도, the screener, the collapsed 종목 고르기 row, 내 포트폴리오 진단 σ · β; every English screen of
  the 종목 고르기 row (2.0 has no English). 예전 뱁새 기업분석 and 기업 비교 in English mode keep the numbers with the Korean line, as
  they already do for the pxBad line. One place does it: `src/repair.js` `pxAdjHold` sets the numbers aside at load (2.0
  `src/v2/load.js`; old app `src/data.js` `mergeStocks` and `corpPxAdjHold`), and the line screens read them back with `pxAdjFull` /
  `pxAdjRowFull` (2.0 company page and its Fit ranks, 두 종목 비교; 예전 뱁새 기업분석, 기업 비교, the opened Korean 종목 고르기 row).
  A mark the app cannot read, or a kind with no approved copy, keeps nothing aside: those numbers show nowhere. The console says how
  many stocks were held and how many keep their numbers with the line.
- The line shows only when the stock is Korean, carries a valid `pxAdj` and at least one number in `pxAdjF` is actually on the
  screen; a stock that is also marked pxBad shows the pxBad line, and the repair line only where a repaired number is still shown.

**Screen marks** (`mark_px_adj`, right after the record and before `mark_px_bad`): data.json and corp.json rows of repaired stocks
carry `pxAdj` = [[first new bar, kind]…] (oldest first) and `pxAdjF` = the fields whose calculation window holds a repaired bar
(the whole-series fields always; a window's fields when an event is after its first bar). Only when the switch is on and the
stock's series was really repaired today; a stock that left the table, or whose entry was skipped, loses its mark the same run.
Repaired numbers never ship without a mark (#224 review S3): `kr_px_repair_step` builds the stock's mark (`kr_px_adj_events`, the
same function the marking uses) before it repairs; when it can't, that stock is not repaired (Naver's series, hidden with the pxBad
line as before, skip `err`, loud log). After the loop, `px_adj_mark_step` marks with the window rule; if that raises, it marks
every repaired stock with every field (`PX_BAD_DATA`, windows ignored) and logs `!!` with counts; a stock whose mark still can't be
made has its `PX_BAD_DATA` numbers blanked (loud; the gate warns "고쳤는데 표시 pxAdj 없음"). Going back to Naver's series is not
possible at that point (every number was already built from the repaired series in `one()`), which is why the check sits before
the repair.

**Backup days** (`kr_own_close_step`, 당일 확인 종가 · `pxd`): a stock carried or reused from the previous publish keeps its marks
(`KR_OWN_KEYS` holds `pxAdj` · `pxAdjF`), and its `krSeries.adj.fix` entries are copied from the previous publish with `pxd` (the
price date they were computed on), so the record, the marks and the numbers stay together. The log says "옮겨 실은 종목의 과거 주가
병합 보정 사건 n건 (krSeries.adj · pxd)", loudly when a carried mark has no entry in the previous record. A previous publish with
the switch off contributes nothing. Entries of stocks no longer published are dropped.

**Rollback — what happens when they all go back at once after a switched-on publish (#182 review, Fable S2; #224 review S1 and
round 2).** Once a
switched-on run has published, the repaired stocks are out of `krSeries.jump` in the last successful publish. Anything that then puts
them all back at once — reverting #224 as one PR, turning `KR_PX_REPAIR_ON` off, or a bug that makes the repair raise for every table
stock — puts 10 stocks (the 12-08 publish; up to 11, since 110790's event has left the three-year window) back into
`krSeries.jump` in one run, and the FAIL row "새로 생긴 과거 주가 기록 오류 종목 수 (10종목 이상이면 실패)" (`PX_BAD_NEW_FAIL`) stops
the publish.

**Revert or fix forward? (#224 review round 2 and the reviews of the 12-13 changes; Jack's yes of 2026-12-13; CLAUDE.md "After every
merge", step 3, says revert right away when something is wrong.)** Jack, 2026-12-13 (verbatim): "fixing forward after the first
publish is fine, but only if the fix lands the same KST day. If the site shows wrong prices and you can't fix it that day, revert as
usual."

**When a change reaches the site.** Only at the next successful publish. After merging a fix, a removal or a revert, the session
starts a manual run on `main` right away (`dart=cache`, `timer` off; never a second full-DART run in a KST day). The hold step
(`tools/publish_hold.py` `same_day_decision`) then decides:
- **Primary-source day** (the last publish's `pxSrc.px` is `listing`): the manual run publishes ("같은 기준일 · 1차 출처 — 예전 그대로 발행해요"), so
  the change lands the same KST day.
- **Backup day** (`pxSrc.px` is `daum+yahoo`, `PX_SRC_FB`): a run with the same price date publishes only if it confirms more closes
  than the last publish (or brings a newer US date); otherwise it is held as "same". That can't be counted on, so **on a backup day
  the wrong prices stay on the site until the next new-date publish (normally the next morning), whatever path is taken: fix
  forward, removal or revert.** Jack's same-day condition can't be met on such a day. Tell him so right away, and still take the
  fastest path below.
- A KST day can have two successful publishes (`data`: 12-09 at 00:51 and 06:41, 12-11 at 01:00 and 06:33; a late run, then the
  morning run), so the cap below counts publishes, not days.

**One cap for every removal: at most 7 − K stocks off per successful publish.** `PX_BAD_NEW_FAIL` fails when 10 or more stocks are
in today's `krSeries.jump` but not in the last *successful* publish's, so 9 is the most one publish can take; a normal day adds 0–2
newly broken stocks of its own, and 7 leaves room for them (10 − 1 − 2). A held or failed run doesn't move that baseline.
- **K** = stocks already taken off the table that the last successful publish has not counted yet: still carried or reused on a
  backup day (in `pxSrc.own`), or left out of the publish after 5 trading days without a confirmed close. Each one turns up as new
  the publish its own close comes back, which can be the same publish as the next batch. Check: removed stocks not in `krSeries.jump`
  of data.json on `data` (ignore one whose event has left the window, like 110790):
  `git show origin/data:data.json | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(set(sys.argv[1].split(',')) - {j[0] for j in d['krSeries']['jump']}))" 003060,007460`
- Example (the 11 stocks the table can still repair): 7 off, 4 of them carried that day (009310 and the three KONEX stocks), so 3
  count. At the next publish the other 4 off, the 4 coming back and a normal day's 2 make 10: FAIL, and FAIL again on every run until
  a PR fixes it. With K, the second batch is at most 7 − 4 = 3 (3 + 4 + 2 = 9, PASS), and the last one comes off after that.
- A dry run of the removal's branch shows the margin ("새로 N종목": N must stay under 10) only against the real last publish. The gate
  compares with the branch's own data.json (`--prev-ref` defaults to `HEAD`), so merge `main` into the branch first, or start the dry
  run with `prev_ref` = `data`.

**The tests a removal changes (Jack's yes needed; asked 2026-12-14).** Taking a stock off `KR_PX_REPAIRS` fails tests in
`tests/test_kr_px_repair.py` that use the table as it is (simulated on this branch: each of the 12 stocks off in turn and the
switch off, in the two repair test files; the whole suite with the table emptied fails nothing else, and no other test names the
table or the switch):
- every removal: `test_table_entries_are_well_formed` (the count line: 13 entries, 12 stocks), the removed entry's own
  `test_each_table_entry_fits_the_real_naver_bars` case(s), and the `rep_rows` tests `test_record_when_off` and
  `test_record_when_on_and_loud_skips` (they read every entry);
- by stock: `test_known_values` (001465, 003060, 012170, 425040, 472850), `test_one_stocks_repair_error_rehides_only_that_stock`
  (001465, 003060, 007460), `test_a_repair_whose_mark_cannot_be_made_is_not_done` (003060, 007460; the "never a repaired number
  without its line" test), `test_konex_limit_is_used` (311060);
- switching `KR_PX_REPAIR_ON` off: `test_switch_is_on_with_jacks_two_lines` (the pin).

003060 and 007460 are a pair (two 에이프로젠 companies, the same 15:1 merge, both re-listed 2026-05-08), so a wrong factor there likely
takes both off together, and the two behaviour tests above use exactly those two.

What may change under Jack's yes, and nothing else: the removed entry's own fit and value checks (its
`test_each_table_entry_fits_the_real_naver_bars` case and its lines in `test_known_values`), the table counts in
`test_table_entries_are_well_formed`, and, for the switch-off, the pin. The other five (`test_one_stocks_repair_error_rehides_only_that_stock`,
`test_a_repair_whose_mark_cannot_be_made_is_not_done`, `test_konex_limit_is_used`, and the two `rep_rows` tests) keep every check:
they get a test-local copy of the original entries and pass it as `table=` (`kr_px_repair_step`, `kr_px_repair` and
`kr_px_adj_step` all take it; the mark itself, `kr_px_adj_events`, reads no table). Checked on a scratch copy of this branch: with
003060, 007460 and 311060 off, and with the table emptied and the switch off, only the checks named here failed, and the five passed
with every assertion. (Changing only the counts would not do for the `rep_rows` tests: their 11-21 jump list still names the removed
stock, so the log would name it under "아직 확인하지 않은 움직임" and their check that this never appears would fail too.)

Asked 2026-12-14: "When a repaired stock shows wrong prices and comes off the repair table (or the switch goes off), may these test
lines change in the same PR, without asking you first: the removed entry's own fit and value checks, the table's entry and stock
counts, and the switch pin? The other tests that use these stocks keep every check by using their own copy of the original
entries." **Jack's answer (2026-12-15, design chat, relayed by Jack): "Yes. Change only that stock's tests, and list each one by name under 안전 규칙 변경."** So a removal PR changes only those lines,
adds the copy where a test needs it, names each change by name under 안전 규칙 변경, and never restructures the tests.

(a) **Before the first switched-on publish lands** (the first daily run after the merge that publishes; until then data.json on the
`data` branch carries no `pxAdj` mark), a one-PR revert of #224 is safe and is the normal CLAUDE.md revert: the last successful
publish still has these stocks in `krSeries.jump`, so nothing re-enters it, and `main`'s app reads that data as it does today.
Before relying on it, check that no daily run is in progress: a run that checked out `main` before the revert merged runs #224's
code and can still publish switched-on data after it. If one is running, look again once it has ended; if it published (`pxAdj` in
data.json on `data`), (a) no longer applies.
(b) **After it, fix forward only when the fix lands the same KST day** (a primary-source day, with the manual run above): a code fix,
or taking the wrong stocks off the table (inside the cap, with the test edits above). Anything bigger is not a fix forward: it is the
way out below.
(c) **If the site shows wrong prices and the fix can't land that KST day, take the affected stocks off the repair table right
away.** This is how "revert as usual" is done after the first switched-on publish without tripping a safety check.

- Remove them from `KR_PX_REPAIRS` in a PR, **at most 7 − K per successful publish** (the cap above), with the test edits above,
  then start the manual run.
- **More wrong than the cap allows:** the rest come off after the next successful publish, so getting them all off takes more than
  one publish. That part of Jack's same-day condition can't be met without loosening the stop row, which is never done; tell Jack.
- **On a backup day nothing lands that KST day** (above): tell Jack right away that the wrong prices stay until the next new-date
  publish.
- Those stocks go back to Naver's series, back into `krSeries.jump`, and back to blanked numbers with the existing pxBad line, as
  before #224: no code revert and no gate change.
- **Except a stock carried on a backup day** (`PX_SRC_FB`): a stock whose own close isn't confirmed that day is carried or reused
  from the last publish (`kr_own_close_carry`, for up to `KR_OWN_CLOSE_MAX_DAYS` = 5 trading days) with its repaired numbers and its
  `pxAdj` line (`KR_OWN_KEYS` holds `pxAdj`), so the removal doesn't reach that stock's screen until its own close comes back: the
  line stays, and so do the wrong prices. The likely ones: the KONEX table stocks (227420, 311060, 331660) and 009310 (halted;
  carried on the 12-08 publish, a backup day). After the removal's publish, check `pxSrc.own` (`codes` carried, `reuse.codes`
  reused) and the removed stocks' `pxAdj` in data.json on `data`, and tell Jack which removed stocks are still carried (they are
  in K):
  `git show origin/data:data.json | python3 -c "import json,sys; d=json.load(sys.stdin); print((d.get('pxSrc') or {}).get('own')); print([s['t'] for s in d['stocks'] if s.get('pxAdj')])"`.
- Tell Jack right away.
- Never a one-step code revert after the first switched-on publish. The next run would put every repaired stock back into
  `krSeries.jump` at once, so with 10 or more (the 12-08 publish has 10) `PX_BAD_NEW_FAIL` stops that publish and every later one
  (below). Meanwhile the site keeps serving the switched-on files, which the reverted app (`main`'s code knows nothing of `pxAdj`)
  shows with their repaired numbers on every screen and no line: both disasters at once. Never loosen the row.

(d) **An app-only revert** (`src/` and the built pages back to `main`'s, the pipeline left on) has the same problem from the next page load: repaired numbers on every screen with no line. That breaks a locked
product rule (every adjusted number says why), so it is Jack's call, never an automatic step.

**The way out of the feature after the first switched-on publish** (the staged plan; the only way out, which (c) starts), without
changing any gate threshold:
1. Remove entries from `KR_PX_REPAIRS` in a PR, **at most 7 − K stocks per successful publish** (the cap above), with the test
   edits above. Each removed stock goes back to Naver's series, back into `krSeries.jump`, and its numbers are hidden with the pxBad
   line as before; its repair line goes away the same run (except a carried stock on a backup day, (c)).
2. Repeat after each successful publish until the table is empty (at least two publishes for today's 10).
3. Wait for a successful publish whose data.json on `data` has no stock with `pxAdj` (the second line of the check in (c) prints `[]`). An empty table
   is not enough while a carried stock still has its mark.
4. Only then switch `KR_PX_REPAIR_ON` off and revert the code (app and pipeline). Before that publish, a reverted app (`main`'s app
   ignores `pxAdj`) would show repaired numbers with no line, and `main`'s `KR_OWN_KEYS` has no `pxAdj`, so a backup day would carry
   a stock's repaired numbers without its mark.
- To undo one wrong entry fast, remove just that entry (1 stock, or the pair 003060 · 007460).
- Never touch `PX_BAD_NEW_FAIL`, the pxBad FAIL row or the must-have rows for this.
- **If a run stops on that row anyway, every later run stops too, and the site stays stale.** The row compares today with the last
  *successful* publish, which still has the stocks repaired, so the same 10 count as new on every run. Nothing fixes itself: this is
  an emergency (CLAUDE.md). Fix the code (when a bug makes the repair raise for every table stock, editing the table changes
  nothing), put the entries back, or stage the removal by hand as above (at most 7 − K off against the last successful publish), in
  a PR, then run again.
Checked on the 12-08 data with a simulation (switch-on copy vs real publish, `check_px_bad`): switch-on day "새로 0종목" PASS;
5 removed "새로 5종목" PASS; the other 5 at the next publish "새로 5종목" PASS; switch off with the table empty "새로 0종목" PASS; all
10 at once "새로 10종목" FAIL, and FAIL again on the next run against the same last publish.
A failure inside one stock's repair is contained: `kr_px_repair_step` catches it, that stock alone keeps Naver's series (hidden as
before, skip `err`, loud log line), and every other table stock is still repaired (tested).

**Which events, which factor.** Only events whose factor two independent sources agree on are in the table `KR_PX_REPAIRS`
(stock, date of the first bar on the new basis as `krSeries.jump` names it) → (factor, optional first bar, kind, sources). Factor
= new basis ÷ old basis (10 → 1 consolidation: 10; 1 → 10 split: 0.1).
- 병합 · 감자 · 분할: the listed-share ratio (= the filed ratio, what a holder actually had). The KRX 기준가 on a 감자 re-listing day
  is the opening auction price (50–200% range), so it can differ from the ratio by the day's real move (에이프로젠 5,070 vs 293 × 15 =
  4,395). Naver's own rescale (where it did one) uses 기준가 ÷ previous close instead, e.g. 003060's 2024 10:1 감자 at 9.568 and 304840's
  2026-11-20 2:1 at 2.175; those stocks are not in `krSeries.jump` and are left as Naver has them.
- 무상증자 권리락: KRX 기준가 ÷ the previous close (the new shares list weeks later, so the share count does not move that day).
- An exact ×2 or ×0.5 after a halt is not enough on its own: 121890's re-listing auction hit exactly 200% (739 → 1,478) with no share
  event, and 229500's base is exactly half with nothing else to confirm it.
Sources read on 2026-11-24 (no DART calls): KRX listing files in `fdr_krx_data_cache` (2026 dates only: `Stocks`, `Close − Changes`),
Daum daily quotes (KRX official close, change, listed shares), Naver daily quotes (equal to KRX before Nextrade started in 2025-03;
KONEX is not on Nextrade) and Yahoo's split records (yfinance `Stock Splits`).

| Stock | Event (first new bar) | Factor | Kind | Agreeing sources |
|---|---|---|---|---|
| 001465 BYC우 | 2024-04-17 | ×0.1 | 1 → 10 split | KRX 기준가 19,890 = 198,900 × 0.1 · shares 215,385 → 2,153,850 · Yahoo 1:10 |
| 003060 에이프로젠바이오로직스 | 2026-05-08 | ×15 | 15 → 1 감자 | shares 198,407,845 → 13,227,189 (KRX file, Daum) · Yahoo 15:1 |
| 007460 에이프로젠 | 2026-05-08 | ×15 | 15 → 1 감자 | shares 329,305,030 → 21,953,668 (KRX file, Daum) · Yahoo 15:1 |
| 009310 참엔지니어링 | 2026-05-11 | ×5 | 5 → 1 (halted) | shares 21,885,074 → 4,377,014 (KRX file, Daum) · price 1,065 → 5,330 at the same cap · Yahoo 5:1 |
| 012170 아센디오 | 2025-03-06 | ×10 | 10 → 1 감자 | shares 103,569,488 → 10,356,948 (Daum) · Yahoo 10:1 |
| 012170 아센디오 | 2026-08-28 | ×5 | 5 → 1 | KRX 기준가 3,740 = 748 × 5 · shares 20,250,194 → 4,050,038 · Yahoo 5:1 |
| 012210 삼미금속 | 2025-04-24 | ×2 | 2 → 1 (KONEX then) | Yahoo 2:1 · KRX 기준가 4,000 vs 1,998 × 2 = 3,996 |
| 110790 크리스에프앤씨 | 2023-10-20 | ×0.5 | 1 → 2 split | KRX 기준가 9,480 = 18,960 × 0.5 · shares × 2 · Yahoo 1:2 |
| 227420 도부 | 2024-01-19 | ×2 | 2 → 1 (KONEX, halted) | KRX 기준가 1,808 = 904 × 2 · Yahoo 2:1 |
| 311060 엘에이티 | 2024-01-25 | ×0.5 | 1:1 무상증자 권리락 (KONEX) | KRX 기준가 4,135 = 8,270 × 0.5 · Yahoo 1:2 |
| 331660 한국미라클피플사 | 2026-05-06 | ×0.2 | 1 → 5 split (KONEX) | KRX 기준가 3,290 = 16,450 × 0.2 · shares 1,100,000 → 5,500,000 · Yahoo 1:5 |
| 425040 티이엠씨 | 2024-01-02, from 2023-12-28 | ×0.5 | 1:1 무상증자 권리락 | KRX 기준가 25,800 = 51,600 × 0.5 · Naver rescaled every earlier bar by 0.5 but missed 12-28 · Yahoo 1:2 |
| 472850 폰드그룹 | 2026-01-02, from 2025-12-30 | ×5,660/10,060 | 무상증자 권리락 | KRX 기준가 5,660 = 10,060 × 0.5626 · Naver rescaled every earlier bar by 0.5626 but missed 12-30 (Yahoo 1:1.780175, 0.15% off) |

Not repaired (still hidden, reason in the log from `KR_PX_NOFIX`): 007610 선도전기, 121890 에스디시스템, 206950 볼빅 (real moves after a
halt, no share event), 107640 한중엔시에스 and 250030 진코스텍 (KONEX → KOSDAQ transfer listings), 210120 빅텐츠 (one Naver bar, 1,552 on
2026-10-08, is not the official close 2,345 — not a share event; replacing that bar is a different fix), 229500 노브메타파마 (one source
only), 304840 타임X AI (2:1 감자, but ×2 still leaves +41% on the re-listing day; Naver has since rescaled it by 기준가 ÷ close, so it
should leave `krSeries.jump` by itself).

**Every run re-checks each entry** on the series it just downloaded (`kr_px_repair`). For each boundary of the event (the bar before
the event date → the event bar; with a first bar, also the bar before it → it, unless the window now starts at or after that first
bar: then the repair runs from the window's first bar and only the event boundary is checked), the raw move must be outside the
daily-limit bounds (`jump_bounds`, the same as `kr_jumps`) and inside them after the factor. This check is coarse: it only proves the
event day's move is within ±30% (KONEX ±15%), so ×12 instead of ×15 would pass for 007460. The table's two sources are the real guard;
the daily check only stops a factor from being applied to a series that has changed shape. Otherwise the entry is skipped with a reason
(`KR_PX_ADJ_SKIP`): `same` (Naver has rescaled it: never applied twice), `after` (after `pxDate`), `old` (the event left the
three-year window), `nobar`, `still` (the factor no longer fits), `conflict` (all of one stock's entries together break a boundary:
none applied), `err`. Rescaled bars are rounded to whole won, as Naver's are. Bars after the event, volume and `c1w` (official closes
from listing files) are untouched.

**Log** (every run): "과거 주가 병합 보정 (KR_PX_REPAIR_ON 켜짐 | 꺼짐 …): 고친 종목 n (m건 · 숨김에서 빠짐 x) | 켜면 고칠 종목 n (m건) —
code name date ×factor … · 숨긴 채 남는 종목 k (reason n: names …) · 표의 사건을 건너뜀 s: … · 표에 있는데 오늘 보지 못한 종목 … ·
표에 있는데 발행하지 않는 종목 …". A move on a table event's date or on its first bar counts as that event (fixed, or its skip reason);
other moves take their `KR_PX_NOFIX` reason, or "아직 확인하지 않은 움직임". With the 11-21 list the OFF line says 12 to repair (13
events) and 8 to stay hidden. Loud (`!!`) only when an entry is skipped for something other than `same`, `after` or `old`: a verified
factor no longer fits today's Naver series. Then compare Naver's chart with the table's sources; fix the table in a PR, never the
bounds.

**Record** data.json `krSeries.adj` = `{on, fix: [{t, d, f, from?, k, n, src}], skip: [[code, date, reason]]}` (published stocks
only; with the switch off, `fix` lists what turning it on would repair). **Gate** (new, warning only, never fails): "국내 과거 주가 병합
보정 (krSeries.adj · 경고만)" names each repaired stock and factor (and adds them to the summary when on); it warns on a malformed
record, on a repaired stock still in `krSeries.jump` on any date (when ON: for example a stale repair after Naver rescaled part of the
history), and on a skip other than `same` · `after` · `old`. A file without `adj` passes. Any error inside the row becomes a warning of
that row (`run_checks` wraps it), so it can never stop the gate.

**Adding an event** (a new stock in `krSeries.jump`, or the `new` reason in the log): read the event day in two independent sources
(listed shares before/after and the KRX 기준가 from the listing file or Daum, Yahoo's split record; DART's decision if the run's cache
has it). Add it only when two agree on the factor, and run `tests/test_kr_px_repair.py` (add the real bars around the event to
`REAL`). Never add an entry from the jump size alone.

**On the live copy of 2026-11-21 (pxDate 11-20), simulated with the switch on:** the 12 stocks above leave `krSeries.jump` (20 → 8
names); the gate's other rows are unchanged except "국내 beta · vol 채움" (96.6% → 97.0%, both now PASS) and the mz · lz coverage, and
230 other stocks' 추세 · 저변동 percentiles move by the re-ranking. Against Yahoo's split-adjusted closes over the same dates: for the
events inside the last year, the 52주 range and 1-year return match for 003060, 007460, 012170 and 472850 (Yahoo rounds 1/15 as
0.0667, so 003060's high is 9,660 vs 9,655); for the older events only whole-series numbers come back, and the 3-year return and
largest drop match for 001465, 227420, 311060 and 425040. Yahoo's own series is not usable for 009310, 331660 and 012210 (it applies
its split record only to the last few bars), and for 110790 it also adjusts a 2.9% stock dividend that Naver and KRX did not.

## Korean stocks with no trade or no change today (국내 거래 없는 종목 · 빈 d1)

The KRX listing file has no halt flag. A stock that did not trade on the price date (`pxDate`) has a row with volume 0, open 0
and trading value 0 (11-11 to 11-13: 135 to 141 such rows a day; on the 11-14 publish 66 published stocks, e.g. 금양, STX,
삼부토건, and 6 KONEX names). Until 2026-11-14 their `d1` was 0.00%, as if the price had simply not moved. Now (`fetch_data.py`
`kr_no_trade` · `kr_d1_split`, Jack 2026-11-14 with the design chat's lines of 2026-11-08):
- such a stock gets `noTrade: true`, its `d1` is blank and `d1Why` is `noTrade`; the reference price's change that day (0 for a
  halt; a KONEX price can move without a trade) goes to `ntD1`, which the app uses only for a portfolio's 오늘 amount, so holding
  a halted stock never takes that amount away;
- every other blank Korean `d1` carries its reason in `d1Why`: `range` beyond ±30% (a new listing, a re-listing after a halt, a
  감자, a split without that day's `splits` row; since #303 a split or merge day with that row counts against KRX's base price, see
  the next section), `new` (no official close in the previous day's file), `prev` (no usable previous-day file: then every stock, except, since
  #163, the stocks whose KRX base price matches the last publish's close to the won; see "Backup days and the first volunteer-final
  day after them" below);
- data.json `d1Blank` holds the published counts per reason, `seen` (whether no-trade could be told at all) and the source
  oddities: `odd` (volume and open 0 but a trading value that is not 0, or blank: the row contradicts itself, not marked) and
  `must` (a gate must-have stock that looked like no trade: not marked, its `d1` is computed as before, so one bad row cannot
  fail "필수 종목 d1"). Nobody is marked, and every stock shows its `d1` as before (0.00% for the halted ones), when the file
  has no Volume/Open columns (`unseen: cols`), when fewer than 90% of its rows have a number in both (`unseen: blank`: the
  columns changed to blanks; on 11-11 to 11-13 every row had both), or when more than 10% of its rows look like no trade
  (`unseen: many`, a broken file; normal days are 4.7–4.9%). All of this is decided in one pure function,
  `fetch_data.kr_no_trade_plan`.
- Limit-up and limit-down moves (exactly ±30%) keep their `d1`. Before 2026-11-14, 4,030 ÷ 3,100 − 1 came out as
  30.000000000000004%, so the limit-ups of 베셀 and 모아라이프플러스 (11-12) and 디와이에이 (11-13) were blanked. The test now
  allows only that floating-point tail (`D1_LIMIT_EPS`, 1e-9): 30.004% is still blank.

The run log says "· 거래 없는 종목 (기준일 … 거래량 0 · 시가 0 · 거래대금 0): N종목 → d1 빈 칸 · noTrade (…): names" and
"· 국내 d1 빈 칸 이유 (목록 파일): 거래 없음 … · ±30% 밖 … · 직전 거래일 행 없음 … · 직전 거래일 파일을 쓸 수 없음 …", loud ("!!")
for missing columns, a broken file, a must-have that looked like no trade, a contradicting row, or a missing previous-day file.
In the app: "{md} 거래 없음 (거래정지일 수 있어요)" for `noTrade`, "오늘 등락률은 받지 못했어요." for another blank, where the change
would show (company page header, 홈 and 포트폴리오 가진 종목 rows, the 종목 tab's lists). The 종목 순위 rows have no room for those lines:
their change spot says "거래 없음" or "등락률 없음" (Jack, 2026-11-15). Jack also approved "거래정지" for halted stocks, but the KRX listing
file has no halt field (its columns are Code, ISU_CD, Name, Market, Dept, Close, ChangeCode, Changes, ChagesRatio, Open, High, Low,
Volume, Amount, Marcap, Stocks, MarketId, lateInfoMsgCd: ChangeCode is the price direction, Dept the 소속부, lateInfoMsgCd "ME005" on
every row of 11-11 to 11-13), so a halt and a day nobody traded look the same; it stays off (`src/v2/fixnote.jsx` HALT_LABEL, and a
`halt: true` mark no source writes yet) until a halt source is added. Gate rows:

- **FAIL "국내 거래 없는 종목 · 빈 d1 이유 (noTrade · d1Why)"**: only our own values disagree (`validate_data.kr_no_trade_problems`):
  a `noTrade` stock with a `d1` number, a trading value or another `d1Why`; `d1Why` with a `d1` number or an unknown reason; a
  blank `d1` of a listing stock (cls kr, not a fund) without `d1Why`; `ntD1` on a stock that traded, not a number or beyond ±30%;
  a mark on a US stock or a fund; `d1Blank` counts that differ from the stocks, `seen` false with marks, or a stock listed in
  `odd`/`must` that is marked. It never fires on the listing file itself (Jack 2026-11-13: one source glitch must not hold
  everyone's data): fix the code in a PR. A file without `d1Blank` (before 2026-11-14) is only a warning, unless the previous
  publish had it or a stock carries a mark.
- **WARN "국내 거래 없는 종목: 목록 파일의 칸 (경고만)"**: no-trade could not be told today (`unseen`: cols · blank · many), or
  it could but no published stock was marked (normal days have 135–141 such rows: the columns may have changed meaning), or a
  row contradicted itself (`odd`), or a must-have looked like no trade (`must`). The publish goes ahead with those stocks
  unmarked. If it repeats, look at that day's listing file (FinanceData cache) before anything else; the run log has the same
  case as a "!!" line.

## Korean one-day change on a day KRX resets the base price (기준가가 새로 정해진 날의 d1, since #303)

On a 권리락 or 배당락 day (주식배당, 무상증자, 유상증자), a split, a merge, a 감자 or a KONEX base change, KRX sets that day's base
price (기준가) away from the previous close, and KRX, Naver and brokerages show the day's change against it. Until 2026-12-30 our
`d1` was the official close ÷ the previous official close − 1, so those stocks showed a false drop (12-29: ten stocks, e.g. 094170
동운아나텍 −7.29% instead of +1.77%) and split days were blank (`range`). Now, in two steps:
- `fetch_korea` only proposes (`kr_d1_reset_plan`, right after `kr_d1_split`; it changes nothing): on days the run uses the previous
  trading day's final file (`ok_prev`; the `kr_d1_base_day` path is unchanged), for stocks that traded (a no-trade stock keeps
  `noTrade` and `ntD1`) whose link breaks by the same test the 이번 주 정리 (`c1w`) rule uses (`kr_ref_links`: today's Close −
  Changes, KRX's base, is more than 1원 from the previous file's official close), `d1` = (today's official close − that base) ÷
  that base, rounded the way KRX rounds (`kr_change_ratio`: two decimals, a half away from zero). The close itself stays the
  official close. The base has one source: the same listing-file row as the official close (on a backup-source day, the Daum row
  whose close matched Yahoo's). Two checks below compare it with other numbers from that same file; neither is a second source.
- `main` applies it (`kr_d1_reset_main`, after the Korean split steps `kr_splits_step`, `kr_hold_add_resets` and the split checks,
  before data.json is built) only to a stock whose reset that day is explained by a share-count event the run already knows for that
  exact date (`kr_d1_reset_known`; no new source, no DART call): (1) a published `splits` row dated that day whose `splitsKr.rows`
  type is split, merge, bonus (무상증자) or sdiv (주식배당); (2) a 주식배당 decision in `splitsKr.sdiv.dec` with that ex-date, whose
  recorded previous close and base are within 1원 of today's file (a consistency check: that decision row was started by the same
  listing file's base reset); (3) a small 무상증자 decision in `splitsKr.bonus.small.dec` whose 신주배정기준일 gives that day as the
  권리락 day (`kr_bonus_small_day` on the holiday table's trading days: 002240's 2027-01-01 → 12-29). Before applying, the value
  must be within 0.01 of that row's own 등락률 column (`ChagesRatio`) whenever the column has a number (a same-file consistency
  check; on 12-08 the cache's Close − Changes disagreed with that column on 1,858 of 2,316 breaks, and only the 100 cap stopped it).
  So every applied value equals the listing file's ChagesRatio (all 15 applied in December: equal).
- The gate's must-have stocks (`validate_data.MUST`, imported as the same list) always keep the old value, even with a known event
  (`must`, loud, named): 「필수 종목 d1 (야후)」 compares them with Yahoo's close ÷ previous close, and a 주식배당 or small 무상증자 that
  Yahoo has not adjusted yet when the gate runs would fail it. Their `d1`, `d1Why` and `ntD1` are exactly main's. So on such a day a
  must-have keeps the old count (close ÷ previous close); changing that needs Jack's yes on that gate row.
- Every other reset keeps the old value (close ÷ previous close − 1), named in the log by reason (data.json `d1Reset.keptT`):
  `none` no known share-count event (a rights issue 권리락; a large 무상증자 on its 권리락 day, which the run knows then only from prices,
  as a `splitsKr.hold` 'reset' row that a large rights issue also produces; anything unexplained); `pref` a 우선주 whose common stock
  has the event that day (the run does not know the preferred share's part of it; 2026-12 had none); `reduce` a 감자 re-listing (KRX
  sets that base in an auction); `kind` a `splits` row of another type (`fixed`); `pb` a 주식배당 decision whose prices differ from
  today's file; `ratio` the value differs from the row's ChagesRatio; `wait` a 주식배당 candidate DART has not confirmed yet
  (`sdiv.wq`); `hol` a small 무상증자 whose 신주배정기준일 is past the holiday table's end; `src` that event record is missing from the
  run (split step stopped, DART off, a record not yet built; the missing record is named); `row` a stock whose price or `d1` changed
  between the two steps; `gone` a stock not published. `must`, `kind`, `pb`, `ratio`, `wait`, `hol`, `src` and `row` make the line loud;
  `none`, `pref`, `reduce` and `gone` are named but quiet.
- **The `ratio` check can keep a correct value.** On a day the listing file's Close is the after-hours (NXT) price rather than the
  official close (12-09: 2,071 rows), the row's ChagesRatio follows that Close, so an explained stock's KRX-base value can differ by
  more than 0.01 and is kept as `ratio` (loud): the site then shows the old, previous-close number for that stock that day. That
  errs on the safe side; checking against the NXT Close would not have caught 12-08's broken Changes column.
- **A held same-day republish (rare).** On a split or 병합 day the first publish shows KRX's number where main showed a blank
  `range`. If a same-day rerun on a backup-source day can't apply it (its split step stopped: `src`), the value goes back to blank
  and `tools/publish_hold.py` (`kr_d1_lost`) counts it as lost and holds the republish. The site keeps the first publish, so no
  wrong number is shown. If it happens: read the rerun's `src` reason, fix the split step, and rerun.
- An explained stock beyond ±30% of the base is blank with `d1Why` `range` (KRX's daily limit is set from the base, so the base
  can't be right; only when the row's ChagesRatio is blank or agrees, else `ratio`; 0 times on 11-30 to 12-29); a base at or below 0
  or not in whole won keeps the old value (`bad`, loud); Changes blank (link 'unknown', e.g. KONEX rows on a backup day) keeps the
  old value; more than 100 resets in a day (`D1_RESET_MAX`; December 2026: 0–10 a day) keep every old value (loud: look at the
  listing file).

The log line, every run that uses the previous day's file: "· 한국 d1 (전일 대비): KRX 기준가가 새로 정해진 n종목 중 그날 알려진 주식 수
변화 (분할 · 병합 · 무상증자 · 주식배당) 가 있는 m종목은 KRX 처럼 그 기준가 대비로 셌어요 (실음 … · 기준가 대비 ±30% 밖 → 빈 칸 …): code name
prev→base old%→new% (source), … · 기준가가 바뀌었지만 알려진 주식 수 변화가 없어 예전처럼 전일 종가 대비: k종목 (code name prev→base, …)
· <reason> — 예전처럼 전일 종가 대비: j종목 (…) · …" (one group per reason; the "알려진 주식 수 변화가 없어" group is `none` only), loud
("!!") as above, or when anything was blanked or unreadable, over the cap, or a step stopped on an error (then every stock keeps the
old value; the step puts back any value it had already changed, and an error while writing the log line does the same).
data.json `d1Reset` ({v 1, n, ok, range, nt, bad, kept, keptWhy, keptT [[code, reason]], miss, rows [[code, previous official
close, KRX base, today's official close, old d1 or null, published d1 or null]], optional big · carried · dropped · droppedT ·
err}) has rows only for the applied stocks that are published with the same price and `d1`. Just before data.json is built
(`d1_reset_publish`, before `d1Blank` is counted), an applied stock that is dropped from the rows because its published row no longer
matches gets its old value back if its `d1` is still the base-relative one (loud, with counts), so no base-relative `d1` is
published without its row; if building the record stops, every applied stock gets its old value back (loud). Its only reader is the
이번 주 정리 check of past publishes (`c1w_pub_rows`), which takes the old value from the row, so `c1w` is exactly as before; a
same-day republish carries the earlier publish's rows for stocks it republishes with the same price and `d1` (logged with the
count). The app does not read it.

Effects in the app, for the applied stocks: the stock page, the lists, the 크게 움직인 종목 note (|d1| ≥ 5%), 왜 움직였나, 업종별 등락
and the portfolio's 오늘 amount use the KRX number (094170 is no longer a −7.29% big move on 12-29). One effect to know: the 2.0
portfolio works out yesterday's value of a holding as today's value ÷ (1 + d1) (`src/v2/dayshare.js`, `dayTotal`). On a 주식배당
ex-date, before the stock's `splits` row exists (it comes once the new shares list), the app still counts the old number of
shares. So for N shares of 094170 on 12-29 the 오늘 amount shows +N × 320원 (18,450 − 18,130, the brokerage's 전일 대비),
while the holding's 평가금액 on the same screen fell by N × 1,450원 (19,900 → 18,450). Before this change both said −N × 1,450원. The
two numbers disagree on that day until the new shares are counted; the same holds for a small 무상증자 on its 권리락 day.

Gate: no row changed. 「필수 종목 d1 (야후)」 compares a must-have stock's `d1` with Yahoo's close ÷ previous close (Yahoo adjusts its
closes only for the splits it records); a blank `d1` fails it, and more than 0.3%p apart fails it. Must-haves keep main's value on
every reset day (above), so the row passes and fails exactly as on main. It still fails, as on main, on a must-have's split or
merge day (blank `range`, or a false move) and on a must-have's 주식배당 or 무상증자 day that Yahoo records as a split. If either
happens: check the stock's 기준가 on KRX and Yahoo's split list and ask Jack (a gate decision); do not change the row. For
the record, Yahoo recorded each of the 15 explained events of December 2026 on the right day (e.g. 282880: Yahoo's 12-28 close
10,582.52 = 10,900 ÷ 1.03), and the KRX-base values were 0.01–0.44%p from Yahoo's on 12-29's ten stocks, where the old values
were 0.97–9.83%p off.

## Korean stocks at their last confirmed close (국내 마지막 확인 종가, since #159)

Jack, 2026-11-19: "The 129 unconfirmed stocks: stop showing "이 종목의 데이터를 찾지 못했어요." Show each stock's last confirmed close
with its own date (the existing own-close mechanism), plus "오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요." It must never sit
under today's date label without that line."

- **When:** only on second-source days (`pxSrc.px` = `daum+yahoo`: the volunteer KRX file was not final, closes came from Daum ×
  Yahoo). A stock in that day's universe that the two sources could not confirm (KONEX: no second source; or Daum and Yahoo
  disagree, or one is missing) is carried at the **previous publish's** price (`fetch_data.py` `kr_own_close_carry`): its `pxd` is
  the previous publish's `pxDate`, or, if it was already carried, the same `pxd` and price (never re-dated). No Daum or Yahoo value
  from today is used. No `d1`. Its market-data numbers (시가총액, 52주, 출렁임, 베타, 수익률, the description's 시가총액) are copied
  from that publish; PER, PBR, 배당수익률 and the scores are made again today from that price. A company whose common stock is
  carried but whose listed 우선주 has today's close gets no EV / P/CF (`corp.json` `evNo: "ownPx"`: the two dates would mix).
- **Not carried (stays out, as before):** not in the previous publish (most KONEX names are below the top-2,500 cut), more than
  `KR_OWN_CLOSE_MAX_DAYS` (5) KRX trading days after its close, the previous publish has the same `pxDate`, or a price-history mark
  without its recorded move. The run log says `!! 국내 종가 미확인 {n}종목 … 마지막 확인 종가로 실음 {k}종목 (pxd …) — names` and
  `!! 마지막 확인 종가로도 싣지 못한 국내 종목 {m} … — names (reason)`.
- **Past the 5-day limit (Jack, 2026-11-20 a):** a stock still unconfirmed whose last confirmed close is more than 5 KRX trading
  days old is left out and recorded in `pxSrc.own.aged` (`[{t, nk, pxd}]`, `fetch_data.kr_own_aged`); the log says `!! 마지막 확인
  종가가 5거래일을 넘어 잠시 뺀 국내 종목 {n} …`. Each later second-source run keeps it there while it stays unconfirmed (from the
  previous publish's record; it is no longer in its stocks), and removes it once it is confirmed again or leaves the listing. A
  normal day writes no record. The apps show "며칠째 종가를 확인하지 못해서 이 종목은 잠시 빼 두었어요." instead of "이 종목의 데이터를
  찾지 못했어요." on its company page (both apps), under its row in the 2.0 portfolios that hold it (built and 가진 종목) and on its
  관심 종목 card. **Known limit:** a carried stock the pipeline drops just before writing (`kr_own_close_final`: a wrong row), and
  every carry on a day the carry step or its check stopped (`own.err`), is not added to `aged`: it shows "이 종목의 데이터를 찾지
  못했어요." until it is confirmed again (no wrong number is shown; the gate warns about those days).
- **KONEX with #158 (Yahoo .KQ × Naver):** a KONEX stock the two sources confirmed is never carried: it is in that day's file
  (`pxSrc.fb.knx.kept`) or, below the usual market-cap cut, simply not published (`capOut`), exactly like a confirmed KOSPI or
  KOSDAQ stock below the cut. Only the KONEX stocks #158 left out (`pxSrc.fb.knx.left`) go to the carry step, with the reason
  `knx` ("야후 .KQ × 네이버로 확인 못 함 (코넥스)"); on a day the KONEX stage did not run or stopped, every KONEX stock goes there with
  the reason `mkt`, as before #158. The log line `· 코넥스 {n}종목 (야후 .KQ × 네이버): 그날 파일 … · 확인됐지만 시가총액 기준 아래라
  싣지 않음 … · 확인 못 함 …` says where each went (`!!` when the counts differ from #158's record or `left` cannot be read; then every
  KONEX stock outside the file counts as unconfirmed). A carried KONEX stock is not in `pxSrc.knx.t`, and #158's `코넥스 종가 두 출처`
  row leaves clean carries out of its comparison; the carry row warns if `pxSrc.own.unconfWhy.knx` differs from `len(left)`.
- **Normal days:** nothing changes. No Korean stock gets `pxd`.
- **data.json:** `pxSrc.own` = `{v, max, n, codes, unconf, unconfWhy, drop, dropEx, bad, aged, ind?, err?}`; `pxSrc.n` counts only stocks at
  `pxDate`. The rows the final check drops are also in `ownDrop.krOwn` (`{n, rows}`, beside the other own-processing checks; the
  carry row warns if its `n` differs from `pxSrc.own.bad.n`).
- **Gate:** `국내 자기 가격 날짜 (pxd)` fails exactly what the US `pxd` row fails (a `pxd` that is not a date before `pxDate`, or a
  `d1` beside it, still in the file). Since 2026-11-20 (Jack d: "drop a carry with a broken date and warn; block only above 5.") it
  also counts the rows the pipeline dropped in the run, per reason (`pxSrc.own.bad.why`; Jack's standing rule: more than 5 rows fail
  one check in one run): any drop warns; more than `KR_OWN_DROP_MAX` (5) for one reason fails, so nothing publishes (that check is
  broken, not one stock). Reasons are not added up (a broken date also counts as "not the previous publish's date"). A run whose
  check itself stopped (`own.err`) only warns. `국내 마지막 확인 종가 (pxSrc.own · 경고만)` only warns: a carried stock not in `pxSrc.own.codes`, on a normal day,
  older than the limit, or not the previous publish's price and date, or rows the pipeline itself dropped just before writing
  (`pxSrc.own.bad`, same function `validate_data.kr_own_close_bad`). Only clean carries (recorded, before `pxDate`, no daily change,
  within the limit, and the previous publish's price and date) are left out of the `pxDate` price checks (`한국 가격 = 공식 종가`,
  the gate's Daum × Yahoo sample and its confirmed count: `kr_own_codes`); anything else with a `pxd` is still checked as a
  `pxDate` price, and "국내 거래 없는 종목 · 빈 d1 이유" accepts a blank `d1` only for a clean carry (any other Korean `pxd` fails it, as
  before). The pipeline runs the same check right after the Korean price stage, so a dropped carry never reaches the dividend,
  income or score steps. On such a day the 국내 beta · vol 채움 rows can warn (small KONEX names often have no beta).
- **Never stops the run:** any error in the carry step (`fetch_data.kr_own_close_step`) or in the check after it is logged as
  `!! 마지막 확인 종가 단계가 오류로 멈췄어요 (…)` / `!! 마지막 확인 종가 점검이 오류로 멈췄어요 (…)`; nothing is carried (unconfirmed
  stocks are left out, as before #159), `pxSrc.own.err` holds the reason and the gate's carry row warns. Fix forward; the publish goes on.
- **Pre-publish screen check (`tests/smoke_app.py --data .`):** the scenes that compare the own-close text exactly (미국날짜,
  확인종가) first remove every real Korean `pxd` from their copy of the data (`strip_kr_carries`) and test only the ones they plant,
  so a real carry on a second-source day never fails the screen check; extra scenes run them on a copy with planted carries to
  prove it: the three stocks the 11-20 dry run really carried (`tests/fixtures/kr_own_close_real_1120.json`, rows exactly as the
  pipeline wrote them) plus 삼성전자우 and 삼성전기.
- **The 11-20 dry run (44627568844) failed this check** (smoke_app 156 / 160: 확인종가 banner and cards, both runs), so a real
  publish would have been blocked. Cause: a test bug, not the data. The old app's portfolio screen switches its own language one
  React task after the header's EN button; the scene read the banner right after the click, and on GitHub's machine that read
  came before the switch. The second check then failed because the screen was left in English. Users saw nothing wrong. Fixed
  (2026-11-20): the scene waits until the text is exactly the expected one and checks it again 0.3 s later, and the second check
  and every later check starts on the Korean screen. A third run uses a **slow screen** (`slow_screen`: React's scheduled work
  delayed 0.3 s), which opens that gap on every machine: with the old scene the same four checks fail there (the banner detail
  differs: the slow screen keeps the Korean line longer), the fixed one passes. That run tests the scene, not the app, so it runs
  only in CI and local runs on the fixture, never in this daily check (`--data`). If this check fails only on GitHub, look for a
  read right after a click that does not wait for the new text.
- **Industry words of a carried stock (review S1, 2026-11-20):** a carried row copies the previous publish's description. If that
  publish had filled the stock's industry from DART (`indSrc.dartT`) or from its common stock (`indSrc.prefT`, #146), those words
  are not copied as they are (`kr_own_ind_reset`, same rule as #146's `kr_prev_desc`): today's KRX-DESC words if it has them,
  otherwise the words are taken off and the stock is filled again today, so it is in today's `dartT`/`prefT` and the gate checks
  it. The log says "· 마지막 확인 종가 종목의 업종 글자: … 오늘 다시 채움 n · 오늘 KRX 글자로 m"; `pxSrc.own.ind` has the counts.
- **Daily lists:** a carried stock's trading value is its old day's, so it is left out of today's 거래대금 and 거래 급증 lists
  (2.0) and of `data.json` `popular`, like 큰 움직임. It stays in 시가총액 and the 기준 lists, named under the list.
- **On a warning:** read the named rows in the run summary. A carried stock with a different price or date than the previous
  publish means our carry step broke: say so to Jack; the stock itself is still labelled with its own date and line.
- **Check on the site:** search a carried stock (the log names them): its company page shows "{date} 종가" and Jack's line under the
  price; lists and portfolio totals with it say "{name}: 오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요." (one line per date, since
  2026-11-20); the old app's 기업분석 header and the first screen's card show Jack's line under the price (English card: "We couldn't
  confirm today's close, so this shows the {date} close."). A stock in `pxSrc.own.aged`: its company page says "며칠째 종가를 확인하지
  못해서 이 종목은 잠시 빼 두었어요.".
- **Late data (#144) with a carried stock (Jack, 2026-11-20 f; 2026-11-21 answer 4: "Not all-or-nothing. Leave that one stock out
  with the approved line … and check the rest."):** on late data (the closes at most 5 trading days behind) a Korean stock priced
  at its last confirmed close whose own close is more than 5 KRX trading days before today in total, or is not a readable date,
  is left out of that day's check (`src/v2/rules.js` `lateLeftOut` / `todayCtx`; console "[v2] late data: left out of the check,
  shown with the aged line: …"). The check reads it as not in today's data (its row stays and shows "며칠째 종가를 확인하지
  못해서 이 종목은 잠시 빼 두었어요."; totals and weights leave it out; a sold-out holding is not read; a portfolio holding only that
  stock shows that row and no totals). Every other stock and portfolio is checked as usual and the screens keep "{date} 종가로
  점검했어요". The stale state ("데이터가 {n}일째 갱신되지 않아 오늘은 점검하지 않았어요") comes only when the data itself is more than
  5 trading days late, as on main. A US stock carried at its last confirmed close (`pxc`, since #165) is left out the same way, counted
  in NYSE trading days; a US stock at Yahoo's own older bar (halted) is not touched. 내 수익 reads the same day's context: with that
  stock left out it shows no amounts on late data (its existing rule for a stock missing from the data). The old app has no
  late-data check.

## US stocks at their last confirmed close (미국 마지막 확인 종가, since #165)

Jack, 2026-11-20 (verbatim): "Also: US stocks carry like Korean ones. A US stock with no close from Yahoo carries its last confirmed
close with its own date and the same line. Block only if many are missing (set the number from history), so a Yahoo gap never stops
the Korean data again."

Why: on 11-20 Yahoo's newest US daily bars came back blank for hours (01:11 UTC: 799 of 800 tickers; 03:59 and 04:19 UTC: 200), while
the S&P 500 index bar was there. The gate row `미국 d1 채움` (≥ 98%) failed every trial run in that window, and with it the whole
publish, Korean data included.

- **What counts as "no close":** the stock's bar for `usPxDate` (the S&P 500's last finished bar) is missing, blank, infinite, 0 or
  negative (trailing bars like that are dropped first: `fetch_data.us_px_tail_clean`, so a 0 close never becomes a row priced 0), or Yahoo
  sent no usable price at all or the download for it failed (only for tickers the previous publish had, or had left out as aged).
- **Carried (`fetch_data.us_own_close_carry`, step `us_own_close_step`, inside `fetch_us` before the stock details are attached):** if the
  previous publish (`data.json` the run starts from) had the stock at its `usPxDate` close, it is published at **that price**, `pxd` = that
  publish's `usPxDate`, `pxc: true`, no `d1`. If it was already carried (`pxc`), the same price and `pxd` (never re-dated). Market numbers
  made from the price series (출렁임, 베타, 52주, 샤프, 최대낙폭, 상승 월, 모멘텀: `US_OWN_KEYS`) are copied from that publish; name, industry,
  PER, PBR, 시가총액 and 배당수익률 are attached today from that price as for any stock (won amounts use today's rate, as for any US
  price at an earlier close).
- **A newer Yahoo bar wins (review, 2026-11-20):** if today's download has the stock's own bar dated after the carried close, before
  `usPxDate` and on an NYSE day (a day with an S&P 500 bar; a stray bar on a holiday is ignored) (e.g. last publish's US date 11-18, today's 11-20, Yahoo has 11-19 but not 11-20), that bar is used instead: Yahoo's price
  and date, the series numbers up to it, `pxc: true`, no `d1` (the existing own-date row, marked). Recorded in `usSrc.own.newer`
  (`[{t, pxd, px}]`). An aged stock with such a bar comes back on the same terms (its age counts from the new date).
- **A split after the carried close (review, 2026-11-20):** if the stock has a split dated after its carried `pxd` (today's download, the
  previous publish's `splits` or the fixed table), it is not carried: that price is pre-split while the app (`held.js splitFactor`) would
  multiply the shares. It gets exactly what it got before this change: Yahoo's own-date row (Yahoo's split-adjusted series, the halted
  wording, no `pxc`), or left out when Yahoo has nothing (no aged entry, so the app says "이 종목의 데이터를 찾지 못했어요." as before).
  Recorded in `usSrc.own.split` (log `!! 마지막 확인 종가 뒤에 주식 분할이 있어 싣지 않은 미국 종목 …`). After `splits_fields` the published
  list is checked again (`us_own_split_late`: a split found only through the seed or the history backfill): a stock that had its own
  Yahoo row today gets that pre-change row back (its split row stays); one Yahoo had nothing for is removed with its new split rows
  (`split` entry with `late: true`). If the split column cannot be read even per stock, the stock is not carried either (pre-change
  path, `unread`). Every removal (final check, drop-all, late split) cleans its `umeta` records as #139 does and writes an EXTRA_US
  reason (`us_own_drop_rows`). A must-have in these states behaves as before (no exemption).
- **Details of a carried stock (review, 2026-11-20):** Yahoo's PER, PBR, 시가총액 and 배당수익률 follow Yahoo's current quote, so for a
  carried row the info cache records Yahoo's quote price (`currentPrice` / `regularMarketPrice`) as its reference and the numbers are
  rescaled to the carried close. Without a quote price, or with one more than 50% away from the carried close, a cached copy under 14 days old is kept as it was; otherwise those four numbers
  are left blank for that row (`pxBad` on the cache entry; log `마지막 확인 종가 종목 …의 상세 정보: …`).
- **Same US date again (`usSrc.own.same`):** if the previous publish already has the same `usPxDate` (a second publish the same day, which is
  what 11-20's trial runs were), the stock keeps that publish's close **and its `d1`** for that day: it is that day's confirmed close, so no
  `pxd`, no `pxc` and no line.
- **Not carried, as before (`drop`):** `none` not in the previous publish, `halted` the previous publish had it with its own Yahoo date (`pxd`
  without `pxc`: a halted stock), `bad` unreadable price or date. These keep the existing path: Yahoo's own last bar with its `pxd` (the
  existing "{티커} 가격은 {md} 종가예요." / "미국 {md} 종가"), or left out when Yahoo has nothing. Since #169 (below) a new ticker that
  waits never reaches this step, so `none` is left only for new tickers that don't wait: a ticker the previous publish left out on
  purpose (`usLeftOut`), a run whose previous `data.json` is missing, unreadable or has no US rows, and a run where the wait step
  itself stopped on an error.
- **New tickers wait for a confirmed close (since #169, Jack 2026-11-22, verbatim):** "2. No relaxation. Instead, a stock newly added to
  the S&P (or NASDAQ) list joins our list only once it has a confirmed close; until then it isn't added. Nobody can hold it in the app
  before it joins, so nothing is lost, and the check stays as it is." Why: a ticker the previous publish did not have has no last
  confirmed close to carry, so it used to go out at Yahoo's older bar with its own date, and every such stock counts as missing in
  `미국 d1 채움` (fails above 5). In trial run 44849045557 (11-21, Yahoo's 10:00–10:40 KST gap) 796 stocks were carried and 4 were
  missing: LGND, MKTX, SNDK, VRNS, none of them in that run's previous file. On a full Yahoo blank on a day the S&P list adds 6 or more
  tickers, that one row would have stopped the whole publish, Korean data included.
  **"Nobody can hold it" is not always true (review, 2026-11-22):** a ticker can drop out of one publish and come back. LGND and SNDK
  were in every `main` publish from 11-06 to 11-18, missing on 11-19 (Yahoo sent SNDK only 2–3 days of history: `spGone` "가격 이력
  3일") and back on 11-20. Safety still holds: a waiting ticker was also missing from the previous publish, so anyone holding it from
  an earlier day: the previous publish already showed it missing, and it shows the same line again ("이 종목의 데이터를 찾지 못했어요.") and no number. It can't
  be added while it waits.
  - **Rule (`fetch_data.us_new_wait`, step `us_new_wait_step` in `fetch_us`, right before the carry step):** a ticker on today's US list
    (S&P 500, NASDAQ top 400 and `EXTRA_US`, its ETFs included) that is in neither the previous publish's US stock rows (`cls` us, not a
    fund) nor its `usSrc.own.aged`, and has no close for `usPxDate` (Yahoo has its history but the day's bar is missing, blank, 0,
    negative or infinite), is **not added today**: its row is removed before the carry step, the split read, the stock details and the
    split list, so it reaches no part of the file. It joins, like any other stock, on the first run where Yahoo has its close for the US
    date. Recorded in `data.json` `usSrc.newWait` (sorted tickers; the key is there only when something waits, so a normal day's `usSrc` and US
    rows are unchanged; `units.usSrc` describes it), and its reason `새로 들어온 종목 · 확인된 종가를 기다려요 (…)` goes into `usExtraMissing` (a hand-added stock: the gate's
    EXTRA_US row warns, not fails), `usListSym.missing` (BF-B: warns) and `usListSym.spGone` (an S&P 500 ticker: named only).
  - **Tickers the previous publish left out on purpose don't wait (review, 2026-11-22):** a ticker in the previous publish's
    `usLeftOut.preferred` or `usLeftOut.krListing` (the lists `clean_us_list` removes every day; e.g. SKHY, GOOGM, GOOGN, STRC) takes its old path: the later
    steps leave it out again and record it in that day's `usLeftOut` as before (if it waited, that day's `usLeftOut` would come out empty
    and the next day would log it as joining). Log: `· 지난 발행본이 일부러 뺀 티커(usLeftOut) 중 미국 기준일 {date} 종가가 야후에 없는
    {n}: names — 기다리지 않고 예전 길 그대로 …`. Only these two lists: a ticker the previous publish left out as `badBar` (or in any
    list added later) was not in that publish, so it waits like any new ticker (verification review, 2026-11-22).
  - **Known effect:** "new" means "not in the previous publish's US rows, aged list or `usLeftOut.preferred` / `krListing`". A ticker that was missing from the
    previous publish for any one-day reason is new by this rule, and waits if Yahoo has no close for it today, where `main` would have
    published Yahoo's older bar with its own date: under 60 days of history that day (SNDK on 11-19), dropped by the carry check
    (`us_own_close_final`, `us_own_close_drop_all`) or the late split check (`us_own_split_late`), or Yahoo sending nothing for a ticker
    that had nothing to carry. It joins on the next run with a confirmed close, like any new ticker.
  - **Unchanged:** a ticker the previous publish had, or had left out as aged, keeps the carry path above; a new ticker Yahoo sends no
    price for at all (`empty`, `err`) or with under 60 days of history is left out as before, with its old reason (`usListSym.noPx`
    still picks those up); KR-listed funds, bond ETFs and gold are fixed lists outside `fetch_us` and are not touched.
  - **No previous publish** (first run, or `data.json` unreadable or with no US rows): we can't tell what is new, so today's behaviour
    stays (Yahoo's older bar with its own date) and the log says so: `!! 지난 발행본이 없거나 읽지 못했어요 (첫 실행?) — 새로 들어온 미국
    종목을 가릴 수 없어 예전 그대로예요 …` (or `!! 지난 발행본에 미국 종목 행이 없어요 — …`). An error in the step itself is logged (`!! 새로
    들어온 미국 종목을 가리다 오류로 멈췄어요 …`), every change the step made is undone, and the run goes on with today's behaviour; it
    never stops the run.
  - **Run log:** `!! 새로 들어온 미국 종목 {n} (지난 발행본에 없고 미국 기준일 {date} 종가가 야후에 없음): names — 오늘은 넣지 않아요 · 미국
    기준일 종가가 확인되면 넣어요 (usSrc.newWait …)`, then `· 새로 들어온 미국 종목 중 미국 기준일 {date} 종가가 있어 오늘 들어감 {k}: names`.
    Normal day: `· 새로 들어온 미국 종목 (지난 발행본에 없던 티커): 미국 기준일 {date} 종가가 있어 오늘 들어감 {k} · 종가를 기다림 0` (tickers the
    previous publish recorded in `usLeftOut`, such as preferred shares, are not listed as joining).
  - **Gate:** no existing row changed. `미국 d1 채움 (미국 기준일 봉)` still fails above `US_NO_CLOSE_MAX` (5) stocks with no `d1` that are
    not a clean carry; a waiting ticker is simply not in the file. New row **`미국 새 종목 확인 종가 기다림 (usSrc.newWait · 경고만)`**
    (`validate_data.check_us_new_wait`), **warning only, it never fails** (publish, deploy and watchdog alike; a warning never changes
    the gate's exit code): PASS when `usSrc.newWait` is absent or empty; WARN naming the waiting tickers, and separately those the
    previous publish's `newWait` already had ("지난 발행본부터 이어서 기다림 n: …", publish runs only: the site checks have no previous
    publish); WARN when the record is malformed (not a list of non-empty strings) or names a ticker that is in the file anyway. Before
    this change the `미국 d1 채움` row named such tickers; this row keeps a waiting ticker from going unnoticed by the morning check.
  - **On a warning:** read the named tickers. One waiting a day is Yahoo missing its close: nothing to fix, it joins with the next
    confirmed close. One "이어서 기다림" (two publishes or more) means Yahoo still has no close for it (a renamed, delisted or
    not-yet-trading ticker in the source list): check the source list (FinanceDataReader's S&P 500, Nasdaq's first 400, `EXTRA_US`);
    nothing on our side shows a wrong number while it waits.
- **Age limit:** `US_OWN_CLOSE_MAX_DAYS` = 5 NYSE trading days after the close, counted on S&P 500 daily bars up to `usPxDate` (holidays such
  as Thanksgiving have no bar, so they don't count). Past it the stock is left out and recorded in `usSrc.own.aged` (`[{t, nk, pxd}]`,
  `us_own_aged`), kept there on later runs while Yahoo still has no close, removed once it does or the ticker leaves the list. An entry
  more than 20 NYSE trading days old gets a `!! 잠시 뺀 지 20거래일이 넘은 미국 종목 …` line (a delisted or renamed ticker may still be in
  the source list: check it).
- **Never stops the run:** any error in the step is logged (`!! 마지막 확인 종가 단계(미국)가 오류로 멈췄어요 …`), the rows go back to the
  existing path, `usSrc.own.err` holds the reason, and the gate warns. Right after the US list is final, `us_own_close_final` runs the
  gate's own function (`validate_data.us_own_close_bad`) and drops a wrong row (`usSrc.own.bad`, per reason); if that check itself errors,
  every carried row is dropped (`us_own_close_drop_all`).
- **Run log:** `!! 미국 종가 미확인 {n}종목 (기준일 … · 까닭별 수): 마지막 확인 종가로 실음 {k}종목 (pxd …) — names · 지난 발행본이 같은 기준일이라
  그날 종가 · d1 을 그대로 {m}종목 — names`, `!! 마지막 확인 종가로 싣지 않은 미국 종목 …`, `!! 마지막 확인 종가가 5거래일을 넘어 잠시 뺀 미국 종목 …`,
  `· 마지막 확인 종가 점검 (미국 · 관문과 같은 함수): {n}종목 빼고 발행`. Normal day: `· 미국 종가 미확인 0종목`.
- **data.json:** `usSrc` = `{v: 1, own: {v, max, n, codes, same, newer, split, unconf, why {bar · empty · err}, drop, dropEx, bad {n, rows, why}, aged, err?}, newWait?}`;
  the stock row has `pxc: true`. `newWait` (since #169) lists the new tickers left out today while they wait for a confirmed close (above);
  `unconf` and `why` count only the stocks that went to the carry step, so waiting tickers are not in them.
- **Gate:**
  - `미국 d1 채움 (미국 기준일 봉)`: a clean carry (`validate_data.us_own_codes`: `pxc`, `pxd` before `usPxDate`, no `d1`, a price, listed in
    `usSrc.own.codes`, within 5 NYSE days, and in a publish run exactly the previous publish's price and date) is **not counted as missing**,
    however many there are (warning, named). The row **fails only when more than `US_NO_CLOSE_MAX` (5) US stocks have no `d1` and are not a
    clean carry** (Yahoo's own older bar, a wrong carry). N = max(5, 3 × the most seen): the 27 publishes on the `data` branch from 11-05 to
    11-20 had 0 such stocks each (table in the PR). A file without `usSrc` (published before this) keeps the old rule (≥ 98%).
  - `미국 필수 종목 d1` (AAPL · MSFT · NVDA): a clean carry warns (named with its date) instead of failing; no `d1` without a clean carry still fails.
  - `미국 종목 수` and `미국 종목 수 변화` (thresholds unchanged) count what main would publish for the same input (`us_px_count`):
    every row without `pxc`, plus carried and same-day rows where Yahoo had the stock's history but no bar for the US date
    (`usSrc.own.from` = `bar`: main would have published Yahoo's own-date row). Rows where Yahoo sent nothing (`empty`, `err`: main
    would have dropped them) are not counted, on both sides of the change row. So a Yahoo gap (history present, the day's bar
    missing) carries and never stops the publish, while Yahoo returning nothing for most stocks (a broken source) still fails these
    rows as before. A carried row without a recorded source fails the carry row.
  - `미국 가격이 바뀌었는지`: clean carries are left out (their price is the previous publish's by design); with nothing left to compare, it warns.
  - New `미국 마지막 확인 종가 (usSrc.own · pxc)`: **fails** on a carried row still in the file with a broken date, a `d1` beside it, a
    `pxc` mark without `pxd` (as the Korean `pxd` row), a split in `data.json splits` dated after its `pxd`, or a same-day row (`same`)
    that is not exactly the previous publish's close and `d1`, and when the pipeline dropped more than `US_OWN_DROP_MAX` (5) rows for one reason in the
    run (Jack's standing rule). A `newer` row must match its record (date and price), be an NYSE day on the S&P 500 bars and come after
    the previous publish's close date for that stock (its `pxd` if carried, else that publish's `usPxDate`, or its aged entry's date);
    otherwise it is treated as today's price (warning). It warns on carries, same-day closes, aged stocks, dropped rows and records that disagree (those rows are then
    treated as today's prices by the rows above). A run whose check itself stopped only warns.
  - `미국 자기 가격 날짜 (pxd)` is unchanged (every US `pxd` before `usPxDate`, no `d1` beside it).
- **App (both):** a carried US stock (`pxc`) reads like a Korean carry: on its own screen "오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요."
  under its "미국 {md} 종가"; in lists and totals one line per date "{티커}: 오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요." (in the same
  line as Korean stocks of the same date); the old app's English lists "{티커}: we couldn't confirm today's close, so this shows the {date}
  close." (one stock; two or more: "…, so these show the {date} close."; 종목 고르기 cuts to five names "… and {n} more: …" and,
  above the US cap, "US stocks: we couldn't confirm today's close, so these show the {date} close.", since 2026-11-22); a stock in `usSrc.own.aged`: "며칠째 종가를 확인하지 못해서 이 종목은 잠시 빼 두었어요." on its company page and under its row in
  portfolios. A US `pxd` without `pxc` keeps "{티커} 가격은 {md} 종가예요." and "미국 {md} 종가". On late data the check leaves out a
  carried US stock whose close is more than 5 NYSE trading days old in total (`rules.lateLeftOut`, like a Korean carry: its row shows
  the aged line, the rest is checked).
- **Halted stocks:** the existing wording ("{티커} 가격은 {md} 종가예요." / "미국 {md} 종가") now remains only for stocks already halted
  before this change (and, on a run without a readable previous publish, for new tickers); a stock that stops trading after it becomes a
  carry with Jack's line and is left out after 5 NYSE trading days. Since #169 a new ticker without a close waits instead (above).
- **A long full outage:** every US stock is carried for 5 NYSE trading days (warnings); on day 6 they age out and the US count and
  must-have rows stop the publish.
- **App late cap:** counts NYSE days up to the KST date (one day stricter than the pipeline's count, the safe side).
- **Popular list:** keeps US carries (`val` is from average volume, not one day's).
- **Long lists (Jack, 2026-11-21, answers 8 and 6; market-wide lists only, the build session's decision the same day):** on a market-wide
  list (2.0 종목 순위, 종목 찾기 results, 내 기준으로 찾기, 후보 고르기, the 포트폴리오 만들기 preview; old app 종목 고르기 and the 기업분석
  lists; `ownCloseGroups(…, { compact: true })`) a line names at most 5 carried stocks, then "외 {n}종목" (Korean screens, US and Korean
  carries). When more than half of the US stocks in the file are carried (`data.js` `US_CARRY_WIDE`; history: partial Yahoo gaps ~200 of
  800, full blanks 799–800), the US side of those lists is one line, "미국 종목은 오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요."
  (console: "[v2] … US stocks at their last confirmed close (more than half)"). Lists of the user's own stocks (portfolio cards, 오늘
  확인할 일, 내 수익, records, 매수 계획, 관심 종목; old app banner, memo, CSV) always name every carried stock in the existing line. Company
  pages keep the per-stock line. English screens (old app, Jack 2026-11-22): the same rules in English, "{codes} and {n} more: we couldn't confirm today's close, so these show the {date} close." and "US stocks: we couldn't confirm today's close, so these show the {date} close."; every English list line naming two or more stocks says "these show", one stock "this shows".
- **Known limit:** US carries never make a later run re-run. Since #161, later scheduled runs keep going only while a backup-day
  publish has open **Korean** closes (`already_published.open_closes` counts Korean closes only; its US count is always 0, decided in
  the #161 second review). Such a run fetches US prices again: if it publishes (more Korean stocks at that date's close, nothing lost),
  US closes Yahoo has filled since come with it; a US improvement alone never publishes on the same US date. Otherwise the carried
  closes stay until the next day's publish (a newer US date), as with Korean carries. A manual run refreshes them on a KRX-final day
  (same-date runs there publish as before); on a backup day it follows the same same-day rule as the scheduled runs.
- **On a warning:** read the named rows. Many carries on one day means Yahoo was blank for them: nothing to fix on our side; the next
  publish takes Yahoo's closes again. A wrong carry (not the previous publish's price or date) means the carry step broke: tell Jack.
- **On a failure:** "마지막 확인 종가로 싣지 못한 종목 > 5" means many US stocks had no Yahoo close **and** no previous close to carry (a
  first run without a previous publish, halted stocks, splits after the carried close, tickers the previous publish left out on purpose
  (`usLeftOut.preferred` / `krListing`), or a broken carry step; since #169 other new tickers wait instead of counting here). The previous publish stays live. Never raise N to get a publish out; a different N needs Jack's yes with
  new evidence.
- **Check on the site:** search a carried ticker (the log names them): its company page shows its date and Jack's line; a portfolio holding it
  shows "{티커}: 오늘 종가를 …". 005930 and 현대차 unchanged.

## Backup days and the first volunteer-final day after them (직전 거래일 최종본 없는 날의 d1, since #163)

A backup day is a finished trading day the volunteer KRX list has no final file for: the run builds it from Daum × Yahoo (the
two-source rule, #137; time limits in the next section) and publishes with `pxSrc.px` = `daum+yahoo`. When the volunteer list comes
back, it often posts only the newest day's final file; its files for the backup days stay the intraday copies it committed during
those days. Example (dry run 44783218618, 11-21 02:33 KST): backup days 11-17/18/19 (published 11-20 06:40, pxDate 11-19), then a
final 11-20 file (23:23 KST commit, 2,878 stocks), while the 11-17/18/19 files were last committed at 15:29, 14:52 and 14:52 KST,
before each day's close (11-19 was the CSAT day, close 16:30). That run is a normal volunteer-file day for 11-20 (pxDate 11-20,
`pxSrc.px` = `listing`, the Yahoo spot check of must-haves + sample and the KONEX Naver check as usual), except that the previous
trading day has no final file:

- **`d1`** (before #163: blank for every stock, so "필수 종목 d1" failed and nothing published). Now (`fetch_data.kr_d1_base_day`): a
  stock gets `d1` = today's official close ÷ the last publish's close − 1 only when KRX's own base price in today's final file
  (Close − Changes, the relation the "KRX 기준가 연결" check uses) equals, to the won, the close in the last publish (the data.json
  the run starts from: since v17.6 3b the `data` branch commit that 직전 발행본 받기 (`tools/prev_data.sh`) recorded in
  `prev-data.sha`, the same file the gate reads with `git show <that commit>:data.json` through `--prev-ref`; before 3b,
  `HEAD:data.json`). Two independent sources: KRX's base price and
  a close we already confirmed from two sources. The last publish counts only when its pxDate is the previous KOSPI trading day and
  its price source is the volunteer list or Daum × Yahoo; a row counts only when it is a confirmed close of that day (a row with its
  own price date `pxd`, a carried close, or a no-trade row does not). The ±30% and no-trade rules are unchanged. Every other stock
  keeps a blank `d1` with `d1Why` `prev`; nothing is guessed.
- The log says it in one loud line: "!! d1: 직전 거래일 최종본이 없어 KRX 기준가 × 지난 발행본 종가로 확인 n / m · 다름 k · 지난 발행본에
  없음 j · 그날 확인된 종가가 아님 c · 기준가 없음 b (…) — 다름: names with both values — …". When the last publish cannot be used:
  "!! d1: 직전 거래일 … 최종본이 없고 지난 발행본의 가격 날짜가 직전 거래일이 아니에요 … d1 을 비워요 n종목".
- data.json `d1Base` (only on such a day): `{v, day, pub, why, n, ok, diff, noPub, notConf, noBase, ex}` (`day` the previous trading
  day, `pub` the last publish's pxDate, `why` none · day · src when the last publish could not be used, counts over the processed
  stocks, up to 12 examples per reason). The gate does not read it; its rows stay as they were: "필수 종목 d1" fails if a must-have
  is still blank, "국내 d1 채움" warns below 95%.
- On the real 11-20 files: 2,371 of 2,500 confirmed, 0 differ, 88 not in the last publish (stocks the 11-19 backup did not
  confirm, such as 바이오비쥬 489460, or new to the top 2,500), 41 no-trade rows on 11-19 (all without a trade on 11-20 too). `d1`
  filled 2,370 of 2,500 (94.8%, so expect the WARN "국내 d1 채움"), every confirmed value equal to KRX's own change ratio, all 7
  must-haves present (삼성전자 −7.01%).
- **Other things that use the previous days' files** behave as on any day with a non-final file, and say so loudly ("!! … 파일의
  마지막 커밋이 … — … 그날 값은 가격 고정·거래대금에 쓰지 않아요"): `val20` averages the 20 newest final files (today and the 19 final
  days before the gap), so on 11-20 its window reaches three trading days further back; the backup days' Naver bars are not pinned
  to official closes (their only official closes were the backup files, which this run does not rebuild), so volatility, beta, 52-week
  and the price-history checks read those three bars as Naver gives them, like any unpinned day ("최근 19거래일 중 고치지 않고 네이버 봉 그대로
  둔 봉"); "KRX 기준가 연결" reads "확인 못 함" for every stock across the gap. "pxDate 뒤 끝난 거래일 없음" passes (pxDate is the
  newest day).
- **When it still stops:** if the last publish is older than the previous trading day (the backup also failed that day), every
  `d1` stays blank and "필수 종목 d1" fails: nothing publishes, the site keeps its dated data, and the next trading day publishes
  normally (today's final file is then the previous-day file). The same if a must-have's base differs (a corporate action on a
  must-have that day). Do not loosen the gate row; check the "d1:" log line and tell Jack in plain words.

## Korean second-source time limit (2차 출처 시간 한도, since #151)

When the volunteer KRX list has no final file for a finished trading day, the run builds that day from Daum's daily prices and
keeps only the stocks whose Yahoo `.KS`/`.KQ` close agrees to the won (#137, Jack's two-source rule). It asks stock by stock in
three phases: Daum daily prices (4 at a time), Yahoo daily closes (one chart per stock, 6 at a time; before this change a
yfinance batch download, 200 stocks per batch), and, for the newest day only, a Yahoo chart re-read of the stocks whose daily
close Yahoo still leaves blank (6 at a time). After the Korean day ends Yahoo leaves the newest daily close blank for hours (seen
blank at 01:40 and 02:15 KST, filled by 06:40), so runs in that window re-read about 2,770 charts.

Until 2026-11-20 each request had a limit (20 s, three tries) but no phase did, and the phases' notes were printed only at the
end. Two branch dry runs on 11-19/20 (23:19 and 00:34 KST starts) sat silent after "· 종목 목록: 2026-11-16 최종본 …" for 74 and
61 minutes and were cancelled; the same inputs had finished this stage in 3m40s twenty minutes earlier. A slow or throttling source
could hold a run for hours (Daum timing out on every try: 2,772 ÷ 4 × 66 s ≈ 12.7 hours), and one yfinance batch could wait with no
limit at all (it loops until every ticker answers, and an abandoned batch would keep the process from ending).

Now (`fetch_data.KR_FB_PHASE_BUDGET_S` = 600 s per phase; normal phase times on four runs, 11-18 03:19 · 06:40 and 11-19 22:59
KST: Daum 108–144 s, Yahoo batch 111–178 s, chart re-read 0–41 s, 41 s even for 2,764 stocks; on the first dry run with this
change, 44578437586 on the night of 11-20: Daum 133 s, Yahoo one chart per stock 31 s for 2,766 of 2,772, re-read 30 s for 2,765):
- each phase logs a line when it starts ("· 2차 출처: 다음 일별 시세 묻는 중 — …"), so a stuck run shows which source it is waiting on;
- the order is: must-have stocks, then every other stock by the market cap in the volunteer list's last **final** file, largest
  first (the day's own cache file can be the pre-market version with blank caps, so it is never used to rank), then stocks with no
  cap there by code. The log says it: "· 2차 출처 묻는 순서: 필수 종목 7 → 1차 출처 최종본 시가총액 큰 순 … → 시가총액 모름 … (코드 순)";
- when a phase runs out of time it stops asking; requests already in flight finish under their own limits (one stock: 3 tries ×
  (20 s to connect + 20 s between bytes) + at most 10 s of pauses ≈ 130 s; a DNS lookup and a server that sends a byte every few
  seconds are outside those limits, never seen). So a phase ends within about 12 minutes and the three phases within about 37
  minutes, however slow the sources are;
- between tries a stock waits 1 s, then 2 s; after a 429 ("too many requests") it waits what the server's Retry-After asks, at
  most 5 s (2 s, then 4 s when there is none); there is no wait after the last try. The Yahoo phases ask about 90 times a second
  (6 at a time, `KR_FB_META_WORKERS`); if 429 answers grow, lower that number;
- the stocks not asked are unconfirmed, exactly like a stock whose source did not answer: left out of that day's file, or, when
  it was in the previous publish, carried at that publish's confirmed close with its own date and Jack's line (see "Korean stocks
  at their last confirmed close" above); never an older price under the new date. The log says so at once ("!! 2차 출처 시간 한도 600초: 다음 일별 시세를 더 묻지 않아요 …") and in the summary ("!! 2차
  출처 시간 한도 600초 — 다음 일별 시세: 받은 n / 대상 m — 나머지 k종목은 확인 못 한 종목 (…)"); the same for 야후 일봉 종가 and 야후
  차트 다시 읽기;
- data.json `pxSrc.fb.cut` = `{s, daum, yahoo, fill}`: the limit and the stocks not asked in each phase (also kept when the second
  source ran but found no usable day; `pxSrc.chk.cut` on volunteer-file days, where only the Yahoo spot check of must-haves + sample
  can shrink);
- the gate and the watchdog show **WARN "가격 확인 시간 한도 (경고만)"** when any count is above 0 (a file from before this change
  has no record: SKIP). It never stops a publish by itself.
- The KOSPI daily series (FinanceDataReader `KS11`, read from the volunteer cache without any time limit) is now read under a
  60 s socket limit (`KR_INDEX_TIMEOUT`) and logged: "· KOSPI 일봉 (KS11 · FinanceDataReader 캐시): n일 · 마지막 … (k초)", loud
  ("!!") when its last day is before the volunteer final date or when more than 10 calendar days are missing at the start or
  between two days (that library silently skips a year file it could not read). The data step also runs with `PYTHONUNBUFFERED=1`.

What protects users when the limit hits (and what does not):
- **Must-haves:** they are asked first. If one is still unconfirmed, that day is not used: the data stays on the last volunteer
  final day and the gate fails "pxDate 뒤 끝난 거래일 없음", so nothing publishes (no old price under a new date).
- **Market-cap order:** the run publishes the top 2,500 Korean stocks by market cap among the confirmed ones, so a cut first
  removes the smallest stocks. How many can go unasked before a published stock is lost depends on how many are unconfirmed anyway:
  - On a night when Yahoo's newest daily close is still blank (runs from the close until roughly 06:40 KST, when the close is read
    from Yahoo's price just after the close), about 9% are unconfirmed (2,526 of 2,771 on 11-19), so the room is only about 25–50.
    Measured on the 11-19 data (stocks not asked → published stocks lost), market-cap order: 25 → 0 · 50 → 3 · 100 → 22 · 200 → 73
    · 240 → 104 · 300 → 156 · 440 → 278; plain code order: 50 → 34 · 100 → 68 · 200 → 159 · 240 → 195 (code order also drops
    large recent listings such as LG에너지솔루션 373220 and SK스퀘어 402340, which have high codes).
  - When Yahoo's newest daily close is filled (e.g. the 06:40 run), about 1.2% are unconfirmed and a cut of up to about 200–240
    loses none (simulated in `tests/test_kr_fb_budget.py`).
- **The count rows** stop only large cuts: "국내 종목 수" fails below 2,300 published Korean stocks, which on a blank-close night is
  about 320 stocks not asked (about 440 when the close is filled); "국내 종목 수 변화" (more than 10% from the last publish) comes later.
  Since #158 (KONEX Yahoo × Naver) these numbers hold as before on a blank-close night (no KONEX stock can be confirmed then); when the
  close is filled, the ~23 KONEX stocks a normal day publishes also count, so the floor trips at about 465 not asked instead of
  about 440, with the same number of normally-published stocks missing (see "KONEX closes: Yahoo × Naver").
  Stocks carried at their last confirmed close (`pxd`, #159) never count toward either row: both count only Korean stocks priced
  at `pxDate` (`validate_data.kr_px_count`; the row's value names the carried count beside it), so these numbers hold as on main.
- **Plainly, the gap:** on a blank-close night, from about 50 to about 320 stocks not asked, the data publishes with published
  stocks missing (about 3 at 50, about 156 at 300) and only the WARN row. A check that stops the publish there would be a new
  publish-stopping rule and needs Jack's yes. Since the last-confirmed-close change, a stock from the previous publish is carried at
  its last confirmed close with its own date and Jack's line instead of going missing (at most 5 KRX trading days).
  Since #161 a run whose KOSPI/KOSDAQ coverage falls below the floor (97%) does not publish at all, at any time of day, and
  later runs republish the same day when they confirm more ("Backup days: coverage floor and same-day updates" below).

If the WARN shows:
1. Find the phase in the run log: the "· 2차 출처: … 묻는 중" line before the "!!" line has the GitHub timestamp, so the gap shows
   which source was slow.
2. A stock that was in the previous publish shows its last confirmed close with its own date and Jack's line ("오늘 종가를 확인하지
   못해서 {date} 종가를 보여 드려요."); any other stock left out shows "이 종목의 데이터를 찾지 못했어요" (portfolios: "오늘 데이터에 없는
   종목 … 빼고 계산했어요"). Since #161 later scheduled runs **do** try to fill them in: on a backup day `already_published.py`
   lets every later start run fully while the published file still has unconfirmed Korean closes, and a run that confirms more
   (losing none) republishes the same day ("Backup days: coverage floor and same-day updates").
3. Do not raise the limit to make one run pass. If it hits on days when both sources answer at normal speed, bring the phase
   times from the logs to Jack before changing `KR_FB_PHASE_BUDGET_S`.
4. If it hits on every run (a source blocking GitHub's servers), the must-haves stay unconfirmed and nothing publishes: that is
   the two-source rule working. Tell Jack in plain words which source is down.

## KONEX closes: Yahoo × Naver (코넥스 두 출처, since #158)

Jack, 2026-11-19 (answer 5, verbatim): "Yes: Naver for KONEX only, always with Yahoo, published only when they agree to the won;
daily KONEX checking too." CLAUDE.md says the same under "Two sources for official closes".

Why KONEX needs its own pair: Daum has no KONEX (all 107 codes answer HTTP 400), so until #158 every KONEX stock (about 31 of them
are in the published top 2,500) was left out on second-source days, and on volunteer-file days no KONEX close was ever
cross-checked (`kr_primary_check` samples only KOSPI/KOSDAQ codes). Naver's daily close is the official close for KONEX only:
KONEX has no after-hours trading and Nextrade does not trade it, so Naver matched the KRX final file on 2,881 of 2,881 KONEX
stock-days (27 final days, 2026-09-15 to 11-16, no-trade days included), against 186 of 1,276 for KOSPI/KOSDAQ. Naver is never
used for KOSPI or KOSDAQ.

**Second-source days** (`fetch_data.kr_knx_phases` · `kr_knx_confirm`): after the three Daum × Yahoo phases have finished (their
order, time limit and results are unchanged), the run asks, for the KONEX stocks only, in the same order (must-haves, then the last
final file's market cap) and under the same 600 s limit per phase (`KR_FB_PHASE_BUDGET_S`):
1. Naver daily bars (`api.stock.naver.com/chart/domestic/item/{code}/day`, 4 at a time, 20 s × 3 tries per stock), from the last
   final day px0 (for the anchor check below) to the newest second-source day;
2. Yahoo `{code}.KQ` daily closes (Yahoo carries 96 of 107 KONEX stocks, mislabelled MUTUALFUND/KOSDAQ, with a quote header frozen
   since 2024-07, but the daily bars are right);
3. for the newest day, a chart re-read of the stocks Yahoo answered but left that day's close blank (stocks Yahoo does not carry
   at all are not asked again).

Normally the three KONEX phases take about 10 seconds (107 stocks; 9–10 s on the live check of 2026-11-20). In the worst case
(every request timing out) each is cut at 600 s plus the requests in flight, like the Daum × Yahoo phases, so the second source
as a whole can now take about 74 minutes instead of 37 before the run moves on (the data job's limit is 300 minutes). A KONEX
stock not asked in time is left out like any unconfirmed one.

If the KONEX stage itself breaks (an unexpected error, not a source that doesn't answer), the run says so loudly ("!! 코넥스 2차
출처 단계가 고장 났어요 …"), leaves KONEX out of that day's file as before #158, and carries on with KOSPI/KOSDAQ unchanged; the gate
row below then warns "코넥스 단계를 묻지 않았어요". The same holds when the per-day KONEX confirmation or the cut-off step breaks
("!! {day} 코넥스 2차 출처 확인이 고장 났어요 …"): that day's file gets no KONEX rows and no half-built record.

A KONEX stock is confirmed when Yahoo's close (the value used) and Naver's close (the check) agree to the won
(`KR_FB_CLOSE_TOL`). Otherwise it is left out, exactly like a KOSPI/KOSDAQ stock with one source or two that disagree: the log line
"… 코넥스 2차 출처(야후 .KQ × 네이버 종가 원 단위까지 같음): 확인 a / b종목 · 빠짐 … — 다름: … — 야후 종가 없음: …" names every stock left
out with the reason. It is a plain "·" line on a usual day and a loud "!!" line only for the unexpected, by the same rules as the gate
row below: a missing Naver bar, an unreadable value, more Yahoo gaps or disagreements than usual, fewer than half confirmed, the time
limit, or no cut-off. Expected every day: the 11 KONEX stocks Yahoo does not carry (496320 본시스템즈, 238540 나노솔루션,
0077H0, 495810 유비씨, 0203K0 송우인포텍, 0230E0, 059180 엔더블유시, 0070X0, 403810, 476710, 332190) and 3–9 stocks on a day when KRX
moved the reference price without a trade (Yahoo keeps the last traded price: EMB 11-16, Naver 2,715 · Yahoo 2,895). On the live
check of 2026-11-20 (pxDate 11-10 … 11-19): 87–93 of 107 confirmed each day, and on the five final days every confirmed close equalled
the KRX final file (447 of 447, volumes and no-trade flags too).

**Anchor check: both sources can agree on an adjusted price** (second review M1, `kr_knx_anchor` · `kr_knx_confirm(anchor=…)`).
Yahoo's close is split-adjusted (it books 무상증자 as a split too), and Naver's daily bars are 수정주가 on the endpoints we use for
KOSPI/KOSDAQ (unverified for this one). Example: backup day 11-16, last final file (px0) 11-13, a KONEX stock's split or 무상증자
ex-date 11-17. A run on 11-17 can find both sources showing 11-16's close ÷ the ratio, equal to the won, and would publish that as
the 11-16 official close with pre-action shares (wrong market cap and d1); the gate's own re-check samples KOSPI/KOSDAQ only. So a
KONEX stock is confirmed only when, in addition, Naver's close on px0 equals the official close (market cap ÷ shares) in the px0
final file. An adjustment rewrites every bar before the ex-date, px0 included, so if Naver's px0 bar is untouched, its later bars are
too; the published value equals Naver's to the won, so it is unadjusted whatever Yahoo did (if only Yahoo adjusted, the two disagree
and the stock drops out). Yahoo's px0 bar is not required: on a no-trade day where KRX moved the reference price it is the last
traded price (3–9 stocks a day), so requiring it would only drop correct stocks. A stock that fails this is left out of that day's
file, as before #158, loudly ("!!" line: "기준일 {px0} 종가가 최종본과 다름 …" with both values, or "기준일 {px0} 종가로 맞춰 보지 못함"
when the px0 file has no official close for it, such as a listing after px0, or Naver has no px0 bar), and counted in
`pxSrc.fb.knx.adj` / `noAnchor`. When there is no px0 final file at all, no KONEX stock is confirmed (no cut-off either). On the
fixtures the check changes nothing; it was not re-run live, but Naver matched the final file 107 of 107 on each final day 11-10 …
11-16, so with any of those days as px0 every stock would have passed it.

**Only the KONEX stocks a normal day would publish go into the file** (review M1, `kr_knx_cap_floor` · `kr_knx_cap_keep`): a
confirmed KONEX stock is added only when its market cap (close × listed shares) is at least the 2,500th market cap (`MAX_KR`) in the
volunteer list's last final file, the same file that sets the asking order. For 11-19 (cut-off from the 11-16 final file) that was
199억원, and 23 of the 91 confirmed KONEX stocks were above it (live check, 2026-11-20); on 11-16, a volunteer-file day, 33 KONEX
stocks were inside the top 2,500 and 31 were published (5 of those 33 are among the 11 Yahoo lacks). Why: if every confirmed KONEX
stock (about 90) were added, they would fill the gaps on a morning when many KOSPI/KOSDAQ stocks go unconfirmed, and the "국내 종목 수"
floor (2,300) would trip about 70 stocks later than on a normal day (91 confirmed vs 23 above the cut-off on 11-19). Example (tests/test_konex_two_source.py): 500 KOSPI/KOSDAQ not
asked in time leaves 2,240; all KONEX would make it 2,347 and publish with about 230 normally-published stocks missing all day; with
this rule it is 2,270 and the floor stops the publish, as it does without KONEX. When the last final file has fewer than 2,500 known
market caps the rule cannot be set, so no KONEX stock is added that day (loud: "!! 코넥스 시가총액 기준을 정할 수 없어요"). The log
names the cut-off once ("· 코넥스 시가총액 기준 … 2,500번째 시가총액 …억원 이상") and, per day, how many confirmed KONEX stocks went
in and which were left out under the cut-off ("그날 파일에 넣은 코넥스 k … · 확인됐지만 시가총액 기준 아래라 뺀 m: …").

What this changes for KOSPI/KOSDAQ, plainly: their prices, sources, checks and asking order are unchanged, but which of them are
published on a second-source day is not. The published list is the top 2,500 by market cap among confirmed stocks, so the ~23 KONEX
stocks take back their places and about as many of the smallest KOSPI/KOSDAQ stocks near the cut-off (about 200억원) drop out of that
day's file, exactly as they do on every volunteer-file day.

The #151 trip points ("Korean second-source time limit" above) are unchanged in the sense that matters: on both main and this
branch every published stock is one a normal day would publish, so the floor trips when more than 200 normally-published stocks are
missing. Counted in KOSPI/KOSDAQ stocks not asked: on a blank-close night nothing changes at all (Yahoo's newest KONEX close is blank
too and cannot be read from its frozen quote header, so no KONEX stock is confirmed or added); once the close is filled (the 06:40
run), the ~23 KONEX stocks count toward the 2,300, so the floor trips about 23 not-asked stocks later than on main (about 465 instead
of about 440), with the same number of normally-published stocks missing.

The KONEX row is built like the KRX file: close, listed shares, market cap = close × shares, volume, open, high and low from
Naver. The listed shares come from that day's list file in the volunteer cache, or, when that day has no file, from the nearest
earlier one ("!! … 캐시 파일의 종목 목록" in the log): neither Yahoo nor Naver gives a share count, so it is not cross-checked (Daum
gives it for KOSPI/KOSDAQ). The close is exact either way (official close = market cap ÷ shares); only the market cap, and so the
cut-off test above, can be a few days old after a share change. Two fields are left blank on purpose:
- **거래대금 (Amount)** on a day with trades: neither Yahoo nor Naver gives a trading value, so it is not guessed. That day's `val` is
  blank and `val20` averages the days that have one (a no-trade day has exactly 0, which is kept). What users see: nothing changes.
  `val` appears only in 2.0's 종목 순위 거래대금 and 거래 급증 lists, which only include stocks whose 20-day average is at least
  5억원; no KONEX stock is near that (the largest was 0.3억원 on 11-16). A KONEX stock's `val20` would go blank only after 11 or more
  second-source days in a row. Known bias, left as is (second review nit): a traded backup day is skipped while a no-trade day counts
  0, so a KONEX `val20` that spans backup days reads a little low; it never matters against the 5억원 cut-off.
- **전일 대비 (Changes) and the change sign/ratio:** KRX moves a KONEX reference price without a trade (EMB 11-18: previous close 2,600,
  reference 2,700) and neither source gives it, so the KRX reference-price chain (`kr_ref_links`) counts these stocks as unchecked.
  They are expected, so the log counts them on their own plain line ("· KRX 기준가 연결 — 2차 출처 날 코넥스 … 확인 못 한 종목 n:
  예상한 것이에요", `kr_ref_blank_knx`), and the main "KRX 기준가 연결" line stays "!!" only for any other unchecked stock (second
  review S3). `krSeries.ref.unknownStocks` in data.json still counts all of them, as before. No value changes: Naver's bars for KONEX
  are already the official closes, so the pinning step has nothing to replace. `d1` is unaffected (it compares official closes).

**Volunteer-file days** (`kr_knx_daily_check` · `kr_knx_check`): every KONEX stock the run processes (the published top 2,500) has
its final-file close compared with Naver's daily close for pxDate, under a 120 s limit (`KR_KNX_CHK_BUDGET_S`; normally a few
seconds). The log line "코넥스 종가 네이버 확인 (1차 출처 날 …): 같음 n / n" is loud and names every stock when one differs, has no
Naver value, was not asked in time, or Naver could not be read. Nothing is dropped and nothing stops the publish on this check:
a publish-stopping rule or dropping a mismatching stock needs Jack's yes. On the five final days 11-10 … 11-16 the check matched
107 of 107 each day.

**data.json `pxSrc`:** `pxSrc.knx` = `{px, t, n, chk}`: where the published KONEX closes came from (`listing` or `yahoo+naver`; `null`
when a second-source day had no KONEX stage), the published KONEX codes, the count by source, and the volunteer-day check
(`{src: naver, n, same, none, noneEx, diff, fail, cut {s, naver}, err}`). `pxSrc.fb.knx` (second-source days) =
`{n, conf, kept, capOut, floor, noNaver, bad, noYahoo, diff, diffEx, anchor, adj, noAnchor, adjEx, left, yMeta, cut {s, yahoo, fill, naver}}`
(conf confirmed by both sources, kept put into that day's file, capOut confirmed but under the cut-off, floor the cut-off in won,
anchor the px0 date, adj / noAnchor the stocks both sources agreed on but the anchor check left out, adjEx examples
"code name final/naver"). `pxSrc.fb.conf` now
counts every stock in that day's file, the kept KONEX stocks included (the gate's "confirmed ≥ published" test needs that once
KONEX is published; a confirmed KONEX stock under the cut-off is not counted); the other `fb` counts stay KOSPI/KOSDAQ
(Daum × Yahoo) only.

**Gate rows** (all warnings; none stops a publish):
- **WARN "코넥스 종가 두 출처 (경고만)"** (review S1). On a second-source day the value always shows the counts, the cut-off and a few
  disagreements; it warns ("— 경고: …") when Naver had no bar for some KONEX stock (Naver down or changed), when more than 15 KONEX
  stocks had no Yahoo close (`KNX_NOYAHOO_WARN`: the same 11 every day 11-10 … 11-19, plus room for a few new listings Yahoo has not
  picked up; more means Yahoo left that day's KONEX closes blank, as it does for hours after the close), when fewer than half were
  confirmed, when a value could not be trusted, when more than 20 disagreed (`KNX_DIFF_WARN`: 3–9 a day on the same eight days, all
  reference-price moves without a trade; more means a source changed), when the cut-off could not be set or is not a positive number,
  when the anchor check left out any stock (`adj` or `noAnchor` above 0; a file without these keys reads as 0), or when the stage did
  not run. The routine 3–9 disagreements alone do not warn (they are in the value every day; a warning that is on every day gets
  ignored). On a volunteer-file day it warns when a published KONEX close differs from Naver, has no Naver value, was cut by the
  time limit or Naver could not be read. On any day it warns when the record is malformed or its codes differ from the published
  KONEX stocks (read from the description's "KONEX 상장"). A file from before #PR has no `pxSrc.knx`: SKIP. It never fails.
- **"가격 확인 시간 한도 (경고만)"** also lists the KONEX phases ("코넥스 2차 출처: 묻지 못함 야후 일봉 · 야후 다시 읽기 · 네이버") and the
  volunteer-day Naver check ("1차 출처 코넥스 네이버 확인").
- The gate's own price re-check on second-source days (`http_px_alt`) still samples KOSPI/KOSDAQ only; KONEX closes rest on the
  pipeline's Yahoo × Naver record. Open for Jack: whether the gate should also re-fetch a KONEX sample (Naver × Yahoo) itself;
  stricter, but the gate would then depend on Naver.

If the KONEX row warns (read the reasons after "경고:"):
1. Second-source day, "다름 n > 20": the routine 3–9 come from KRX moving a KONEX reference price without a trade (those stocks are
   out of that day's file, "이 종목의 데이터를 찾지 못했어요." on their pages, and come back on the next day both sources agree). More
   than 20 means one source changed: compare a few names on Naver's and Yahoo's charts.
   "야후 없음 n > 15" or "확인이 절반 아래" at night: Yahoo has not filled that day's KONEX closes yet; KONEX is out of that night's file
   and comes back with the next publish (a manual run after about 06:40 KST brings it back sooner; follow the DART rule).
   "네이버 행 없음": see 3. "시가총액 기준 모름": the volunteer list's last final file had fewer than 2,500 market caps; look at that file.
   "기준일 종가 다름 n": both sources agreed, but Naver's px0 close differs from the final file. Look for a split, merger, 무상증자 or
   other ex-date after px0 for that stock (the log line names it with both values); it stays out until the volunteer file is final
   again, which is the safe outcome. If it hits many stocks at once, Naver's bars may have changed basis: compare Naver's chart with the
   final file. "기준일 맞춰 보지 못함 n": the stock has no official close in the px0 file (listed after px0) or Naver has no px0 bar.
2. Volunteer-file day, "다름": this has never happened (0 of 2,881 KONEX stock-days, 09-15 … 11-16; the live check of 11-20 found the
   same on 11-10 … 11-16). Open the KRX final file and Naver's chart for
   that stock and date and tell Jack which one is wrong; the published close is the KRX file's.
3. "네이버 값 없음" for many or "받지 못함": Naver may be blocking GitHub's servers; the KOSPI/KOSDAQ path does not use Naver, so only
   KONEX is affected (on second-source days every KONEX stock drops out).

## Backup days: coverage floor and same-day updates (2차 출처 날 확인 비율 바닥 · 같은 날 다시 발행, since #161)

Jack, 2026-11-21, verbatim: "(c), with no new timer for Jack. KRX's final file has been stuck since 11-16, so treat Daum × Yahoo as the
normal path. Publish at 06:40 with what's confirmed (carries with their date line). Later runs update that day's data when more
closes are confirmed. Hold only if confirmed coverage is below a floor; set it from last week's 06:40 coverage and show the number in
the PR." (This replaced the first version of #161, which held runs before 08:00 below 97% of the last publish.)

A backup day is a day the volunteer KRX list has no final file for the price date, so the Korean closes come from Daum × Yahoo and are
kept only where the two agree to the won (#137). Price dates 11-17 to 11-19 were backup days; the publish of 11-21 (price date
11-20) used the KRX final file again (the volunteer cache posted it late), so backup days come and go with that cache.

**One decision per run** (`tools/publish_hold.py`, step "발행 판단 (2차 출처 날 확인 비율 바닥 · 같은 날 다시 발행은 더 나을 때만)", id
`hold`, right after the data step and before the gate; at any time of day). **"The last publish" is the file the site shows: the
`data` branch's `data.json`.** Since v17.6 3b it is exactly the commit the run received at its start (step "직전 발행본 받기",
`$RUNNER_TEMP/prev-data.sha`, passed as `--prev-ref`), the same commit the gate compares with and the only parent the publish step
accepts. `main` has no data files and is not read. (Between #161's third review and 3b it read the `data` branch itself and looked at
main's `HEAD` to spot a half-finished publish; before the third review it compared with main's `HEAD`, and when "커밋 & 푸시"
succeeded but "data 브랜치에 올리기" failed, the next run looked "same, not better", closed the alarm and left the site a day behind.)
1. **Dates never go back.** If this run's Korean price date or US price date is earlier than the last publish's, it does not publish
   (warning "발행 보류 (날짜가 뒤로 감)"). Example: a delayed 08:17 start running at about 10:15, inside Yahoo's 10:00–10:40 gap, gets a
   US date one day older while the Korean date stays. A US date going back is a neutral hold. A **Korean** date going back also fails
   the gate row "pxDate 가 뒤로 가지 않음" (the gate compares with the same `data` branch commit), so that run ends red and the watchdog alarms.
2. **Coverage floor (backup days).** Coverage = KOSPI/KOSDAQ closes confirmed by both sources (plus closes re-used from an earlier
   publish of the same day) ÷ the day's KOSPI/KOSDAQ list: (`pxSrc.fb.conf` − KONEX `fb.knx.kept` + `pxSrc.own.reuse.kk`) ÷
   (`fb.n` − `fb.mkt`), used only when the record adds up; carried closes (`pxd`, #159) never count. Below `COVERAGE_FLOOR_PCT`
   (97%) the run does not publish (warning "발행 보류 (2차 출처 확인 비율 바닥 아래)"). Exactly the floor publishes.
   Last week's 06:40 publishes (data branch): 11-19 2,743 / 2,771 = 98.99%; 11-20 2,740 / 2,771 = 98.88% (the only backup days;
   11-17 … 11-19 runs saw about 98.7%); 11-13, 11-14 and 11-17 were KRX-final days (100%). 97% of 2,771 is 2,688: up to 83 unconfirmed
   still publish. Chosen over 98% (only about 0.7 points of room) because since #159 unconfirmed stocks show their last close with
   Jack's line. A night when Yahoo has not yet filled the day's closes (about 2,526, 91%) is still held.
3. **Same-day updates.** A run with the same Korean price date as the last publish publishes only if it **loses nothing** of that
   publish (`publish_hold.lost_stocks`): every Korean stock at that date's close stays at that date's close; every carried Korean stock
   is still there, carried or now at that date's close; every US stock, fund, gold and bond row is still there; when the US date is the
   same, every US stock at the US date's close stays at that close (a US close that falls back to Yahoo's older bar or to a carry is a
   loss); every Korean stock that had d1 and still has the same close (to the won) keeps its d1 (a stock now marked 거래 없음 is not a
   loss). **And**:
   - the US date is the same and the file has **strictly more Korean stocks at that date's close** (`validate_data.kr_px_count`;
     confirmations of stocks outside the published file don't count), or
   - the US date is newer (the US update is never blocked by Korean counts).
   Otherwise: "같은 날 · 더 낫지 않음" (notice) or "지난 발행본의 종목을 잃음" (warning; the decision line names the stocks, US closes that
   went back to an older date, and stocks that lost d1). If the last publish was a KRX-final day and this run is a backup day, it does
   not publish. If this run is KRX-final (the volunteer final file for the same date appeared later in the day) the same rule applies:
   it publishes when it loses nothing and has more Korean stocks at that date's close, which it usually has (the morning's carried
   stocks now have official closes); otherwise it is "같은 날 · 더 낫지 않음" and the morning publish stays.
   - When the US date is newer, US stocks that left the list (an S&P 500 change, a carry past 5 US trading days) are not a loss
     (otherwise US prices would stall through Korean holidays such as 설 and 추석; the gate's US count rows still apply). Funds
     (including US-listed fund rows such as 379800 KODEX 미국S&P500), gold and bond rows are a fixed list and still count.
   - **Half-finished publish (before v17.6 3b only):** when the daily run committed to `main` first, a failed "data 브랜치에 올리기"
     could leave main's `HEAD` newer than the site; a run that would be "같은 날 · 더 낫지 않음" then published to repair it. Since 3b
     nothing is committed to `main`, so a failed publish step leaves no half: the `data` branch, the site and the next run's comparison
     all stay on the last publish. The code path remains only for a hand run without `--prev-ref`, and finds no `data.json` on `main`.
4. **When it can't decide:**
   - Today's file unreadable → no hold (warning; the gate fails on that file anyway).
   - Today's coverage can't be computed (the record doesn't add up) → the floor is skipped but the same-day rule still applies (a
     same-day file that loses stocks is held); if nothing is held, it publishes with a warning.
   - No previous file to compare (a `bootstrap` run started with no `data` branch, `--no-prev`) → floor only (warning). Since v17.6 3b a
     run whose previous publish (or a dry run's compare commit) can't be fetched stops at "직전 발행본 받기" before it collects anything.
   - **Can't decide on a same-day run** (kind `stop`): the decision crashed and today's file has the same Korean date as the last
     publish, or it can't tell. The script writes `hold=true`, ends with exit code 3, and the step fails: the gate, the screen check and
     the publish step are skipped, the run is red and the watchdog alarms (not neutral). The next run tries again. (Before v17.6 3b
     the step also read the `data` branch itself and stopped the same way when it couldn't; since 3b the run already holds the
     commit it compares with, and a `data` branch that can't be read stops the run at "직전 발행본 받기" instead. If the recorded
     commit itself can't be read, the decision falls back to the floor only and the gate's "직전 발행본 읽기" row stops the publish.)
   - A crash on the day's first run (a new Korean date) → no hold (warning), as before: the gate and the screen check decide. If the
     script can't start at all (exit code other than 0 or 3), the step also falls back to no hold.

Later runs on a backup day (`already_published.py`, `open_closes`):
- The day counts as open only while the published file has unconfirmed Korean closes **that a re-ask can change**: `pxSrc.fb.open`
  (no Daum row, unreadable Daum row, Yahoo close still blank) plus `fb.knx.open` (KONEX: no Naver row, unreadable, Yahoo blank),
  minus closes re-used the same day. Persistent cases don't count: Daum and Yahoo disagreeing (about 25 a day, e.g. STX), and stocks
  Yahoo answered "no data" for (`noList`: a well-formed empty chart or Yahoo's own 404 "Not Found"; about 5 KOSPI/KOSDAQ and 11
  KONEX). A Yahoo request that failed or timed out is not "no data": that stock stays open and the next run asks again. On 11-19 that
  left 1 open stock. A day with nothing open stops early as before.
- **Quiet period.** A live (not dry) run that re-ran the live file's Korean and US price dates records in `.dart-cache/kr-rerun-v1.json`
  (saved with the DART cache) how many Korean stocks at that date's close it added, with its GitHub run number. If it added none,
  scheduled and timer starts in the next 3 hours do not collect data, but only when: that run ended **green** (the gate and the screen
  check passed; read from GitHub's public run record, without a token; if it can't be read, the run collects as usual), the record and
  the start are on the same KST day between 07:00 and 15:30 (no new Korean or US trading day can end in between), and the live file
  still has the recorded dates. The log says "!! 같은 기준일을 다시 도는 실행이에요: … 3시간이 지나기 전이라 데이터를 모으지 않아요"; the
  files stay as published, and the decision is "쉼" (quiet), which is **neutral** for the watchdog: a run that tested nothing new never
  closes an alarm. Manual runs always run. A record from an earlier day (for example Saturday's, seen on Monday) never quiets a run.
  Third review: a quiet run writes no new file, so the gate checks the live `data.json` as it is, and its row "publishedAt 12시간 이내"
  would fail on an old publish (Monday re-runs of Saturday's publish, the day after a holiday). So a run is quiet only if the live
  file's `publishedAt` is less than 11 hours old (`KR_RERUN_QUIET_PUB_AGE` = the gate's `PUBLISHED_MAX_HOURS` − 1); otherwise it runs.
  The quiet window's 15:30 end stays fixed: the special-sessions table can only move the close later, so 15:30 is never after the
  real close.
- **Fewer requests.** The second-source stage keeps the values it confirmed on the newest day (Daum row fields and Yahoo close; KONEX:
  Naver row and Yahoo close) in `.dart-cache/kr-fb-v1.json`. A later run of the same price date does not ask Daum, Yahoo or Naver
  again for a stock the published file has at that date's close when the kept values match that close to the won
  (`fetch_data.kr_fb_cache_pick`); everything else is asked (`pxSrc.fb.skip` = stocks not asked; the log line "!! 2차 출처 같은 날 다시
  쓰기 …" gives asked vs re-used). Kept values of stocks the publish does not have at that date's close are not trusted (the cache is
  saved before the gate, so it can come from a held, gate-failed or dry run).
- **Top-2,500 cut on a same-day run** (`fetch_data.kr_same_day_keep`, #161 second review): a run with the same Korean price date as a
  backup-day publish processes the top 2,500 by market cap **plus every Korean stock that publish had** (at that date's close or
  carried) that is on today's list (confirmed by both sources, or in the KRX final file). Why: on a day with more confirmed stocks than
  2,500 (11-20: 2,740), a stock carried at 06:40 and confirmed later moved into the top 2,500 and pushed out a stock published at that
  date's close (confirmed, so neither re-used nor carried), or fell below the cut itself, and every useful re-run was a loss hold. Log:
  "같은 기준일을 다시 도는 실행: 지난 발행본의 국내 종목 … 상위 밖에서 더한 종목 n" (loud when n > 0, with names). The list can then be
  slightly above 2,500 (about 2,500 plus the morning's carried stocks now confirmed); the gate's two Korean count rows have no upper
  bound (≥ 2,300; ±10% against the last publish) and the next new price date goes back to exactly the top 2,500. The first run of the
  day (the last publish is the previous day's) and runs after a KRX-final publish are unchanged.
- **d1 on the run that switches to the volunteer final file** (`fetch_data.kr_d1_same_day`, #161 second review): when the volunteer
  list posts the same date's final file later in the day while the day before is still an intraday copy, that run has no usable
  previous-day file, and the last publish is that morning's (same price date), not the previous day's that #163's path needs. Before
  this fix every Korean d1 was blank and the gate row "필수 종목 d1" failed on every later slot. Now it keeps the morning publish's d1
  for every stock whose official close equals that publish's price to the won (same previous-day base, already checked by the gate);
  a different close, a stock the morning publish did not have, had carried (`pxd`) or marked 거래 없음, or also left blank stays blank
  (d1Why prev; a morning "range" stays range). Logged loudly ("d1: 직전 거래일 … 지난 발행본이 같은 기준일 …") with counts and examples,
  in `d1Base` with `same: 1`. #163's path (the last publish is the previous trading day) is unchanged. Third review: when today's file
  has the KRX base price (Close − Changes), a morning d1 is re-used only if it is within 0.01 of the change against that base
  (rounded to 2 places); otherwise it stays blank (count `d1Base.krx`, with examples "morning → KRX"). This catches a day KRX reset the
  base (rights, splits) while the morning's d1 used the two-source previous close.
- **US closes:** same-day updates fill Korean closes only. US carries (`pxc`) never make a later run re-run (`open_closes` counts 0 for
  US). A re-run started for Korean closes fetches US prices again, and if it publishes, US closes Yahoo filled since come with it; a US
  improvement alone does not publish on the same US date. US carries otherwise wait for the next day's publish (a newer US date).
  Counting `pxc` as open was not chosen: carries can last up to 5 US trading days (also on KRX-final days, where same-date runs make
  DART calls), and the "better" rule would have to count US closes too.
- **Same-day re-use.** A stock the earlier same-day publish had at that date's close that this run could not confirm (and has no
  matching kept value for) keeps the earlier close (`fetch_data.kr_same_day_reuse`, logged, `pxSrc.own.reuse`). Not re-used, so the
  run loses it and does not publish: the sources now disagree on it, only one source gave a close today and it differs from the
  published close (third review: `pxSrc._one`, kept in memory only — Daum's close when Yahoo is blank, Yahoo's when Daum has no usable
  row), it left the list, its price-history mark lacks its move, it would
  exceed this run's confirmed count (the gate row "확인 종목 수 ≥ 발행한 국내 종목 수" stays), or it is KONEX (the day's KONEX rows are
  only this run's confirmations, so the gate's KONEX row counts stay right; earlier KONEX come back through the kept values).
- **No DART calls on a re-run of the same price date** (this run and the live file are backup days with the same Korean price date,
  whatever day the live file was published, so Monday's re-runs of Friday's data count), **and the restored DART cache covers the live
  publish** (third review, `fetch_data.dart_cache_covers`: the cache's `meta.dartAt` — the `publishedAt` of the last run whose
  financials and disclosures came from that cache with DART not down, written by `dart_cache_mark` — is at or after the live file's
  `publishedAt`). If it doesn't (the morning's cache save failed, or an older cache was restored), the run calls DART as usual
  (cache-backed: entries in the cache are not fetched again, so it is not a full-DART run) instead of rolling financials back. If the
  cache is empty, a same-day run stops before any DART call (an empty-cache DART run is a full-DART run, allowed once a day and only
  by hand); the site keeps the live publish and the run is red. Caches saved before this change have no `dartAt`, so the first
  same-day re-runs after it ships call DART once (about 670 disclosure calls plus anything missing); the first run that finishes
  writes it. Dry runs never write `dartAt` (their cache is saved in main's scope too and may lack a live run's entries). With a
  covering cache the DART client makes no requests;
  fundamentals come from the DART cache, and the 90-day re-checks and re-reads wait for the next new-day run without being counted.
  The log's DART line says how many requests it held back. The disclosure file is the live `disc.json` as it is, but only if the US
  price date is the same too and that `disc.json` belongs to the same publish as the live `data.json` (same `publishedAt`); otherwise
  disclosures are fetched from DART as before (loud). The re-used file keeps its own content date (`asOf`), so disclosures filed since
  then (for example over a weekend) come with the next new-day publish, and the file says how old its content is. A first run of the
  day makes about 670 DART calls for disclosures; repeating them on every re-run, plus a full-DART day, could pass the 20,000-a-day
  limit.

Expected requests on a backup day like 11-19 (first run at 06:40, then re-runs while 1 stock is open):

| Source | First run of the day | Full re-run | Quiet run (within 3 h of a run that added nothing) |
|---|---|---|---|
| Daum daily rows (KOSPI/KOSDAQ) | about 2,772 | about 300 (not at that date's close in the publish: about 270 below the top-2,500 cut + about 30 unconfirmed) | 0 |
| Yahoo daily closes + re-read | about 2,772 + 0–41 (about 2,770 on a Yahoo-blank night) | about 300 + a few | 0 |
| KONEX Naver + Yahoo .KQ | 107 + 107 | about 80–107 each (published KONEX are re-used; others asked) | 0 |
| Naver price series (FinanceDataReader) | about 2,500 | about 2,500 + the morning's stocks kept above the cut (a few dozen; not re-used, see below) | 0 |
| US prices (Yahoo) | about 800 | about 800 | 0 |
| DART | about 670 (disclosures) | 0 | 0 |
| Gate's own Daum × Yahoo spot check | about 412 (206 × 2) | about 412 | about 412 |

With the quiet period, a day like 11-19 has about 2–3 full re-runs at most (one every 3 hours until 15:30, plus a delayed afternoon
start after 15:30); a day with nothing open has none. The Naver price series are not re-used on a re-run: that step also builds
run-wide price-history records (official-close pins over the last 19 sessions, reference-price links, jump marks) that the gate
checks across every stock, so re-using per-stock results needs those records carried consistently; that is a separate change.

What the other pieces see:
- **Watchdog:** a run that did not publish is either **neutral**, **healthy** or **red**. Red: a `stop` decision, or a hold whose gate
  or screen check failed (for example a Korean date going back) — it alarms like any failed run. Neutral (floor hold, a US date
  going back, a lost stock, can't compare, quiet; the run itself ended green): the step "발행 판단 표시 (감시에 중립인 보류)" runs, and
  `watchdog.is_held_run` skips the run when judging
  "the last daily run" (it neither opens nor closes an alarm). Healthy ("같은 날 · 더 낫지 않음": the gate and the screen check passed
  and the dates equal the live file's): that step is skipped and the run counts like a successful run, so **an alarm opened by a red
  later run closes at the next healthy run** ("정상화됐어요"). Runs from before this marker count as neutral.
- **Deploy:** deploys only after "data 브랜치에 올리기" succeeded, so a run that did not publish deploys nothing.
- **09:13 check:** since v17.6 3b the only publishing step is "data 브랜치에 올리기" ("커밋 & 푸시" is gone); the check finds
  publishes by that step and reads data.json from the live site (its prompt already did both when checked on 2026-12-08, so 3b
  needs no change to it). It reports the floor, dates-back and lost-stock warnings; the same-day and quiet notices are normal.
- **Gate:** the rows that compare with the last publish pass a same-day republish unchanged (pxDate is not earlier; the KR count change
  is small; same-date prices don't move; `tests/test_publish_hold.py`, also with a re-use record and KONEX rows). No gate row changed.

Costs and limits:
- **A later run can still go red** on a source problem (the gate and the screen check run on every run). That opens a data alarm
  while the site keeps the good earlier publish; the next healthy run (a "같은 날 · 더 낫지 않음" run or a publish) closes it.
- **Floor holds all day:** if a source stays broken, every run is held and the site keeps the last publish with its date; the
  watchdog's stale-price check alarms after 15:30.
- The floor counts the whole KOSPI/KOSDAQ list, not just the ~2,500 published stocks.

What to do:
- A same-day "발행 안 함" notice is normal. A floor-hold warning on the 06:40 run: wait for the next run; if no scheduled run has
  started by about 11:00 KST, start Actions → 시세 데이터 갱신 → Run workflow (following the DART rule).
- A "날짜가 뒤로 감" warning: a source gap during that run; the next run usually has the dates back. A "종목을 잃음" warning: read which
  stocks (the decision line names them, including US closes that went back to an older date and stocks that lost d1); one-off source
  trouble clears on the next run, a repeat means the pipeline drops rows or d1 (for d1, read the run's "d1:" lines).
- A red later run on a backup day: read which row failed. If the site's data is the good earlier publish (check the date on the
  site), it is a source problem on that run; the next healthy run closes the alarm. Never loosen the row.
- Never change the floor (`COVERAGE_FLOOR_PCT`) or the quiet period (`KR_RERUN_QUIET`) without Jack's yes.

## Deploy gate: Daum spot-check time limit and refusal (관문 두 출처 확인 시간 한도 · 거절, since #157 and #164)

Jack, 2026-11-20 (verbatim): "Yes to 10 minutes, but a timeout skips the Daum spot-check with a loud warning; the deploy continues
on the other checks. An outside site must never block a code fix."

On a second-source day (data.json `pxSrc.px` = `daum+yahoo`) while the volunteer cache still has no final file for pxDate, the gate
fetches its own closes to compare: the 7 must-haves plus a 200-stock sample, about 206 stocks in all on real data (`http_px_alt`,
4 at a time, 20 s per request, three tries). The deploy and the watchdog run the gate with `--live`, and there it asks Daum only. On
11-20 at 09:03 KST the deploy sat 19 minutes in that step with no output (Daum slow); the job's only limit was 80 minutes. A normal
run takes about a minute (from here on 11-20: 54 s for 206 stocks, the whole gate 66 s).

**Who gets the limit: the deploy only.** Jack's yes names the deploy. The deploy's gate step (`deploy.yml`, "발행 관문
(validate_data.py --live, 올릴 파일 그대로)") sets `BAEPSAE_DAUM_LIMIT_S: "600"` (= `PX_ALT_LIVE_BUDGET_S`) in that step's `env`; by
hand the same is `python validate_data.py --live --daum-limit 600 --dir DIR`. A limit shorter than 600 s, or a value that is not a
number, stops the gate with FAIL before anything is fetched (a shorter limit would skip more often). Not limited, as before:
- the **watchdog** (`watchdog.py` calls `validate_data.py --live --dir …` with no limit, and removes `BAEPSAE_DAUM_LIMIT_S` from the
  environment it passes to the gate, so it can never inherit one). It opens an alert only on a gate FAIL, so a WARN would turn a
  slow-Daum watchdog run into a quiet pass. If Daum hangs there, the watchdog job's own 30-minute limit ends it, as before;
- the **daily run's gate** (publish mode) and `--bootstrap`: never this limit or its skip, even if one is given ("· 다음 확인 시간
  한도(…)는 사이트 점검(--live)에서만 써요 — 이 실행(publish)은 한도 없이 예전 그대로 묻는 대신, 이 값이 아닌 발행 관문의 한도 600초 안에서
  물어요 (…)"), coverage short means FAIL.
  Since #198 they have their own 600 s limit that never skips: over it, the check is asked again once, and a second time over is a
  FAIL (next section, "Publish gate: spot-check time limit").

In the deploy, the whole spot check has a 600 s limit:
- it logs a start line: "· 관문의 두 출처 확인 시작 (… · 다음 일별 시세 + 발행 기록): 206종목 · 동시 4 · 시간 한도 600초 (배포 — …)"
  (the watchdog says "시간 한도 없음 (예전 그대로)", the daily gate since #198 "시간 한도 600초 (발행 관문 — …)"), and the result line
  "관문의 두 출처 공식 종가 …" ends with "걸린 시간 n초";
- the must-haves are asked first; after 600 s no new request is sent, retries included. A request already in flight finishes under
  its own limits (20 s to connect + 20 s between bytes, so about 40 s; a DNS lookup or a server dribbling bytes is outside that,
  never seen), so the spot check ends by about 10 min 40 s at worst. All worker threads have ended when it returns;
- each stock ends in exactly one of four states (retries and their pauses are the same whatever the error):
  - **close received**;
  - **network error**: all three tries used, and the last one failed with a connection error or timeout (requests' `ConnectionError`
    or `Timeout`, Python's `ConnectionError` or `TimeoutError`) or HTTP 429 or 5xx;
  - **Daum's definite non-answer**: no row for that day, HTTP 4xx other than 429, no close in the row, or the last try failed with
    anything that is not a network error (a 200 reply that is not JSON or has the wrong shape, such as a block or captcha page). A
    stock whose last answer before the limit was one of these counts here even if its retry was cut;
  - **cut**: not asked, or not asked again after a network error, before the limit. The last errors of the stocks cut after a
    network error are kept apart from the general error examples and printed on the second "!!" line (up to five, with the count:
    "네트워크 오류 뒤 다시 묻지 못한 종목 m (마지막 오류: … (시간 한도로 다시 묻지 않음))");
- the log says it twice: at the moment ("!! 관문의 두 출처 확인 시간 한도 600초: 다음 일별 시세를 더 묻지 않아요 …") and after
  ("!! 관문의 두 출처 확인이 시간 한도 600초에 걸렸어요 (Jack 2026-11-20): 확인 n / 206종목 · 시간 한도로 건너뜀 k · 네트워크 오류 e ·
  다음이 그날 종가를 주지 않음 d … · 네트워크 오류 뒤 다시 묻지 못한 종목 m (마지막 오류: …)", ending with what the gate will do).

**What a cut skips, and what still fails.** Only the shortfall that the cut (and network errors) can explain is skipped:
- **WARN, deploy continues:** every must-have was received, cut or hit a network error, and received + cut + network errors is at
  least 90% of the stocks asked. The row **"pxDate 최종본 여부" turns WARN** with the counts ("…를 시간 한도 600초로 건너뜀 (Jack
  2026-11-20) — 한도 전에 확인 n / 206종목 (시간 한도로 건너뜀 k · 네트워크 오류 e · 다음이 그날 종가를 주지 않음 d) …"). It is a GitHub
  warning annotation, so the morning check sees it;
- **still FAIL, as before ("최종본 날짜 계산"):** a must-have that Daum definitely did not answer (no row, HTTP 4xx, no close, a
  reply that is not JSON), or
  so many definite non-answers that even counting every cut and network-error stock as received stays under 90% ("… 모두 받았다고
  쳐도 n / 206 (기준 90%) …"). These are not caused by the time limit, so the time limit does not excuse them;
- **still FAIL, as before:** the file's own record (pxSrc says second source, its date is pxDate, no must-have unconfirmed at
  publish, confirmed count ≥ published Korean stocks), pxDate before today and after that day's close + 30 min;
- **wrong closes still FAIL:** every close Daum did return is compared with the published price. "005930 = 공식 종가" must match to
  the won. Whenever the limit was hit, "한국 가격 = 공식 종가" counts the wrong closes it saw against all the stocks it meant to ask
  (about 206), treating the stocks it never received as matching: it FAILs when (asked − wrong seen) / asked is under 99%, so a FAIL
  here always means the full check would have failed too (1 wrong among 60 received: 205/206 → WARN; 2 wrong among 192 received:
  204/206 → WARN; 3 wrong: 203/206 = 98.5% → FAIL). It is a WARN while it passes, because it saw only part of the sample; a FAIL that
  would round to "99.0%" shows two decimals (e.g. "98.99%"). With no close received, both price rows WARN;
- if the limit hits after the must-haves and 90% of the sample have already answered, "pxDate 최종본 여부" is checked as before and
  passes, with a WARN that says how many were skipped; the price row is counted as above.

**When Daum refuses outright (since #164, Jack 2026-11-21).** Jack's question 3 of 11-20, verbatim: "Deploy price check when Daum
refuses instead of being slow. Your 10-minute limit covers a slow Daum. If Daum starts refusing GitHub's servers outright, the way KRX
did, nothing times out, and every code deploy stops until Daum answers again. Skip the Daum check in that case too, with the same loud
warning? It loosens a check, so it's yours. (Recommended: yes, for code deploys only. The daily data publish keeps its own two-source
checks either way.)" Jack, 2026-11-21: "3. Yes."

**Code deploys only: its own switch.** The refusal rule needs both #157's limit and its own switch `BAEPSAE_DAUM_REFUSE_SKIP=1`
(`PX_ALT_REFUSE_ENV`; by hand `--daum-refuse-skip` together with `--daum-limit 600`). The deploy's gate step sets it with
`BAEPSAE_DAUM_REFUSE_SKIP: "${{ github.event_name != 'workflow_run' && '1' || '0' }}"`: **1** for a code deploy (a merge to main = push,
or Run workflow by hand), **0** for the deploy that runs right after a data publish (`workflow_run`), which keeps only the 10-minute
limit and fails on a refusal as before. Any value other than 1, 0 or empty stops a `--live` gate with FAIL before anything is fetched.
The watchdog removes the switch (and the limit) from the environment it passes to the gate; the daily publish gate ignores both. A
code deploy logs "· 다음의 거절로 건너뛰기: 켜짐 (코드 배포 · Jack 2026-11-21)" and its start line ends "· 다음이 거절하면 (답이 정해진 21종목
이상이 모두 거절 · 필수 종목 모두) 그만 묻고 경고로 건너뛰어요 (코드 배포만)".
- **A refusal** (per stock): Daum answers HTTP 401, 403 or 451; or all three tries fail with a refused connection, a connection reset
  or abort (including "Remote end closed connection without response" and broken pipe), the far end cutting or closing TLS
  (`SSLEOFError`, `SSLZeroReturnError`), a TLS alert the far end sends that means "no" (`PX_REFUSE_TLS_ALERTS`: handshake failure,
  access denied, protocol version, insufficient security, unrecognized name), or HTTP 429. Not a refusal (unchanged): timeouts (the
  time limit covers those), HTTP 5xx, a DNS failure, a proxy error, TLS errors our own client raises (certificate verification,
  WRONG_VERSION_NUMBER, UNSAFE_LEGACY_RENEGOTIATION_DISABLED, DH_KEY_TOO_SMALL, a local HANDSHAKE_FAILURE: any such error inside the
  chain makes the whole try a non-refusal), the far end's "broken" alerts (internal error, bad record MAC), a bare connection error
  that names no cause, a 200 reply that is not JSON (it could be a block page, but it could as well be a changed address, so it stays
  a definite non-answer), HTTP 404 and other 4xx, no row for the day. Every refusal is already a #157 network error or a #157
  definite non-answer (`px_refusal_error`, `px_refusal_answer`). The examples name the innermost cause (`px_refusal_name`: "HTTP
  403", "ConnectionRefusedError", "RemoteDisconnected", "SSLEOFError", "SSLError TLSV1_ALERT_ACCESS_DENIED", "HTTP 429"), not the
  outer "HTTPSConnectionPool(host=…" text.
- **Daum refuses outright** when every stock whose Daum answer is settled so far is a refusal (no close, no "no row", nothing else),
  every must-have is among them, and there are at least `px_alt_refuse_need(asked)` of them: the smallest count that already makes
  the old 90% rule impossible even if every other stock answered (21 for 206 or 207 stocks). At that point the old check could not
  pass anyway. The must-haves are asked first, so with 4 at a time this takes seconds (403: 21–24 requests, since up to 3 more are
  already in flight; refused connections: 21–24 stocks × 3 tries). If any other answer arrives first, the rule is off for that run and
  everything behaves as before (**partial refusal = as today**).
- Then the check stops asking (retries included; requests already in flight finish under their own limits, and their closes are
  kept), logs at the moment "!! 관문의 두 출처 확인: 다음이 거절해요 — 답이 정해진 21종목이 모두 거절 (필수 종목 7 / 7 · 보기: …) …" and
  after it "!! 관문의 두 출처 확인을 다음이 거절했어요 (Jack 2026-11-21 · 코드 배포만): 거절 21종목 … · 거절 뒤 묻지 않음 n · 확인 … — 다음의
  확인을 건너뛰고 경고 ('pxDate 최종본 여부' 줄) …". The row **"pxDate 최종본 여부" turns WARN** ("…을 다음이 거절해 건너뜀 (Jack
  2026-11-21 · 코드 배포만) — 거절 21종목 (필수 종목 7 / 7 · 보기: …) · 거절 뒤 묻지 않음 n · 확인 … · 발행 때 2차 출처(다음 × 야후) 확인 …"), so
  it is in the run summary table and a GitHub warning annotation the morning check reads. The deploy continues on the other checks.
- **Still FAIL, exactly as #157:** a must-have Daum definitely answered with no close (no row, 404, a reply that is not JSON): that is
  an answer, so the refusal rule never starts; the file's own record conditions; and every close Daum did return (in-flight ones
  after the stop) is compared in the price rows by #157's rule ("005930 = 공식 종가" to the won when received; "한국 가격 = 공식 종가"
  counts wrong closes against all stocks asked, e.g. 3 wrong: 204/207 = 98.6% → FAIL). With no close received, both price rows WARN
  with "다음이 거절: …".
- Known limit after this change: a Daum outage that fails fast with **5xx**, a block that serves a **200 page that is not JSON**, a
  **DNS** failure, or a TLS failure our own client raises still blocks every code deploy (not refusals by the definition above;
  widening it needs Jack's yes). The deploy right after a data publish fails on any refusal, as before.

If the WARN shows:
1. Read "걸린 시간 n초" at the end of the line "관문의 두 출처 공식 종가 …" in the deploy log (and the counts on the "!!" line after
   it): that is Daum's speed today. (The time between the start line and the "!!" line is not reliable where the output is collected
   and printed at the end.)
2. The deploy went ahead on the other checks. Nothing to undo; the next deploy, and the watchdog's own unlimited run, check again. If
   the volunteer cache gets its final file for pxDate later, the gate compares against that file instead and Daum is not asked at all.
3. Do not shorten or raise the limit to make a run pass. If it hits on days when Daum answers at normal speed, bring the log times
   to Jack.
4. If a price row or "최종본 날짜 계산" fails on a timeout day, it is not the timeout: it is a real mismatch between Daum's close and
   the published price, a must-have Daum has no close for, or too many stocks with no close. Treat it like the same row failing on
   a normal day.
5. If the WARN says "다음이 거절해 건너뜀": read the examples on the "!!" lines ("HTTP 403", "ConnectionRefusedError", …).
   - **First check whether it is us.** If the warning first appears on a deploy whose own change touched `validate_data.py`'s Daum
     request (`PX_DAUM_DAYS`, `_daum_day_close`: address, headers, Referer), suspect our code, not Daum: a broken request can get
     403 for every stock. Revert or fix that change; the next deploy (or the watchdog) shows whether Daum answers the old request.
   - A firewall or proxy on the machine running the gate that resets connections also reads as a refusal. That can only happen on a
     hand run (GitHub's runners have no proxy); on a hand run behind a proxy, read the examples before believing "Daum refuses".
   - Otherwise one deploy is nothing to act on. If every code deploy shows it, or the watchdog's own run (no limit) or a deploy after
     a data publish fails "최종본 날짜 계산" with the same errors, Daum is blocking GitHub's servers: tell Jack in plain words, since
     code deploys then check prices only against the daily run's two-source record. Do not change the refusal definition, the alert
     list or the count to make a run pass.

## Publish gate: spot-check time limit (발행 관문 두 출처 확인 시간 한도, since #198)

Jack, 2026-11-27, answer 8, verbatim. The question: "May I add a 10-minute limit? If the limit is hit, that run doesn't publish and
the next scheduled run tries again. That adds a way to stop the publish, so it needs your yes." Jack: "Yes, with one immediate retry
inside the same run before giving up."

Why: on a backup day (`pxSrc.px` = `daum+yahoo`, no volunteer final file for pxDate yet) the daily run's gate asks Daum and Yahoo
itself for the 7 must-haves plus a 200-stock sample (`http_px_alt`, 4 at a time, 20 s per request, three tries). Until this change
that check had no overall limit in the daily gate. On 11-24 a branch dry run sat 46 minutes on "· 관문의 두 출처 확인 시작 (… · 다음 ×
야후): 204종목 · 동시 4 · 시간 한도 없음 (발행 관문 · 예전 그대로)" with no output (the rerun took 52 s). In the 06:40 publish that
would have delayed the morning data by up to hours with nobody told. A normal check takes about a minute.

**Who gets it:** the daily run's gate (`update-data.yml`, step "발행 관문 (validate_data.py)", publish mode), its dry runs and
`--bootstrap`. There is no switch: the limit is in the code (`validate_data.PX_ALT_GATE_BUDGET_S` = 600, `PX_ALT_GATE_TRIES` = 2).
Unchanged: the deploy's gate (its own 600 s limit that skips with a warning, previous section), and the watchdog (no limit).

**What happens:**
- The start line says so: "· 관문의 두 출처 확인 시작 (… · 다음 × 야후): 206종목 · 동시 4 · 시간 한도 600초 (발행 관문 — 넘으면 처음부터
  한 번 더 묻고, 또 넘으면 이번 실행은 발행하지 않아요)".
- After 600 s no new request is sent (retries included). Requests already in flight finish under their own limits (20 s to connect +
  20 s between bytes, about 40 s), and every worker thread has ended before the gate goes on. So one try ends by about 10 min 40 s.
- **First time over:** the log says so at the moment ("!! 관문의 두 출처 확인 시간 한도 600초 (발행 관문): 다음 · 야후에 더 묻지 않아요
  (확인 n / 대상 m) …") and after ("!! 관문의 두 출처 확인이 시간 한도 600초를 넘겼어요 (발행 관문 · 1/2번째 · Jack 2026-11-27): 대상 m종목 ·
  끝까지 물은 a (확인 n) · 남은 k · 걸린 시간 s초 — 처음부터 한 번 더 물어요 (… 모든 종목을 다시 물어요 · 이번에 다르거나 받지 못한 종목은
  그대로 세요)"), and the whole check starts again at once with a fresh 600 s. Every stock is asked again; no first-try close is
  reused to confirm anything, but nothing the first try found wrong is forgotten either (next bullet but one). The counts: 대상 = stocks to ask; 남은 (left) = stocks the
  limit stopped from being asked, or from being asked again; 끝까지 물은 = 대상 − 남은, every stock whose asking ended on its own (same
  close, different close, no close that day, or three failed tries); 확인 = stocks where Daum and Yahoo agree.
- **"Over the limit" means at least one stock was left (`cut`), whatever its last error.** Unlike the deploy's gate, a stock whose
  re-ask the limit stopped counts as left even when its last answer was not a network error (a reply that is not JSON, a Yahoo 404).
  Both round-1 reviewers of #198 found that the first version counted such a stock as "no close that day": the check then looked
  finished, so it was not asked again, and it could pass what the old rules stop or fail after one try. So a check with nothing left
  was asked exactly as the old rules ask (same tries, same pauses) and is judged exactly as they judge it.
- **What the first try saw still counts (since review round 2 of #198).** Fable found that the first version let the retry's record
  replace the first try's: a wrong close or a missing close the first try had already seen (005930 different between Daum and Yahoo
  in the first 10 minutes) was forgotten, and a clean retry passed a run the old rules fail. Now the gate keeps, for each stock,
  what each try saw (`px_alt_gate_merge`, `px_alt_gate_fold`):
  - a stock the first try asked to the end without confirming it (different closes, no close that day, three failed tries, Yahoo not
    confirmed) stays not confirmed, with the first try's reason, whatever the retry gets (if the retry saw two different closes for it,
    that also counts as a different close: no different close either try saw is dropped);
  - a stock the first try confirmed: confirmed only if the retry confirms the same close. If the retry's two sources differ, that
    difference stands. If the retry confirms another close, or reads another Daum close it can't confirm, it counts as a different
    close ("두 확인이 다름"). If the retry gets no Daum close, or the same Daum close without Yahoo, it is not confirmed, and the
    price rows still compare the first try's close, as the old rules would;
  - a stock the first try had only Daum's close for (the limit hit while asking Yahoo): confirmed only if the retry confirms that same
    close; a retry where the two sources differ keeps that difference; anything else counts as a different close;
  - a stock the first try never finished: the retry's result;
  - if any try's per-stock record is missing a stock (the worker itself crashed on it, which today's sources can't cause; since #216 the
    crash is also counted on the row "가격 확인 중 멈춘 종목", see the next section), nothing is
    merged and the check is not used: "!! 관문의 두 출처 확인: 종목별 기록을 합칠 수 없어요 (종목별 기록 1번째 206 · 2번째 207 / 대상 207) — 이
    확인은 쓰지 않아요 …", and the date row FAILs with "… 다시 물었지만 종목별 기록을 합칠 수 없어 이 확인은 쓰지 않았어요 (…)". A stock the first
    try crashed on is never read as "not asked" (review round 3 of #198: that would have let the retry confirm a stock `main` could not).
  The gate logs them by name: "!! 관문의 두 출처 확인: 첫 확인에서 다르거나 받지 못한 종목 n: 005930 다음 … · 야후 …; … — 다시 물은 확인에서도
  그대로 세요" and "… 첫 확인과 다시 물은 확인이 다른 종목 m: … — 확인으로 치지 않아요", and the date row's note repeats the counts with
  examples. Up to the limit the first try asks exactly what the old rules ask, so a stock it finished got the same answer the old
  rules got. So for every stock the first try finished, the merged check confirms it only if the old rules confirm it, with the
  same close. It fails every such stock the old rules fail, and its price rows count every different close the old rules count for
  those stocks.
- **The second try finishes in time:** it is judged by the same rows and thresholds as before, on the merged record above (a wrong
  close or a missing must-have fails as before, including one only the first try saw). The log says "!! 관문의 두 출처 확인: 다시 물은
  확인은 시간 한도 안에 끝났어요 (2/2번째 …) — 예전 기준 그대로 판단해요 (… 첫 확인이 한도를 넘긴 것은 날짜 줄에 적혀요: 다른 까닭이 없으면 경고,
  있으면 그 실패와 함께)". If nothing else fails, the row **"pxDate = 최종본 날짜" turns WARN** with "첫 확인이 시간 한도 600초를 넘겨 처음부터 다시 물었어요 (Jack 2026-11-27 · 첫 확인: 대상 m종목
  · 끝까지 물은 a (확인 n) · 남은 k) …". The run publishes (if everything else passes); the 09:13 check sees the warning.
- **The second try is over too: FAIL, no publish this run.** The log: "!! 관문의 두 출처 확인이 시간 한도 600초를 두 번 넘겼어요 (발행 관문 ·
  2/2번째 · Jack 2026-11-27): … — 이번 실행은 발행하지 않아요 (관문 실패 · 다음 예정 실행이 다시 해요)". The row "pxDate = 최종본 날짜" (or
  "최종본 날짜 계산" when the cache has no final file at all) **FAILs** with "관문의 두 출처 확인(다음 × 야후)이 시간 한도 600초를 두 번 넘김
  (Jack 2026-11-27) — 다시 물은 확인: 대상 m종목 · 끝까지 물은 a (확인 n) · 남은 k · 이번 실행은 발행하지 않아요 (다음 예정 실행이 다시 해요)". It
  is a GitHub error annotation "발행 관문 실패", which the 09:13 check reads, and the run ends red, so the watchdog raises its alert as
  for any failed daily run.
- A check that ran out of time (anything left) is never a pass and never a skip, even when the closes received before the limit would
  have met the usual bar (all must-haves, 90% of the sample): the stocks it never received could have had a different close.
- In one case the retry's result is not what the old rules would have seen: stocks the first try never finished are judged on the
  retry's answers, taken a few minutes after the old rules would have asked. That is the same as the old rules on their next run.
  The gate never treats them more kindly than the answers the retry got.
- Worst case the gate step takes about 21 minutes longer (2 × 10 min 40 s); the job's limit is 300 minutes.

**What a FAIL here means:** Daum or Yahoo (or the runner's network) was too slow for 10 minutes, twice in a row. Nothing wrong was
published: the site keeps the last publish, labelled with its own date.

**What to do:**
1. One FAIL: nothing. The next scheduled start of the daily run (see `update-data.yml`) checks again from the start. If the volunteer
   KRX list gets its final file for pxDate in the meantime, the gate compares against that file instead and does not ask Daum or Yahoo.
2. Read the "!!" lines in the gate log: "걸린 시간", how many were asked to the end ("끝까지 물은") and left ("남은"), and "오류 예" on the
   line "관문의 두 출처 공식 종가 …" (time-outs, HTTP 429 or 5xx say which side was slow; "(시간 한도로 다시 묻지 않음)" marks a stock the
   limit stopped from being asked again).
3. If the next start fails the same way and the data is now more than one trading day late, it is an emergency (CLAUDE.md): find out
   which source is slow from GitHub's runners (the deploy's and the watchdog's own spot checks ask Daum too) and tell Jack in plain
   words. Do not raise the limit, skip the check, reuse the first try's answers, or count a partial check as passed to get a publish:
   that loosens a safety check (Jack decides).
4. A WARN "첫 확인이 시간 한도 600초를 넘겨 처음부터 다시 물었어요": nothing to do once. If it shows on most backup days, the sources are getting
   slower; bring the "걸린 시간" numbers to Jack before it turns into FAILs.

**Known limit:** a request stuck outside its own time limits (a DNS lookup that never returns, or a server sending a byte every few
seconds forever) is still waited for, as in the deploy's gate; never seen. The job's 300-minute limit is the backstop.

## A price worker that crashes (가격 확인 중 멈춘 종목, since #216)

Jack, 2026-12-08, verbatim: "#216: (a), with limits. A crash on one stock counts as that stock unconfirmed: it carries with its date and
line, and the crash is logged loudly. The publish stops if more than 5 stocks crash in one run or a must-have stock crashes; the 97% floor
still applies. Also fix the root cause of the random crash."

**What a crash is:** the per-stock worker itself ends with an error, which means a bug in our code. A source or network error is not a
crash: it stays "no close" / "못 받음" exactly as before.

**Before:** every per-stock price phase ran its workers with Python's `ex.map`. When one worker crashed, `ex.map` cancelled every stock
not yet started, and how many were left depended on thread timing. In the gate's two-source check (`validate_data.http_px_alt`) that made
`tests/test_gate_time_limit.py::test_review3_…worker_crashed…` fail at random in CI (and in production the gate usually failed, by
chance). In the pipeline the crash stopped the whole phase.

**Now** every stock is handed out and every result awaited (`http_px_alt`; `fetch_data.fb_run_all` for the Daum, Yahoo close, Yahoo
re-read and KONEX Naver phases). A crash on one stock never cancels the others. The crashed stock counts as not received in that phase:
- the gate's two-source check: unconfirmed exactly like a stock no source confirmed (removed from the confirmed count, the closes and
  every other count; `crash`, `crashMust`, `crashT`, `crashEx` on the check's record; its error goes first in `err` as "코드: 오류").
  The must-have rule and the 90% sample bar are unchanged. On a retried check (first try over the time limit) the per-stock record rule
  above still applies: a crashed stock has no record, so the check is not used. One exception (#216 review): a stock the worker had
  already seen the two sources disagree on keeps that difference ("두 출처가 다름" and an unmatched close), so the price row
  "한국 가격 = 공식 종가" counts it as a different close, exactly as without the crash; the crash still counts on the row below;
- a backup day in the pipeline: not confirmed, so it is published at its last confirmed close with its date (`pxd`) and Jack's line
  ("오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요."), or left out if it can't be carried, like any unconfirmed stock. It counts in
  `pxSrc.fb` as `noDaum` / `noYahoo`, so the 97% coverage floor (`tools/publish_hold.py`) counts it as unconfirmed;
- a KRX-final day's Yahoo check and KONEX Naver check: the stock counts as "no value" in that check, which still only warns (the close
  comes from the KRX file). The crash itself counts on the row below like any other ("in one run"), so a must-have crash or more than 5
  crashes there stops the publish.

**Logs:** one line per crashed stock, "!! 관문의 두 출처 확인: {코드} 종목을 확인하던 일하는 함수가 멈췄어요 ({오류}) — 이 종목은 확인하지
못한 것으로 세요 …" in the gate and "!! {단계}: {코드} 종목을 묻던 일하는 함수가 멈췄어요 ({오류}) — 이 종목은 받지 못한 종목이에요 …" in the
pipeline, then "!! {단계}: 일하는 함수가 멈춘 종목 n / 대상 m". The pipeline ends its price steps with "가격 단계에서 일하는 함수가 멈춘 종목 n"
(loud when n > 0) and writes data.json `pxSrc.crash` {v, n, t (codes), must (must-haves among them), ex (up to 10 "코드 단계 오류 이름")}.

**Gate row "가격 확인 중 멈춘 종목"** (right after the pxSrc rows): counts the stocks that crashed in this run, once each: the pipeline's
`pxSrc.crash` plus the gate's own two-source check (both tries). FAIL when a must-have is among them or more than 5 (`PX_CRASH_MAX`)
crashed; WARN for 1 to 5 (a GitHub warning the 09:13 check reads); PASS with none. An unreadable `pxSrc.crash` FAILs (the count is
unknown). The deploy's and the watchdog's site check (`--live`) counts only its own check: the pipeline record was judged by the publish
gate of the run that made the data. SKIP when there is neither a record (a file from before #216) nor a gate check. In the publish
and bootstrap gate, a day the gate ran its two-source check but data.json has no `pxSrc.crash` WARNs with a loud "!! 가격 확인 중 멈춘
종목: 파이프라인의 멈춘 종목 기록 (data.json pxSrc.crash) 이 없어요 …" line: the pipeline writes the record in every run since #216, so a
missing one is a bug, and that day only the gate's own check was counted (#216 review; a WARN, not a FAIL: a new stop rule is Jack's call).

**What to do:**
1. Any WARN or FAIL on this row is a bug in our code. Find the "!!" lines (stock and error) and fix the code in a PR. Do not raise
   `PX_CRASH_MAX`, skip the row or catch the error inside the worker to make it pass (that loosens a safety check; Jack decides).
2. A FAIL means that run did not publish; the next scheduled start tries again, but a code bug usually repeats. If the data becomes more
   than one trading day late, it is an emergency (CLAUDE.md): fix the code first.

## Korean dividend proof (배당 기준 증명, since #PR — Jack 2026-11-14, item 5)

A Korean payer whose dividend could not be put on today's share basis (`divSt` nc · nd) used to show "배당을 줘요" with no
yield. The daily run now tries to prove that basis (`fetch_data.py` `DivWhy.prove`, after the `dvWhy` check, before the
yield and the 배당 rank): the factor is the product of the 액면분할 · 주식병합 · 무상증자 filings after the report year
(the same DART decision lookups and cache entry as `dvWhy`; whole split ratios such as 2, 5, 0.5, and since #PR the exact bonus
ratio a 무상증자 filing gives, below), and it must agree with
the share counts, either **today** (the dividend total ÷ today's listed shares = the dividend per share ÷ the factor, ±3%) or
**yearEnd** (the shares that got the dividend = that year-end's outstanding shares in 주식의 총수 현황 ±3%, and today's
listed shares between those × the factor and the year-end issued shares × the factor plus the new shares that filed
제3자배정 · 일반공모 rights issues and bonds explain, each scaled only by the share events after its own date, +3%).
An earlier year's bar comes back only when the shares that got each year's dividend differ by the filings' factor (±15%).

**Exact bonus ratios (since #PR — Jack's explicit yes, 2026-11-15, answer 12; a loosening of the gate's whole-ratio rule, recorded
under 안전 규칙 변경).** A 무상증자 ratio that is not a whole split ratio (대한제강 ×1.6616554, TJ미디어 ×1.5, 알테오젠 ×1.3 …) is
used when all three guards hold: (a) every event whose ratio is not a whole split ratio is a bonus read from the fricDecsn · pifricDecsn
API with r = 1 + x (x = new shares per common share, the API's own value; the pipeline computes with 1 + x, `prove_exact_bonus` ·
`prove_prod`); whole events beside it (남성's ×0.1 merge from the filing) are as before; (b) the product of the events equals the
published `dpsF` to 1e-6 for every such year; (c) the proof's share-count checks pass (today or yearEnd for this year, the ±15% rule
for an earlier bar). The gate checks the same three guards on the published numbers (`validate_data.py` `exact_bonus_problem`) and
only then lets that stock's non-whole `dpsF` pass `_factor_ok` and its non-whole events pass `_dvwhy_clean` (in "국내 dps3a = dps3 ÷
배율", the two "배당 맞춤 이유" rows and "되살린 배당수익률"). Every other non-whole factor fails exactly as before: a factor the
pipeline guesses from share counts (`div_basis` uses whole ratios only), an event that is not a bonus or has no `x` or r ≠ 1 + x, a
product off by more than 1e-6, a year this run's proof did not restore, or no `dvProof`. On the 11-14 data 6 of the 7 come back
(대한제강 3.73%, TJ미디어 5.73%, 폰드그룹 4.09%, 남성 4.18%, 알테오젠 0.16%, 가온전선 0.03%); 대동기어 does not: the rights part of its
유무상증자 is a 64% 주주배정, so the rights rule below holds it (with the rights line). The earlier bars of 10 more stocks come back by
the same rule (코리안리, 더블유게임즈, 풍산홀딩스, 헥토파이낸셜, 유비쿼스, 유아이엘, 링네트, 하이텍팜, 네오오토, 제너셈).

It does **not** restore (the stock stays exactly as before, with its reason in `divCheck.proof` and the run log):
- `ratio` — a filed ratio that is neither a whole split ratio nor an exact API bonus ratio (a split or merge filing with an odd par
  value ratio, a 감자 ratio); none on 2026-11-14;
- `basis` — a spin-off or stock-dividend decision in between;
- `rights` — a 주주배정 rights issue (주주배정후 실권주 일반공모 too, and any issue whose method is not stated) of more than 10%
  was decided from half a year before the report year-end to the price date: KRX lowers the price on the 권리락 day, so today's
  price is on the new basis while the filed dividend is on the old one. This is checked on every restore path (today and
  yearEnd, whether or not new shares were needed to explain the count) and for an earlier bar when such an issue falls between
  the two years. A rights decision whose method or size could not be read is a lookup failure (`fail`), never restored.
  Dividing by the 권리락 factor is a later PR. Since #PR (Jack, 2026-11-15, answer 11) the 2.0 app says why — "유상증자로 주가 기준이
  바뀌어서, 배당수익률은 다시 계산하는 동안 비워 두었어요." (`dvLine` 2) — only where it is literally true: a blocking decision is read as
  주주배정 and its new shares are already in today's listed count (listing comes after payment, so the 권리락 has passed; `sh`). A
  주주배정 whose new shares are not listed yet (`shnew`) or a decision whose method is unknown (`unk`) gets no line;
- `uncounted` — a filing explains the change but its share count is not read (주식교환, 합병, 감자, 주식소각);
- `data` — the stock's dividend table cannot be matched to its share counts. Since #PR (Jack, 2026-11-15, answer 13) the case is
  recorded (`divCheck.proofSub.data`) and only a real disagreement gets the line "회사가 공시한 배당 자료와 주식 수가 서로 맞지 않아서
  배당수익률은 비워 두었어요." (`dvLine` 3): `div`, the cash dividend total ÷ the dividend per share is more than 3% off both the
  company's year-end outstanding common shares (주식의 총수 현황) and today's listed shares ÷ the factor (each of the 15 on 11-14 was read
  against the raw DART tables on 2026-11-15: interim dividends in the total, the total written in the per-share cell, a total that
  includes preferred shares the table gives no amount for, a share table in units of 1,000 …). Where the company's filings lack a
  piece the calculation needs, Jack's line of 2026-11-19 ("no blank without a reason") "회사 공시에 배당 계산에 필요한 자료가 빠져 있어서
  배당수익률은 비워 두었어요." (`dvLine` 4): `nototal` (no total: 하림지주, 한신기계, HDC, 토니모리, 펌텍코리아), `nostk` (no readable
  year-end share table: 대신밸류리츠), `pref0` (a preferred dividend row while the share table lists no separate preferred count —
  voting preferred shares are written with the common ones: 메디톡스), `nopfo`, `prefmix`. No line only for `neg` (the total is smaller
  than the preferred share of it: a disagreement or our grouping of share classes) and `noshr` (no listed share count: not a company
  filing); 0 stocks. A dividend-table reason text the run has no name for (`prove_receiving` returned a text missing from
  `PROVE_DATA_WHY`) is recorded as `other`: no line (we do not know which one is true), a loud "!! 배당 표의 이름 없는 이유" log line
  with the count, and a gate warning. Fix: read the stock's dividend table, then give the new text its case in `PROVE_DATA_WHY`
  (both files' `PROVE_SUB` if it is a new case) — never map it to a line by guess;
- `fail` — a lookup failed (DART, the per-run limit, an unreadable filing, the share report not received): nothing changes and
  the next run tries again.

`line` gets Jack's line "주식 수가 바뀐 비율을 공시로 확인하지 못해 배당수익률은 보여 드리지 않아요." on the 2.0 배당 tile and
tab (`dvLine` 1; since #PR `rights` and `data` can carry their own lines above, 2 and 3, in the same two places, one line at most): the proof found the share count changed and no filing at all in between (no rights issue, bond, cancellation, exchange,
spin-off or stock dividend). That one place sets both `dvWhy` nc-unexplained and `dvLine: 1` (data.json); the app shows the
line only where `dvLine` is 1, so a `dvWhy` nc-unexplained from the older #98 check alone (which looks only at rights issues and
bonds, e.g. after a spin-off) never shows it, and the stock stays exactly as before. A restored stock carries `dvProof`
(data.json), including the share events (`ev`) its factor came from.
On the 2026-11-14 publish: 29 of the 72 hidden yields come back (21 with their bars), 23 of the 86 yields without bars get their
bars back; still hidden: ratio 7, basis 4, rights 7, uncounted 2, data 22, a 32.5% yield 1; line 0. With #PR on the same data: 35
of the 72 come back (+ the 6 exact bonus ratios), 31 of the 86 get all their bars back (+ 8); still hidden: ratio 0, basis 4, rights 8 (+ 대동기어),
uncounted 2, data 22, the 32.5% yield 1; lines: 1 → 0 stocks, 2 → 8, 3 → 15, 4 → 7 (every `rights` and `data` stock has a line).

- **DART calls:** about 4 per stock the first time (the filings lists, decisions, the year-end share report, rights and
  bond counts when needed), at most 150 companies a run (`PROVE_PER_RUN`, separate from `dvWhy`'s own 150); about 160
  stocks on 2026-11-14, so the first run does most of them (about 600 calls) and the next run the rest, then 0–10 a day.
  A cached lookup is fetched again when today's listed shares have moved more than 3% since it was fetched (a new decision may
  be missing), also when the `dvWhy` check used it earlier in the same run; an entry fetched without a share count is not
  fetched again for that reason. The run log line "배당 기준 증명 조회" gives companies fetched, read from cache and stopped by the limit, and the
  stage's own DART call count. Not a full-DART run; a full-DART run adds about 640 calls to its estimate (logged separately).
- **FAIL "배당 기준 증명 기록 (divCheck.proof)"**: the counts in `divCheck.proof` differ from the stocks' `dvProof`, a named
  stock does not exist, carries a proof, shows a yield (except `fail`, which can be an earlier year only), is in two lists,
  or is listed under `line` without `dvWhy` nc-unexplained; or `dvLine` is on a stock not listed under `line` (or missing
  from one that is). It is our own bookkeeping: look at the run's "배당 기준 증명" log lines. A publish without
  `divCheck.proof` after one that had it fails too, and so does a `dvProof` or `dvLine` without it.
- **FAIL "되살린 배당수익률 = 배당 총액 ÷ 시가총액 (dvProof)"**: a restored yield does not agree with the dividend total ÷
  market cap within what the recorded year-end treasury shares and filed new shares explain, a proof's numbers differ from
  corp.json `cash3` or today's share count, its events (`ev`) do not multiply to the factor or fall outside the report
  year-end to the price date, the published per-share dividend is not the filed one ÷ the factor (to the 전), or an earlier
  bar's factor does not match the two years' dividend totals. New shares are scaled by the proof's own events, not by
  `dvWhy` (which is absent when the events multiply to 1). The ratio is the pipeline's exact one (dividend total × factor ÷
  today's shares), not one recomputed from the rounded per-share dividend. For
  yearEnd the market-cap form restates the share-count inequality; the independent parts are the dividend total against the
  year-end outstanding shares and against corp.json. That is a wrong conversion; never loosen the row. The detail list under
  the table names each stock and the failing number.
- **WARN "배당 기준 증명 경고 (되살리지 않은 이유 · 조회 실패)"**: names the stocks not restored, by reason (with the `proofSub` case and
  whether it shows a line, since #PR).
- **"숨긴 배당수익률의 줄 (divCheck.proofSub · dvLine 2 · 3 · 4)"** — since #149 under Jack's standing rule (section "Checks on our own
  processing" above): the run blanks every line the record does not back (`ownDrop.divLine`) and publishes; the row fails only when
  more than 5 distinct stocks lose their line in the run (blanked, still wrong, or lost together with a missing or malformed `proofSub`,
  counted from the previous publish, all added up) or a line the record does not back is still in the file, and warns otherwise. The rules below are
  what "backed" means, and they are the whole rule for files without `ownDrop` (#142's FAIL as written).
  (since #PR): `divCheck.proofSub` is not v1 with exactly `rights`
  and `data`, its stocks differ from the proof's `rightsT` · `dataT`, a case is unknown, or the marks differ: `dvLine` 2 must be on
  exactly the `rights` stocks with case `sh`, `dvLine` 3 on exactly the `data` stocks with case `div`, `dvLine` 4 on exactly the `data`
  stocks with case `nototal` · `nostk` · `pref0` · `nopfo` · `prefmix`, and since #179 `nodps` while the stock's `dps` and
  `dps3[0]` are blank, `divCheck.raw.contra` lists this year and corp.json's `cash3[0]` is above 0 (`PROVE_SUB_LINE`; section "Korean dividend tables that contradict themselves" below); a `data` stock with case `other` carries no
  line, and any `other` turns the row into a WARN (see `data` above). Our own bookkeeping only: look at the run's
  "숨긴 배당수익률의 줄" and "그대로 숨김" log lines. A file without `proofSub` (before #PR) is only a warning unless the previous publish
  had it; without it a `dvLine` 2, 3 or 4 fails the "배당 기준 증명 기록" row.

## Korean dividend tables that contradict themselves (since #179, 2026-11-23 audit of the 11-21 publish)

DART's 배당 table sometimes disagrees with itself. The daily run now checks the parsed table after the DART cache (the cached
parse is unchanged, so no dividend entry is fetched again) and before the split check (`fetch_data.py` `div_raw_guard`, then
`apply_div_basis`, then `div_dy_guard`). The rules live once in `validate_data.py` (`div_zero_contra`, `dps_far_years`, `dy_far`,
`dy_window_ok`). Both steps are all-or-nothing: they look at every stock and build the record and the log lines first, then
change values at the end, so a crash blanks nothing (logged loudly; the run publishes the old values without the record).
Stocks left exactly as before, named in the log: foreign issuers (9…: the proof stage gives them no reason line), and a company
whose this-year 0 has a total that corp.json will not carry above 0 (statements not in won, where `build_corp` drops `cash3`, or a
total under 50만원 that rounds to 0.00억원; `corp_cash3_of` is the one rounding rule) — the gate accepts line 4 only with a corp
total above 0, so no line goes out that the gate would reject. After `apply_div_basis` the log counts the blanked stocks with
and without a reason line ("DART 배당 표 맞춤: 올해를 비운 종목 …"; without a line should always be 0).

What the DART tables say (read on 2026-11-23, 2025 사업보고서, `alotMatter`): 현대코퍼레이션, 한텍, 에코프로머티 and 솔루스첨단소재 have
one common 주당 현금배당금 row and its 2025 cell is "-" next to a cash total (현대코퍼레이션 also files a 3.10% common yield). There is
no second common row: the per-share figure is missing from the filing, so line 4 is literally true. 티에스아이 is a preferred-only
payer (common "-", 우선주 505원 for three years, total 23.60억원 = 4,673,989 preferred shares × 505원). 케이프 files its 700원 under
a row labelled 우선주 while the total ÷ 700원 is exactly its common share count and its common yield row says 6.60%: the run treats it
as unknown (line 4); taking such a mislabelled row would be a separate parser change.

- **0 with a total → unknown.** A year whose common 주당 현금배당금 is 0 ("-") while that year's 현금배당금총액 is above 0 becomes
  unknown (blank), never 0: 0 means "no dividend", and 2.0 said "배당을 주지 않았어요" and ranked those payers last (on 11-21, with the
  real preferred rows of 8 companies: up to 17 this year, 25 companies / 41 years in all; 16 this year if the run's own share report
  shows HL D&I's 560원 went to about 9.0M preferred shares). The 0 stays only when the preferred shares took the whole total: that year's preferred
  주당 배당 × today's listed preferred shares (or, when an unlisted class was paid, the latest year-end 주식의 총수 현황 count, used for
  the earlier years too) explains the total within ±15% (`PREF_ONLY_TOL`). Otherwise unknown. A per-share figure is never made up
  from the total. When this year's figure is blanked and DART's `dy` for it is 0 (a "-" read as 0), that `dy` is blanked too.
  Blanking this year also removes the earlier bars in 2.0: the split check needs this year's dividend for its factor, so
  `dps3a` becomes all blank and `divSt` nd (현대코퍼레이션: 700 · 600원 stay in `dps3` for the old app, no bars in 2.0).
- **A per-share cell that is not a per-share amount → blank** that year: 주당 배당 × today's common shares above 1,000 × that year's
  total (`DPS_CASH_FAR`; 와이엔텍 wrote the total in the per-share cell, 18 million ×; sound values on 11-21 stay under 70 ×, including
  splits and pre-listing years). A figure at or above today's close is not blanked: when the total confirms it, it is a real
  figure; when there is no total, the proof stage gives its existing `nototal` line 4 as before.
- When this year's figure is blanked (always with a total above 0), the stock is recorded in the proof's `data` and gets a line:
  - 0 with a total → new case `nodps`, `dvLine` 4, Jack's line of 2026-11-19 ("회사 공시에 배당 계산에 필요한 자료가 빠져 있어서
    배당수익률은 비워 두었어요."). The gate accepts `nodps` only while the stock's `dps` and `dps3[0]` are blank, `divCheck.raw.contra`
    lists this year and corp.json's `cash3[0]` is above 0 (`div_line_bad_rows`); otherwise the run blanks the line
    (`ownDrop.divLine`) like any other unbacked line. A file without a well-formed `ownDrop.divLine` (the older rule's path) never
    lets `nodps` set a line: such a line fails, as before #179. None of the five existing line-4 cases fits: each names the piece
    that is missing (`nototal` "총액 없음" …), and here the total is there. Accepting `nodps` is a loosening Jack approved on
    2026-11-27: "#179: yes. The dividend shows as unknown with the existing line "회사 공시에 배당 계산에 필요한 자료가 빠져 있어서
    배당수익률은 비워 두었어요." Block only if many appear in one run."
  - a per-share cell more than 1,000 × off the total → the existing case `div`, `dvLine` 3 ("회사가 공시한 배당 자료와 주식 수가 서로
    맞지 않아서 배당수익률은 비워 두었어요.") — the same case and line the proof stage gave 와이엔텍 before. No gate change for it.
  - Every blanked year 0 gets one of these lines; nothing is blanked without a line.
- **2.0** (`src/v2/company.js` `divBlankKind`): a Korean stock with no `dps` and `dvLine` 4 shows 자료가 없어요 with line 4 (whether the
  common shares were paid is not known, so never 배당을 줘요, and no 배당성향); with `dvLine` 3 it shows 배당을 줘요 with line 3 and the
  배당성향 from the totals only while corp.json's `cash3[0]` is above 0 (else 자료가 없어요 with line 3). Same places as the other
  lines: the 배당 tile and tab, 관심 종목, 두 종목 비교 (each shows the line once; `tests/test_kr_div_unknown_lines.py`). corp.json keeps
  `cash3` · `eps3r` · `epsNi3` · `epsB` for every stock with a 배당 table, also when all three per-share years were blanked (와이엔텍's ring).
- **The old app (예전 뱁새)** gets no reason line and no new wording, but its company card changes where `dps3[0]` is blank: the
  per-share bars and their 증가 · 감소 · 유지 word give way to its existing "3년 추이 데이터 없음" (현대코퍼레이션 loses "600 · 700 · 0"
  and "감소"; so do the other 16 and 와이엔텍). Its 배당수익률 is DART's own `dy` (data.json, and corp.json for the company card), so a
  company keeps the yield it filed (현대코퍼레이션 3.1%; the check below has no per-share figure to compare it with) and shows "—" where
  `dy` was blanked (a 0 next to the blanked year: HL D&I, 한텍, 에코프로머티 showed 0.0% before). It reads no `dps` for the yield; no
  배당성향 without `dps` (as before for a 0); a holding with no `dy` is counted in its existing note ("배당 정보가 없는 종목 {n}개는
  0원으로 계산했어요.").
- **DART 배당수익률 (`dy`, the old app's 배당수익률) → blank** when it is more than 3 × away (`DY_FAR`) from today's per-share
  dividend (`dps3a[0]`, only where the split check confirmed this year's basis) over the 52-week high–low range and today's close
  (흥국 56.0 = dividend ÷ par, 지투파워 33.7 = the payout ratio, 아비코전자 30.0, 알피바이오 10.0); a 0 with a payer, or a yield with a 0
  dividend, too. When the report year's 31 December lies outside the 52-week window (`dy_window_ok`: from January to the new
  사업보고서, and for companies still on an older report) the band widens to 4 × (`DY_FAR_OUT`) instead of switching off; a value
  kept only because of the wider band is named in the log and by the gate's warning row. 2.0 does not use `dy`. On 11-21: kept
  values stay under 2.4 ×, blanked ones start at 5.1 × (17 blanked); with today set to 2027-01-01 the same 흥국 56.0 · 지투파워 33.7 ·
  아비코전자 30.0 · 알피바이오 10.0 · 한일철강 6.0 · 갤럭시아머니트리 0.05 · 디와이피엔에프 0.5 are still blanked and none is kept by the
  wider band.
- **Record:** data.json `divCheck.raw` = `{v: 1, contra, prefOnly, dpsBad: {code: [year index 0 · 1 · 2]}, dyBad: {code: the
  blanked dy}, dyOk, dyNo, pre: {code: [dps, dy] before blanking}}`, present whenever anything was
  blanked. Run log: "DART 배당 표 0원인데 그해 현금배당금총액이 있는 해" (with the 우선주 · 종류주만 받아 0 그대로 count and names),
  "DART 주당 배당이 주당 금액이 아닌 해", "DART 배당 표 맞춤", "DART 배당수익률(dy)이 … 벗어남".
- **"주당 배당금·배당수익률 맞음" (existing FAIL row, kept at full strength):** blanking removes exactly the mismatches this row counts,
  so the row adds back every stock that `pre` shows was mismatched before blanking (0 with a yield, or the reverse) — the same count
  as before #179 on the same DART input, against the same `DPS_DY_ODD_MAX` (11-21: 21, 0.8%). A record that is present but
  malformed fails the row (it can't count the blanked values).
- **Gate (warning only, never fails, also when the check itself crashes):** "DART 배당 표 0원인데 총액이 있는 해 (경고만)" names any
  year still at 0 with a total (except `prefOnly`) and any year the record says was blanked but still has a value; "DART 주당 배당 ·
  배당수익률 그럴듯함 (경고만)" names any per-share figure or `dy` still outside the rules, with the count of yields checked and
  kept. Both warn when the record is missing (a file from before this change) or malformed. What to do: read the stock's 배당 table
  on DART; if the rule caught something sound, the threshold is a safety rule — ask Jack with the evidence, never loosen it.
- **Gate (FAIL, Jack 2026-11-27: "Block only if many appear in one run"):** "DART 배당 표로 새로 모름이 된 종목 수 (20종목 이상이면
  실패)" (`check_div_unknown_new`, `DIV_UNKNOWN_NEW_FAIL` = 20) counts the stocks whose this-year dividend the run left unknown
  (`divCheck.raw.contra` lists year 0) and that were not already like that in the previous publish. 1–19 warns and names them (all
  in the summary list); 20 or more fails the publish. No previous publish (not publish mode) → not compared.
  - "Already like that" (`div_unknown_before`): with a well-formed record, the previous publish's `contra` year 0. Without one (a file
    from before #179, a day `div_raw_guard` crashed, a revert, a data-branch rollback) or with a malformed one, the previous publish's
    own rows: this year's common 주당 배당 0 with that year's total above 0 in its corp.json (`div_zero_contra`, the same count as the
    warning row above), plus its `proofSub.data` `nodps` stocks. A preferred-only 0 can't be told from rows, so it counts as "already".
    So one publish without the record does not make every later run count the same companies again (review #179 round 3, S1).
  - On the 11-27 copies: today 17 unknown; the previous publish (made by `main`'s code) shows 18 as 0 with a total (the 17 + 티에스아이)
    → "새로 0종목". The first run after #179 should read about 0. New ones come only with a new or corrected 사업보고서 (about 9 in a
    whole March season, spread over the filing days).
  - A record that is present but malformed fails this row too, the same condition that fails "주당 배당금·배당수익률 맞음".
  - Known limit: a per-share cell blanked as "not a per-share amount" (`dpsBad`, line 3, 와이엔텍's kind) is not counted here; many of
    those at once would only warn in "DART 주당 배당 · 배당수익률 그럴듯함 (경고만)" (the nearest stop is the dividend coverage drop).
  - What to do when it fails: read the run log's "DART 배당 표" lines and two or three of the named companies' 배당 tables on DART. If
    our parse broke, fix the parser; if the tables really say so (a new annual-report season), ask Jack with the evidence — never
    raise the number on your own.

## Short fiscal periods: hidden dividend yields (짧은 회계기간, since #287 — Jack 2026-12-23 A2 · A5 · A6 · line 1a)

Most REITs file a 사업보고서 two or four times a year (6- or 3-month fiscal periods). DART's dividend table holds one period's
dividend per share, so that ÷ today's close is not a yearly yield (신한알파리츠 showed 3.07%; a full year is about 6.5%). Until the
full-year figure is worked out (Jack A3 · A4, lines 1b · 1c: the next section, since 2026-12-24), the daily run hides it, by
rule, not by a hand list (A5):

- **The rule** (`fetch_data.kr_per_step` · `kr_per_caught`; the gate re-counts it with its own copy, `validate_data.per_caught`): every
  company's 사업보고서 list (OpenDART `list.json`, `pblntf_detail_ty=A001`, `last_reprt_at=Y`, no corp code, 90-day windows). Each
  report's period end is read from its name ("사업보고서 (2026.09)", corrected reports too). A stock is caught when two different
  period ends within the 15 months before the price date's month are less than 12 months apart. On 2026-12-23 that is 22 listed
  stocks (dry run of 12-23, list read to 12-22): 20 REITs and two that aren't REITs, 이엠티 (232530, KONEX, moved its year-end
  from December to March) and 아시아종묘 (154030, moved it from September to December). Both pay nothing and keep 0% with no line.
- **The list's state** lives in the publication (`data.json` `divCheck.per`: `to` read up to, `since` read from, `ends` period end →
  codes). The first run after a missing state reads 480 days back (39 calls in the 12-23 dry run); a normal day reads one page. At most 80 calls a run
  (`KR_PER_MAX`), inside the day's DART budget. A window is kept only when it was read to its end; a failed page, a status other than
  000 · 013 or the cap stops there and the next run starts from that window.
- **What is hidden** (`apply_div_basis`, after the proof and before `dyt`): a caught stock that paid this report (`dps3[0]` > 0) loses
  `dyt`, `dz`, `dps3a` and `dpsF` (each one counts a period as a year), gets `divSt` nd and `dvLine` 5 (2.0 line 1a: 「한 해에 여러 번
  주는 배당을 한 번만 세고 있어, 고치는 동안 배당수익률을 비워 두었어요.」). Every caught payer also loses DART's own yield `dy`
  (the old app's tile) and gets `dvPer` 1 (data.json and corp.json; the old app puts line 1a under its 배당수익률 tile). A stock
  already hidden for another reason keeps that line (`dvLine` 1 to 4, `kept`: line); one the proof restored (`dvProof`, `kept`: proof)
  keeps its yield and the run and the gate say so loudly. A zero dividend (이엠티 0%) is right and stays.
- **When the list cannot be read** (no DART key, a same-day rerun, DART down): the last published state is used (`src` prev). A state
  not yet covering 15 months uses the last published result (`prevT`). With neither, nothing is hidden (`none`): the log says so with
  `!!` and the gate warns.
- **Gate:** "배당 기준 증명 기록 (divCheck.proof)" takes `dvLine` 5 only on stocks the record lists under `hid` (inside `T`), with a
  well-formed record; every other rule of that row is unchanged (안전 규칙 변경, Jack's yes A2 · line 1a). The new row "짧은 회계기간
  배당수익률 숨김 (divCheck.per · 줄 1a)" only warns (A6): no record, a run that did not read the list, a state older than 7 days or not
  yet covering 15 months, a re-count that differs, a caught payer whose `dyt` or `dy` still shows, `dvPer` or `dvLine` 5 that differs
  from the record, or a caught payer left as it was.
- **To switch it off:** `KR_PER_ON = False` in `fetch_data.py` (a PR; the wrong one-period yields come back and the gate warns).

### The full-year yield (#293 — Jack 2026-12-23 A1 · A3 · A4 · A5 · A6 · lines 1b · 1c; Jack 2026-12-30 answers 6a · 6b · 6c · 6d)

Right after the hide and the split checks (`fetch_data.kr_per_year_step`, after `mark_split_nofile`), every stock the rule hid
(`divCheck.per.hid`) is worked out again, by rule (no hand list):

- **The rule (A3):** add the per-share cash dividends whose 배당기준일 falls in the 12 months up to `pxDate` (window start = `pxDate`
  minus 12 months, exclusive; `pxDate` inclusive), divide by today's close. Dividends and record dates come from the company's own
  dividend decisions (거래소 공시 「부동산투자회사금전배당결정」: OpenDART `list.json` `pblntf_ty=I`, `last_reprt_at=Y`, 640 days back; each
  decision's `document.xml`, the last form in a 정정 document; fields 「2. 1주당 배당금(원) 보통주식」 and 「4. 배당기준일」). Not
  DART's 사업보고서 table (alotMatter): that holds one period.
- **Shows (line 1b):** `dyt` (and `dz` from it), `dpsY` the sum, `dvYn` the number added, `dvPer` 2, no `dvLine` (data.json; corp.json
  mirrors `dvPer` · `dpsY` · `dvYn` · `dyt` · `dvWait` · `dvCut`). 2.0 shows the yield where line 1a was (요약 tile, 배당 tab with 「1주당 1년
  배당」, 후보 receipts, 관심 종목, 두 종목 비교) with 「최근 1년 배당 {n}번을 합쳐서 계산했어요.」 (Jack 2026-12-30, 6a: it replaced the
  12-23 wording everywhere); the old app's 배당수익률 tile shows the same yield and line.
- **A cut (line 6d, Jack 2026-12-30):** on a stock with line 1b, when the latest dividend in the record is under half of the one before
  (`fetch_data.per_yr_cut`, the gate's `per_yr_cut` the same), `dvCut` [latest, previous] (원, from the record) and the screens add
  「가장 최근 배당은 1주당 {latest}원으로, 그 전 배당 {prev}원의 절반이 안 돼요.」 next to the yield (요약 tile under line 1b, 배당 tab under the
  yield, receipts, 관심 종목, 두 종목 비교 after line 1b, the old app's tile after line 1b). Exactly half is not a cut. Never without a yield.
  12-23 and 12-30: 미래에셋글로벌리츠 (56 · 130) and 신한글로벌액티브리츠 (34 · 130). Per-period bars, 증가·감소·유지, 오늘 기준 1주 배당 and the daily 배당 삭감 check stay as #287 left them.
  매수 계획's 연 배당금 uses `dpsY` × shares, and the 배당 tab's 100만원어치 card uses `dpsY` ÷ close with line 1b as its basis line
  (#293 review N2): `dpsY` is on today's share basis because the rule takes it only with no share-count event in the window and each
  decision's 배당금총액 ÷ 1주당 배당금 within 0.9–1.1 × today's listed shares.
- **Under 12 months (A4, line 1c):** listed inside the window (the price series' first bar after the window start) and no dividend
  before the window: `dvPer` 3, `dvLine` 5 stays, yield blank, 「배당을 주기 시작한 지 1년이 안 돼 1년 치를 합칠 수 없어 비워 두었어요.」
- **Anything in doubt stays on line 1a** (`dvPer` 1, `dvLine` 5, logged with `!!` and its reason, `divCheck.per.yr.no`): list or a
  decision near the window not read (`list` · `doc`), a decision whose record date or per-share dividend can't be read (`read`), a
  share-count event inside the window (`share`: published `splits`, every list in `splitsKr`, `spNo`; no `splitsKr` at all = every
  stock), uneven periods or a length that doesn't divide 12 (`len`), a 사업보고서 past its deadline (period end + 90 days) missing
  (`gap`), dividends that don't map one per period (`map`), a count other than 12 ÷ period length (`count`), the first period's length
  unknown (`first`), 배당금총액 ÷ 1주당 배당금 outside 0.9–1.1 × today's
  listed shares (`tot`, named in the warning row: 0.9 so a 2:1 split the share-event lists missed can't pass; 12-23's eleven sit at
  0.959–1.075; the upper edge stays 1.1 for 신한알파리츠's 1.074, whose total includes its 종류주식. What is left: a missed 무상증자 of
  about 10% or less (0.909) still passes this check, so it relies on the share-event lists (`splitsKr`), the first guard, alone. Both
  would have to miss it, and the yield would then be about 10% too high), a decision with
  no 배당금총액 or no listed share count today so that check can't be made (`totna`, named in the warning row), a per-share figure,
  total or record date that is not a finite number (`read`), no price (`price`), over 30% (`max`), no corp code (`corp`).
- **Waiting for a decision (line 6c, Jack 2026-12-30; `fetch_data.per_yr_wait`, decided per stock each run):** when the window is
  short of 12 ÷ period length only because the decision for the period(s) after the last dividend in the window isn't filed yet, the
  stock stays blank but says 「1년 치 배당 공시가 아직 다 나오지 않아 배당수익률을 비워 두었어요.」 instead of line 1a (`divCheck.per.yr.no`
  reason `wait`; the stock `dvWait` 1 with `dvPer` 1 and `dvLine` 5 as before). All of these must hold, otherwise it is `count` and
  line 1a: at least one dividend in the window; the missing periods follow it with no gap and make up the count exactly; no decision
  read has a record date after `pxDate` (a decision filed with its record date still ahead is not "not filed"); at the company's own
  record-date offset (its last dividend in the window: record date minus period end) each missing record date is already past (a company
  that moved its record date past the window, like 코람코라이프인프라리츠 in 2026, is not waiting); and each missing period ended at most
  `KR_PER_YR_WAIT` = 90 days ago (the 사업보고서 deadline: after it, no decision is not "not filed yet", like 제이알글로벌리츠's 2026.06
  period on 12-30). The same checks as a full year (`first`, `totna`, `tot`, `price`) still come first. The line goes the day a check
  stops holding. 12-30 (filings cached to 12-24): 6c on NH프라임리츠, 미래에셋맵스리츠, ESR켄달스퀘어리츠 (2026.11 period, 30 days); 1a on
  제이알글로벌리츠 and 코람코라이프인프라리츠.
- **It comes and goes with the calendar (#293 review S2):** a stock whose next decision is not filed yet has one dividend in the window
  where two are due and is blank until it is filed: 이리츠코크렙 (088260), 이지스레지던스리츠 (350520), SK리츠 (395400), NH올원리츠
  (400760) and 신한서부티엔디리츠 (404990) pay on 6-30 and 12-31 record dates: from about 2027-01-04 (the 2025-12-31 dividend leaves the
  window) until their 12-31 decision is filed (February–March) they show line 6c, and the same each July–September before the 6-30
  decision. Replaying the rule day by day on the real 2026 filings, the yield is blank about 48–146 days a year per REIT from filing
  timing alone (most of it line 6c). The 배당 rank (`dz`), the finder and 관심 종목 conditions follow the yield: while it is blank the
  stock has no 배당 rank and a 배당수익률 condition reads 정보 없음 (never met). Expected, not a fault: the log names each with `wait` or
  `count`.
- **DART calls:** per hidden stock one list call a day (cached as `{corp}|perYr1|list`, reused on a same-day rerun) and one
  `document.xml` per decision never seen before (cached for good as `{corp}|perYr1|{rcept_no}`; entries older than the list's window are
  dropped). Caps per run: 80 list calls, 120 documents. The first DART-on run after this ships reads every decision once (2026-12-24
  test: 18 list + 56 document calls for 16 stocks); a normal day is about 16–20 list calls. A run that may not call DART (`dart=cache`
  rerun, DART down) uses the cache whatever its age; a stock with nothing cached stays on line 1a and the log says why.
- **Gate:** row "국내 오늘 배당수익률 dyt = dps3a[0] ÷ 종가 · dz" takes `dyt` = the record's sum ÷ close only on stocks listed under
  `divCheck.per.yr.ok` that are in `hid`, with `dvPer` 2, no `dvLine` and `dvYn`/`dpsY` equal to the record (안전 규칙 변경 that needs
  Jack's yes, category 2: the row now accepts a value it used to reject, and it can stop the publish over the new record). "짧은 회계기간 배당수익률 숨김" expects line 1a only on `hid` minus those. The new row
  "짧은 회계기간 1년 치 배당수익률 (divCheck.per.yr · 줄 1b · 1c)" only warns (A6): no record, a bad shape, a run that used only the cache,
  stocks left unread, a record that disagrees with the stocks, a `dvWait` or `dvCut` that disagrees with the record (6c · 6d), a stock the
  check before writing blanked (6b).
- **The check before writing (6b, Jack 2026-12-30: "If a REIT's record doesn't match its own figures, blank that REIT's yield before
  the check runs, log it, and let the publish go on. The check still fails if a yield that doesn't match its record would be shown."):**
  `fetch_data.kr_per_year_recheck` runs in `main` after every later step that can touch these stocks (just before the percentiles and
  the files are written). It uses the gate's own functions (`validate_data.per_yr_rec`, `per_yr_ok`, the same 0.011 tolerance): a stock
  marked 1b whose record is missing or malformed, whose `dpsY` · `dvYn` · `dvPer` · `dvLine` differ from the record, whose `dyt` is blank
  or differs from the record's sum ÷ close, or whose record's own yield differs, is put back on line 1a (`dvPer` 1, `dvLine` 5, no
  `dyt` · `dz` · `dpsY` · `dvYn` · `dvCut`; the record moves it to `no` with reason `match`) and named with its reason in one `!!` log line;
  the publish goes on and the gate's year row warns. `dvCut` is put back to what the record says; `dvWait` stays only on a stock whose
  record says `wait` and that is on line 1a. The gate's dyt row is unchanged: a full-year `dyt` that doesn't match its record still
  fails the publish. If the check itself crashes, `kr_per_year_fail` puts every hidden stock back on line 1a.
- **A crash in the step:** the step works everything out (record, cache pruning, log lines) before it writes to a stock, and undoes
  its own writes if anything after them fails; main's `kr_per_year_fail` then records every hidden stock as `err` and puts any stock
  still marked 1b, 1c, 6c or 6d back on line 1a (#293 review S3), so the dyt row passes and the new row warns 「단계가 오류로 멈췄어요」.
- **To switch it off:** `KR_PER_YR_ON = False` (a PR): every hidden stock goes back to line 1a and the gate's new row warns.

## Short fiscal periods: hidden one-period figures (짧은 회계기간, since #307 line 4a; widened by line 4c — Jack 2026-12-30 answer 4, option b)

The same stocks have the same problem in their profit and sales: one 사업보고서's 순이익 and 매출 were counted as a year, so PER was
inflated several times over (신한알파리츠 PER 275.5배 on the 12-29 publish; about 48배 on a full year) and 매출 was one period (SK리츠
703.6억 = one quarter). Until the full-year figures ship (line 4b, a later PR), the daily run hides them by #287's rule, with no hand list.
#307 hid PER, EPS, ROE and 매출 with line 4a; Jack, 2026-12-30 evening (answer 4, option b): "Hide 영업이익, 순이익, their growth, EV/매출,
P/CF, the reverse DCF, 배당성향, and anything else that compares one period's figure with a price, a balance sheet or a year. Don't hide
figures the short period doesn't distort, such as 영업이익률 … or 부채비율." Line 4c replaces 4a everywhere on these stocks.

- **Who** (`fetch_data.kr_short_hide`, called in `main` right after `apply_div_basis`, before the income check, the scores and corp.json):
  every Korean stock in that run's `divCheck.per.T` (same switch `KR_PER_ON`, whatever `src` is). On the 12-29 publish: 20 REITs.
  A caught stock with nothing to blank (이엠티 232530: no statements) stays as it is and is listed under `nil`.
- **What is blanked:** data.json `per`, `eps`, `roe`, `g3` (매출 growth) and `qz` (the 수익성 score, so it is not ranked: pandas ranks
  without blanks, in the numerator and the denominator, and the gate re-ranks the same way). corp.json (`build_corp`): the same five;
  `rev`, `op` and `ni` for all three periods (`KR_SHORT_FIN`); `nio3`, `nio3Hyb`, `evE`, `evR`, `pcf` are left out (`KR_SHORT_CORP`, the
  same list as `validate_data.SHORT_CORP` and `src/repair.js PER_SHORT_CORP`); the EPS and ROE receipts (`epsIn`, `roeIn`) are dropped
  (line 4a's `epsInHeld` is gone too); `dcfReady` is false (no reverse DCF start); and the 3-years-of-losses check (`l3`) is taken out
  of `fl` and `flRan`, fired or not (three short periods are about 18 months, not three years, so the check cannot say either way: on
  the 12-29 data it fired for SK리츠 481850 only, and 396690 and 432320 lost money over their latest 12 months although one half-year
  was profitable; #310 review S4). 2.0 then counts it among the checks that could not run (「4가지 중 1가지는 필요한 자료가 없어서
  확인하지 못했어요.」, no 「3년 연속 적자 아님」 chip; a 가진 종목 portfolio's 재무 경고 0개 rule reads 확인하지 못했어요 for a holding with
  no flag). The mark `perShort` 1 is on both rows. **Kept:** 영업이익률 (`opm`: profit and sales of the same period), 부채비율, PBR,
  BPS, equity and its receipt, 유동비율, 자본잠식 and 이자보상배율 (`fl.cr` · `fl.imp` · `fl.icr`: a balance sheet, or two figures of the
  same period), the dividend figures (#287's own rule) and every price-based figure.
- **Files published before line 4c:** both apps read a marked company in a line 4a corp.json as the next publish writes it
  (`src/repair.js perShortHold`: 2.0 `load.js resolveLoad`, the old app `data.js loadCorpOnce` and 기업분석 `corpPerShortHold`), with
  one console warning naming the codes. The old app's corp.json sector quartiles (`evEQ`, `pcfQ`) in such a file still count those
  companies until the next publish recomputes them.
- **Record:** data.json `perHide` {`v` 1, `src` (divCheck.per's), `hid` marked codes, `nil` caught with nothing to blank}, and
  `err` when the step stopped (then nothing is blanked, the log says `!!` and the gate warns). The log lines are
  "· 짧은 회계기간 실적 숨김: n종목 (…)" and, from `build_corp`, "!! 짧은 회계기간 종목 n곳: corp.json 의 매출 · 영업이익 · …".
- **Screens:** line 4c (2.0 `C.fix.perShort`, the old app `FIX_PER_SHORT`: 「보고서 하나에 담긴 기간이 1년보다 짧은데 1년 치로
  계산하고 있었어요. 고치는 동안 매출과 이익, 그리고 이 숫자로 계산하는 지표를 비워 두었어요.」) once per screen. 2.0: before the
  요약 tiles (no 실적 tile), the 실적 tab (no headline, chart, industry comparison, 주가는 무엇으로 움직였나 or 자세히) and 실적 자세히 (no
  table), under PER's "–" on 가치 (no 지금 가격이 가정하는 것) and 가치 자세히 (no EV/EBITDA, P/CF or 직접 계산해 보기; the industry
  medians leave out marked peers), the 배당 tab of a payer in its 배당성향 card's place, 내 기준과 맞는 정도, 종목 고르기's receipts,
  두 종목 비교 (내 기준 점수 or 지금 가격이 가정하는 성장, once per table) and a held stock's ROE or 영업이익 rule (once per holding). A
  screen that shows a holding's status lines and its rules says it once (#310 review S1, `daily.jsx shortLineIn` · `shortRuleOf`): the
  status line (확인 필요) says it and the rules below leave it out (왜 움직였나, an opened 포트폴리오 row); 요약 says it before the tiles (or
  on 내 기준과 맞는 정도), else in the first holding block that would (a sold-out row, then 다시 볼 조건; `company.jsx summaryShortAt`). In the
  old app: 기업분석 투자지표 (no 02 3개년 실적 흐름, 04 주가는 무엇으로 움직였나 or 05 DCF card; no EPS period after the heading; the
  EV/EBITDA and P/영업현금흐름 tiles show "—" without a no-data caption), under the 기업 비교 table, the 조건 검색 (also when EV/EBITDA or
  P/CF is a shown column) and 기업 찾기 lists, and the portfolio's opened stock row (its tiles, 간단 점검 and 같은 업종 table;
  `data.js mergeStocks` carries `perShort` for it; Korean screen only). The stocks drop out of 수익성, 성장, PER and 매출 lists like any
  blank, and out of the old portfolio's PER and 퀄리티 averages as any blank does (no line there). 2.0's 실적 tab shows no 영업이익률 for
  these stocks (its per-year margins sit in the table that is left out; showing the latest `opm` there is a possible follow-up).
- **Gate:** one row, warning only: "짧은 회계기간 실적 숨김 (perHide · perShort · 줄 4c · 경고만)". It warns on no record, a
  misshapen record, a stopped step, a mark that differs from `hid`, a marked stock that still shows one of the figures, 매출, 영업이익
  or 순이익, keeps `epsIn`/`roeIn` or any `SHORT_CORP` field, has `dcfReady` true or `l3` in `fl` or `flRan`, a caught stock missing from the
  record, `epsInHeld` without the mark, or a list not read this run. The older warning row 「재무제표는 있는데 손익 줄을 하나도 못
  읽은 회사」 still names these companies (their 매출 · 영업이익 · 순이익 are all blank now), after the others and with their count
  (「… (그중 짧은 회계기간으로 비운 곳 20 · perShort)」), so a company whose statements really were not read stays among the first names.
- **To switch it off:** `KR_PER_ON = False` switches off #287 and this together (a PR). To keep #287 and stop this one only, take the
  `kr_short_hide` call out of `main` (a PR; the inflated figures come back and the gate row warns 기록 없음).

## 소액주주 yield for differential dividends (차등배당, since #183 — Jack 2026-11-19 Q6, 2026-11-23)

Some Korean companies pay a **차등배당**: the largest shareholder takes less (often nothing) and everyone else gets the per-share
dividend in the 사업보고서's table. DART's dividend API (alotMatter) gives that figure as a plain 보통주 row; the note that says whose
figure it is sits only under the table in the report itself. Because the total ÷ that figure is far below the share count, the
dividend proof hides these yields as `data` / `div` (dvLine 3, "회사가 공시한 배당 자료와 주식 수가 서로 맞지 않아서 …"). An individual
investor gets the 소액주주 figure, so Jack asked for that yield, "labelled as the 소액주주 rate".

What the daily run does (`fetch_data.py` `small_holder_div`, right after `apply_div_basis`, before the DART cache is saved):
- **Who:** only the payers the proof left as `data` / `div` this run (`divCheck.proofSub.data` case `div`; **16** on the 11-21 publish).
  Four were read by hand on 11-23: 교보증권 and TPC로보틱스 qualify; 엘앤씨바이오 and 블랙야크아이앤씨 do not mention 차등배당. The other
  12 (CR홀딩스, 화천기공, 신영증권, 아세아제지, 와이엔텍, 지에이이노더스, 인화정공, 아이패밀리에스씨, 인터로조, 유니테크노, 젝시믹스, 조선내화)
  have not been read by anyone: the first run may find more. **Before the switch PR, read the evidence sentence (`q`) of every company in
  `divSmall.on` against the filing.** (남성 and 대동기어, named as examples in the 11-23 brief, are not differential: 남성's API rows say
  보통주(소액주주) 25 and 보통주(최대주주) 25; 대동기어 has one 보통주 row.)
- **Basis first** (`small_div_basis`, no DART call: the proof's own filings lookup and year-end share table): no split, merge or bonus
  issue of any size after the year end; no 유상증자, 회사분할, 주식배당, 감자, 주식교환 or 합병 decision from half a year before the year end
  to the price date; today's listed common shares between the year-end outstanding −3% and the year-end issued +3%. Otherwise nothing
  (`divSmall.no` ev · blk · nostk · shr). Known limit: the filings lookup is cached (refetched when the share count moves 3%), so a
  decision filed in the last few weeks whose shares are not listed yet may not be seen; the proof has the same limit.
- **The report** (`small_div_doc`, cached under `{corp}|{fy}|11011|sdiv2`): `list.json` (정기공시 A001, last versions) finds the
  "사업보고서 ({fy}.12)" receipt number — **December year-ends only** (a March year-end company would match an earlier year's report:
  left as `nf`); `document.xml` gives the report; `small_div_section` cuts the "배당에 관한 사항" section (its TITLE to the end of that
  SECTION level; the 60,000-character cap applies only when that end is missing) and keeps paragraph and table-cell ends as line breaks,
  so a table header's 전기 never joins the note under it. Two DART calls per company the first time, at most `SMALL_DIV_PER_RUN` = 30
  reports a run; read again after 90 days (a corrected report), a report or section not found after 7 days; a failed re-read keeps the
  facts found before. A run that may not call DART (same-day re-run `no_call`) uses whatever is cached, whatever its age, spends no
  limit, and leaves uncached companies as `nocall` (not a failure).
- **The figure** (`small_div_facts` · `small_div_pick`, tightened after #183's first review; the cache tag went sdiv1 → sdiv2 so every
  report is read once more, about 32 calls): a sentence, or the 주N) note it sits in, must
  - say **차등배당** or **차등 배당** (not a bare 차등: 차등의결권 does not count), with no 않 · 없 · 미실시 · 아니 next to it, no 전기 · 전전기 ·
    전년 · 작년 · 지난해, and no year other than the report's own (`2024년` in a 2025 report rejects it; so does a record date written as
    `2026년 3월`, which costs a figure rather than risk one);
  - tie a number to 소액주주 / 기타주주 / 일반주주: the first "N원" (`won`) or "N주" (`cnt`) within 120 characters after the word, with no
    최대주주 · 대주주 · 특수관계 · 우선주 · 종류주 · 액면 · 전기 or another holder word in between ("최대주주 외", "최대주주를 제외한",
    "최대주주 및 자기주식 외" are exclusions and fine; a number is never read from the middle of another, so "550.5원" is 550.5, not 5);
  - and exactly one distinct amount must be tied to the small holders, equal to the table's dividend per share (`won`: 교보증권 2025
    "기타주주(최대주주 외) 550원, 최대주주 무배당을 배당하는 차등배당입니다."), or, with no amount, exactly one share count whose × the table's
    dividend per share equals the table's total within max(1백만원, 0.1%) (`cnt`: TPC로보틱스 2025 10원 × 7,787,204주 = 77,872,040원 against
    78백만원). Two or more → `many`; one that does not match → `nofig`; no usable 차등배당 sentence → `nodiff`.
  The figure is always the table's own per-share number, published as it is (a fractional figure is not rounded) with `dytSmall`
  worked from that same value; nothing is computed but the yield. Above 30% → `big`; under 0.005% → `tiny`.
  `tests/test_smallholder_div.py` holds both real notes and every note the first review built to fool the first version.
- **Written:** data.json stock `dpsSmall` (원) and `dytSmall` (dpsSmall ÷ today's close, %, 2 decimals), the same two in corp.json, and
  data.json `divSmall` {v, cand, on {code: nk · d · y · how · rc · q (the sentence relied on)}, no {code: reason}, fail {code: why},
  read, calls, skip, err}; data.json `units` describes `dpsSmall`, `dytSmall` and `divSmall`. Fields left from an earlier row are removed
  first. `dps`, `dyt`, `dz` and `dvLine` are not touched: **the dividend ranking keeps `dyt` only**, so these companies stay out of it.
  The stage never stops the run: an error clears every `dpsSmall` · `dytSmall`, logs "!!" and writes `divSmall.err`.
- **Log lines:** "소액주주 배당(차등배당 · dpsSmall · dytSmall): 대상 N · 실음 n: 030610 교보증권 550원 7.33% (won) … · 그대로 m (reasons) ·
  조회 실패 k … · 건너뜀 … · 원문 새로 읽음 r · DART 호출 c", with "!!" when something failed; then one "근거 {code} …: {sentence}" line
  per company published, then the names left as they are.

Gate: **WARN "소액주주 배당수익률 (dpsSmall · dytSmall · divSmall · 경고만)"** — never fails (no Jack yes for a publish-stopping row). It
names the companies and figures (PASS) and shows `divSmall.skip`. It warns when a company joins `on` that the previous publish did not
have (its evidence sentence is listed under the table for a person to read — on the first publish with this stage, every company), when
the previous publish had `divSmall` and this one does not, when a field disagrees with the table's dividend per share, with ÷ today's
close or with the record, is not a number (text "550" counts as wrong), lacks its sentence, disagrees with corp.json, sits on a stock
whose yield shows, on another mark, on a non-Korean or preferred row, when the record is missing or malformed, when a lookup failed, or
when the stage errored. Look at the run's "소액주주 배당" log lines.

App: 2.0 only, behind `src/v2/smallcfg.js` `SMALL_YIELD.on` and the copy `C.co.div.smallBasis` · `smallLine`; **on since the switch-on
PR of 2026-12-03** (Jack's answer 7: the label "소액주주 기준" and the line "이 회사는 소액주주에게 배당을 더 줘요(차등배당). 소액주주가 받는
1주당 배당금으로 계산했어요."): the 요약 배당 tile shows "배당수익률 {y} · {smallBasis}" with `smallLine` in the hidden-yield line's place, the 배당 tab the 소액주주
dividend per share and yield labelled, 두 종목 비교 the yield labelled with the line (`company.js divSmallView`). Switch off, or on without
the words, every screen renders exactly as without the fields (test). 종목 순위, 내 기준으로 찾기 and plans keep `dyt`. So does the
요약's 내 기준과 맞는 정도: since the #210 follow-up (#217; Jack 12-07, answer 8) a company the ranking counts whose page shows its 소액주주 yield keeps its 배당
row at "–" with Jack's line (a 우선주 keeps only its own 우선주 line) "배당 순위는 모든 주주에게 똑같이 주는 배당으로 매겨요. 이 회사는 주주마다 배당금이 달라서 순위에 넣지 않았어요." once
under the rows, in the card and its 8-card sheet (`company.js smallRowsBlank` · `fixnote.jsx SmallFitNote`; `tests/test_small_fit_line.py`,
smoke_v2 `scene_small_fit`). 예전 뱁새
shows no label (#183 review: its 배당수익률 is the report's own yield, never checked to be the 소액주주 rate).

**관심 종목 follows the switch (since #206; Jack 2026-11-27, answer 14: "Yes, use the 소액주주 yield where it exists (관심 종목 배당수익률
condition), labelled as such."):** `src/v2/watch.js` `watchValue(s, "dyAtLeast")` reads `dytSmall` only for a Korean stock whose
all-holder yield (`dytOf`) is blank, with exact data, where `divSmallView` gives a 소액주주 yield (the switch on, the numbers agree,
dvLine 3 or none) and both lines are set (`watchSmall`); rounded as the chip shows it (one decimal, two below 0.1%). It is judged,
marked (`hitAt`) and dated exactly like the all-holder yield: met / not on fresh data, shown but never judged on stale data or an
earlier close (`pxd`), blank without exact data. `condState` and `watchHits` add `small: true` only then, and the screens label it
"{y} · {smallBasis}": the chip ("지금 0.2% · 소액주주 기준"), the condition sheet, and 홈's 관심 종목 조건 row ("… 조건에 맞아요. 지금 0.2% ·
소액주주 기준이에요."; the label only: a one-line notice whose tap opens the card); the card shows `smallLine` once where its
blank-value reason lines go (`div-small`), instead of the dataHidden line, and the condition sheet once under the 배당수익률 field (as
#203's fund line sits under PBR). The console names those stocks once per load ("[v2] watch list: dividend yield on the small-shareholder
basis (dytSmall, labelled) …"). Switch off, or either line null: identical to main 5d12ef1 for every stock
(`tests/test_watch_small_yield.py`, against a copy of main's watch.js · watch.jsx in `tests/fixtures/watch_before_small_5d12ef1`;
`BAEPSAE_WATCH_DATA=DIR` adds a data copy), and smoke_v2 `scene_watch_small` (390 · 1280: the shipped build, switch on, and a
throwaway build with the switch off). `tests/test_v196c_watch.py`
`test_on_todays_real_data_every_value_is_a_shown_number_or_blank_and_pipeline_blanks_stay_blank` counts a Korean stock with `dyt` blank
and a dividend value as a leak; since the switch-on it excepts exactly the labelled 소액주주 value (`watchSmall` true, `dytSmall` a
positive number, and the value exactly `dytSmall` rounded as the chip shows it), so any other value behind a blank `dyt` still fails.

## 오늘 볼 것 data (v19.6b, since #PR): disc.json `issue`, insider `role`, US `ed` · `xd`

What the daily run writes (`fetch_data.py` `fetch_issues`, `fill_issue_bd`, `insider_pos_role`, `us_event_dates`):
- **`issue`** — 유상증자 · 전환사채 · 신주인수권부사채 decisions of Korean stocks in our list, filed in the last 90 days, and
  유무상증자 (a rights issue and a bonus issue in one decision; Jack 2026-11-19, 7a). The run reads DART's 주요사항보고서 list
  (about 25 pages), then, for each (company, kind) with a filing it has not seen, DART's structured lookup (`piicDecsn` ·
  `cvbdIsDecsn` · `bdwtIsDecsn` · `pifricDecsn`, asked from 2015 so a correction of an old decision is found).
  DART gives one row per decision, under the filing number of its newest version; an attachment-only correction keeps the
  earlier number (corrections follow this DART record: Jack's yes 2026-11-19). A row is a decision whose filing number is in
  the 90-day list. Results are cached in the DART cache
  (`{filing number}|issue|v4`: decision row · older version · missing; v4 re-reads rows parsed before the same-class rule and the
  missing-is-not-zero rule), also in a full-DART run, and dropped when the filing
  leaves the window (keys of other versions are dropped too). At most 150 (company, kind) lookups a run (`ISSUE_PER_RUN`),
  newest first; the rest wait for the next run and their newest filings show as `pend: true` with blank numbers meanwhile
  (while a pair has such a filing, its filings the list marks "정" are left out, so an outdated number never shows as current).
  A filing the lookup does not return although it should is asked again the next KST day. Share counts and amounts are read
  only as whole numbers.
- **Rights-issue numbers (Jack 2026-11-19, 7b: same class)** — `n` is the new common shares when the decision issues common
  shares, else the new 기타주식 (`cls` says which: `common` · `other`); `p` is `n` ÷ the existing shares of that same class
  (육일씨엔에쓰 2026-08-26: 2,305,918 ÷ 11,204,255 common = 20.58 %). With no existing shares of that class (DART's "-": a
  first 기타주식 issue) `p` is null; a count field that is missing, blank or unreadable is never read as 0 — that ratio is null
  too, and the log counts the two reasons apart ("비율 없음: 증자 전 기타주식이 없어 … · … 읽지 못해 …", also for `p2`). When a decision issues both classes, `n` · `p` are the common shares and `n2` · `p2` the 기타주식 (those two
  keys only then). Every rights row has `cls` (null when unknown, withdrawn or pending).
- **유무상증자 (`bonus: true`)** — the row is `kind: "rights"` with `bonus: true`; `n` · `p` · `how` describe the paid part
  (`piic_` fields), the bonus part's numbers are not carried, and `bd` is DART's own board date (`fric_bddd`), window-checked
  like any rights board date. A withdrawal is marked `wd` like a rights issue.
- **Rights-issue board date (`bd`, Q18, Jack 2026-11-19)** — DART's 유상증자 lookup has no board-date field, so after
  `fetch_issues` the run reads it from each rights filing's own document (`fill_issue_bd`, `document.xml`): only the zip's main
  file `{filing number}.xml` (never an attachment), the table row "N. 이사회결의일(결정일)" in the filed form (a correction's
  before/after table is skipped), whose value DART writes as `<TU AUNIT="DRC_DT" AUNITVALUE="YYYYMMDD">`; the cell must be one
  whole, real date and the coded value must say the same day. Withdrawn (`wd`) and pending (`pend`) rows are not read.
  - Cache: `{filing number}|issuebd|v2`, also in a full-DART run, dropped when the filing leaves the 90 days. It keeps the date
    the document gives, or "unreadable" with the reason (no date in the form, or no main file in the zip). A filing is read
    once ever; an unreadable-but-delivered document is not read again.
  - Window: `fill_issue_bd` uses the date only when it is not more than `ISSUE_BD_MAX_YEARS` (1; Jack's yes, 11-19, 7d) before
    the filing date. This is checked each time the cached date is used, so changing the limit needs no re-read. A date outside
    it leaves `bd` null and is logged separately ("!! 결의일이 공시일보다 1년 넘게 앞이라 비운 유상증자 공시 …", 8–10 a run in
    the 11-19 dry runs), apart from unreadable documents ("!! 결의일을 못 읽은 유상증자 공시 …"). These window blanks do not
    count toward the gate's N; the gate only warns about blank board dates, every day they are there. A date after the filing
    date is not handled here: it passes through and the shared step before writing (`own_check_disc`, below) blanks it and
    counts it in `ownDrop.issueBd`.
  - Retried next run (not cached): a failed or slow fetch, an empty zip, a main file that is empty or won't decode, a parser
    crash, the per-run limit (100 documents, `ISSUE_BD_PER_RUN`, newest first) and the time limit (180 s,
    `ISSUE_BD_SECONDS`). None of this stops the run or changes `issueOk`. On a day the list failed (`issueOk` false) nothing
    is read and last run's rows keep their dates.
  - Log: "유상증자 이사회 결의일(공시 원문 document.xml): 문서에서 읽음 a / 대상 b, 못 읽음 c, 기간 밖이라 비움 l, 다음 실행으로 d".
- **Withdrawals (`wd: true`, kept: Jack's yes 2026-11-19)**: DART files a withdrawal as a `[기재정정]` whose number fields are all "-" (the list never marks
  it "철" and the name has no "철회": 더코디 2026-11-05 "납입금미납으로 유상증자철회", 크라우드웍스 2026-08-21, 쏘닉스 CB 2026-11-10).
  Such a row stays, marked `wd: true` with every number blank, so the cards can skip it; the original filing is an older version
  and has no row. The run log names them ("!! 주요사항 공시 철회 …").
- **DART stops in this phase** (daily limit 020, key errors): last run's rows stay with `issueOk` false and the run goes on
  (no screen reads `issue` yet). The 지분공시 phase before it still stops the run, as before.
- **insider `role`** — 임원 when the filing names a position or 등기/비등기임원, 주요주주 when it names only a major-holder
  relation, 임원·주요주주 (exactly that text; Jack 2026-11-19, 7c) when it names both, else null. No screen reads `role` yet. DART's "-" means empty (it used to show as a position). Rows from earlier runs are fixed from the same
  day's lookup of that company; a row the run could not look up again keeps `role` null. A major holder's position is DART's
  own relation word (10%이상주주, 사실상지배주주; Jack's yes 2026-11-19); `fetch_data.INSIDER_POS_HOLDER_WORDS = False` blanks it
  instead (one line). The run log counts the words ("주요주주 줄의 직위 …").
- **US `ed` · `xd`** — from the Yahoo details the run already caches (3 days): `ed` only when Yahoo says the earnings date is not
  an estimate and it is one day; `xd` is Yahoo's ex-dividend date (midnight UTC, read as that date). Either can be in the past.

Gate rows (`validate_data.py` `check_v196b` and `check_issue_bd`), under **Jack's standing rule (2026-11-19 ~17:45 KST)**:
"Standing rule for checks on our own processing: a single bad row is dropped or blanked with a loud warning and the rest
publishes. Block only when many rows fail in one run (set the number from recent runs and show it in the PR) or when a value
would show a wrong number."

How it works for these four checks: the bad rows are picked by one function each in `validate_data.py` (`issue_bad_rows`,
`issue_bd_bad_rows`, `insider_bad_rows`, `us_date_bad_rows`). The pipeline runs the same function just before writing the file
(`fetch_data.own_check_disc` before disc.json, `own_us_dates` before data.json), drops the row or blanks the value, logs it
("!! {check}: n건 빼고 발행 / 비움 — rows (reason)", or a "·" line with 0), and records it in that file's
`ownDrop[key] = {"n": count, "rows": [[name, reason]] first 30}` (written on clean runs too, as 0). The gate reads the record
and runs the same function on the file:
- **FAIL** when this run dropped or blanked more than N rows (N = 5 for each check: the PR #145 table, 25 data-branch publishes
  and 5 branch dry runs, all 0 → max(5, 3 × 0)), or when a bad value is still in the file and would show a wrong number (the
  drop step failed).
- **WARN** (naming the rows) when 1..N rows were dropped or blanked, or a remaining bad value shows no number.
- **PASS** when 0. A file without the record (from before #PR) keeps the old rule of each row: a bad row fails. A file whose
  `ownDrop` is not an object, or whose record has the wrong shape, also keeps the old rule, plus a warning (as #149 does).
- The rule is about single rows. A whole section is never replaced: an `insider` that is not a list is left as it is and
  logged with "!!", so the gate fails (an empty list would make the 공시 tab show "no reports" as live data). An `issue` that is
  not a list is written as an empty list with `issueOk` false, the same as a day the list failed (the app shows its failed
  state; the gate warns; no screen reads `issue` yet).

| Row (key) | Bad row | Pipeline | Remaining value FAILs? |
|---|---|---|---|
| 주요사항 공시 (`disc.json` `issueShape`) | a malformed `issue` row (missing or wrong field, date outside the 90 days, method or share count on a bond, amount on a rights issue, non-positive number, a `wd` / `pend` / `cor` mark that is not true/false or a number on a `wd` / `pend` row, `cls` / `n2` / `p2` / `bonus` out of place), or a filing number that appears more than once (every copy) | drops the row (its numbers can't be trusted; no card is better than a wrong one) | yes for dates, numbers and the marks that change how numbers read (`d`, `bd`, `n`, `p`, `amt`, `n2`, `p2`, `kind`, `cls`, `bonus`, `wd`, `pend`); yes for a filing number that appears more than once (two rows could carry different numbers); no for filing number, ticker, name, method, correction mark. A non-boolean `issueOk` only warns (no screen reads `issue` yet) |
| 유상증자 이사회 결의일 (`disc.json` `issueBd`) | a rights row (not `wd`, not `pend`) whose board date is after its filing date (bonds' DART board dates are not checked for this: a known gap, as before) | blanks `bd` (the rest of the row came from DART's lookup; only our reading of the date is wrong). `fill_issue_bd` now applies only the one-year window (Jack, 11-19, 7d) and leaves "after the filing date" to this check, so a run that misreads many dates is caught by N | yes (the date labels the decision's numbers) |
| 임원 · 주요주주 역할 (`disc.json` `insiderRole`) | a `role` other than 임원, 주요주주, 임원·주요주주 or null; a row that is not an object | blanks `role` (the trade's numbers are right; the role is a title word) · drops a non-object row | yes for a non-object row (the old app reads fields of every row and throws on one that isn't an object: `src/disc.jsx` `x.s`, `src/corp.jsx` `x.t`; 2.0 reads its share count and amount); no for a bad role (no screen reads `role` yet). `insider` not a list still fails (left as it is, see above) |
| 미국 일정 (`data.json` `usDates`) | an `ed` / `xd` that is not a real YYYY-MM-DD, or one on a stock that is not American | blanks that field only; the stock row stays (prices and dividends are right; dropping a stock would break other checks such as the v19.1i dividend proof lists) | no (event dates, not dates that label a number) |

Other WARNs, unchanged: no `issue` section (a file from before #PR, e.g. the live site right after the merge), `issueOk` false
(the list failed and last run's rows were kept), 0 rows, a row whose stock left today's list, a ratio (`p` or `p2`) above
3,000 % (check the filing; STX's 1,855.66 % on 2026-10-14 is real), more than 10 % of rows without any number (normal on the
first run after the merge), rights rows with a blank board date, insider rows without `role` or with "-" as the position, no US
dates at all among more than 100 US stocks, a US date more than 400 days ahead. **SKIP** "유상증자 이사회 결의일" when there is
no `issue` section.

DART calls: the first run after the merge (no cached lookups) makes about 25 list calls, 150 lookups and up to 100 rights
documents; the next run the remaining ~75 lookups and ~60–70 documents (about 160 rights rows in 90 days on 2026-11-16); then
about 25 list calls, 10–20 lookups and 3–5 documents a run. A full-DART run with an empty cache adds up to about 275 calls
(logged separately from the pinned estimate).

## 이번 주 정리 data (v19.6e, since #170): data.json `c1w`, `wkFrom`, `usWkFrom`

What the daily run writes (`fetch_data.py`: `kr_week_closes` in `fetch_korea`, `us_week_start` · `us_c1w_add` · `us_c1w_finish` in
`fetch_us`, `fund_c1w` in `fetch_bonds` · `fetch_kr_funds`, then `c1w_step` in `main`, after every step that drops rows and before
the file is written). No new downloads and no DART calls.
- **The week.** A market's current week is Monday–Sunday of the week holding its price date (`pxDate` for Korea, `usPxDate` for
  the US). The week-start date is the last trading day before that Monday in the market's index bars (KOSPI, S&P 500): a Friday
  holiday makes it Thursday, a Monday price date makes it the Friday before. `wkFrom` and `usWkFrom` are those dates.
  **Which date a row uses (for the screen):** `usWkFrom` when `cls` is `us` and the row is not a `fund`; `wkFrom` for every other row
  (Korean stocks, bonds, ETFs, gold, and Korean-listed funds such as 379800 even though their `cls` is `us`).
- **Checks on the date** (any failure writes that market's date blank and blanks every `c1w` of that market, because a wrong week
  start would show a wrong weekly move): the date is a holiday in `data/market_holidays.csv`, or a weekday between it and the Monday
  is a trading day the index bars left out; it is more than 12 days (`C1W_FROM_MAX_DAYS`) before the price date; for Korea, a final
  listing file exists for a day between it and the Monday; for the US, more than 10 stocks (`C1W_US_BARS_MAX`) have a bar between it
  and the Monday (this catches a missing ^GSPC bar even on a day the holiday table cannot be read).
- **`c1w`** — each row's actual close on that date, price only in both markets (owner's rule: never mix units or markets):
  - Korean stocks: the official close (market cap ÷ listed shares) in that day's final listing file (`kr_recent_sessions`: the
    commit after the close + 30 minutes, or the two-source rows of a backup day; the log says which). The file is never an intraday
    or pre-market one, so the week-start close is never a partial bar. When that file is missing, `wkFrom` is still written and
    Korean `c1w` are all blank ("그날 최종본 목록 파일이 없음" in the log).
  - US stocks: the bar of that date in the same Yahoo series `price` uses. That series is Yahoo's adjusted close (yfinance 1.7.0,
    `auto_adjust=True`, no repair: the chart API's `adjclose`), which lowers every bar before an ex-dividend date by
    m = 1 − D ÷ (actual close of the trading day before). When ex-dates fall inside the week, the run undoes them from the download's
    `Dividends` column, latest first: with A = the adjusted close of the trading day before the ex-date (divided first by the later
    m's), m = A ÷ (A + D), and `c1w` = adjusted value ÷ Π m (`us_c1w_close`). So `price ÷ c1w − 1` is the price move only, as in
    Korea, and a dividend the user records in 받은 배당 is not counted twice. A present US `c1w` is on today's share basis (there is no
    split between it and today; see below).
  - Bonds, ETFs and gold: the bar of `wkFrom` in the series their `price` comes from (FinanceDataReader's Naver daily bars and the
    KRX gold market — not Yahoo's adjusted series). Gold priced from the world gold price (`est`) has no `c1w`.
- **Blank (no `c1w` key)** when:
  - the row is shown at its own older date (`pxd`, `pxc`: last confirmed close or halted; and `est` gold) — `price ÷ c1w − 1`
    would then be a move up to that row's own date, not the week, so the screen leaves the stock out and names it (Part E);
  - the series or that day's listing has no row for that date (new listings; an earlier day is never used);
  - Korea: the KRX base-price link from that day to the price date is not confirmed "ok" for every day of the week. A link is
    "ok" when that day's KRX base price (`Close − Changes`) is within 1 won of the previous trading day's close. Between final listing
    files this is `kr_ref_links`; "break" means KRX reset the base price (split, merge, capital reduction, 권리락, 무상증자, a KONEX
    base move on a no-trade day). This is stricter than the spec on purpose: in a 무상증자 the price drops on the 권리락 day while the
    new shares list weeks later, so the share-count rule alone would show a fake −54% (the same case `pin_why_not` already guards,
    코나아이 1.5×). **Days without a final listing file** (backup-source days, the volunteer cache only committed intraday — 3 of 5
    days in the week of 11-16; the first dry run had 0 / 2,474 Korean `c1w`) are checked one by one from other evidence
    (`kr_c1w_rescue`, run in `fetch_korea` after the price phase):
    - **A, KRX base day by day (`krx`, exact).** The day's base price from that day's non-final cache file (`kr_recent_sessions`
      now hands those files over, only when committed at or after that day's open — 09:00, or the special-session table's start such as
      10:00 on the CSAT day — and never when the commit time is unknown, because a pre-open file can still carry the previous day's
      values; KRX fixes the base before the open, so an intraday file has the right one — checked on the real 11-17 file: 13 / 13 equal
      the 11-16 official close), a final file, or the last backup run's Daum rows (`.dart-cache/kr-fb-v1.json`, close − change, used
      only when `prevClosingPrice` > 0 and close − change equals it: a halted stock's Daum row carries `prevClosingPrice` 0 and
      `changePrice` 0 as filler, STX 011810); the previous close from a final file, the previous publish (its `pxDate`), or the Daum
      cache when Daum and Yahoo agree to the won. Sources that disagree → blank (`conflict`); when a day's close and base are both known,
      their ratio must be inside the daily price limit (30%, KONEX 15%), else that day is a conflict too. Any reset seen → blank
      (counted as a base reset). A stock is rescued by A only when every day of the week settles this way.
      **Why A settled 0 stocks in the 11-16 week (dry run 44998856207):** the closes of 11-17 and 11-18 existed nowhere in that run
      (no final file, the previous publish was 11-19, and the Daum file did not exist yet: it came with #161 on 11-21), so the 11-18
      and 11-19 links could not be checked exactly. The next item supplies them.
    - **A with our own publishes (`pub`, Jack 2026-11-22: "take a Korean stock's last week's close from our own published data for
      that day … Use Naver only for a stock missing from our own data … Leave a stock out only if neither exists").** Only in a week
      with a day that has no final listing file (`c1w_pub_need`: the week-start day itself, or a day in between — a normal week reads
      nothing and logs "읽지 않아요"), `c1w_pub_step` reads the `data` branch history: per price date (`pxDate`) the **latest**
      publish of that day, rows of Korean stocks without `pxd`, only publishes whose price source is an official close list (a final
      file, or Daum × Yahoo equal to the won — every close published since the outage; the same rule as `kr_prev_pub_closes`, #161).
      Those closes become "the previous trading day's close" of path A.
      - **No-trade rows** (`noTrade`, e.g. 금양 001570 halted all week at 9,900): a no-trade day's official close equals that day's
        KRX base, so it is used for the day-by-day link checks only, never as the week-start `c1w` value (`c1w_pub_rows` keeps them
        apart as `nt`). Without this the 11-16 week lost 41 halted stocks that round 4 had kept via Naver.
      - **Rolled-back publishes:** the bad-data rollback below is a revert commit on `data`. Reading newest → oldest, once a publish
        with an earlier price date has appeared, an older commit with a later price date was rolled back and is never used (logged
        "되돌린 발행본이라 쓰지 않음 sha (date)"); that day then counts as having no publish.
      - **A day with no publish at all** (11-17: nothing was published with that price date) is covered by the next trading day's
        publish: its `d1` (that day's close ÷ the previous close − 1, rounded to 0.01%) gives the previous close to within ±0.005
        percentage points (`C1W_PUB_D1_HALF`) plus 1 won, and the next day's KRX base must fall inside that range ("ok"), else it is
        a reset ("break" → blank). Checked on the real 11-18 publish: the 11-18 intraday base of 2,431 / 2,431 stocks with a `d1` is
        inside the range (삼성전자: range 190,295–190,313, base 190,300). **Blind spot:** a reset smaller than the range — 0.01% or
        1–2 won, whichever is larger — would pass, and the weekly move of that stock would be off by that much. When a close of that
        day is also known from a final file or the Daum file, it must sit inside the range too (else `conflict`).
      - **Is that `d1` against the previous close, not the reset base? (reviewer S4 — verified offline on one real case.)** The 11-17
        close behind the 11-18 publish's `d1` came from Daum × Yahoo during the outage. Yahoo rewrites past closes after a split or
        merge; if Daum's daily bars did too, both could agree on an adjusted close and `d1` would be measured against the new base,
        hiding the reset. The real Daum response in `tests/fixtures/kr_two_source/daum_days.json` (fetched around 11-19, after
        유니온머티리얼 047400's 5:1 merge on 11-16) shows the bars before the merge unchanged at 746 won (and the old share count
        42,000,000), while Yahoo shows 3,730 for the same days. So Daum's past bars are **not** rewritten for a merge, the two sources
        then disagree, and that day is simply not confirmed (the stock drops out of that backup day) — the two-source rule fails
        safe. Not verified: other kinds of reset (rights issues, bonus issues, splits) in Daum's history; no such case is in the
        fixtures and checking it needs a live Daum call. The same fact underlies PR #170's use of the Daum file's closes.
      - A stock rescued this way is counted as `pub` (at least one day's previous close came only from our publishes) — exact, no
        `c1wv`. If the week-start day has no final file, that day's publish gives `c1w` itself and the [Q9] share count
        (`kr_week_closes(..., pub=)`, source "지난 발행본"); every link is then checked by A from that close. When it cannot (no
        publish of that day, the publish is unusable, or the history could not be read), all Korean `c1w` stay blank and the first
        `c1w` log line says which ("그날 지난 발행본도 없음" · "그날 지난 발행본은 쓸 수 없음 (가격 출처)" · "지난 발행본을 읽지 못함").
      - **Conflict rule:** a published close (or `d1` range) that differs by more than 1 won from a final listing file of the same day
        blanks that stock — every Korean stock, also those linked between final files (`c1w_pub_diff` → `pubDiff`, logged with "!!").
      - **How it is read (cost):** a throw-away bare repo in the runner's temp folder (the checkout's `.git` is never touched; removed
        afterwards), `git fetch --no-tags --filter=blob:none --depth=150` of `data` (commits and trees only, a few hundred KB), then
        `data.json` only for the commits needed, newest first (one file ≈ 0.5 MB downloaded, 2.7 MB unpacked — the log shows the
        unpacked total, "data.json 풀어서 21.6MB" ≈ 4 MB downloaded), stopping when every day from the week start to the day before the
        price date is found, or a publish older than every missing day appears (publishes go in date order), or the commit date is
        before the week start, or 80 publishes were read (`C1W_PUB_MAX_READ`; the log says so with "!!" when that cap stops the read
        with days still missing). The address is `GITHUB_SERVER_URL/GITHUB_REPOSITORY` (https), else the checkout's origin when it is
        an https or file address (never ssh). The repo is public, so no token is used (as `already_published.py`). Git runs with a
        minimal environment (PATH, HOME, LANG, LC_ALL, TMPDIR, proxy and CA-file settings only — no API keys, no `GIT_DIR`,
        `GIT_WORK_TREE`, `GIT_INDEX_FILE` or `GIT_CONFIG_*`), `GIT_TERMINAL_PROMPT=0`, empty `GIT_ASKPASS`, `-c credential.helper=`,
        `-c core.askPass=`, empty stdin, and `-c http.lowSpeedLimit=1000 -c http.lowSpeedTime=30` (git gives up by itself after 30
        seconds under 1 KB/s). Dry run 45022241453 (11-22): 4.3 s.
      - **Fail-safe — exactly what happens:**
        - *Time:* one deadline for the whole read, 180 s (`C1W_PUB_DEADLINE`), checked before every git call; each call may take at
          most 120 s (`C1W_PUB_TIMEOUT`) or what is left of the 180 s, whichever is shorter. When a call runs over, its whole process
          group is killed (no `git-remote-https` left behind) and **the whole read stops there** — no further publish is tried. The
          log says "!! c1w 지난 발행본 (data 브랜치) 을 읽지 못했어요 — 시간 초과 — 거기서 멈춤 (git cat-file 이 Ns 안에 끝나지 않음 …)",
          naming the git step (fetch, log, ls-tree or cat-file), or "전체 180s 를 넘어 git … 앞에서 멈춤". The morning run is
          delayed by at most about 3 minutes.
        - *Any other failure of the read* (no usable address, fetch refused, `git log` failing, any exception): the same "!!" line
          with the reason, and **nothing from the history is used**: the later steps run exactly as in round 4 (only the previous
          publish, intraday files, the Daum file and Naver; `c1wSrc.pub` is 0; no `pubDiff`). The same happens when the read worked
          but found no publish in the week (tested: a failed read gives the same `c1w`, `c1wv`, rescue and counts as round 4).
        - *One broken or unreadable publish* (bad JSON, a download error that is not a timeout): that publish is skipped and named
          ("!! 읽지 못한 발행본 sha (…)"); the read goes on with the next commit. Its day then counts as having no publish.
        - Nothing in this step can stop the run or the publish.
      - **The 11-16 week with this (real files, real publishes, real Naver bars, price date 11-20, simulated):** Korean `c1w` 2,405 /
        2,474 (97.2%): `pub` 2,363 (exact) and Naver 42 (the halted stocks and a few missing from one publish, tagged `c1wv: "nv"`);
        blank 69: the price date's link unknown 62 (stocks missing from the 11-19 publish — Daum and Yahoo disagreed, no Yahoo
        close, KONEX), Naver basis more than 1% off 3, share count 3, a reset 1 (유니온머티리얼 5:1 merge). Dry run 45022241453
        (before the no-trade change): 2,366 (`pub` 2,363 · Naver 3).
      - **Why the 62 stay blank (`pxLink`, kept on purpose):** Naver is never trusted for the newest day — its last bar can lag a day
        or carry after-hours trades — so the price date's own link must be settled by A. A stock that is not in the publish of the day
        before the price date has no confirmed close for that day, so its link to the price date cannot be checked and it is left out.
    - **B, Naver adjusted series (`naver`), only for days A could not settle — and, when our publishes were read, only for a stock
      whose previous close of such a day is missing from every source (missing from our own publishes); a stock whose closes are all
      known but whose KRX base of a day is missing is blanked (`noBase`) without asking Naver.** Naver rewrites every bar before a reset onto the new
      basis. So: the median of Naver ÷ official close over the 5–10 linked days up to the last settled day (G0) must be within 1%
      (`C1W_NV_TOL`; real 2026-11-14 samples: normal stocks 0.0–0.7%, single days up to ±3% from after-hours trades, which is why it
      is a median); Naver must have a bar on every day after G0, no Naver day move beyond the price limit (30%, KONEX 15%: a large reset
      Naver has not applied yet), every unsettled day must have a KRX base from an intraday file or the Daum cache, within 5%
      (`PIN_PX_TOL`) of Naver's previous bar (a smaller reset Naver has not applied yet), and the price date's own link must be
      settled by A (Naver could lag on the newest day). Any missing piece → blank, with its reason.
    - **What can still slip through (rescued `naver` rows only — rare):** a reset Naver has applied that moves the basis by about 2%
      or less (1% plus the median's after-hours wobble), or one Naver has not applied yet of at most about 5% **plus that day's
      after-hours difference**: the `near` check compares the day's KRX base with Naver's previous bar, which is the last trade
      including after-hours (NXT and KRX single-price sessions), not the official close. Usually that difference is under 3%, but on
      a day with a big after-hours move it can be larger, and a reset of that size in the same direction would pass (reviewer probe
      `rev_a2_exp1`: an 8% reset with Naver's previous bar 4% under the official close is kept, −18.2% instead of about −11%). These
      are typically small 주주배정 rights issues or stock dividends on a day without a final file; the weekly move of that stock is
      then off by that much. Rows rescued by A carry no such error. Comparing with an official close instead of Naver's bar is path
      A, which needs exactly the closes that are missing. **Every row rescued by B carries `c1wv: "nv"`** (absent otherwise), so the
      screen can decide whether to use, footnote or leave out those rows (owner's decision in the screens PR).
    - **Known false blanks (lower coverage, never a wrong value):** a week whose start day has neither a final listing file nor a
      usable publish of its own (all Korean `c1w` blank; the log says why: "그날 지난 발행본도 없음" · "… 쓸 수 없음" · "… 읽지 못함"); a
      stock missing from the publish of
      the day before the price date (the price date's link stays unknown, `pxLink` — Naver is not used for the newest day); a stock with a base reset in the few days before the last settled day
      (fewer than 5 linked days to compare with Naver, `few`); a stock not in the previous publish when the price date's link is
      unknown (`pxLink`); a single after-hours day more than 5% away (`near`) or a median more than 1% away (`adj`) without any reset.
      In the 11-16 week (dry run 44998856207): Korean `c1w` 2,069 / 2,474 (83.6%), all rescued by Naver; blank 405: adj 236 · near
      98 · pxLink 62 · move 5 · base reset 1 · share count 3. Real cases blanked in the tests: 코나아이 1.5× bonus, 엘앤씨바이오 1:1 bonus, CMG제약 10:1
      merge, DGI 권리락, 유니온머티리얼 5:1 merge, and the reviewers' 000660 권리락 probes;
  - Korea, [Q9]: the listed share count changed by more than 20% between that day's file and today (`C1W_SHR_PCT`; exactly 20% is
    kept; an unknown count also blanks). That day's count is used inside the run only and is not written to data.json;
  - US: a split dated after the week start and up to the price date (the download's `Stock Splits` column, any non-zero value
    including spin-off adjustments, or a row of the published `splits`);
  - US: an ex-dividend inside the week that cannot be undone: the `Dividends` column unreadable, a blank or infinite value on a day
    with a price bar, a negative value, an ex-dividend or a capital-gains distribution after the price date in the download, a
    fund's capital-gains distribution that week, no bar on the trading day before the ex-date, or a dividend on a day (from the week
    start to the price date) whose next US trading day has no bar for that stock (yfinance 1.7.0 `safe_merge_dfs` moves a dividend
    whose ex-date has no bar onto the previous bar, so it could sit on the week start and look outside the week).
- **Log** (every run; "!!" when a market's week date or listing file could not be used, fewer than 95% of the rows priced at the
  market's date have `c1w`, a bond/ETF/gold row lacks one, any Korean row was blanked for an unconfirmed link, or a US dividend could
  not be undone). The counts use the same denominator as the 95% rule and the gate (rows priced at the market's date); rows at their
  own date are named separately:
  - "c1w (이번 주 정리 · 그 시장의 이번 주 앞 마지막 거래일 종가 · 기준일 종가 종목 중): 국내 k / n (wkFrom … · 최종본 목록 파일 | 2차 출처
    행 (두 출처로 확인한 n종목) · 자기 가격 날짜 x종목은 빼고) · 미국 k / n (usWkFrom … · 야후 일봉 · 실제 종가 기준 …) · 채권·ETF·금 k / n"
  - "c1w 국내 빈 칸 b: {reason} {count} · …" (one line per market with blanks)
  - "c1w 주식 수 20% 넘게 바뀌어 비움: n / N — code name (then → now주) …"
  - "c1w KRX 기준가가 그 사이 새로 정해져 비움 (분할 · 병합 · 감자 · 권리락 · 무상증자 · 코넥스 기준가 조정 등): n / N — …"
  - "c1w 기준가 연결을 목록 파일끼리 확인 못 함 n / N (그 사이 최종본 목록 파일이 없는 거래일: …) — 다른 자료로 확인해 실음 r (KRX 기준가로 날마다 a ·
    네이버 수정주가로 b) · 다른 자료로 본 기준가 재설정 x · 비움 k (reason counts) — code name (reason) …"
  - "c1w 기준가 연결 자료: 장중 목록 파일 … · 지난 발행본 … · 다음 보관본 … · 네이버 일봉 n종목 — 실은 종목 (예): code name (how) …" (only when n > 0;
    with our publishes read, "지난 발행본" lists every publish day used)
  - 5차, right after the week-start line of the price phase: "c1w 지난 발행본: 읽지 않아요 (그 주 날마다 최종본 목록 파일이 있어요)" in a
    normal week, else "c1w 지난 발행본 (data 브랜치 · 기준일마다 그날의 마지막 발행본 · {why}: days): 2026-11-13 db341a0 2,407종목 · 거래 없음 66
    · 2026-11-17 발행본 없음 (다음 거래일 발행본의 등락률로 그날 종가 범위 2,431종목) · … — 커밋 28개 · 읽은 발행본 8개 (data.json 풀어서 21.6MB
    · 5.8s · {why it stopped})" ("!!" when a day without a final file has neither its own publish nor a next-day range, when the
    week-start day needed for `c1w` has no publish, when a publish could not be read, or when the 80-publish cap stopped the read with
    days still missing; rolled-back publishes are named); "!! c1w 지난 발행본 (data 브랜치) 을 읽지 못했어요 — {reason} … → 오늘 받은
    자료만으로 확인해요 (4차 그대로 …)" on failure. Whenever the run could look at publishes, the link line adds "지난 발행본 종가와 KRX 기준가로
    p"; when publishes were read and used, one more line: "c1w 지난 발행본 종가 ↔ 같은 날 최종본 목록 파일: 다른 종목 n (비움) — code name (day
    발행 v · 파일 w)" ("!!" when n > 0).
- **`c1wv`** (Korean rows only): `"nv"` when that row's `c1w` was confirmed by path B (Naver); absent for rows confirmed between final
  files or by path A. **`c1wSrc`** (meta, Korean stocks): `{v: 1, listing, krx, pub, naver, blank: {reason: n}, link: {reason: n}}` —
  `listing` + `krx` + `pub` + `naver` = Korean rows with `c1w` (by how the base link was confirmed; `pub` = path A that needed our own
  publishes, present whenever the run could look at them — 0 in a normal week; `naver` = rows with `c1wv`), `blank`
  counts the Korean rows without `c1w` by the log's reasons (week, own, none, base, link, shr, bad), `link` splits `blank.link` by
  path-B reason (conflict, pxLink, noNaver, stale, move, noBase, near, few, adj, none, rows, err, and `pubDiff`: a published close
  differs from the final file of that day). Blank (`null`) when the step crashed.
  - "c1w 미국 그 주 배당락: 실제 종가로 되돌림 n (…) · 되돌리지 못해 비움 k (ticker reason …) · 그 주 분할로 비움 s (…)"
  The last four are printed every run, also with 0. If this step crashes, every `c1w` is removed, both dates are written blank, the
  run logs "!! c1w 단계가 오류로 멈췄어요" and publishes as usual. A crash while collecting one US stock's or one fund's week-start
  close leaves that row and its other fields untouched (logged, first three named).

Gate row **이번 주 시작 종가 (c1w · wkFrom · usWkFrom · 경고만)** (`validate_data.check_v196e`, after the v19.6b rows). It only
**warns**, in every mode (Jack's yes is needed before any of it may stop a publish; to be asked with the screens PR), and a crash of
the check itself is a warning too. The Korean part of its value shows how the rows were confirmed, e.g. "국내 2,366 / 2,474 (wkFrom
2026-11-13 · 목록 0 · KRX 0 · 지난 발행본 2,363 · 네이버 3)" (dry run 45022241453) ("지난 발행본" only when `c1wSrc` has `pub`). It warns when: `c1wSrc` is
missing, malformed (also a non-integer `pub`), or its counts disagree with the rows (`listing` + `krx` + `pub` + `naver` ≠ Korean
`c1w` rows, or `naver` ≠ rows with `c1wv`); a `c1wv` is anything but `"nv"` next to a Korean
`c1w`; the file has none of the three fields (a file from before #170, e.g. the live site
right after the merge); `wkFrom` / `usWkFrom` is missing, blank, not a real date, not before the Monday of the price date's week,
more than 12 days before the price date, on a weekend, or different from the gate's own count from the holiday table (read by its own
loader) or from `macro.json` `idxHist`; the holiday table cannot be read; a `c1w` is not a positive finite number, sits on a row shown
at its own date, or has no market date; fewer than 95% (`C1W_COVER_MIN`) of the Korean or US rows priced at the market's date have
`c1w`; a bond/ETF/gold row lacks it; a US, bond, ETF or gold `price ÷ c1w` is outside 0.5–2.0 (`C1W_RATIO_BAND`: down by more than
half or up by more than double in a week — it can be real; the row names the stocks to check); a Korean ratio is outside the daily
price limit compounded over the week's trading days (30%, KONEX 15%). Outside that limit usually means a base reset the blanking
missed; the exception is a 정리매매 (delisting liquidation) week, which has no limit. A Korean ratio outside 0.5–2.0 but inside the
compounded limit is only named in the value, without a warning (real theme-stock moves happen a few times a month; they should not
raise the morning alarm). When `idxHist` KOSPI or SP500 is missing or malformed, the value says which cross-checks were skipped, and a
Korean ratio outside 0.5–2.0 then warns (the limit is unknown).
The gate cannot see the base-price link itself (data.json carries only counts in `krSeries.ref`), so a Korean row the pipeline
should have blanked for an unconfirmed link is caught by the gate only if its move breaks the compounded limit.

## When the S&P 500 list can't be read (S&P 500 목록 이어 쓰기, since #199)

**What happened.** FinanceDataReader reads the S&P 500 list from Wikipedia ("List of S&P 500 companies"). On 2026-11-28 at
00:35 KST (run 46026291142 on `main`) Wikipedia answered 429 ("We suspect this request is automated: if so, please respect our
robot policy"). The run logged "(S&P500 목록 실패: …)", went on with Nasdaq's first 400 and `EXTRA_US` only (465 tickers), and the
gate correctly failed "미국 종목 수 458 (기준 ≥ 500)" and "미국 종목 수 변화 800 → 458". Nothing was published. Earlier runs read the
list fine (different runner addresses), so it may be intermittent, but one refusal at 06:40 would hold the morning publish. We
respect Wikipedia's policy: no changed or rotated User-Agent, no proxy, no other route to the same page.

**What the run does now** (`fetch_data.us_tickers`, `us_sp500_prev`, `us_sp500_odd`):
1. If the read raises, or returns a list it can't trust, the run waits `US_SP500_RETRY_PAUSE_S` (5) seconds and sends the same
   request once more (`US_SP500_TRIES` = 2; never more). "Can't trust" uses the two numbers the run already uses after the price
   download (`US_SP500_MIN` 400 overlap, `US_SP500_MAX` 550 tickers); at read time today's prices aren't there yet, so the overlap
   is with the last publish's US list. With no last publish only an empty or over-550 list counts. The later check on today's
   priced list (`sp_ok`, below under "When the S&P 500 list can't be trusted") is unchanged.
2. If that fails too, and the last publish's `usListSym.spTickers` is a plausible list (Yahoo-form tickers, no repeats, at most
   550, overlapping that publish's US list by at least 400), those tickers become the S&P 500 part of today's list and the S&P 500
   set every later step uses. Log: `!! S&P 500 목록을 읽지 못해 (1차: … · 2차: …) 지난 발행본의 목록(2026-11-27 읽음 · 503종목 · 1일 전)을
   썼어요 …`. The head says what happened: `읽지 못해` (both reads stopped, e.g. the 429), `읽었지만 쓸 수 없어` (both returned a list that
   can't be trusted) or `한 번은 읽지 못하고 한 번은 읽었지만 쓸 수 없어`. For a list that came back unusable each reason gives the rows
   received, the usable tickers, the rows that could not become a Yahoo ticker with the first three raw values, and the plausibility
   reason, e.g. `받은 목록 503행 · 쓸 수 있는 티커 12곳 · 야후 모양으로 바꾸지 못한 행 491 (앞: 'APPLE INC.', …) — 목록 12곳 · …` (a
   renamed ticker column looks like this; a 429 looks like `HTTPError: 429 Client Error …`). The tickers read that day are not used.
3. The record: `data.json` `usListSym.spCarried` = `{"from": the day the list was first read (KST), "why": both reads' reasons
   ("1차: … · 2차: …", "1차와 같음" when the same; at most 600 characters)}`, only on such a day (normal days' files are unchanged).
   "First read" is the last publish's `publishedAt` date (KST), or, if that publish had itself carried the list, its
   `spCarried.from`: carrying a carried list never resets the date. A `spCarried` that is present but unreadable (including
   `null`) is not carried, and the gate row warns on it.
4. A list first read more than `US_SP500_CARRY_DAYS` (7) calendar days (KST) before today is not used, nor one whose date can't be
   read. Then the run behaves exactly as before: no S&P 500 part, BF-B named as missing, and the gate's US count rows hold the publish.

**How the carried list is treated downstream (same as a list read that day):** `spTickers` is the carried list, `spGone` · `noPx` ·
`spErr` are measured against it, `usForeign.sp500` records its overlap with today's priced list and the country rule (#133) uses it
when that overlap passes, BF-B comes through the carried list (it has `BF-B` in Yahoo form), and `read` keeps its meaning ("the run
left a source-ticker record"; it did). Within 7 days the index changes by a handful of companies at most: one that joined since is
missing unless it is in Nasdaq's first 400 (its absence is not named); one that left stays in our list for those days. A carried
ticker Yahoo has no price for (delisted since) warns in the share-class row's `noPx`, and the log says the list was carried. US
companies get no list name from the S&P list that day (`listName`); Yahoo's names are still used for the preferred-share rule.

On a carried day `mapped` has no S&P 500 rows (nothing was read from the S&P list, and the carried tickers are already in Yahoo
form), so the share-class row "미국 목록 출처 티커" reads "바꿈 0" and its "관문 표와 다르게 바꿈" check has nothing to compare for BRK-B
and BF-B that day. Harmless: the carried list is the one a gated publish used, and the next day's read is checked as usual.

**Gate row "미국 S&P 500 목록 이어 씀 (usListSym.spCarried · 경고만)"** (`check_us_sp_carry`, warning only, never fails in any
mode, also when its own check crashes): PASS "이어 쓰지 않음 (그날 읽은 목록)" on a normal day (or "… 그날 S&P 500 목록 없음 — 미국 종목 수
줄들이 봐요" when there was none); WARN naming the list's first-read day, the days to the file's publish date, the count and the
reasons, e.g. "지난 발행본의 S&P 500 목록을 이어 씀: 2026-11-27 읽음 (발행일 2026-11-28 까지 1일) · 503종목 · 오늘의 목록을 쓰지 못한 까닭:
1차: HTTPError: 429 …"; it also warns on a malformed record (`spCarried: null` included) or a list older than 7 days (the pipeline
should never write one). On a publish it also checks the first-read day against the previous publish on its own (the same rule as
the pipeline: that publish's `spCarried.from` if it carried, else its `publishedAt` day) and adds "처음 읽은 날 … 이 … 보다 뒤 — 날짜가
새로 매겨졌을 수 있어요 (7일 한도 확인 필요)" when it is later (or "… 와 맞춰 봄 (같음)"); the 7-day limit itself is enforced by the
pipeline only (making the gate fail on it would need Jack's yes). SKIP for a file without `usListSym`. No other gate row changed.

**Where it shows.** The gate's GitHub annotations show at most 10 warnings per step (`validate_data.annotations`, then "외 N개 더"),
so this row can be pushed out of them. The data step ("데이터 수집") therefore prints its own annotation, which the 09:13 KST check
reads like the gate's: `::warning title=S&P 500 목록 이어 씀 (지난 발행본)::S&P 500 목록을 읽지 못해: 2026-11-27 에 읽은 지난 발행본의
목록 503종목을 썼어요 (…) — 까닭: …` on a carried day, and `::warning title=S&P 500 목록 없음 (이어 쓰지 못함)::…` on a day nothing could
be carried (the US count rows then fail). It is the only annotation that step prints. In the run: the log line `!! S&P 500 목록을
읽지 못해 …` / `읽었지만 쓸 수 없어 …` in "데이터 수집", the gate's `!! 경고  미국 S&P 500 목록 이어 씀 …` line, and the row
"미국 S&P 500 목록 이어 씀 (usListSym.spCarried · 경고만)" in the run summary's "뱁새 발행 관문" table.

**What to do.** One carried day: nothing; the next run reads the list again. Several days in a row (the warning repeats with the
same first-read date): Wikipedia is refusing the runner's requests, or the list's format changed (the reasons say which: `HTTPError:
429` vs `받은 목록 … 바꾸지 못한 행 …`); tell Jack before day 7, because on day 8 the publish stops on the US count. Do not work around
the block; a second, independent source for the S&P 500 list is Jack's decision (outside services). A format change needs a code
fix in `us_tickers` (with a test). Rolling back: a revert PR; the old code ignores `spCarried` and the old gate has no such row.

## When Yahoo's S&P 500 close is blank (S&P 500 종가 빈 칸, since #270)

**What happened.** On 2026-12-16 from about 17:50 to 22:22 KST, Yahoo's ^GSPC daily series had no close for 12-15 (it had it at 06:33
and again the next morning). `_yf_close` drops a blank row, so five runs set the US date (`usPxDate`, "the last S&P 500 bar") to 12-14,
cut every US stock to 12-14, and the publish decision held them (「날짜가 뒤로 가요」, the published US date was 12-15). The check job
(`already_published.py`) built its US calendar from ^GSPC days with a close, so it expected 12-14, saw 12-15 published and started
each of them as a full run (about 3 hours of runner time). Had the blank hit the first run of a day, the US side would have published
a day behind and later runs would have skipped.

**What the run does now** (`fetch_data.us_index_prev`, in `fetch_us` before the US date is set; the stock download moved up for it,
same request): D = the last finished US trading day (`us_last_complete_day`, then back over weekends and the US holidays in
`data/market_holidays.csv`). If ^GSPC has no close for D, the run reuses the previous publish's D close as ^GSPC's D row, that day and
that value only, when all of these hold:
1. the previous publish has D: `data.json` `usPxDate` = D, `macro.json` `idxHist.SP500` last row and `asOf` = D, and both files have the
   same `publishedAt`;
2. Yahoo's last ^GSPC bar is the US trading day right before D (by the same table), so Yahoo is blank on D alone, and the 5 rows
   before D in that publish all agree with Yahoo within 1 cent (`US_IDX_PREV_TOL`; all 5 compared, none off). If Yahoo is blank on more
   than one day, nothing is reused: reusing D then would publish an S&P 500 history with holes (review of #270);
3. at least 98% (`US_IDX_PREV_BARS_PCT`) of the requested US tickers have their own finite, positive D bar in the download, counted
   before anything is cut.
Log: `!! 야후 S&P 500 종가가 비어 있어요 (D) → 직전 발행본의 같은 날 종가 X 를 썼어요 · 그날 봉이 있는 미국 종목 n / N (…% · 98% 이상) ·
앞 거래일 k일 종가가 야후와 같아요 (직전 발행본 … · usSrc.idx)`. Record: `data.json` `usSrc.idx` = `{v, src: "prev", d, close, from, bars:
[n, N], chk}`, only on such a day. Then everything downstream sees D as on a normal day (US closes, d1, beta, `usVol`, c1w, `nextPub`),
and `idxHist.SP500` ends on D, so the gate's 「지수 이력」 row (last row = `usPxDate`) passes honestly.
Otherwise nothing changes: the US date is Yahoo's last bar as before, and the log says why (`… → 직전 발행본의 종가를 쓰지 않아요 (…)`).
A real US holiday never triggers this (D comes from the table), a day the table does not cover is not judged, and no close is ever
made up or carried to a day 뱁새 never published. No new source: a second source (Naver) would need Jack's yes.

**Gate row "S&P 500 종가 출처 (usSrc.idx · 경고만)"** (`check_us_idx_src`, warning only, never fails, also when its own check crashes):
PASS 「야후」 on a normal day; WARN naming the day, the close, the previous publish and the bar count on a reuse day, plus 「그런데 …」
when the record's day is not `usPxDate` or `idxHist.SP500`'s row for it is not that close, or 「모양이 잘못됨」 for a malformed record.

**The check job** (`already_published.py`): the expected US day comes from the same holiday table; Yahoo's ^GSPC days are only a
cross-check (a Yahoo close on a day the table calls a holiday raises the expectation; a Yahoo blank does not lower it). The US side
counts as in when the published `usPxDate` is at least the expected day and not after the last finished weekday. Without the table, or
without Yahoo's calendar to compare with, it uses the weekday rule (runs on US holidays, never skips a late day). The log names the table
(「· 미국 휴장일 표: …」) and any disagreement (「야후 ^GSPC 의 마지막 종가는 …」).

**What to do.** A reuse day: nothing; check the next morning's publish has the next US date. A day the table does not know is closed
(an unscheduled US closure): that day's scheduled runs are full runs that publish nothing; add the day to `data/market_holidays.csv` in a
PR. Never loosen the 98% or the 1-cent conditions without Jack's yes. Rolling back: a revert PR (the old code ignores `usSrc.idx`; the
old gate has no such row).

## When Yahoo blanks the previous US trading day (그 전 거래일 종가 빈 칸, since 2026-12-24)

**What happened.** On the morning of 2026-12-24 KST, Yahoo's daily series had no close for 12-22 (a normal US trading day) in 799 of
the 801 published US stocks (all but HUBB and SHEL) and in ^GSPC; 12-21 and 12-23 were there. `_yf_close` drops a blank row, so `us_d1`
divided 12-23 by 12-21 and published a two-day move as each of those stocks' one-day change (AAPL 0.12 against a one-day +0.26, NVDA
−0.45 against +4.36). `macro.json` `idxHist.SP500` lost its 12-22 row, so the app's S&P 500 tile (its last two rows) showed +0.40% against
a one-day +0.82%. No gate row noticed.

**What the run does now** (`fetch_data.us_d1_pick`, in `fetch_us`'s stock loop). D = `usPxDate`; P = the US trading day before D and
Q = the one before P, both from `data/market_holidays.csv` (`us_last_session`). For a stock whose last bar is D:
- the bar before D is P (any ordinary day, and a holiday in between such as Thanksgiving, where P comes from the table): unchanged;
- the bar before D is older than P (Yahoo has no P close for it): d1 = D close ÷ the previous publish's P price − 1, only when the previous
  publish's `usPxDate` is P, the stock is in it with a P close (no `pxd`, no `pxc`, a finite price above 0, a d1), and that publish
  cross-checks against today's Yahoo: its price ÷ (1 + its d1) is the Q close it compared with, and it must equal Yahoo's Q close within
  what the rounding alone allows (price to the cent, d1 to 0.01 point: `us_d1_prev_band`, plus 2e-6 for float noise), with no dividend or
  split in Yahoo's columns after Q, to the end of the download. Yahoo's adjusted closes rescale every earlier close on an ex-dividend or
  split day, so a different basis fails the check instead of slipping through. On the blanked day itself Yahoo's dividend and split
  cells are blank too (on 12-22, for 799 of the 801), so for that day the price check is the only guard: an event on P that Yahoo had
  already applied when the previous publish ran leaves both bases equal, and the d1 is right; one applied later fails the check unless
  its effect is inside the rounding band, which then bounds the error. A blank cell is not treated as a refusal (that would refuse all
  799);
- a re-run on the same US day: when the previous publish already has D and its `usSrc.d1Prev` names the same P and lists all its
  unconfirmed stocks (`old` has b + c entries), the stock keeps that publish's d1 (only when its price equals today's D close to the cent).
  A stock in that `old` list stays unconfirmed (code `old`). So does one that today's Yahoo has no D close for either, whose row the
  last-confirmed-close step carries from that publish (`usSrc.own.same`): it is listed again with code `old` (`us_d1_prev_carry`, after
  that step), so a later re-run can't count its multi-day number as checked. The one exception is a crash path: after a run that wrote
  `{v, d, err}`, the next same-day run can't re-mark stocks it carries through `usSrc.own.same`, so a third same-day run could count
  such a stock's multi-day number as checked (only if all three runs fall on one US day and the middle one crashed). A stock counts in
  the record only once its row is finished (`out`), so a row that fails later is never counted as checked;
- anything else (no usable previous publish, the stock not in it, a mismatch, a dividend or split, Yahoo also blank on Q, an error): the
  stock keeps today's behaviour, d1 = its last bar ÷ the bar before it (a move over several days), and it is named in the log line, in
  `usSrc.d1Prev.old` and in the gate's warning row. Its row is exactly what `main`'s code made before, so no other gate row sees anything
  new. Leaving such stocks out for the day (branch `claude/us-d1-gap-leftout`) waits for Jack: in the mass case it can hold a publish;
- P cannot be set (the table does not cover the day or could not be read): as before (the bar before D), with a loud log line.
Log, only on such a day: `!! 미국 d1: 그 전 거래일(P) 야후 종가 빈 칸 n → 직전 발행본 종가로 계산 a · 확인하지 못해 예전 방식(여러 날 변화)
그대로 b+c: 맞춰 보기 다름 b (…) · 직전 발행본에 쓸 값이 없음 c (…) — 직전 발행본 … · 까닭 … · usSrc.d1Prev` (names: the first 30; all of
them in the record). Record: `data.json` `usSrc.d1Prev` = `{v, P, d, from, pd, n, a, b, c, old: [[ticker, chk|none, code]] (all b + c),
same (re-run only)}`. Codes: `abs` not in the previous publish, `pxd`/`pxc` its price there was not a P close, `px`/`d1` unreadable there,
`prev` that publish is not on P, `old` a same-day publish that could not confirm it either, `noQ` Yahoo has no Q close either, `diff` the
cross-check failed, `act` a dividend or split, `err` an error.

**The S&P 500 history** (`fetch_data.us_index_gap`, right after the 12-17 rule): a row the previous publish's `idxHist.SP500` carries for a
US trading day (by the table) that Yahoo's ^GSPC now lacks, between Yahoo's first and last bars, goes back in with the previous publish's
value, that day and that value only, when: Yahoo's last ^GSPC bar is the last finished US trading day (otherwise nothing, a log line only,
so a run where the US date falls back is unchanged); `data.json` and `macro.json` have the same `publishedAt`; the 5 rows before it in that
publish all agree with Yahoo within 1 cent; every later row Yahoo also has agrees; at most 5 such days (`US_IDX_GAP_MAX`). A day the
previous publish never had is never made up. The 12-17 rule's 98% bar count is not used: Yahoo blanked that day in every stock, and the
previous publish shows the day was a trading day with a real close. Record: `usSrc.idxGap` = `{v, rows: [[day, close]], left: [[day,
why]], from}`.

What uses the restored series (`spx_hist`): only `macro.json` `idxHist.SP500` (the app's S&P 500 tile, and the dates the gate's
「휴장일 표」 and c1w rows compare with). The age of a last confirmed close is counted on that calendar **minus the restored days**
(`usSrc.idxGap.rows`), which is exactly Yahoo's calendar and so exactly `main`'s ages: `fetch_data.us_age_days_of` for the carry step
(`us_own_close_step`, `usSrc.own.aged`) and the final check (`us_own_close_final`), `validate_data.us_age_days` for the gate (the
「미국 마지막 확인 종가」 row and the `pxc` stocks the must-have and d1-fill rows set aside). All three use one rule, so the final check
never drops a stock the carry step kept (`own.bad` stays 0). Counting the restored day as a session would be more accurate (the stock
really is one session older), but it would set such a stock aside one publish sooner than `main`, and with it the US count rows
(「미국 종목 수」, 「미국 종목 수 변화」: they count `pxc` rows from `bar`) and 「미국 필수 종목 d1」 could stop a publish that `main` lets
through. That makes a publish-stopping check bite sooner, so it waits for Jack (branch `claude/us-d1-gap-ages`, unmerged). What stays
on Yahoo's own series as well: `usPxDate`, beta, `usVol` and c1w/`usWkFrom`. If the restored day is the last US session before the current week, the gate's c1w row (경고만) adds 「usWkFrom … ≠
지수 일봉(idxHist SP500)으로 본 …」: no stock has a close on that day either, so `usWkFrom` stays on the session before it, which is the
closest real close there is. That row is warning-only and can't fail the publish. Moving `usWkFrom` to the restored day instead would
blank c1w for every blanked stock, so it was left on Yahoo's series on purpose. On 12-24 the restored day (12-22) is inside the week, so
that warning does not appear.

**Gate row 「미국 그 전 거래일 종가 (usSrc.d1Prev · idxGap · 경고만)」** (`check_us_d1_prev`, warning only, never fails, also when its own
check crashes): PASS 「없음 (…)」 on a normal day; WARN 「확인하지 못함 — …」 when the holiday table can't name the US trading day before
`usPxDate` (unreadable, or not covering it), because the run then could not check for a blank; on such a day WARN with P, the counts, 「그 전 거래일 종가를 확인하지 못해 예전 방식(여러 날
변화) 그대로: n — names」 (all names in the run summary), the previous publish and the rows put back, plus 「그런데 …」 when the record's day
is not `usPxDate` or a row put back is not in `idxHist.SP500` with that value, or 「모양이 잘못됨」 for a malformed record. When the run
crashed while building the day-before context (`us_d1_prev_ctx`), re-marking carried stocks (`us_d1_prev_carry`) or the record itself, it
logs loudly and writes `{v, d, err}` instead of the record (`pub_err` text); the row then WARNs 「확인하지 못함 — 파이프라인이 그 전 거래일
단계에서 멈춤 (…)」, never the PASS text. The stocks' d1 are already set by then (a crash in the context leaves every one on `main`'s
behaviour) and the run goes on. A same-day re-run doesn't use such a record: every stock Yahoo blanked P for gets the old number (code
`prev`) and is named.

**Limits.** The fill needs the previous publish to be on P. When the blank shows up only after a publish already moved to D with the old
two-day numbers (as on 12-24), the next run cannot repair D: every blanked stock keeps the old multi-day d1 (code `prev`), the files are
what `main`'s code made, and the warning row names them. The next US day (P = a day Yahoo has) publishes normally. The 12-22 row can come
back to `idxHist.SP500` only from a publish that still has it. The live publish of 12-24 (9a32648b) has no 12-22 row, so unless Yahoo
refills that day, `idxHist.SP500` keeps the hole: the 「휴장일 표」 row warns 「US 2026-12-22 봉 없음·표에 없음」 for about 90 days
(`HOL_CHECK_DAYS`). Ages of last confirmed closes don't count 12-22 either way (no restored row there, and a restored day is not counted).
- A same-day re-run after a clean first run (no `usSrc.d1Prev`): a stock Yahoo has blanked since gets the old multi-day d1 (code `prev`),
  replacing the first run's one-day d1, exactly as `main` would, and is named.
- A restored S&P 500 row is put back on every run while Yahoo keeps the hole, so the warning row repeats daily while that day is in the
  download (or until a sixth hole trips `US_IDX_GAP_MAX` and nothing is put back). A restored value is not Yahoo's, so it stays visible on
  purpose. A second hole within 5 sessions of a restored one is not put back: its 5 rows before include the restored row, which Yahoo
  lacks (`left`).
- The counts and names in `usSrc.d1Prev` cover every downloaded US ticker, including rows the run drops later (class drop, the final
  check, `newWait`), so a name there may not be on the site.
- A filled d1 divides by the previous publish's price, which is rounded to the cent: for a $2.68 stock that is up to ±0.19 point (on
  the real 12-24 data the largest difference from Yahoo's own one-day change was 0.02, VOD).

**What to do.** A fill day: nothing; check the next morning's publish has no `usSrc.d1Prev`. A warning naming stocks kept on the old
multi-day d1: their one-day change on the site is a move over several days until the next US day; check whether Yahoo has the P close
again and re-run once it does (within the DART rule). Never loosen the cross-check. Rolling back: a revert PR (the old code ignores
`usSrc.d1Prev` and `usSrc.idxGap`; the old gate has no such row).

## US stocks added by hand (EXTRA_US)

The US list is the S&P 500 (FinanceDataReader's list), Nasdaq's first 400 and `EXTRA_US` in `fetch_data.py`, every ticker in
Yahoo's form (`us_symbol`; see "US share-class tickers" below). On
2026-11-14 28 companies were added (Jack, 11-13 "Missing US stocks"; `EXTRA_US_ADDED`): BTI, ADC, NNN (Jack's names); MAIN,
WPC, STAG, EPR, OHI, ENB, BCE, TD, RY (widely held dividend stocks outside both lists); SHEL, BP, UL, TM, SONY, AZN, HSBC,
SAP, NVS, RIO, BHP, TTE, DEO, BUD, SAN, GSK (foreign companies listed in New York). SEIBro's ranking of Korean investors'
US holdings could not be read here (its page fills the table through the site's own internal calls; its open API needs a
key and was not reachable), so the list follows Jack's fallback. Left out on purpose: BNS (Yahoo's short name is "Bank Nova
Scotia Halifax Pfd 3", which the preferred-share rule drops), EPD and ET (publicly traded partnerships: a non-US seller
has 10% of the sale proceeds withheld, and several Korean brokers restricted buying them in 2023).

**To add a US stock** (one small PR):
1. `EXTRA_US_ADDED` (or `EXTRA_US`), and `US_NOT_ETF` or `US_ETFS` (the run refuses to start if a ticker has no ETF decision).
2. A foreign company (ADR or foreign ordinary share): nothing to add since #PR — the daily rule finds it (statement currency,
   or headquarters outside the US for a company outside the S&P 500; see "Which companies count as foreign" below). Check its
   Yahoo `country` once. `US_FOREIGN` stays the 21 of #126 (a floor, and pinned by a test).
3. The gate's own copy in `validate_data.py`: `US_ADDED_SET` (or `US_ETF_SET`). The tests check that the two files agree.
4. Its splits since 2016: read Yahoo's split column once (yfinance `download(..., start="2016-01-01", actions=True)`), keep
   only clean ratios, check each against the company's own announcement, and add the rows and the ticker to
   `data/us_splits_seed_more.csv` and its codes file (never to the first seed). Otherwise the daily run reads the history
   itself, 20 stocks a run, and warns (`gap`) until it is done. The gate warns once ("새 줄 정수 아닌 배율") for a seed row
   whose ratio is not a whole number or its inverse (GSK 4:5 on the first publish after 2026-11-14).
5. Check Yahoo's names (`shortName`, `longName`) against the preferred-share rule (`us_preferred_reason`), and its
   industry against `data/industry_us.csv` (an industry not in the table means no 업종 group; the run log names it).
6. Since #169 (Jack, 2026-11-22) a newly added stock joins on the first run where Yahoo has its close for the US date: until
   then it waits (`usSrc.newWait`) and `usExtraMissing` gives "새로 들어온 종목 · 확인된 종가를 기다려요 (…)", so the gate row
   below warns ("US stocks at their last confirmed close", "New tickers wait for a confirmed close").

**Gate row "손으로 더한 미국 종목 (EXTRA_US): 목록에 있거나 빠진 이유".** Every `EXTRA_US` stock must be in the day's
data, or named in `data.json` `usExtraMissing` with the reason the run left it out (Yahoo gave no prices, less than 60
days of prices, a broken bar, a preferred share, a Korean company's US listing, since #169 a new stock waiting for its first
confirmed close; if the run cannot tell, the reason says so and asks for a check). A named stock warns, with its reason.
Since #162 (Jack, 2026-11-21: "Yes, warn.", under his 11-20 rule "one stock missing from a source never holds the publish",
the same as BF-B in #149), a stock that is neither in the list nor in the record also only warns, named in the row ("이유 없이
빠짐 n: …"), the gate log ("!! 경고 …" and the "!! 손으로 더한 미국 종목 중 오늘 없는 종목" list, "BTI: 이유 없음") and the run summary. A stock
Yahoo doesn't send always had a reason, so this case means our own code lost the stock after the US list was built (no code
does today); the limit below is Jack's standing rule for checks on our own processing (section above). The publish still
fails, as before, when (1) more than 5 such stocks are missing with no reason (`US_EXTRA_QUIET_MAX`; the run writes a reason
for every stock it leaves out, so that many means the pipeline's list no longer matches the gate's own list `US_EXTRA_SET`,
or the record broke, not one stock missing. History, the 27 data-branch publishes 11-06 to 11-20 KST: the 11 with the record
(from 11-14) had 0 of 67 missing; the 16 before had all 39 stocks of the list as it was then; so N = max(5, 3 × 0) = 5,
Jack's default. The 16 older files lack the 28 added on 11-14, the kind of list mismatch this catches), (2) a stock's row is
in the list without a price and the record gives no reason (the app would show it without a price), or data.json has a row
for that ticker that is not a US stock row (`cls` not `us`, or `fund`: a wrong row, not a missing one), or (3) the record
names the stock but its reason is not text (null, empty, a number: a broken record). Stocks named with a reason never fail,
however many. A file without the record (or whose record is not an object) warns on a publish and is skipped by the site
checks (deploy, watchdog), which only warn on everything above, so code that adds a stock can go live before the next
publish brings it in.

**Gate row "미국 상장 외국 회사: 회사 합계와 맞춘 PER·PBR·배당수익률만".** For the foreign companies in the US list that
report in dollars (no `fcur`; the others are blanked by the currency rule, #114), the run compares Yahoo's per-share
numbers with company totals (`us_foreign_cuts`): PER with market cap ÷ net income to common (within 10%), PBR with
(market cap ÷ net income) × ROE (within 1.35×: narrower than √2, so a 2× ADR mistake never stays inside it; the largest
gap for a correct PBR on 2026-11-14 was BHP's 1.24×, ROE uses average equity), and the dividend yield with the dividends actually
paid in the last 350 days (Yahoo's dividend records, per ADR, in dollars) ÷ today's close (within 10%). Anything that
does not match, or cannot be compared (no net income, no ROE, no dividend records, or Yahoo did not confirm that the
statements are in dollars: then all three are blanked), is blanked and listed in
`data.json` `usForeign.cut` with the numbers, and the stock carries `fgnCut` (`{per | pbr | dy: "mismatch" | "currency"}`);
the run log prints one line per blank. On 2026-11-14 (local run): BP PER
and PBR (Yahoo PBR 7.62 is the ADR price over one ordinary share's book value; an ADR is 6 shares), HSBC PBR (7.07) and
yield (Yahoo's 2.23% leaves out the larger fourth dividend; paid in the last year: 4.18%), Diageo PBR (93.64), AB InBev
PBR (no ROE) and yield, BHP yield (Yahoo annualises the last half-year dividend: 4.98% vs 4.33% paid), AstraZeneca and
TotalEnergies yield (Yahoo's dividend records miss a payment, so the check cannot confirm a correct 1.74% / 4.38%; they
come back when Yahoo's records are complete). Shell, Novartis and Rio Tinto show all three. The row fails if a blanked
number is back (pbr also blanks the 가치 score `vz`), if a foreign company's numbers were published unchecked, if a
blanked number has no `fgnCut` mark on its stock (the app would say "자료가 없어요" instead of the reason), if a mark has
no matching `usForeign.cut` row, or if a file carries marks without the `usForeign` record. 2.0 shows each
blanked number as "–" under its label with Jack's line "자료의 숫자가 회사 전체 재무제표와 맞지 않아서 비워 두었어요." (Jack,
2026-11-14) right under it, in the same places as the currency line (#114): the 가치 and 배당 tiles of 요약, 내 기준과 맞는 정도
(card and sheet), the 가치 tab, 가치 자세히 and the 배당 tab. A number blanked because the statement currency was not
confirmed gets the same line (the currency line needs a currency name). **On a day the check itself stops** (run log "!! 미국
상장 외국 회사 검사가 멈췄어요"), the companies it had already finished keep their blanks and their line; every remaining
foreign company that reports in dollars (since #PR the whole `usForeign.set` without `fcur`: 40 on 2026-11-14, the 21 included)
has PER, PBR and 배당수익률 blanked unchecked, each marked `stopped`, and 2.0 shows "–" with Jack's line "오늘은 이 숫자를 확인하지
못해서 비워 두었어요." (`co.fgnStopped`, Jack 2026-11-15) in the same places — no longer "자료가 없어요". The gate row warns that day
(naming the companies; it never holds the publish). The next run checks again. A file from before #PR has no marks on such a day
(the gate reads it as before). The old app shows "–" for these, as for the currency case.

**Recently split US companies (since #188, 2026-11-24; SNDK).** After its 8:1 split on 2026-11-20, Yahoo's trailing EPS for Sandisk
read 923.70 a share and the 11-24 publish showed PER 0.1. That EPS is about 54 times the company's own figure (net income 19.42십억 달러
÷ 1.138십억 shares ≈ 17.06 a share; about 136 even before the split), not off by the split ratio; market cap ÷ net income is 5.14.
The run now puts every US company with a split dated from 30 days before `usPxDate` up to the run day (KST) through the foreign
companies' comparison (`us_split_step` → `us_split_check` in `fetch_data.py`, right after the foreign check and after #176's rescale):
the split list comes from the same sources as the published `splits` (today's download, the previous publish's `splits`,
`SPLIT_OVERRIDES`), the comparison is `us_foreign_cuts` with the same kinds and switch, and the inputs are the same cached Yahoo details
(`us-info-v1`, refreshed every 3 days) and the download's dividend column: **no extra Yahoo requests**. **The band is the split's size,
not the foreign band** (#188 review 1): a number is cut only when it is off by more than max(1.5, √ratio), applied to PER, PBR and the
yield alike (`us_split_check_band`, the same function as #176's gate row, `validate_data.us_split_band`; 8:1 → 2.83×, 2:1 → 1.5×, 1:10
→ 3.16×). The foreign bands (1.10 · 1.35 · 1.10) blank correct numbers on ordinary US companies: NVDA's PBR is 1.39× off because ROE uses
average equity, APH's forward yield is 1.19× its trailing dividends after a raise, Up-C companies like IBKR fail all three. The foreign
check keeps its own bands. Still possible false positives, which fail safe (blank plus the approved line): a split company whose
forward yield is at least 1.5× its trailing dividends, an Up-C structure, and a company with no PER or ROE (its PBR is blanked as
can't-compare, then held after the 30 days until it can be compared and agrees). Foreign companies (already checked), `fcur` companies (already blank) and ETFs/funds (no company totals)
are skipped by name. A number that agrees stays; one that does not, or cannot be compared, is blanked with the same kind (`mismatch`,
`currency`, `norecord`, `nocompare-own`, `stopped` if the check crashes), and 2.0 shows an approved line under it: `co.fgnCut` for
`mismatch`, `co.fgnNoCmp` ("회사 전체 숫자와 비교할 수 없어서 …") for `nocompare-own` **and, on a split company, for `currency` and
`norecord`** (nothing was compared, so "…맞지 않아서" would be untrue; a foreign company keeps its lines), `co.fgnStopped` for `stopped`
(in the 가치 tab and 가치 자세히 for PER; PBR and yield also in 한눈에, 비교 and 내 기준). `co.fgnNoCmp` under `norecord` (and a yield under
`currency`) is truer than "…맞지 않아서" but not literal: what is missing there is the dividend record or the price, not company totals.
**After 30 days (the hold, #188 review 2 S1)**, every field blanked in the previous publish (`splCut`, any kind) and every field in the
previous `usSplitChk.held` stays checked (`held` {ticker: {d split date, f fields, since first held day}}, with its last split's band).
A held field is released only when a run actually compared it and it agreed; can't-compare, a stopped check, a crashed step (the
guard blanks held stocks too), a missing value or missing details keep it held and blank, with the approved line for that kind. The
next run after the release stops checking the stock. **Permanent holds:** a company whose per-share numbers structurally disagree with
its totals (an Up-C like IBKR, PER 29.2 against market cap ÷ net income 110.7; in the 11-24 file 22 of 581 US companies are beyond
1.5× on PBR ↔ PER × ROE) stays blanked after a split until they agree, which may be never. The line stays true, and the gate row warns
every day while anything is held, naming each stock, its fields and since when. If a held stock is truly fine, a person decides (there
is no switch for it yet; ask Jack). The mark is the
stock's `splCut` (same shape as `fgnCut`), not `fgnCut`, because the gate row above fails `fgnCut` on any stock outside the foreign set
and that row stays as it is; `src/v2/fcur.js` reads both marks. Record: `data.json usSplitChk` (`days`, `recent` {ticker: split date},
`held` {ticker: {d, f, since}}, `band` {ticker: band}, `checked`, `cut`, `kind`, `kept`, `nocmp`, `skip` {foreign, fcur, etf}, `srcErr`,
`holdErr`, `bandErr`, `err`). Reason text never carries nan/None/null/undefined (written "없음"). Run log: `· 최근 30일 안에 분할한 미국
종목 … (… 폭 2.83배)`, `!! 30일이 지났지만 … 이어서 봐요` when a stock is held, and `!! 최근 30일 안에 분할한 미국 회사의 주당 숫자 … PER 비움
N곳 (…)` with one line per blank and its band. If the step itself crashes, `fetch_us` carries on (`us_split_guard`): a loud `!!` line,
and the recent-split companies from the previous publish's `splits` and the fixed table, and the held stocks, are blanked unchecked
(`stopped`). If the recent-split list can't be worked out, the held stocks are still checked. Reason text also goes through #178's last
cleaning pass (`usSplitChk` is in `PUB_SWEEP_KEYS`). Gate row
`미국 분할 뒤 주당 숫자: 회사 합계와 맞춤 (splCut · 경고만)` (`check_us_split_cut`) only ever warns: any held stock (named with its fields,
since when and for how many days), unchecked numbers of a recently split or held company, a blanked or held number back, a blank
without a mark or a mark without a `cut` row, a mark on a foreign / `fcur` / ETF stock or outside `recent` and `held`, a wrong kind, a
bad `held` / `band`, a crash, the split column unread, or `holdErr` / `bandErr`. Usually nothing to do by hand: Yahoo usually corrects
itself, the cache is re-read every 3 days and the number comes back once it agrees. A hold that lasts weeks is the structural case
above. Known limits: an
ETF that split is not checked (no company totals; 2026-11-23: SOXX PBR 0.37 after its 3:1 split, 가치 점수 100), a split smaller than
1.5:1, or a 3:2 split's full 1.5× error, leaves its error inside the band (the test is "more than"), a halved PBR after a 2:1 split
on an NVDA-like company reads 1.44× and stays, and a pre-split cached copy rescaled by price alone or by a wrong factor moves PER and market cap
together, which this comparison cannot see (#176's record `usSrc.split` and its gate row name those). The check reads the same cache
entry #176 chose, so a copy × split factor that agrees stays; Yahoo's fresh EPS that #176 accepts (SNDK 11-24, not a 1/8 pattern) is
blanked here. Rolling back: a revert PR; the old gate and app ignore `splCut` and `usSplitChk`, and the blanked number comes back with
the next publish.

**Which companies count as foreign (since #PR; Jack, 2026-11-14 Q5: "widen it").** The run finds them by a rule every day
(`us_foreign_set` in `fetch_data.py`, never a hand list), among company shares (not ETFs or funds):
1. statements not in dollars (`fcur`, #114): their PER, PBR and yield are already blank with the currency line; this check skips
   them, so they keep exactly #114's line and never get a second one;
2. outside the S&P 500, with Yahoo's headquarters country (`country`, a new field in the US info cache) not the United States
   (Puerto Rico counts as the US), or a name that says depositary shares (ADR, ADS, American Depositary — also when Yahoo's
   31-character short name cuts it to "- American D…" or "- Americ…"; a cut shorter than "- Am" is not recognised, which matters
   only when Yahoo also leaves out the country);
3. the 21 of #126 (`US_FOREIGN`) stay in as a floor: the rule finds all of them on its own, and the run log names any that only
   the floor caught ("규칙이 찾지 못해 손으로 정한 목록(US_FOREIGN)으로 넣은 곳" — Yahoo left out the country).

S&P 500 companies are never foreign here, wherever their headquarters: S&P admits only US companies (they file 10-K reports
with dollar statements, and the shares that trade are their ordinary shares, not depositary receipts), so Yahoo's per-share
numbers for LIN, MDT, ACN, ETN, JCI, STX, CB, TEL, AON, WTW, ACGL, EG and the rest are on the same share as the price. Checked
against Yahoo on 2026-11-14 (23 such companies): PER within 1.00–1.09× of market cap ÷ net income (APTV 1.59×), PBR within
1.00–1.11× (STX 2.04×: tiny equity); putting them through this check would have blanked 10 correct yields (ACN, ALLE, AMCR,
AON, CB, EG, JCI, LYB, TEL, TT: Yahoo's dividend records miss a payment) plus APTV's PER and STX's PBR. The run log lists them
("S&P 500 회사라 외국 회사로 보지 않은 미국 밖 본사 N곳"). A company outside the S&P 500 whose country Yahoo did not give is not
counted as foreign (as #114 does for an unknown currency): the log names it, `usForeign.unknown` records it, the gate row
warns, and the next run asks Yahoo again. The run also re-reads, once, any cached entry of a company outside the S&P 500 that
has no country yet (about 270 on the first run after #PR; the S&P 500 companies are not re-read).

**When the S&P 500 list can't be trusted.** The run trusts the S&P 500 list only when it overlaps today's priced US list by at
least 400 tickers and has at most 550 (`US_SP500_MIN`, `US_SP500_MAX` in `validate_data.py`; 503 listed, 500 in our list on
2026-11-14). If FinanceDataReader fails, or renames the
symbol column so names come back instead of tickers, the overlap drops and the run does **not** apply the country rule that day:
it checks only the 21, the non-dollar companies and the companies in yesterday's published `usForeign.set` (basis `prev`), and
logs "!! S&P 500 목록을 쓸 수 없어요 …". `usForeign.sp500` records `{n, inList, ok}`; the gate row warns that day (never holds the
publish) and fails only if the record contradicts itself (ok with an overlap under 400 or a list over 550, basis `country`/`adr` on a day the list
was not trusted, `prev` on a day it was). Nothing to fix by hand: the next run reads the list again. If it repeats for days, look at
the FinanceDataReader S&P 500 listing (its columns). The same fallback (21 · non-dollar · yesterday's set, basis `error`) is used
if the rule itself crashes ("!! 미국 상장 외국 회사를 찾다가 멈췄어요"); it never widens to every company outside the S&P 500.

**Kinds of blank, and Jack's open question (the one switch).** Each blanked number carries its kind in `fgnCut` and in
`usForeign.kind`:
- `mismatch`: compared, and Yahoo's number disagreed (also a PER that Yahoo shows positive while net income is 0 or below);
- `currency`: statements not confirmed in dollars (#126) — all three blank, whatever the switch (a mixed-currency PBR is the
  TSMC 78.88 case);
- `norecord`: a yield whose dividend record or price the run could not read — blank whatever the switch. This is our own data
  missing, not the company: the gate row **warns** with the count and names ("배당 기록 · 가격을 읽지 못해 비운 배당수익률 N곳"). One or
  two names: nothing to do. Many (a whole day's download without its Dividends column blanks about 40 yields): look at the run log
  around the price download and tell Jack if it repeats;
- `nocompare`: a PER or PBR the company's own figures cannot check (a loss, or Yahoo gives no ROE) — Yahoo's number may well be
  right. On 2026-11-14 these are six PBRs: Alkermes 4.24, IREN 1.45, Roivant 7.12 and INNIO 32.31 (they look right), Bending Spoons
  19.62 (looks wrong: two share classes) and AB InBev 10.71 (unknown).

Jack's 11-13 rule blanks a number when there is nothing to compare it with, and that stays. Jack chose the line under those
blanks on 2026-11-15 (Q8): "회사 전체 숫자와 비교할 수 없어서 이 숫자는 비워 두었어요." (`co.fgnNoCmp`). The switch is
`US_FGN_NOCMP` in `validate_data.py`, now `"own"`; the pipeline and the gate follow it, and the app follows the kind the pipeline
wrote into the data:
- `"own"` (now, since #PR, Jack 2026-11-15): blank, kind `nocompare-own`; the app shows `co.fgnNoCmp` for those numbers only (a
  plain "–" if that copy key were missing — a test asks for it whenever the switch is `"own"`). After any own → line flip, keep the
  copy key until a `"line"` run has published: until then the live file still carries `nocompare-own`;
- `"line"` (= #126): blank, kind `nocompare`, the approved line "자료의 숫자가 회사 전체 재무제표와 맞지 않아서 비워 두었어요.";
- `"keep"`: don't blank — Yahoo's number shows, no mark; `usForeign.kept` lists those numbers. This loosens Jack's 11-13 rule for
  PER and PBR.
Changing the switch is a safety-rule change: its own PR, with Jack's yes. The gate fails a mark whose kind does not match its reason
(e.g. `mismatch` on a number that was never compared, or a yield without a dividend record marked anything but `norecord`), a
`usForeign.kind` that differs from the marks, `kept` rows under another switch or for a yield, a `nocmp` that isn't one of the three
values, or (when publishing) a file written under a different switch than the gate's; the site check (`--live`) reads each file
under its own switch.

**Rolling back #PR** is a revert PR **plus a data run**: the gate before #PR does not know the `nocompare` kind or marks on
companies outside the 21, so the reverted code's deploy check and site check fail on today's published file until a data run with
the reverted pipeline republishes it (Actions → 시세 데이터 갱신 → Run workflow, following the DART rule).

On 2026-11-14 (local run on real Yahoo data): 78 foreign companies — 38 with non-dollar statements (unchanged), 40 by
headquarters country (the 21's ten dollar reporters plus 30 more). Of the 30, 12 lose numbers: PER for BSP, GRAB, ICLR, NBIS, TRI
and WSE (Yahoo's EPS does not match the company's net income: e.g. NBIS 90.5 vs 272.6), PBR for CRDO and NBIS (outside 1.35×:
fast-growing equity, so ROE on average equity runs ahead) and for ALKS, BSP, INIO, IREN and ROIV (nothing to compare: loss or no
ROE), and the yield for TIGO and TRI (special dividends in the last year). SHOP, ARM, ARGX, CHKP, GMAB, LOGI, MELI and the
other 11 keep their numbers. Some of the 30 file US-style 10-K reports although headquartered abroad (e.g. ALKS, JAZZ, CRDO, ROIV,
LOGI, MELI); the rule cannot tell them from foreign filers without a filing-type source, so they are checked too (Jack, 2026-11-15: keep checking them) (their correct
numbers stay; ALKS, CRDO, IREN and ROIV lose their PBR). The record `data.json` `usForeign.set` lists every foreign company with
`[country, statement currency, basis]` (basis `fcur`, `country`, `adr`, `floor`, `prev` (yesterday's set, on a day the S&P 500
list was not trusted), or `error` when the run stopped while looking at that stock or the whole rule: then it is checked). The gate row now also fails if a company in `set` (no `fcur`) has numbers that were not checked,
if a mark sits on a stock outside `set` and the 21, if `set` has a bad shape or a basis that contradicts the record (`fcur`
without a currency on the stock, `country` with no country or the US, `floor` outside the 21), or if a listed company of the 21
or with `fcur` is missing from `set`: all of these are our own bookkeeping, never the market. It warns (never holds the publish)
for `unknown`, for basis `error`, for a day the S&P 500 list was not trusted, and if TSM, ASML, BABA, NVO or SHOP is listed but not
in `set`. A file without `set` (before
#PR) is read as before: the 21 only.

BHP and Rio Tinto had no 업종 group until #266 (Yahoo's "Other Industrial Metals & Mining" was not in `data/industry_us.csv`;
Jack, 2026-11-14: keep it that way). Jack's 12-16 answers (H, the 12-16 update's question H4 "map the 5 Yahoo industries 뱁새
doesn't know yet") map it to `metals` 철강·금속 (iron ore, copper, aluminium miners: the umbrella of 철강 + 비철금속), with "Broadcasting"
→ `entertainment` (NXST, beside FOX · FOXA · SKYD · DIS · SIRI, which Yahoo files under Entertainment; #266 review S1), "Mortgage
Finance" → `finance` (RKT; KSIC 649) and SharkNinja (SN) → `appliance` by company in `data/industry_overrides.csv` (Yahoo's
"Furnishings, Fixtures & Appliances" also holds furniture makers, so that name stays unmapped and the run log names a new company
there). A company whose group still has fewer than 5 US companies after merging into its parent carries `data.json` `indSmall` (the
dropped group's id; run log "· 업종 회사가 5곳이 안 되는 미국 회사: n"), and 2.0 shows 「같은 업종 회사가 5곳이 안 돼 업종 안 순위는 매기지
않았어요.」 for it, but only when no group under the dropped one was kept in that market, so the whole family has fewer than 5
(#266 review B1; 3 companies on the 12-15 data: CRH, MLM, VMC). The others (APP · OMC · TTD beside 엔터·콘텐츠, NTES · TTWO beside
소프트웨어, DOW beside 정밀화학·소재) get no mark and are logged on their own line: "· 그룹이 빠졌지만 아래 그룹이 남아 표시하지 않은 미국 회사: n". Since 2026-12-17 (Jack's 12-17 answers, design chat item 2) each of them whose own fine group (the group the table first gave it) has fewer than 5 US companies and no kept group under it carries `data.json` `indFine` (that fine group's id; run log "· 세부 업종이 5곳이 안 되는 미국 회사: n"), and 2.0 shows 「세부 업종이 같은 미국 회사가 5곳이 안 돼 …」 in the 8-card sheet, on 가치 and on 가치 자세히 (company.js `fineGroupOf`). EPD, ET and BNS stay out (Jack, 2026-11-14). Unilever's Yahoo "split" of 2025-12-09 (×0.888)
is a real 8-for-9 share consolidation (shares and ADSs, the ADS stays one share) on the day of the Magnum Ice Cream
demerger, which Yahoo merged with the demerger adjustment; it is in `SPLIT_OVERRIDES` as 8:9 with its sources (Unilever
RNS 2025-12-08, the shareholder circular, IRS Form 8937).

## US companies not reporting in dollars: PER · PBR · yield from company totals (회사 합계, usFcurTot, since #181)

Jack, 2026-11-13: "Next, within days: bring all three back for them, all 27 PBRs included, from whole-company totals: market value
÷ equity (PBR) and ÷ net income (PER), with equity and income converted at that day's rate. That fixes currencies, share classes and
ADR ratios together. Prove it against today's correct figures before showing anything." and "0% yield only where the source clearly
shows no dividends in the last 12 months; a blank field stays hidden."

**What the daily run does (`fetch_data.us_fcur_totals_step`, inside `fetch_us`).** For every US company with `fcur` (statements not in
dollars; 38 on 2026-11-23, the "27" of 11-13 plus 11 of the 11-14 additions) except ETFs and stocks without Yahoo details:
- **Market value (USD)** = Yahoo `marketCap` rescaled to today's close, the same number as the published 시가총액 (`cap`). Yahoo's
  `marketCap` is price × `impliedSharesOutstanding`, which counts every share class in ADR units (checked 2026-11-23 for all 38:
  Novo A+B 4.41B, Baidu A+B, Ericsson A+B, Futu, Kanzhun, Li Auto, XP). No number when the price is not the US date's own close
  (`pxd` · `pxc`) or the cached details have no anchor price (`pxBad`).
- **Equity** = the latest quarterly balance sheet's *Common Stock Equity* (parent's common shareholders: without preferred shares or
  minority interests). The whole row is chosen once: *Stockholders Equity* only when the first row has no value at all, never mixed
  column by column. The last column **with a value** must be the latest reported period (within 7 days of the newest of Yahoo's
  `mostRecentQuarter` and every statement column, empty ones included) and at most 280 days before the US date; otherwise "자본이 최근
  보고 분기 것이 아님" (`eqStale`). Santander, Vodafone, Coca-Cola Europacific and Ferrovial fail this on 11-23 (Yahoo lacks their newest
  balance sheet).
- **Net income (TTM)** = the sum of the last four consecutive quarters of *Net Income Common Stockholders* ending at that latest period
  (half-year reporters: Yahoo's TTM row of that date), confirmed by a second route within 10%: Yahoo's TTM row or `netIncomeToCommon`.
  **The four-quarter sum and the TTM row usually come from the same quarters, so they are not independent** (they only catch a broken
  TTM row, as Futu's 3.80B against 11.08B HKD on 11-23). The near-independent checks are `netIncomeToCommon` and Yahoo's own PER, and
  Yahoo's figures can count continuing operations only. So the sign is also checked against Yahoo's PER: if we find a loss and Yahoo
  shows a positive PER, or a profit and Yahoo a PER of 0 or below, PER is blank with "순이익 두 길이 맞지 않음 (또는 부호가 야후 PER 과
  어긋남)" (`niUnconfirmed`, the row carries `signY`, the log and the gate row name it). A loss otherwise leaves PER blank, as for every
  other US stock (Yahoo shows no PER for a loss, so no sign check then).
- **Discontinued operations (Jack, 2026-11-27: "Sony case: PER stays blank with "자료의 숫자가 회사 전체 재무제표와 맞지 않아서 비워
  두었어요.""):** Sony's four quarters to 2026-09 include the Sony Financial spin-off (the 2025-12 quarter: −1,008.6B JPY, of which about
  −1,386B discontinued), so the total is −134B JPY (a loss), while Yahoo's `netIncomeToCommon` (+1,252B, continuing operations) and
  Yahoo's PER leave it out; Sony's own 20-F for the year to 2026-03 shows the same split (EPS −54.70 JPY for the whole company, +172.51
  from continuing operations). Unilever's TTM row (9.27B EUR) includes the Magnum demerger; `netIncomeToCommon` (5.60B) does not (20-F
  2025: EPS 4.33 total, 2.60 continuing). Every PER blanked as `niUnconfirmed` (the two profit figures disagree, by sign or by more than
  10%) carries the stock mark `fcurNi` when the switch is on, and 2.0 shows that PER "–" with Jack's line (`co.fcurNi`, the same sentence
  as `co.fgnCut`) instead of the currency line.
- **Rate** = Yahoo `{currency}=X` hourly bar: the last bar of the US date that started at or after 12:00 and ended by 16:00 New York time
  (the moment of the stock's close; a bar that has not ended is never used). It is checked against the Bank of Korea's ECOS daily rate
  per US dollar (table 731Y002; CNY through 731Y001 원/달러 ÷ 원/위안) within 2%. **An ECOS row dated d is that Seoul morning's rate,
  i.e. the previous New York close**, so the check uses the first ECOS row *after* the US date (the Korean morning after that New York
  close, up to 4 days later) and, when it is not there yet (usually at the 06:40 publish), the row of the US date or the latest up to
  4 days before. Otherwise that currency's PER and PBR stay blank ("환율을 두 출처로 확인하지 못함"). On 11-20 (checked against the 11-23
  row) the rates agree within 0.1–0.4% (JPY 158.499 ↔ 158.645, KZT 455.33 ↔ 455.705); against the same-dated row JPY was 0.70% and KZT
  1.27% apart. Yahoo's *daily* KZT bar was 3.3% off and is not used. US early closes (13:00: the Friday after Thanksgiving, Christmas
  Eve, some July 3rds) are not in `data/market_holidays.csv`; on a date that may be one (`us_half_day_maybe`), the rate is the last bar
  that ended by 13:00 New York (since 2026-11-28; 11-27 was such a day) and the log says so (`usFcurTot.halfDay`).
- **PER** = market value ÷ (net income ÷ rate), kept for 0 < PER < 500; **PBR** = market value ÷ (equity ÷ rate), kept for
  0.005 ≤ PBR < 100 (the same ranges as other US stocks). Since review round 2 (2026-11-28) the ranges are also checked on the published,
  rounded value with the gate's own constants (`validate_data.US_FCUR_TOT_PER_MAX` · `US_FCUR_TOT_PBR_RANGE` · `US_FCUR_TOT_DY_MAX`, a
  yield under 30%, imported by the pipeline): PER 499.96 rounds to 500.0 and PBR 99.996 to 100.0, so they are blank as "범위 밖"
  (`range`) instead of being marked and failing the publish; so is a confirmed yield of 30% or more, or one that rounds to 0.00.
- **Yield**: dividends actually paid (Yahoo's dividend record: per ADR, in dollars, gross) over the last year ÷ today's close confirm
  Yahoo's own `dividendYield` (÷ the price ratio, like `apply_us_info`), and **the published yield is Yahoo's** (since the switch-on
  PR, 2026-11-27: the same figure as every other US stock and the foreign-company check, so the approved lines "야후 파이낸스 기준" and
  "야후 파이낸스의 배당수익률로 계산했어요." stay true; it is dollars ÷ dollars, so it takes no converted-number line). The run reads the
  payment rhythm from the last five gaps (quarterly 60–120 days, half-yearly 121–245, yearly 300–430) and adds the last 4 / 2 / 1
  payments; blank when the gaps are uneven (a payment missing from Yahoo's record: Royal Bank and TD miss one, Kaspi several), the
  next payment is overdue, or the two differ by more than 10%. 0% only by #114's rule (`us_no_dividend_12m`).

**Statements, load and time.** Yahoo (yfinance 1.7) hides a failed statement request and returns an empty table, so an empty table counts
as a failed fetch (`err` "empty"), except a half-year reporter's empty quarterly income table (balance-sheet columns half a year apart:
BAT, Coca-Cola Europacific, Unilever, Vodafone). Failed tables are asked once more after 20 s; a table that still fails makes that number
blank with "재무제표를 받지 못함" (`stmt`), never "자본 없음" or "순이익 없음", and the log prints "!! 달러 아닌 재무제표 회사의 재무제표 표를
다 받지 못한 곳 …" with each table and reason. Statements are cached next to the US info cache (`.dart-cache/us-fcur-stmt-v1.json.gz`,
or `US_FCUR_STMT_CACHE`) and fetched again every 3 days or as soon as Yahoo's `mostRecentQuarter` changes; on a day they can't be fetched,
a cached copy up to 14 days old is used (a newer quarter then shows as stale, blank). Requests per publish: before this cache, 114
statement requests (38 × 3) every run; now 114 on the first run and every third day (or one company's 3 after a new quarter), 0 on the
days between; plus about 12 hourly-FX and 13 ECOS requests. ECOS gets 2 tries per currency and, after its first failure in a run, is not
asked again (those rates stay unconfirmed). The whole step stops at 180 s (like #172), leaving what is left blank with "시간 한도"
(`time`), logged and recorded in `usFcurTot.src.limit`. The log line "재무제표: 보관본 n · 오늘 받음 n · … — 야후 요청 재무제표 n · 환율 봉 n ·
ECOS n · s초" shows it every run. Local runs on 11-23: 38.8 s with an empty cache, 14.3 s with it.

**The step checks itself with the gate's rule (review round 3, 2026-11-28).** After marking, the step passes exactly what it will
publish (the stock row, the record row, the file's `usPxDate` and the file's rounded won rate) to the gate's own `us_fcur_tot_ok`
(`on=True`); any number it would refuse goes back to what #114 left (blank), leaves the record row, and gets the reason
"실을 숫자를 관문의 확인(us_fcur_tot_ok)이 받지 않음" (`selfChk`), logged loudly with the count. Before, a very small company (market
value under about $140M with a PER near the edge) could be marked from unrounded inputs and fail the gate (the reviewer's fuzz: 158 of 120,000 runs; 0 after the fix).

**Error texts.** Exception messages written into the record (`rows[t].err`, the step's `err`, a currency's `fx[c].why` when ECOS fails)
go through `pub_err` (keys hidden, the gate's banned words "nan · None · null · undefined" written as "빈 값", the original in the log),
and `usFcurTot` is in `PUB_SWEEP_KEYS`, so the last sweep before writing covers it too. Before review round 3 one "KeyError: None of …"
in the record would have failed the gate's 글자 row and stopped everyone's publish, switch off or on.

Everything goes into data.json `usFcurTot` (rows with the inputs, results, Yahoo's own numbers `y`, `signY`, and a reason for every blank;
`n`; `src`; `halfDay`) and the log ("· 달러 아닌 재무제표 38곳: PER n / PBR n / 배당 n 되살림 (배당 0% 그대로 m), 빈 칸 k (reasons with
counts)", then the statement line, the rates and one line per company). `units.usFcurTot`, `units.fcurTot` and `units.fcurNi` describe the fields. A crash
in the step leaves every stock as it was and writes `usFcurTot.err`.

**The switch (`validate_data.US_FCUR_TOT_ON`, `True` since 2026-12-03).** Jack said yes to the switch-on on 2026-11-27 ("#181: yes")
and approved the converted line on 2026-12-03 (answer 6), so the switch and the line went on together. What is on:
- **Pipeline:** with the switch on, the checked numbers go on the stocks (`per` · `pbr` · `dy`; `fcurTot` lists which; the 가치 score
  `vz` then comes from that PBR like any US stock's), and a PER blanked because the two profit figures disagree gets `fcurNi`. A crash
  in the step takes all of it back off. `apply_us_info` clears both marks.
- **Gate:** the #114 row "미국 재무제표 통화가 달러가 아닌 회사: PER·PBR·배당수익률·가치 점수 빈 칸" (`check_us_fcur`) accepts, only while
  the gate's switch is on, a number on an `fcur` stock that is exactly the `usFcurTot` record's (`us_fcur_tot_ok`: the record is on and
  has no `err`, the company's row has the same close as the stock, the stock's `fcurTot` names the field, the values are equal and above
  0, the row has no reason for that field), plus `vz` when the PBR was accepted. Since review round 1 (2026-11-28, stricter only) it also
  needs: the record's date `d` = the file's `usPxDate`; no `pxd` / `pxc` on the stock; not an ETF or fund; a three-letter `fcur`
  equal to the row's `cur`; real numbers only (no text, bool or infinity); a yield under 30%; a `vz` of 0–100; and, **for a PER or PBR
  mark only** (review round 2, 2026-11-28): a known `fcur` (not `XXX`), the record's rate for that currency = the row's `fx`, the row's
  market value at the file's `fx` equal to the stock's `cap` within 0.5% (this catches a missing split factor), and PER under 500 and
  PBR 0.005–100 recomputed from `mc`, `ni`, `eq` and `fx` within rounding. The yield is Yahoo's dollar figure confirmed by the
  dividends paid and uses none of rate, market value or `cap`: on a day without a confirmed rate (ECOS down, no Yahoo FX bar, no
  statements for a currency's only company, a currency outside ECOS's table or unreadable), or with `mc` missing or not matching `cap`,
  the step blanks PER and PBR with that reason and still puts the yield back, and the row accepts it (before round 2 such a day failed
  the whole publish). The yield keeps every other check, so it is no looser than before round 1. Anything else fails as before, and
  with the switch off the row is exactly #114's (20,000 and 40,000 fuzzed stock lists give the same rows as `main`). The warning-only
  row below also names marks that don't match the record.
- **2.0:** each of PER, PBR and the yield on its own (`src/v2/fcur.js` `fcurBlankOf`): a converted PER or PBR shows as usual with the
  converted line (`co.fcurTot`) once per section, in the places of the currency line (요약's 가치 칸, 내 기준과 맞는 정도 card and sheet,
  가치 tab, 가치 자세히, 두 종목 비교's PBR cell, 관심 종목's PBR condition and, since review round 1, 종목 고르기's 근거 and 홈 · 오늘 볼 것's 관심 종목 rows); Sony's PER "–" with `co.fcurNi`; any other blank keeps "–"
  with #114's currency line. The yield takes no line (Yahoo's dollars ÷ dollars). Lists (종목 순위, 주의할 점) show the numbers without a
  line: a list row leaves its reason line to the company page, and the only line a list carries is the one for stocks priced at an
  earlier close (`rank.jsx` `OwnCloseNote`). These lists went to Jack with the `co.fcurTot` question; the answer relayed on 12-03
  (answer 6) gives the line's words only, so the lists stay as built, without a line.
- **예전 뱁새:** shows these companies as #114 left them ("–"), whatever the data says (`src/repair.js` `fcurTotStrip` at load): it has
  no place for the converted line.
- **Splits (review round 1 of the switch-on, 2026-11-28, blocker B1):** when `fetch_us` keeps a details entry taken before a split
  (#176), it multiplies it by the split factor (`sp_k`) for 시가총액. The totals step now gets the same factor (`split=`), so its market
  value matches `cap`; before the fix a 4:1 split left TSMC at a quarter of its market value (PER 21.6 → 5.4) with every check passing.
  A company whose split ratio is unknown is blank as "분할 배율을 확인하지 못함" (`split`): its split judgement stopped (`sp_bad`), or
  (review round 2, S2) #176 asked Yahoo again for its details and did not get them (`sp_left`), or the split record could not be read
  that run and its details entry is not today's (`sp_map` None), or (review round 3, S1) today's download has no split column for it
  and its details entry is not today's (`sp_nocol`), or Yahoo wrote a split event the run did not take (an unclean ratio `spin`, an odd
  ratio `bad`, a date after today `future`) after the details entry's anchor day, unless `SPLIT_OVERRIDES` decides that event (Unilever
  2025-12-09 8:9 is such an override; a 3:2 or 8:9 is inside #176's 2× re-ask band, so it would otherwise count as 1 until the details
  are fetched again). In those cases `cap` is off by the same ratio, so the `cap` check
  can't catch it. `fetch_us` logs the count every time there is one ("!! 분할 배율을 모르는 미국 종목 오늘 n곳 (…) … 그중 달러 아닌
  재무제표 회사 m곳은 … 비워요 (split)"); other US stocks keep #176's behaviour (price ratio only). Any company whose market value
  does not match its `cap` at the day's won rate (0.5%) is blank as "시가총액이 종목의 시가총액(cap)과 맞지 않음" (`cap`). #188's split check
  and its stopped path skip `fcur` companies (`us_split_skip` "fcur"); both split gate rows skip them too, and a stray `splCut` on an
  `fcur` stock is never read by the app (`tests/test_us_fcur_totals.py`, `tests/test_us_fcur_tot_app.py`).
- **The line and the switch (on since 2026-12-03):** Jack's words, verbatim: "재무제표가 {통화} 기준이라 {날짜} 환율을 적용해 미국
  달러로 바꿔 계산했어요." ("미국 달러", so it can't be confused with 대만·홍콩·캐나다 달러). In `src/copy/v2.js` it is `co.fcurTot` =
  "재무제표가 {currency} 기준이라 {md} 환율을 적용해 미국 달러로 바꿔 계산했어요." ({currency} = the currency's Korean name `co.curName`,
  {md} = the US close date of the price and the rate), recorded in `docs/tasks/v18.3-approved-in-chat.md`; for example "재무제표가 대만
  달러 기준이라 12월 2일 환율을 적용해 미국 달러로 바꿔 계산했어요." `US_FCUR_TOT_ON = True`. The two go together: a converted number
  without the line would break the say-why rule, so `tests/test_us_fcur_tot_app.py` (`test_the_switch_and_the_line_go_together`) and
  `tests/test_us_fcur_totals.py` (`test_shipped_switch_is_on_and_shared`) fail unless both are on and the line is exactly Jack's. 2.0
  still drops any converted number whose line it can't say (line `null`, a currency without a Korean name, no US close date:
  `src/v2/load.js`). **To turn it off again** (Jack decides: it changes what users see): set `US_FCUR_TOT_ON = False` and `co.fcurTot`
  back to `null` in the same PR; the two shipped-state tests above change with it, listed under 안전 규칙 변경. **That PR (or a
  revert of #181) does not go live by itself:** the deploy checks the data branch's files with `validate_data.py --live` first, and
  with the switch off the #114 row FAILs on a file published with it on (the numbers are back in the fields: "남은 칸 n"), so the
  deploy stops and the watchdog's site check alarms. Users keep the switched-on build with its line meanwhile, so nothing wrong is
  shown. Never loosen the row to get past this. After merging, start a data run by hand (Actions → 시세 데이터 갱신 → Run workflow,
  `dart=cache`, outside 03:40–08:30 KST; a manual run skips the already-published check): its publish blanks the numbers again with
  the off code, and the deploy that follows passes. Only then do 2.0's screens change.
- **First publish after switching on** (the first daily run after the merge; files published before it were made by a pipeline
  without this step, so they carry no `usFcurTot` and the screens show "–" with #114's line until then):
  - the log's "· 달러 아닌 재무제표 …곳: PER n / PBR n / 배당 n 되살림 … — 스위치 켜짐: 종목 칸에 실었어요" (an in-memory run on the
    11-26 data gave 37 companies, PER 28 / PBR 30 / 배당 20) and its "재무제표:" line (first run: no statement cache, about 114
    statement requests, about 40 s; the 180 s limit must not be hit);
  - the #114 row "미국 재무제표 통화가 달러가 아닌 회사: PER·PBR·배당수익률·가치 점수 빈 칸" PASS with "… 남은 칸 0 · 회사 합계 숫자를
    실은 곳 n (usFcurTot 과 같음)" (n about 34);
  - the warning-only row "달러 아닌 재무제표 회사: 회사 합계로 계산한 PER · PBR · 배당수익률 (usFcurTot · 경고만)" WARN once, naming
    each name for the first time (the previous publish has no record to compare with: FUTU and HTHT by Yahoo's PER, SONY by its sign),
    with "스위치 켬" and no "어긋난 줄" or "스위치 기록";
  - the factor-score row PASS; every US company's 가치 score moves a little (about 30 more companies in the US ranking); #185's US
    수익성 list unchanged (it reads `qeq`, still blank for these companies).
  - On the site (2.0): TSMC (TSM) shows PER and PBR with the line on 요약, the 가치 tab and 가치 자세히; Sony's PER "–" with
    "자료의 숫자가 회사 전체 재무제표와 맞지 않아서 비워 두었어요."; the old app still "–".

**Gate row "달러 아닌 재무제표 회사: 회사 합계로 계산한 PER · PBR · 배당수익률 (usFcurTot · 경고만)".** Never fails: its call is wrapped
(`check_us_fcur_tot_safe`), so any odd record shape becomes a WARN line. It names companies in three kinds and **warns only for names
that were not in the previous publish's record** (every name stays in the row's detail): a PER more than 1.5× from Yahoo's own PER
(Yahoo's PBR is the very number #114 blanked, so it is not compared; on 11-23: Futu 8.2 vs 24.06 and H World 20.0 vs 33.8, where
stockanalysis.com agrees with the company totals, so they warn once, on the first publish); a PER blanked because its sign disagrees
with Yahoo's PER (Sony); a yield record with payments while Yahoo says no dividend and the stock keeps #114's 0%. It always warns on: a
PER or PBR whose price-free part (value ÷ close) moved more than 1.5× from the previous publish (a new quarter, a unit or share-count
change: look at the company's report); computed PER or PBR counts below half of the previous publish's (from 5 or more: statements or
rates not received that day — read the log's "재무제표:" line); the 180 s limit; rows that don't match the stock list or its price; a
broken record; a crashed step; a switch value different from the gate's. A publish without the record warns; the site checks read
older files quietly.

**Proof, 2026-11-23 (US close 11-20; re-run after review round 1).** PER and PBR from company totals against stockanalysis.com's
statements in the reporting currency and its share counts (TSMC, Novo, SAP, ASML, Toyota, JD, Ryanair, Futu, H World, BAT, Kaspi), our
close and ECOS's next-morning rate: all 11 within ±3% (largest H World +2.9% PBR, from the share count; Kaspi +0.1%, was +6.9% against
stockanalysis's own USD conversion). Company releases agree with Yahoo's totals: TSMC Q3 net income NT$763.06B, ASML Q3 €4,960.4M, Novo
nine-month net profit DKK 86,286M. Counts on that day: PER 29, PBR 33, yield 19 (and 10 clear 0%), 23 blanks (6 uneven dividend
records, 5 losses, 4 stale balance sheets, 2 unclear dividends, 2 unconfirmed income: Unilever and Sony, 1 yield mismatch, 1 negative
equity, 1 missing income, 1 stale income).

**Against the companies' own reports (2026-11-27, Jack: "Show in the PR how a sample of the 38 compares with each company's own reported
figures").** The step was run with the switch on (in memory) on the 11-27 publish (US close 11-25), and 15 companies (17 since review round 1: Futu and H World) were compared with
their SEC filings (tagged figures of the annual report: 20-F, 40-F, 10-K; Enbridge also its 2026 10-Qs), converted at the same rate:
- Yahoo's statement totals equal the companies' own: net income to common = the report's profit to owners, common equity = the report's
  equity to owners, for the same year (0% for 13 of 14; BAT −1% / +4%; Royal Bank's equity −8%: its figure includes preferred shares).
- Our method on the company's own totals for the report's year gives the report's per-share PER within 3% for 13 of 16 (Sony has no
  PER) and its PBR within 3% for 9 of 17 (Futu and H World were added in review round 1). The gaps are share counts: our market value
  uses Yahoo's current count, the report's EPS a year's weighted average and its BPS here the year-end count. Toyota −10%: its count fell
  after March 2026 (repurchases and a tender offer for its own shares, 6-Ks of 2026-10-05, 11-04 and 11-05; Yahoo 11.74B, report 13.03B).
  Alibaba +7%: Yahoo 19.9B, report 18.58B (not verified). XP −6% / −5%: Yahoo 496M, report 520M (weighted 527M; not verified). PBR only:
  SAP, GSK, BAT, Sony and Ericsson −4 to −7%: Yahoo counts fewer shares than the report's year-end figure (SAP 1,154M vs 1,229M, GSK
  4,031M vs 4,315M, BAT 2,147M vs 2,312M, Sony 5,828M vs 6,150M, Ericsson 3,238M vs 3,371M), close to their weighted averages.
- Futu and H World, where our PER is far from Yahoo's (8.7 vs 25.49; 20.3 vs 34.26): the companies' own 2025 reports give 8.5 and 20.9
  at our price and rate (Futu EPS 10.17 HKD per share, 8 per ADS; H World 1.65 CNY, 10 per ADS), so ours agree and Yahoo's PER does not
  (its source not traced).
- Enbridge files quarterly figures, so it is a true same-period check: our net income (6,307M CAD) and common equity (60,754M CAD) equal
  the company's own to the million; PER 23.6 vs 23.1 from its EPS (market value uses today's shares), PBR 2.45 vs 2.45.
- The published PER and PBR use the last four quarters and the latest balance sheet, the annual reports an earlier year, so they differ
  by the year's change (TSMC's profit up 49%: PER 23.3 vs 34.7 on 2025's EPS).
- Sony's own report shows Jack's case: EPS −54.70 JPY for the whole company, +172.51 from continuing operations; our PER stays blank.

## US share-class tickers (주식 종류 티커, since #PR)

Jack, 2026-11-15: "fix Brown-Forman B, then check every share-class ticker in the S&P 500 and NASDAQ sources (dots, missing
separators, A/B classes) and add any others missing for the same reason."

**What was wrong.** FinanceDataReader reads the S&P 500 list from Wikipedia and deletes the dot from every ticker
(`Symbol.str.replace('.', '')`): Wikipedia's `BRK.B` and `BF.B` arrive as `BRKB` and `BFB`. Yahoo has no such tickers
(2026-11-15: quote type NONE, no prices), so the run asked for them, got nothing and dropped them without a word. Brown-Forman B
was never in the US list; Berkshire B was there only because `EXTRA_US` lists `BRK-B`. The old code's dot-to-dash step never fired
(the dot was already gone). The Nasdaq list (Naver) uses Nasdaq's own tickers, where the class letter is part of the ticker
(`GOOGL`, `FWONK`, `LLYVK`): those are Yahoo's tickers too.

**The rule** (`us_symbol` in `fetch_data.py`, the one place a source ticker becomes a Yahoo ticker):
- a dot, slash, space or dash before a 1–2 letter class (`BRK.B`, `BRK/B`, `BRK B`, `BRK-B`) becomes Yahoo's dash (`BRK-B`), from any source;
- a ticker with the separator already deleted is never guessed from its last letter (`BFB` could be a real ticker). Only the
  forms in `US_CLASS_JOINED` are mapped, only from the S&P 500 list, and only when the list gives the company's name and it matches
  (a blank name, or a list without a name column, counts as no match): `BRKB` → `BRK-B` (Berkshire Hathaway), `BFB` → `BF-B`
  (Brown–Forman). Evidence, 2026-11-15: Wikipedia's dotted form, the S&P constituent name, Yahoo answering the dashed form with the
  company's name ("Berkshire Hathaway Inc.", "Brown-Forman Corporation"), and nothing for the joined form;
- a plain 1–5 letter ticker stays as it is;
- anything else (a blank cell, non-English letters, a shape that is not a ticker, a joined form whose list name is blank or does
  not match) is not asked for, is logged with "!!" and is named in `data.json` `usListSym.unmapped` with the reason.

**Audit, 2026-11-15: every share-class ticker in both sources.** S&P 500 list: 503 rows (Wikipedia; FinanceDataReader's copy
has the dots deleted). Nasdaq list: 3,985 rows from Naver, of which the run reads the first 400 by market value (rank in
brackets). `EXTRA_US`: 67. Every common-share class ticker below was asked of Yahoo on 2026-11-15 and answers under the same
ticker, except `QVCGA`.

| Source | Ticker (source form) | Yahoo form | In the US list before | Action |
|---|---|---|---|---|
| S&P 500 | `BRKB` (Wikipedia `BRK.B`) | `BRK-B` | yes, only through `EXTRA_US` | mapped by the rule; `EXTRA_US` entry kept (below) |
| S&P 500 | `BFB` (Wikipedia `BF.B`) | `BF-B` | no | mapped by the rule; **added** |
| S&P 500 | `GOOGL` (Class A) / `GOOG` (Class C) | same | yes | none |
| S&P 500 | `FOXA` (Class A) / `FOX` (Class B) | same | yes | none |
| S&P 500 | `NWSA` (Class A) / `NWS` (Class B) | same | yes | none |
| S&P 500 | `LEN` (Lennar A), `MKC` (McCormick non-voting) | same | yes | none — their other class (`LEN-B`, `MKC-V`) is in neither source |
| Neither source | `BRK-A`, `BF-A` | same | no | not added: in neither source (not missing for a ticker-form reason) |
| Hand list (`EXTRA_US`) | `BRK-B` | same | yes | none |
| Nasdaq, top 400 | `GOOGL` (5), `GOOG` (9), `FWONK` (159, Liberty Formula One C), `FOXA` (164), `FCNCA` (165, First Citizens A), `FOX` (241), `NWSA` (288), `LLYVK` (372, Liberty Live C) | same | yes | none |
| Nasdaq, top 400 | `GOOGM` (320), `GOOGN` (321): depositary shares of Alphabet preferred; `METAM` (247): Meta mandatory convertible preferred | same | no (preferred rule; METAM also under 60 days) | none: not common-share classes |
| Nasdaq, below 400 | `NWS` (432) | same | yes, through the S&P 500 list | none |
| Nasdaq, below 400 | `Z` (437) / `ZG` (905) Zillow; `PAGP` (443) Plains GP Holdings Class A; `RUSHA` (524) / `RUSHB` (871) Rush; `BELFB` (653) / `BELFA` (1542) Bel Fuse; `BATRK` (657) / `BATRA` (1295) Liberty Braves; `LLYVA` (674) Liberty Live A; `FWONA` (678) Liberty Formula One A; `CENTA` (745) / `CENT` (1343) Central Garden & Pet; `LBTYA` (785) / `LBTYK` (859) / `LBTYB` (2239) Liberty Global; `LILAK` (888) / `LILA` (1581) Liberty Latin America; `GLIBK` (1047) / `GLIBA` (2514) Liberty Capital; `SENEA` (1086) / `SENEB` (1855) Seneca Foods; `PSNY` (1200) Polestar ADR Class A; `DGICA` (1274) / `DGICB` (2266) Donegal; `KELYA` (1455) / `KELYB` (2611) Kelly Services; `QVCG` (1506) QVC Group; `METC` (1557) / `METCB` (2877) Ramaco; `RDI` (2944) / `RDIB` (3160) Reading International; `UONEK` (3422) / `UONE` (3637) Urban One | same | no | none: below the top-400 cut, not a ticker-form problem |
| Nasdaq, below 400 | `QVCGA` (3655) QVC Group Series A | none: Yahoo has no price | no | none: stale entry in Naver's list |

Not counted as share classes (same company, different security): preferreds and depositary preferreds (`STRC`, `SATA`, `CHSCN`,
`AGNCN`, `FITBP`, `ACGLN`, `CHTRP`, `HBANL` …), warrants (`PSNYW`), units, rights and when-issued lines, and `HONA` (Honeywell
Aerospace, a spun-off company).

Summary, for the 14 share-class tickers the run reads (S&P 500, Nasdaq top 400, `EXTRA_US`): already fine 10 (`GOOGL`, `GOOG`,
`FOXA`, `FOX`, `NWSA`, `NWS`, `FWONK`, `LLYVK`, `FCNCA`, `BRK-B`); dot deleted 2, both mapped (`BRKB` → `BRK-B`, already in
through `EXTRA_US`; `BFB` → `BF-B`); added 1 (`BF-B`); unmappable 0; 2 preferred depositary shares left out as before (`GOOGM`,
`GOOGN`). Below the Nasdaq cut: 36 class tickers (with `NWS`, in through the S&P 500 list, and `QVCGA`, stale), all on Yahoo's
own tickers. Before → after on the real sources: the tickers asked for went from 810 to 809 (`BRKB`, `BFB` out; `BF-B` in; `BRK-B`
already there), the S&P 500 set used by #133 now holds `BRK-B` and `BF-B` (overlap with the priced list 500 → 502), and the
published US list goes from 801 to 802 companies.

**BRK-B stays in `EXTRA_US`.** The rule now covers it, but `EXTRA_US` is the floor on a day the S&P 500 list cannot be read (then
`BRK-B` stays and `BF-B` is named as missing), and the list of 67 is pinned by tests and by the gate's `US_EXTRA_SET`; removing it
would loosen that gate row.

**Both classes of one company.** The pipeline publishes every listing it gets; lists show one row per company in the app
(`engine.sameCompany`: same Yahoo short name and same total share count, as for GOOG / GOOGL). `BF-A` and `BRK-A` are in neither
source, so this PR adds no second class.

**Brown-Forman B.** It comes through the normal run: prices, Yahoo info (USD statements, so no `fcur`), an S&P 500 company so never
foreign (#133), 업종 음식료·담배 (Yahoo "Beverages - Wineries & Distilleries"). Checked against Yahoo on 2026-11-15: close $30.65
(+2.03%), market cap $14.06bn (18.759조원 at 1,333.8), PER 19.8, PBR 3.54, yield 3.01%. Its splits since 2016 are read by the first
run (one stock, under the 20-a-run cap): 2016-08-19 2-for-1 and 2018-03-01 5-for-4, both on the company's own announcements
(investors.brown-forman.com 2016-05-26; the 2018-01-23 announcement and the options adjustment notice for ex-date 2018-03-01). The
gate warns once on that first publish: "주식 분할 목록 변화 … 새 줄 정수 아닌 배율 1: BF-B 2018-03-01 ×1.25" — expected, nothing to do.

**The run record** `data.json` `usListSym`: `mapped` [[source, source ticker, Yahoo ticker]] · `unmapped` [[source, source
ticker, reason]] · `spTickers` the day's S&P 500 tickers in Yahoo form (null when the list could not be read) · `spGone` S&P 500
tickers missing from the day's list → reason (null on a day the list was not trusted, #133) · `noPx` those Yahoo gave no price at
all · `spErr` those whose processing stopped on an error (a different problem: not a sign of a dotted class) · `missing` stocks
this rule added (`BF-B`) that are not in the day's list → reason · `read` whether the run left a ticker record · `spCarried`
(since #199, only on a day the list could not be read and the last publish's list was used: `{from, why}`; `spTickers` is then that
list; see "When the S&P 500 list can't be read" above).

**Gate rows** (`check_us_share_class`; added as stricter-only rows in #139, and since #149 a missing BF-B warns instead of failing):
- "주식 종류 티커로 들어온 미국 종목 (BF-B): 목록에 있거나 빠진 이유" — #126's rule for the stocks this rule added
  (`US_CLASS_SET` = `fetch_data.US_CLASS_ADDED`): in the day's data, or named in `usListSym.missing` with the reason (S&P 500 list not
  read, not in today's S&P 500 list, its list name blank or not matching, too little price history …). **Since #149 (Jack, 2026-11-20:
  "Brown-Forman B: no, it becomes a warning; one stock missing from a source never holds the publish.")** a missing BF-B only warns,
  named with its reason, or "이유 없이 빠짐" when the run wrote none (before #149 that case failed the publish). The row fails the
  publish in one case only: BF-B's row is in the list but has no price (0, blank, negative or not a number) and no reason — the app
  would show it without a price, a wrong value (the same fail as before; the site checks only warn, as before). A published `BFB`
  with another security's numbers is the next row's job and still fails. A file without `usListSym` warns on a publish and is
  skipped by the site checks.
- "미국 목록 출처 티커 (주식 종류 · 점이 지워진 꼴)":
  - **Warns** when a joined form (`BRKB`, `BFB`) is still in that day's S&P 500 tickers (`spTickers`), published or not: the
    mapping row was lost or the rule broke. Yahoo has no such ticker, so that form normally drops for lack of a price; the "들어온 종목"
    row then gives BF-B's reason as "S&P 500 목록에 점이 지워진 꼴 BFB 로 있는데 BF-B 로 바뀌지 않음 (바꾸기 확인 필요)" — a mapping
    problem, not "S&P dropped Brown-Forman" — and `noPx` names `BFB` too. Fix the table (see the recipe below).
  - **Since #149 (Jack's standing rule, section "Checks on our own processing" above):** the run drops the rows this row would fail
    on (`us_class_bad_rows`: the joined form published from the S&P list, the same form when `spTickers` is malformed, the row of a
    ticker mapped differently from the gate's table) and records them in `ownDrop.usClass`. With that record the row fails only when
    more than 5 rows were dropped, such a row is still published, or any `mapped` row is malformed (the mapping can't be checked;
    as strict as before); other record-shape problems and a mapping that differs from the table with no published row left only warn. The bullets below are the rule for files without `ownDrop`, and what "such a row" means.
  - **Fails** only if such a form is also a published ticker. Since Yahoo has no `BFB`/`BRKB`, in practice this catches one case:
    Yahoo answering the joined form with some other security, which would put the wrong company in the list. The same letters from
    another source (a real Nasdaq company that one day gets the ticker `BFB`) are only named, so a real ticker can never block every
    publish; a file without the record names them with a warning (the source can't be told).
  - **Fails on a publish, warns on the site checks** (deploy, watchdog): a joined form mapped differently from the gate's own copy of
    the table (`US_CLASS_JOINED_SET`), or a record with a bad shape (including `spGone` without a `spTickers` list, or `spGone` names
    outside `spTickers`, which would switch the check above off). On the site checks these warn so that a later PR that adds a field
    is not blocked by the older file that is still live; the publish gate still fails them. (These rows are new in #PR, so this is
    not a loosening.)
  - **Warns** when a source ticker could not be mapped (`unmapped`), when an S&P 500 ticker got no price at all (`noPx`: what a new
    dotted class looks like), when processing an S&P 500 ticker stopped on an error (`spErr`), or when the run left no ticker record.
  - The other S&P 500 companies missing from the day's list are only named (`spGone`; e.g. VYLR, Vylor, listed 2026-10-01: 32 days
    of prices, under the 60 needed; it joins by itself in late December).

**When the gate warns "S&P 500 티커인데 야후 가격이 없음 N: XYZA"** (run log "!! S&P 500 목록 종목인데 야후가 가격을 하나도 주지 않은
티커"): S&P has probably added a share class with a dot. (1) Find the company in Wikipedia's "List of S&P 500 companies" and read
its dotted ticker (`XYZ.A`). (2) Ask Yahoo for the dashed form once (`yf.Ticker("XYZ-A").get_info()`) and check the company name.
If both agree, one small PR adds exactly these lines:
1. `fetch_data.py` `US_CLASS_JOINED`: `"XYZA": ("XYZ-A", "<a word from the S&P list name, lower-case letters only>")`;
2. `validate_data.py` `US_CLASS_JOINED_SET`: `"XYZA": "XYZ-A"`;
3. only if the stock is new to our list (not already in `EXTRA_US`): `"XYZ-A"` in `fetch_data.py` `US_CLASS_ADDED` and in
   `validate_data.py` `US_CLASS_SET` — that puts it under the "들어온 종목" gate row;
4. `tests/test_us_share_class.py` `SP_ROWS`: `("XYZA", "<the S&P list name>")`. Nothing else in the tests changes (they build their
   expectations from the tables). If step 4 is forgotten, `test_every_table_row_has_a_fixture_row` fails and names the missing row
   (for a stock added in step 3, a few more tests fail after it for the same reason).

These are added checks, so they need no separate yes (CLAUDE.md, 2026-11-07); list them under 안전 규칙 변경. Its splits since 2016
are read by the next run. If the ticker is instead a real company Yahoo does not know yet (a new listing), nothing to do. **When it
warns "S&P 500 티커를 처리하다 오류"**: look at the run log around the price download for that ticker; the next run asks again.
**When it warns "바꾸지 못함"**: the source sent a ticker in a shape the rule does not know; read the reason in the row's details and
fix the source reading or extend `us_symbol`, with a test.

**If S&P drops Brown-Forman from the index**, BF-B leaves the S&P 500 list, so it leaves our US list and the "들어온 종목" row
warns every day ("오늘 S&P 500 목록에 없음 (지수에서 빠졌는지 확인)"; if instead it says "점이 지워진 꼴 BFB 로 있는데 … 바뀌지 않음",
Brown-Forman is still in the index and the mapping is what broke). Two ways to clear it, and both need Jack's yes first: remove `BF-B` from `US_CLASS_SET`
and `US_CLASS_ADDED` (that removes a check), or move it to `EXTRA_US` and the gate's `US_EXTRA_SET` to keep it in the list by hand
(that changes the pinned list of 67 and its tests). Keep the `US_CLASS_JOINED` line either way: it is harmless when the S&P list no
longer holds `BFB`.

**Rolling back #PR**: a revert PR. The reverted gate ignores `usListSym`; the next data run drops BF-B again (users who saved it
see the existing "no longer in today's data" handling). No data run is needed for the site checks.

## US company sizes for 종목 순위 (미국 최소 크기, since #185)

Jack, 2026-11-13: "v19.5b's US minimum sizes (25억원 of quarterly revenue, 100억원 of equity, at the day's rate) need a small
data PR first." The Korean 기준별 성장 and 수익성 lists keep only companies of 100억원 or more (`src/v2/ranks.js` `MIN_EOK`);
this gives the US lists the figures to do the same.

**What the daily run publishes** (`fetch_data.py` `us_size_step`): for every US company row (not an ETF or fund) whose statements
are in dollars (`financialCurrency` USD), data.json carries
- `qrev` · `qrevD`: the latest quarter's revenue (Yahoo quarterly statements, `TotalRevenue`, or `OperatingRevenue` when
  `TotalRevenue` is missing or an older quarter: see "Yahoo dropped `TotalRevenue`" below) and that quarter's end date;
- `qeq` · `qeqD`: the latest quarter's common equity (`CommonStockEquity`, the equity ROE is computed on; negative = 자본잠식,
  kept as it is) and that quarter's end date.

Whole dollars, like `price`. The app converts with the day's rate (`fx`). Why `CommonStockEquity` rather than
`StockholdersEquity`: on 2026-11-20's 728 dollar filers the two differ only by preferred stock (75 companies), and only one
company lands on the other side of 100억원 — PAA, a partnership whose `StockholdersEquity` is 0.

`data.json` `usSize` records the counts:
- companies, dollar filers and fields filled;
- `noData`, the rows whose size is blank;
- `pending`, described below;
- blank reasons per field (`why`), and `blank`, each blank row's ticker with its reason (pending reasons left out);
- the cache size, today's requests, and the companies given up on (`gaveUp`);
- why the step stopped and what kind of stop it was (`stop`, `stopKind`: `429` or `empty`);
- `qrevSrc`, how many filled `qrev` came from each Yahoo line (`TotalRevenue`, `OperatingRevenue`);
- `lost`, per field, how many companies had a good cached value wiped today because Yahoo answered without that line.

**Where it runs, and what protects the prices** (reviews 2026-11-23 and 11-24):
- **Last in `main()`:** after every Yahoo request the publish depends on. That covers the Korean second source in
  `fetch_korea`, the US closes, company details and split read in `fetch_us`, the split history, the gold price (`GC=F`), the
  funds, `fetch_macro` and the exchange-rate history. It also runs after data.json, corp.json and macro.json are written; only
  the DART disclosure phase follows.
  - There is no separate US second source: a US stock without a Yahoo close carries our own last confirmed close.
  - It runs inside `ph.run("미국 회사 크기", …)`, so its time shows in the run summary (`⏱`).
- **data.json is written twice:** first without the fields (`usSize.stopped` "notRun"), then again with them.
  - If the step stops or the second write fails, the first file stands: the app shows the lists as before and the gate row warns.
  - `write_json` writes a temporary file and swaps it in with `os.replace`, so a failed write never leaves a half-written
    data.json.
  - A leftover `data.json.tmp` is never published: the workflow's publish step adds only the four named data files.
- **One request per company:** all three lines (`TotalRevenue`, `CommonStockEquity`, and the stand-in `OperatingRevenue`,
  `US_SIZE_ASK`) in one call, yfinance's quarterly time-series function `_get_financials_time_series`.
  - Pinned with yfinance 1.7.0; `tests/test_us_min_sizes.py` checks it is there.
  - Unlike the public `get_income_stmt` / `get_balance_sheet` (two requests, about 150 lines each), it raises Yahoo's 429 instead
    of hiding it.
  - A 429 costs more than one request: yfinance retries with a new cookie and then tries the chunked form, so each ticker in
    flight at a 429 sends about 4 requests. At most 3 are in flight, and the step stops at the first 429.
- **At most 300 companies per run** (`US_SIZE_PER_RUN`), in three queues so no cache entry falls out (`us_size_order`):
  1. companies with nothing cached, a broken date, or a last fetch that failed, while they have fewer than 3 failed tries in a
     row (`US_SIZE_TRIES`) — largest market cap first;
  2. every other entry older than 7 days (`US_SIZE_FRESH_DAYS`) — oldest first;
  3. companies that failed 3 times in a row — at most once per 7 days, after the others.
- **Filling the cache:** the first three runs after the merge fetch 300, 300, then 128, so it is complete after the third. A
  simulation on 2026-11-24 took 18 s, 18 s and 7 s, with no refusal.
  - Refreshes then come in weekly lumps, not daily. Seven days later the same 300 / 300 / 128 come due on three days in a row,
    oldest first, then nothing for the rest of the week.
- **Limits:** 180 seconds (`US_SIZE_BUDGET_S`) and 3 at a time. Either stop below is logged with `!!` naming its real cause, and
  the next run continues from where it stopped.
  - The step stops at the first 429 (`stopKind` `429`).
  - It also stops after 3 empty answers or errors in a row (`US_SIZE_EMPTY_STOP`, `stopKind` `empty`), but only counting
    companies that had not failed before. A few companies that always answer empty can no longer stop the step on every run
    (review 2026-11-24, S1).
- **A failed fetch** keeps the cached value, with its own quarter date, adds one to that entry's `tries`, and is retried by the
  next run.

**`pending` and when the app's minimum is on.** `usSize.pending` counts dollar filers whose size can still be learned: nothing
cached yet, or no successful answer yet with fewer than 3 tries. A refused or failed new listing counts as pending (review
2026-11-24, S2).
- Permanently unknown companies don't count: another currency, unknown currency, half-yearly reporters, a quarter older than 200
  days, and companies with 3 failed tries.
- The app applies the minimum only when `pending` is 0.
- A cache loss, or a new listing that hasn't answered yet, turns it off again until the cache is complete. The gate warns when
  `pending` rises from 0.

**Blanks** (each logged with count and tickers; every name is listed except for the still-pending reasons):

| Reason (`usSize.why`) | What it means |
|---|---|
| `fcur` | Statements in another currency (38 on 2026-11-20: TSM, ASML, NVO, SONY, TM, SAP, BABA …). The data has no won rate for that currency, so the field stays blank rather than mixed. Follow-up: once #181's non-dollar company totals are switched on, these companies could get `qeq` in dollars. |
| `cur` | Statement currency unknown (no company details today, `usFcurUnknown`: FISV on 2026-11-20; since 2026-12-17 FISV only on a day the S&P 500 list can't be trusted). |
| `wait` | Not fetched yet: the 300-per-run cap. Pending. |
| `time` / `stop` | The 180-second limit or a stop came before this company. Pending. |
| `retry` | Asked, but no answer yet (refused, error or empty), fewer than 3 tries. Pending. |
| `gaveUp` | 3 failed tries in a row with no answer ever. Permanently unknown; retried once a week. |
| `noRow` | Yahoo's answer had no such line: half-yearly reporters (BHP, RIO, DEO, WSE have no quarterly revenue). |
| `fail` | An earlier answer came, but this line has no value. |
| `old` | The newest quarter ends more than 200 days before the US price date (`US_SIZE_MAX_AGE_DAYS`). |
| `future` | The quarter end is after the US price date (a broken value). |

**The app** (`src/v2/ranks.js` `usMinState`, `usMinOf`, `critOut`, `noteCrit`; `rank.jsx` `critBasis`):
- **On only when the fill is complete** (`usSize.pending` 0) **and the list's figure is on at least 90% of dollar-statement
  companies** (`US_MIN_FILL_PCT` = `validate_data.US_SIZE_FILL_WARN`, #236: 성장 uses `qrev`, 수익성 `qeq`; below it the state is
  `lowFill`). While companies are pending, below that fill, or for a file without the figures, `fx` or a valid `pending`, the US
  lists are exactly as today with no minimum and no line. The console names the state:
  - `pending`: "keeps no minimum size (no line), as before: N US companies still wait to be fetched";
  - `on`: "applies the US minimum …";
  - `lowFill`: off, with the list's fill and the 90% it needs;
  - `noFigure`, `noFx` or `noPending`: off, with the reason.
- **기준별 · 수익성 under 미국, when on** (review 2026-11-24, Fable S3; decided in the build session, Jack told and can reverse it):
  - A company leaves when its equity is known and under 100억원 (`qeq × fx ÷ 10⁸ < 100`, `US_MIN_EQ_EOK`; negative included,
    reason `smallEquity`).
  - It also leaves when its equity is unknown (`noEquity`): another currency, unknown currency, half-yearly, older quarter, or
    given up. This matches the Korean list, which drops a company without equity in corp.json under the same approved line.
  - The approved "· 자본 100억원 이상" is then true of every company shown. Before this, the line would have stated something we
    never checked: Ascendis sat around #13 with negative common equity until 2025-12-31.
  - The browser console names every company dropped, with its reason (from `usSize.blank`) and a count, no cap.
  - Switch: `US_MIN_PROFIT_ON` (on).
- **기준별 · 성장 under 미국, when on** (switch `US_MIN_GROWTH_ON`, on since Jack's yes of 2026-12-13 to its own line "분기 매출
  25억원 이상", `rank.p.floorGrowthUs`, word for word; the Korean words "매출 100억원 이상" are not true of it):
  - A company leaves when its latest quarter's revenue is known and under 25억원 (`qrev × fx ÷ 10⁸ < 25`, `US_MIN_REV_EOK`,
    reason `smallRevenue`) or unknown (`noRevenue`: no dollar revenue figure, e.g. another currency, half-yearly, an older quarter).
  - The line then ends "… · 분기 매출 25억원 이상)예요." and the console names every company dropped, with its reason.
  - It depends on `qrev` being filled: **check the gate row "미국 회사 크기 (qrev · qeq · 경고만)" before switching it on or after a
    Yahoo change.** If Yahoo stops returning quarterly revenue, every refreshed company becomes `noRevenue` (on the 12-11 publish
    only 4 of 768 had `qrev`, which would have left 3 companies).
  - `usSize.pending` 0 does not cover that: `pending` counts only companies still waiting their turn, not a refill where the answer
    came back without the line (`noRow`; pending was 0 on every publish of the 12-08 collapse and on the half-refilled 12-15 one).
  - Fill check (#236 review round 1): each US minimum (성장 `qrev`, 수익성 `qeq`) applies only when its figure is on at least 90%
    of the US companies with dollar statements in the file (`ranks.US_MIN_FILL_PCT`, `ranks.usMinFill`, the gate row's own base);
    below that the list and its line stay as before and the browser console warns with the counts ("only n of N US companies with
    dollar statements have qrev").
  - **The warning to act on is "채움이 90% 아래" on that gate row** (with `usSize.lost` at 10 or more when a source drops a line): the
    app has then fallen back to the list without the minimum. Find why the figure went missing (RUNBOOK, Yahoo dropped
    `TotalRevenue`); the minimum comes back by itself once the fill is at 90% again.
  - To switch it off: `US_MIN_GROWTH_ON = false` in `src/v2/ranks.js`, the matching checks in `tests/test_us_min_ranks.py`, rebuild.
    The line goes with it (rank.jsx names a minimum only when `usMinOf` applies one).
- **Effect on 2026-11-20's data**, with the figures added by running the step three times (simulation on 2026-11-24):
  - After runs 1 and 2 (`pending` 428, then 128) the lists are as today.
  - After run 3 (`pending` 0), 수익성 under 미국 goes from 707 to 664 companies.
    - 6 leave for negative common equity: Gartner #2, Halozyme #6, Las Vegas Sands #8, DaVita #24, Coca-Cola Consolidated #29,
      FDXF.
    - 37 leave because their equity is unknown, all other-currency filers (Ascendis #16, ASML, NVO, TSM, SAP, SONY …).
  - Top 10 before: TPR, IT, STX, CL, MA, HALO, APP, LVS, LYFT, FTAI. After: TPR, STX, CL, MA, APP, LYFT, FTAI, FTNT, AAPL, SNDK.

**Gate row** `미국 회사 크기 (qrev · qeq · 경고만)` (`validate_data.check_us_size`): warning only, it never stops a publish.
- **It warns when:**
  - either field is filled for fewer than 90% of the dollar filers that are not pending (`wait` · `time` · `stop` · `retry` are
    left out, so the planned fill does not warn; `US_SIZE_FILL_WARN`);
  - `usSize.pending` is not a count;
  - `pending` rose from 0 in the previous publish (a cache loss);
  - a field is malformed: not a number, no date, or a date after the US price date or more than 200 days before it;
  - a non-dollar filer, ETF or fund carries a field;
  - `usSize` is missing;
  - the step crashed or never ran (`usSize.stopped`, including "notRun");
  - the step stopped fetching early. The row names which kind: "야후 거절(429)로 받기를 멈춤" or "빈 답이 이어지는 회사가 있어 받기를
    멈춤";
  - 10 or more companies in one field had a good cached value wiped because Yahoo answered without that line (`usSize.lost`,
    `US_SIZE_LOST_WARN`, added 2026-12-13). Fewer than 10 are only counted in the value.
- The value shows "아직 받지 않음 N" with whether the app's minimum is on, and the number of companies given up on.
- A file from before this PR passes with "칸 없음".
- **What to do on a warning:** read the run log's `미국 회사 크기` lines (counts, reasons, tickers).
  - A 429 or many `retry`/`time`: Yahoo was refusing that day. The cache keeps earlier values and the next runs continue.
  - A run of empty answers that keeps naming the same companies after their third try is not a refusal: they move to the
    weekly queue (`gaveUp`).
  - A malformed field is our bug: fix forward.
  - "보관본의 값을 지운 회사" with a large count: Yahoo probably renamed or dropped a line, as on 2026-12-08. The run log's
    `!!` line names the companies. Probe a few tickers by hand to see which line now carries the figure, then fix forward in
    `US_SIZE_ROWS` / `US_SIZE_ALT`. Each refresh wipes about 300 more, so act within a day or two.

**Yahoo dropped `TotalRevenue` (2026-12-08; fixed 2026-12-13, branch `claude/us-qrev-fix`).** From about 2026-12-08 Yahoo's
time-series API stopped returning `TotalRevenue`. Quarterly, annual and trailing were all gone; `CommonStockEquity` was unchanged.
- Every refresh then wiped that company's `qrev` as `noRow`. Filled `qrev` went from 719 on the 12-08 publish → 424 → 127 → 6
  → 4 on the 12-12 publish.
- Only the gate's "fill under 90%" warning showed it. The live site was not affected: the US 성장 minimum that reads `qrev` was
  still off, and the 수익성 minimum reads `qeq` only.
- Probe on 2026-12-13 (73 Yahoo requests in all, no refusal): `TotalRevenue` was missing for every ticker asked.
  `OperatingRevenue` was there for all 60 randomly picked dollar filers.
  - It is the same quarter as 12-07's `qrev` for 58 of them, and within 0.5% for 51 (it matched exactly for JPM, AIG, NVDA,
    XOM, GS, PLD and MET).
  - The other 7 differ by −9.8% to +7.8%: HST, NWSA, SPG, EVRG, VICI, ROL and OXY, companies with large other income.
  - No line among Yahoo's 103 income lines matched the old `TotalRevenue` for HST or OXY.
  - On 12-07's data no company sat within 10% of the 25억원 line, so these gaps move no company across it.
- **The fix:** the same single request also asks for `OperatingRevenue` (`US_SIZE_ALT`). It is used when `TotalRevenue` is
  missing or an older quarter; on the same quarter `TotalRevenue` wins.
  - The cache entry records the line used (`rs`).
  - The run log counts both sources ("· 미국 qrev 출처"), and `usSize.qrevSrc` carries the counts.
  - A wipe of a good cached value now logs `!!` with the count and names (`usSize.lost`). The gate warns at 10 or more.
  - The wipe itself is unchanged. A half-yearly reporter that stops filing quarterly revenue still goes blank rather than
    keeping a stale figure.
- **Refill:** the wiped entries would normally wait for the 7-day rule, so they would come due on 12-16, 12-17 and 12-18.
  Instead, an entry wiped by the old request on or after 2026-12-08 (`US_SIZE_REASK_FROM`) goes to queue 1 once
  (`us_size_reask`).
  - Every entry the new code fetches carries `alt`, so it is not asked again early.
  - Older `noRow` entries (half-yearly reporters) keep the 7-day rule.
  - With 300 per run, the first three publishing runs after the merge refill about 300, 300 and 125. Some days have two
    publishing runs (12-09 and 12-11 did), so `qrev` should be complete within two or three days of the merge.
- **Rolling back:** a revert PR. `qrev` then empties again as entries refresh. The US 성장 minimum is on since #236: while
  `qrev` still covers 90% of the dollar filers, a company whose `qrev` empties leaves that list; below 90% the app keeps the list
  as before (fill check). Switch the minimum off first (`US_MIN_GROWTH_ON = false`, see the US minimum sizes above), or revert
  #236 with it.

**Rolling back #185**: a revert PR. The app then ignores `qrev` · `qeq` (the lists are as before), the reverted pipeline stops
writing them, and the cache file is left unused in `.dart-cache`. No data run needed.
## US stock splits and the Yahoo details copy (분할 뒤 보관본 맞춤 · usSrc.split · gate warning "미국 분할 뒤 상세 숫자", since #176)

Audit, 2026-11-23: SNDK split 8:1 on 2026-11-20; the 11-21 publish had PER 5.1, PBR 0.63, ROE 141.2%, 가치 99. Two different problems
sit behind US numbers after a split:

- **Ours (fixed here): a pre-split copy rescaled by price alone.** `fetch_us` keeps Yahoo's details (PER, PBR, 시가총액, 배당수익률,
  평균 거래량) for up to 3 days (14 when Yahoo refuses) with the price they were fetched at (`px`), and rescales them by today's price ÷
  that price (`us_rescale`). After an N:1 split that ratio is about 1/N, so PER, PBR and 시가총액 came out N times too small, 배당수익률
  N times too big, and 거래대금 (average volume × today's price, never rescaled) N times too small (audit: 8:1, no real move, PER 40 →
  5.0, 134.6조원 → 16.8조원). Now:
  - the split list is read before the details step from the same sources as the published `splits` (today's download, the previous
    publish's `splits`, `SPLIT_OVERRIDES`; `us_info_split_map`), because `splits_fields` only runs in `main` after `fetch_us`. Dates up to
    today (KST). When Yahoo moved a split's date (same ratio within 10 days), the rescale uses Yahoo's current date, which its price series
    follows (the published `splits` keep the earlier date as before); a fixed-table row is never moved, and a Yahoo row near it is the
    same event (never multiplied twice). Ratios that are 0, negative or not a number are ignored;
  - each copy gets a decision (`us_info_split_view`): the splits after the copy's anchor day (`pd`, the run's US date, written since #176;
    older copies: the day before `at`) and up to the stock's price basis (its `pxd` for a carried close, otherwise the US date) are
    multiplied in: today's price × ratios ÷ the copy's price, and the average volume × ratios (reverse splits below 1, two splits multiply).
    A split dated after the US date counts only if Yahoo's series already shows it. Between "no factor", "the dated splits" and "also
    the later-dated ones", the one that puts the price ratio closest to 1 wins (ties go to the dates);
  - a copy whose factor is accepted is **not** fetched again for the split (Yahoo's fresh numbers right after a split can be the stale
    ones), but it is logged with `!!` and the gate warns (`fit`): a factor chosen by dates and prices can be wrong (a copy already on the new
    share count plus a real price fall). When the copy is refreshed the normal way, the fresh numbers are compared with copy × ratio
    (`us_info_fresh_vs_copy`), one direction only: a fresh number counts as pre-split when it is within 1.25× (`US_SPLIT_STALE_TOL`) of the
    copy **without** the ratio and at least 1.5× (`US_SPLIT_DIFF_MIN`) from copy × ratio (so an earnings change, or anything after a 3:2
    split or a stock dividend, never counts). If the fresh 시가총액 is pre-split that way, the factor was wrong (Yahoo computes market cap
    from today's price and today's share count): the fresh details are used and stored (`unfit`). If instead PER, PBR or average volume are
    pre-split while 시가총액 agrees (or can't be compared), Yahoo is still on the old per-share numbers: the copy × ratio is used and kept
    (`diff`), and the next refresh compares again (copies live 14 days; after that the fresh numbers go out);
  - fetched again that run (same three passes and pauses): a copy dated before a split whose factor would move the price ratio further
    from 1 (`odd`: it may already be on the new share count), and a copy whose price moved more than 2× (`US_INFO_JUMP`) with no split
    known (`jump`: a split Yahoo reported late). If Yahoo refuses, the copy is used as before, price ratio only (`left`);
  - a carried row put back on Yahoo's bar after a split found late (`us_own_split_late`) uses the same rule (`us_own_restore_split`),
    with the copy's anchor day from `fetch_us` (`_usOwnInfoPd`): ×N, no copy day known (factor 1, `rNoDay`) or rejected (`rOdd`).
  - Log: `· 미국 분할 뒤 보관본 맞춤 (…): 곱함 0 · 그래서 다시 물음 0` on a normal day; `!!` with names for `fit`, `odd`, `jump`, `left`, a
    split dated after the US date on a copy (not on details fetched today), `diff`, `unfit` or an error. `!! 미국 분할을 읽지 못해 …`: that run keeps the
    price-only rescale for every copy (count given). `!! 오늘 다운로드에 분할 칸이 없는 미국 종목 …`: those tickers use the previous
    publish's and the fixed table's splits only. `!! 야후 봉으로 되돌린 미국 종목 …의 상세 숫자 (분할 배율): …` for the late path.
  - `data.json usSrc.split` (only when there is something to say; `fetch_data.us_split_rec_keep`, rows of tickers no longer in the file
    are dropped): `fit` [[ticker, ratio]] · `odd` · `jump` · `left` · `late` [[ticker, applied]] · `diff` [[ticker, "pbr 8.00배"]] ·
    `unfit` [[ticker, "cap 2.00배"]] · `bad` · `noCol` · `err` (the error's type name only: a pandas message such as "None of [Index…]"
    would fail the gate's `글자에 nan·None·null·undefined 없음` row; the full text is in the log) + `errN` · `rx` · `rNoDay` · `rOdd`.
- **Yahoo's (not fixed, warned): stale per-share numbers right after a split.** The 11-21 SNDK details were a fresh fetch after the split
  (implied shares 142.3M → 1,138M, average volume 10.8M → 84.5M: ×8), so the copy fix above would not have changed them, and there was
  no older copy to compare with. Yahoo's `priceToBook` still used the pre-split book value per share (79.24 ÷ 126 = 0.63; the 11-11
  publish had 7.76 at $977.69); PER and 시가총액 were right. On 11-06 the ETFs that split 11-05 (MTUM, QUAL 4:1, SOXX 3:1) had 거래대금
  3–4 times too small for one day. The old code never rescaled average volume, so a pre-split copy would give exactly that; but the
  same day's 배당수익률, which the old code did rescale by the same price ratio, was normal (MTUM 0.64% vs 0.65% on 11-09, QUAL 0.85% vs
  0.85%, SOXX 0.26% vs 0.27%), and a pre-split copy would have shown it 3–4 times too high. So those details were most likely fetched
  after the split, with Yahoo's average volume not yet adjusted. The file can't prove it either way.
- **Gate row `미국 분할 뒤 상세 숫자 (PBR ↔ PER × ROE · usSrc.split · 경고만)` (`validate_data.check_us_split_pbr`), warning only, in every
  mode, also when its own check stops:**
  - for each US company (not ETF, fund or `fcur`) with a split in `splits` within 30 days up to `usPxDate`, PBR should equal PER × ROE.
    It warns, naming the stock, when they differ by more than √(split ratio), at least 1.5 (`US_SPLIT_BAND_MIN`): the same idea as
    `US_FOREIGN_BAND` (a band narrower than √error puts every error of that size outside it), with a floor from 11-21's 582 US companies
    (95% within 1.40×, 96% within 1.5×, 98% within 2×; SNDK before its split 1.42×). **Blind spots:** an error from a split with a ratio
    of 1.5 or less (3:2, stock dividends) stays inside the floor, and an error that moves PER and PBR together (the copy problem above)
    cancels out. Only `YYYY-MM-DD` dates and ratios other than 1 are read (the `주식 분할 목록 (splits)` row judges the rest);
  - it names every path recorded in `usSrc.split`, all as warnings (`fit` and `rx` too, since a chosen factor can be wrong); a record
    with `errN` but no `err` still warns;
  - SKIP when the file has no `splits` (or `splits` is null) and no `usSrc.split`: the `주식 분할 목록 (splits)` row further down judges
    that (it fails when the previous publish had `splits`).
- **On a warning:** for a named PBR, compare it with the price ÷ book value per share in the latest filing; Yahoo usually corrects
  itself within days, and the copy is fetched again every 3 days. For `left`, `odd` or `jump`, the next run asks Yahoo again; if a
  ticker stays there for more than two runs, look at its split history on Yahoo and add a fixed-table row if Yahoo has it wrong. For
  `diff`, nothing to do while the copy lasts (14 days); if Yahoo is still stale after that, the fresh numbers go out, so tell Jack. For
  `fit`, check the named stock's split on Yahoo: right after a real split it is expected; a `fit` followed by `unfit` means the earlier
  publishes carried that stock's PER, PBR, 시가총액 and 거래대금 off by the ratio, so tell Jack. Blanking
  such a number on the site needs a new line on screen, so it is Jack's decision.

**Rolling back #176**: a revert PR. Copies written with `pd` are read by the old code as before (it ignores the key); `usSrc.split` is
ignored by the old gate and the app.

## Factor scores: companies only (팩터 점수 · gate warning "팩터 점수: 회사끼리 순위", since #189)

`fetch_data.add_percentiles` ranks the six factor scores (규모 `pz`, 가치 `vz`, 추세 `mz`, 퀄리티 `qz`, 저변동 `lz`, 배당 `dz`, Korea
only) within each market over company shares only (preferred shares included); a row with `etf` true or `fund`
(`validate_data.factor_fund`, the 2.0 app's `isStockLike` rule) is not in the ranking. Such a fund still gets each score whose input it has,
placed against that market's companies (`fund_percentile`): with b companies below the fund's value and e equal to it, out of n companies
with a value, its rank is b + (e + 1) ÷ 2 when e > 0 (the tied companies' own average rank, so the same value always gets the same score,
review S1) and b when e = 0; p = rank ÷ n × 100, the score is p (추세, 퀄리티, 배당) or 100 − p (규모, 가치, 저변동), rounded with `round()` as
the companies' are, always 0–100; a blank input means no score, as before. Each score's input and direction is defined once,
`validate_data.FACTOR_SRC`, for companies, funds and the gate. Why: the 11-24 publish ranked 33 US ETFs (23 with
Yahoo's `priceToBook`, meaningless for a fund: SOXX 0.37, TLT 0.55, SPY 1.76 against a real P/B of about 5) and 3 Korean listed
infrastructure funds (088980, 415640, 094800) with the companies, so 547 of 665 US companies' `vz` were off by up to 3 points (mean 1.2;
JPM 67 → 70, TDY 62 → 65), US `mz` · `lz` by up to 2 · 3, Korean `pz` · `mz` · `lz` by 1. Funds keep their scores so that nothing disappears
from the old app's 내 포트폴리오의 성향 card or 기업분석 strip (review #189 S1 · S2); theirs move by up to 3 (SPY `lz` 97 → 99, QQQ `vz` 77 → 79,
GLD `lz` 87 → 90; SOXX and TLT stay 가치 100, because Yahoo's fund PBR is below every company's). The log line after the ranking is `· 팩터 점수 (국내|미국):
회사 주식 N종목 (우선주 n 포함)끼리 순위 (가치 vz … · 추세 mz … · 저변동 lz …) · 펀드 M곳은 순위에 넣지 않고 회사 분포에 견줘 매김 (점수 있는
펀드 m) (names)`. The gate row `팩터 점수: 회사끼리 순위 · 펀드는 회사 분포에 견줌 (다시 매겨 맞춰 봄 · 경고만)` (`check_factor_pool`) re-scores
the file from its own values without pandas (`factor_score_diffs`: average rank ÷ count × 100 for companies, the formula above for funds)
and names every cell that differs (a blank as `빈 값`), plus any score on a `fund` row, a bond, gold or another non-stock row; its value says
what it compared (`모두 같음 (다시 매겨 견준 것: 회사 3,275 · 펀드 36 · 칸 19,944 · 점수가 없어야 할 행 13)` on the re-scored 11-24 file); it
warns, never fails, in every mode, and warns too when it can't read `stocks`. Until the first publish after #189 its warning takes one of
the visible annotation slots (review note N5). On a warning: a file published before #189 differs in about 2,000 cells (expected until
the first publish with this code); otherwise a fund ranked with the companies, a score input changed after the ranking, or a wrong `etf`
mark (see the `etf 표시가 맞음` row). A fund's PBR and 가치 score are blank since #203 (next section), so funds now have no 가치 score at all
and this row expects none (a blank input gives no score); a US fund's PER still comes from Yahoo. Rolling back: a plain revert PR (funds are
ranked with companies again from the next publish; the gate row goes with it; no stored data depends on it).

## ETF and fund PBR (펀드 PBR · gate warning "펀드에 PBR · 가치 점수 없음", since #203)

Jack, 2026-11-27 (answer 12, verbatim): "Yes, hide them: "ETF는 회사가 아니어서 PBR과 가치 점수를 계산하지 않아요."" A fund (`etf` true or
`fund`, `validate_data.factor_fund` · `src/repair.js` `fundRow`) has no book value like a company, so Yahoo's fund-level PBR (SPY 1.70 on the
11-28 publish against a real P/B of about 5, SOXX 0.32, TLT 0.55) and the 가치 score `vz` made from it mean nothing. **Pipeline:**
`fetch_data.fund_book_blank` removes `pbr` and `vz` from every fund row (all lists: Korean, US, bonds, funds; null cells and company rows untouched)
right before `add_percentiles`, so a fund gets no 가치 score and the companies' ranks are exactly as before (funds left the ranking in #189);
corp.json copies the blank (`build_corp`). Log line `· 펀드의 PBR · 가치 점수 비움 (Jack 2026-11-27): N곳 (미국 n · 그 밖 m) — … (names) · 펀드 행 M곳`;
record data.json `fundPb` = {"v": 1, "n": funds blanked this run, "t": [codes]} (11-28: 23 US ETFs, 0 Korean: Korean funds never get a PBR).
**Gate row** `펀드에 PBR · 가치 점수 없음 (data.json · corp.json · 경고만)` (`check_fund_book`, every mode): PASS `없음 (펀드 N곳 · 이번 실행이 비운
펀드 n곳 (…))`; WARN naming each fund cell still carrying a value (`SPY.pbr`, `corp.088980.vz`; 0 counts as a value; a fund left in both files counts as one
place in "N곳"), a malformed `fundPb`, or a check that stopped. It never fails: Jack approved no stricter gate. Until the first publish after the merge the deploy and watchdog checks warn
on the file already on the site (46 cells, "기록 없음"); that is expected. It is not one of the 9 warnings shown one by one (11-28 file: the
12th of 21 warnings), so it only raises the "외 N개 더" count. A warning after that means a step after
the blank put a PBR back on a fund: look at the named rows; the apps still hide them (below). **Apps:** each loader drops the two fields from
fund rows too, so a file published before the change shows none (2.0 `src/v2/load.js` → `fcur.fundBookOff`, console "[v2] PBR and value score
(vz) dropped from N fund rows …"; the old app `src/data.js` `mergeStocks`, console "[뱁새] ETF·펀드의 PBR · 가치 점수(vz)를 뺀 종목 …", marking
the merged row `fundNoBook`). **Reason line** (copy `co.fundPbr`; the old app's `FIX_FUND_PBR`, the same words, Korean screen only as the pxBad
lines): where a US fund's PBR stood (`cls` "us", 379800 included), once per section — 2.0 두 종목 비교 (a held US ETF's PBR cell "–" with the
line; the finder never offers a fund as the candidate), 2.0 관심 종목 (a PBR condition on a US ETF reads 정보 없음, the line under the card; in
the card's condition sheet the PBR field reads 정보 없음, the line under that field), the
old app's 종목 고르기 (an opened US ETF's "PER / PBR" tile reads "… / –", the line under the tiles) and ③ 진단 · 내 포트폴리오의 성향 (a held US ETF
leaves the 가치 average because it has no 가치 score, `fundVzOut`; the line under the bars, also when no tilt can be shown, and also when the user
typed a PBR for it in 종목 데이터 수정, since the fund is still left out). Korean funds keep their display (they never had a PBR, and
"ETF는" would be untrue for the listed infrastructure funds 088980 · 415640 · 094800 and KRX 금현물). The old app's built-in example rows (VOO · QQQ ·
SCHD · 379800 · 069500 and the three gold and silver rows, shown only when that stock is missing from today's data) carry no PBR since #203
either; the four US ones are marked `fundNoBook`, so they show the line like a loaded US fund. Known limit: a PBR the user types into the
old app's 종목 데이터 수정 shows on 종목 고르기, without the line beside it (a fund's PER still shows: answer 12 covers PBR and 가치 only).
Rolling back: a plain revert PR. The apps then show a fund PBR again at once only while the file on the site still carries them (a file
published before #203); after the first publish with #203 the file has none, so they come back with the next publish after the revert.

## US companies with equity below zero: no ROE, no PBR and no 차입금 비율 (미국 자기자본 마이너스 · gate warning "미국 자본이 0 밑인 회사에 ROE · PBR · 차입금 비율 없음", since #289)

Jack, 2026-12-23, verbatim: "If equity is below 0, ROE should be blank with a reason, the same as the US case in question 8." A US company's
ROE (net income ÷ equity) and PBR (price ÷ book value per share) mean nothing when its common equity is below zero, yet on the 12-22 publish six
such companies showed a ROE (COKE 90.0, DVA 96.8, FDXF 69.1, HALO 216.4, IT 365.8, LVS 207.1), ranked on 수익성 with it. **Pipeline:** `fetch_data.us_neg_eq_step`, at the very end of `main`, right after `us_size_step` (which attaches `qeq`, Yahoo's
latest-quarter common stock equity) and before data.json is written again: `us_neg_eq_blank` removes `roe`, `pbr` and the `pbrZero` mark from
every US company share (`cls` "us", not a fund: `validate_data.us_neg_eq_of`, shared with the gate) whose `qeq` is a finite number below 0
and whose Yahoo PBR is not above 0; `qeq`, `yNo` and every other field stay. Since Jack's 12-30 answer 1 ("Yes to all of it, including DVA's debt
ratio"), it removes `debt` (차입금 비율, Yahoo debtToEquity) on the same rows too (`validate_data.US_NEG_EQ_ALSO`; on 12-30 only DVA still had one,
1189.6); `debt` is not an input of the factor scores, so a run that blanks only a debt ratio ranks nothing again, and `yNo` gets no mark (Yahoo did
send it). **A PBR above 0 keeps the row out** (`us_neg_eq_pbr_kept`, #289
review B1): Yahoo's quarterly `qeq` can be a quarter old, and a positive PBR means Yahoo's newer book is positive. HPQ on 12-22: `qeq` −92M at
2026-07-31 (`qeqD`), its 10-K +527M at 2026-10-31, PBR 53.59 matching the newer book; it keeps its PBR, its 가치 score and gets no line. Such
rows are named in the log, the record (`kept`) and the gate row. DELL and LOW (no Yahoo PBR, still below zero in the later quarter) stay in. When it blanked anything it removes every US factor score and runs `add_percentiles(us)` again (that
function sets scores but never removes one whose input went blank), then logs the factor-pool line again with "— 자본이 0 밑인 회사의 ROE · PBR
을 비운 뒤 다시 매김". Log line `· 미국 자기자본 마이너스 (최근 분기 qeq < 0 · 자본이 있는 회사 N곳 중 n곳 · PBR 이 0 보다 커서 뺀 회사 m (tickers)): ROE 비움 k
(tickers) · PBR 비움 k (tickers)[ · PBR 0 표시 비움 k (tickers)][ · 차입금 비율 비움 k (tickers)] · 이미 비어 있던 ROE x · PBR y — 앱은 qeq 로 까닭 줄을
보여요` (the bracketed parts only when non-zero); record data.json `usNegEq` = {"v": 1, "n": companies below 0, "roe": […], "pbr": […], "pbr0": […],
"kept": […]} plus "debt": […] only when a debt ratio was blanked (tickers blanked this run; `kept`: below 0 by `qeq` but a PBR above 0). On
the 12-22 data (simulated on the published file): 45 of 729 companies below 0, 1 kept out (HPQ), ROE blanked on the six, PBR on none, 39 ROE
and 45 PBR already blank; 퀄리티 (`qz`) changed on 288 companies (the six lose theirs, 282 move by at most 1 point); 가치 · 규모 · 추세 ·
저변동 did not move; the gate's factor re-rank found 0 differences. On the 12-30 data (simulated on the published file, US rows only): 46 of 729
below 0, 1 kept out (HPQ), ROE blanked on 7 (COKE, DVA, FDXF, HALO, IT, LVS, TENB), PBR on none, 차입금 비율 on 1 (DVA); the gate's factor re-rank
found 0 differences and the row passed. If the step itself stops (#289 review N1), it puts `roe`, `pbr`, `pbrZero`, `debt` and every factor score
back to their first values on every US row, logs `!! 미국 자기자본 마이너스 단계가 멈춰서 (…) 미국 행 N개의 ROE · PBR · 차입금 비율 · 팩터 점수를 처음
값으로 되돌렸어요`, and `main` logs `!! 미국 자기자본 마이너스 회사의 ROE · PBR · 차입금 비율을 비우다가 멈췄어요 (…) — 바꾼 칸을 되돌리고 그대로
써요` and writes the file with those rows as they came from the US size step (no `usNegEq` record; the gate row warns).
If `us_size_step` stopped, no row has `qeq`, so nothing is blanked (the `usSize` gate row already says so). **Gate row**
`미국 자본이 0 밑인 회사에 ROE · PBR · 차입금 비율 없음 (data.json · 경고만)` (`check_us_neg_eq`, every mode): PASS `없음 (자본(qeq)이 있는 미국 회사
N곳 중 0 밑 n곳 · 야후 PBR 이 0 보다 커서 뺀 곳 m (tickers) · 이번 실행: … [· 차입금 비율 비움 k (tickers)] …)`; WARN naming each cell left (`COKE.roe`,
`DVA.debt`), a malformed `usNegEq` (a `debt` key, when there, must be a non-empty list of tickers), or a check that stopped. It never fails: Jack approved no stricter gate. Until the first publish after the merge, checks of the file already on the site
warn (6 cells on 12-22; 8 on the 12-30 file: seven ROE and DVA's 차입금 비율, "기록 없음");
that is expected. Rows without `qeq` cannot be checked. There is no US ROE or PBR coverage row, so no coverage row moves. **Apps (2.0):**
where both are blank and `qeq` is below 0 (`src/v2/company.js` `usNegEqOf` "both": not where a PBR is in the data, as HPQ's; not for a PBR the
page explains another way: statements
not in dollars, rounding to 0.00, a foreign company's figures; not for a fund or a Korean company), the 12-16 line `co.tiles.roePbrNeg`
「주주 몫의 순자산이 마이너스라 ROE와 PBR을 계산하지 않았어요.」 once per place: 요약's 가치 tile (it also counts as explaining the 수익성 row of
내 기준과 맞는 정도), the 가치 tab, the US 실적 tab in ROE's place, 가치 자세히's ratios card, 포트폴리오 만들기's 후보 receipt and 두 종목 비교's
PBR cell; never together with `co.tiles.pbrNeg`, which stays where only the PBR is blank (a file published before this change). Line 10b of Jack's 12-30
answers, `co.tiles.debtNeg` 「주주 몫의 순자산이 마이너스라 차입금 비율을 계산하지 않았어요.」, where a US company share's 차입금 비율 is blank and its
equity is below zero by the daily run's rule (`company.js usDebtNegEqOf`: `qeq` below 0, no PBR above 0; never a financial company, whose 재무 안정 is
해당 없음, never a figure that is there, never a Korean company or a fund), once per place: 포트폴리오 만들기's 후보 receipt in the 차입금 비율 row's place
(`receipt-debt-us-negeq`, beside `receipt-negeq`: each says why for its own rows) and the 8-card sheet of 내 기준과 맞는 정도 under its rows when its
재무 안정 row reads "–" (`co-fit-debt-negeq`, through `fixnote.jsx usDebtFitText`, so that row does not count for the sheet's general dash line). It is
never with the question-4 line 「차입금 비율 자료를 받지 못해 비워 두었어요.」, which is never for equity below zero. On the 12-30 file: 44 companies
(MSCI is a financial company; DVA still shows its figure); after the next publish, 45. A held US
stock's ROE rule in 매일 점검 shows Jack's question-8 line `daily.negEqRoe` 「자기자본이 마이너스라 ROE를 계산하지 못했어요. 확인이 필요해요.」
(`rules.js` evalRoe `negEq`) instead of 「ROE 자료를 받지 못해 확인이 필요해요」, which stays where the ROE did not arrive and `qeq` is not
below 0, and where a PBR above 0 is in the data (HPQ). On the 12-22 file the 2.0 line shows on 39 pages at once (ROE and PBR already blank: AAL, ABBV, AZO …); after the first publish with
the change, on 45. 종목 순위 has no place for a line: no company leaves 가치 on 12-22, and every company below 0 was already out of 수익성 (the
US minimum size, `qeq` × rate ≥ 100억, keeps them out). **Old app** (Jack, 12-30 answer 1: "the old app's 45 pages"): 종목 고르기's opened
US company shows the 12-16 line (`src/fixnote.jsx FIX_NEG_EQ`, `NegEqLine`, `data-fix="neg-eq"`) once under its tiles when `data.js mergeStocks` marked it
`negEq` (the same rule from `qeq` and `pbr`; only the mark is carried) and its ROE and PBR are both blank: Korean screen only, not in 간단 mode, not
beside a PBR the user typed. 39 companies on the 12-30 file, 46 after the next publish (TENB joined after Jack's 12-22 count of 45). **Known limits:**
the old app's 부채비율 tile (the same Yahoo figure, labelled 부채비율 there) reads "–" with no line on those companies (line 10b names 차입금 비율,
so it would not match the label; a fact for Jack), and so do its 간단 점검 rows, its 같은 섹터 비교 ROE column and its English screen; 2.0's 요약 card of
내 기준과 맞는 정도 keeps the general dash line for a 재무 안정 "–" (as for the question-4 companies); HPQ's 차입금 비율 (1975.9) stays, with its PBR;
the Korean case of Jack's rule (Q14) is still open: Korean ROE and PBR are not touched here. Rolling back: a plain
revert PR; the next publish then carries the ROE, PBR and 차입금 비율 again.

## DART: asking again after a filing deadline (마감 뒤 매일 다시 묻기, since #180)

**Why.** The 11-21 corp.json had every Korean TTM on 2026.2Q (2,244 companies, 3Q none) five days after the 3Q deadline. A DART
statement entry cached as "not filed yet" (013) is asked again daily only from deadline − 7 to deadline + 2 days, then every 7 days
(`dart_entry_due`, unchanged). The coded 3Q deadline 11-14 was a Saturday (legal deadline Monday 11-16), and DART's statement API
fills in days after the filing, so the top-100 entries answered "not yet" on 11-14 to 11-16 and waited until 11-23. Below 70% of
the top 100, every company stays on the older quarter (`QUARTER_CURRENT_SHARE`).

**Rule now** (`fetch_data.dart_late_due` · `dart_late_want` · `dart_late_plan`, on top of the old rule):
- The deadline rolls to the next KRX trading day (`data/market_holidays.csv`; past the table's last year, weekends only).
- Statement entries (CFS · OFS) still "not filed" (013) are asked again once a day from deadline − 7 until rolled deadline + 21
  days (`DART_LATE_DAYS`), also after the quarter is in use, and for the 사업보고서. Then every 7 days as before.
- The old rule is untouched: an entry keeps its old-rule date (`at`), and a late ask writes its own date (`lt`). So every old-rule
  ask happens on the same day as on `main`, and the late asks come on top (an old cache without `lt` works as before; `lt` never
  makes an answer look fresher to the old rule).
- Only entries a run really asks (`dart_late_want`): the 사업보고서 for every company (consolidated, then separate); for the quarter
  in use (and older ones), only the statement the main loop asks for that company (the kind of its 사업보고서, `dart_fin_fs`); for a
  newer quarter not yet in use, only the current top 100 (both statements), in the quarter choice's second count, which asks only
  those planned entries.
- The quarter choice first counts the top 100 with the old rule; only if that leaves the quarter under 70% does it re-ask the top
  100's planned entries. A quarter in use still has its missing entries re-asked after the choice (rule above).
- A report whose other statement was found is skipped (a company that files only separate statements always answers "no data" for
  the consolidated one). The rare company whose consolidated statement shows up later than its separate one waits 7 days for it,
  as on `main`.
- Calls are counted when `report()` makes them (failed answers such as 800, which are not saved, count too; a key is asked at most
  once in a run): `DART_LATE_PER_RUN` = 300 a run, plus `DART_LATE_INUSE_PER_RUN` = 2,500 while the quarter in use is inside its
  window (one statement per company, so every company still missing it is asked every day). Plans take the entries asked longest
  ago first, then the biggest companies, so under the cap every missing entry gets its turn within a few runs.
- Cache runs only: a dart=full run and an empty-cache run (a full-DART run) ask everything anyway and make no plan; a same-day
  re-run that makes no DART calls asks nothing; a 020 (daily limit) or 30 network failures in a row stop these calls like every
  other DART call (`DART_FATAL` · `DART_DOWN_AFTER`). A capped extra on a cache run is not a full-DART run.

**Never later than the old rule, with one exception.** Inside the window every old-rule ask still happens, the quarter in use is
asked every day and the rest rotate, so no company moves to the new quarter later than on `main`. The exception is after rolled
deadline + 21: when this code put the quarter in use on a different weekday than the old rule would have, both then ask a
still-missing company once a week on different weekdays, so a company whose numbers first show up in DART after rolled deadline + 21
can switch up to 6 days later than on `main` (offline 2027-08 holiday case: 21 of 1,200 companies, one publish, 3 days). Offline
comparisons with `main` on twelve cases (3Q adopted early, an 800 day, two runs skipped, 2Q 2026 window close, 사업보고서 2026 with and
without an 800 day, top-100 churn with and without an 800 day, and three replays on the 11-21 company list) had no other day behind.

**Budget.** At most 300 extra calls a run, plus up to 2,500 while the quarter in use is inside its window. 2,500 + 300 is more than
the 2,474 listed companies, so in effect every company still missing the quarter in use is asked once a run (in the offline cases at
most 905 late calls a run for 1,200 companies and 886 for the 2,474 on the live list). Each company newly found for the quarter in
use also makes one first-time call for last year's same quarter (the same call `main` makes when it finds it). A stored answer is
asked at most once a KST day per cache (by `at` and `lt`); a failed answer is not stored, so a second start on the same day (after a
failed publish) can ask it again, and can ask entries the first start left under the cap.
- **Dry runs** (`DRY_RUN=true`) get only the 300, never the 2,500, and log it ("시험 실행(DRY_RUN): '현재' 분기 … 더한 호출 2,500회를 쓰지
  않아요"). The late path is still exercised.
- **Day guard** (`DART_LATE_DAY_STOP` = 10,000): the cache's meta keeps that KST day's DART calls (`dartDay` {d, n}, added at every
  save, counted from the run's start day plus any midnight it crosses). When the count is already past 10,000 when a run starts its
  late asks, the late asks are off for that run, with a loud "!! DART 마감 뒤 매일 다시 묻기를 이번 실행에서 쉬어요: 오늘(KST …) 이 보관본의
  DART 호출이 벌써 N회" line. The old rule's calls are never limited by it. The count lives in each cache: a run sees the calls of the
  earlier runs that saved into the cache it restored (on `main`, that day's earlier `main` runs), not other branches' dry runs. An
  old cache without it starts from 0.
- **Switch day:** the run that first puts a quarter in use costs about 5,000–8,700 calls for the publish alone (`main` too): this
  year's and last year's same quarter for every company not yet asked (about 2 × 2,400), plus its usual calls (about 670 disclosure
  calls, up to 300 re-checks, up to 800 re-reads, and any 7-day re-asks due that day; real runs had at most about 200 "not filed yet"
  answers in a day; the 3,300 in the offline replay is an artefact of its seed run). Other window days cost about 750–1,800. All stay
  under `DART_FULL_TARGET` (16,000 a run).
- **Daily limit (20,000):** a switch-day publish plus a full-DART run (estimate up to 16,000), or plus several branch dry runs that
  start before it without that day's answers, can pass it, with or without this change; the run that hits it stops on 020 and
  publishes nothing. So avoid a full-DART run in the week after a quarter deadline, and see **Dry runs** below.
- Offline replay on the 11-21 company list (2,474 companies, 3Q showing up in DART's API from 11-10 to 11-25, 2% never): the quarter
  is in use from 11-17 (old rule: 11-23); late calls a run 69, 604, 424, 259, 209, 144, 0, 62 (11-17 to 11-25; 0 on 11-24, the old
  rule's 7-day day); every company whose 3Q had shown up was on 3Q the same day.

**Log lines** (DART step): `DART 마감 뒤 매일 다시 묻기 창: 2026.3Q 마감 2026-11-14 → 다음 거래일 2026-11-16 · 아직 없는 재무제표
항목을 2026-12-07 까지 매일 …`; `분기 판단: … 이 70% 가 안 돼 상위 회사의 아직 없는 항목을 다시 물어요 — 계획 P건 (한도 밖 R건) · 물음
A회 · 제출 a곳 → b곳` (only when there is something to ask; `!!` when the cap left some, or A > 0 and nothing new came);
`DART 마감 뒤 매일 다시 묻기 계획 (분기 판단 뒤): P건 (남은 호출 L회 · '현재' 분기 … 2,500회 더)` (`!!` when the cap leaves some); and
at the end `DART 마감 뒤 매일 다시 묻기: 오늘 다시 물음 A회 → 새로 냄 F · 아직 없음 W · 연결 문제 · 점검 · 읽지 못함 X · 다음 실행으로 남김
L건 (why)` (`!!` when L > 0 or calls failed; L counts only entries a later run will really ask; the reason says whether DART
stopped or the cap was reached). A 000 answer that can't be read counts as failed, not as 새로 냄.

**Gate row `분기 판단 (corp.json qPick · 경고만)`** (`validate_data.check_q_pick`). The run writes its choice to corp.json
`qPick` (`{"v": 1, "cur": "2026.3Q" or null, "top": 100, "filed": {"2026.3Q": 64, …}}`; the app does not read it). The row checks
this year's 1Q, 2Q and 3Q reports only: it warns when the quarter in use is still an older one more than 10 days after that
quarter's deadline (rolled to the next KRX trading day), naming how many of the top 100 have filed it. From January 1 to about late
May it has nothing to check, and it never checks the 사업보고서. It only warns, in every mode, also when its own check crashes. A file
without `qPick` (before this change, or a DART-off run) is read from the newest `bq`. **If it warns:** check the DART step's log for
the lines above. "제출 a곳 → a곳" day after day means DART's API still lacks the numbers (nothing to fix; the site shows the older
quarter, which `bq` labels). A missing re-ask line is normal from deadline − 7 to deadline + 2 (the old rule asks daily then) and on
a second run of the same day (everything was asked that morning); after deadline + 2, a first run of the day under 70% with no
re-ask line and no "다시 묻기 창" line is a bug (fix the code, never the gate row).

**Dry runs.** During a deadline window (deadline − 7 to rolled deadline + 21), start branch dry runs only after that KST day's
publish, on a branch with no older DART cache of its own: a branch restores its own older cache first (GitHub's cache order) and then
redoes everything asked since (a whole switch again, about 3,600 calls instead of about 500), and a dry run started before the day's
publish repeats the publish's calls. A dry run on a new branch after 3Q is in use exercises only the post-adoption part (missing
entries of the quarter in use, to 12-07). A dry run on the same KST day as a publish that put a quarter in use makes 0 late calls:
that morning's run already asked every missing entry, so run it on a later day (11-25 or later for #180). The first full use of the
second count is the next quarter that sticks below 70% after its deadline, and of the 사업보고서 window, April 2027. The offline
replays (`fake get`) cover the rest.

**Rolling back #180**: a revert PR. The old 7-day rule returns, the gate row goes with it, and the next publish's corp.json has no
`qPick` (no data run needed).

## DART: re-reading corrected reports (정정 공시 다시 읽기, since #295)

**Why.** A 사업보고서, 반기 or 분기보고서 found in DART (status 000) is cached and only re-checked after 90 days
(`DART_REVALIDATE_DAYS`). A correction ([기재정정]) filed sooner was never read: on 12-24, 6 companies showed figures from a
superseded report (412540 제일엠앤에스: PER 9.8 and EPS 400 from the old report; the correction shows a loss, EPS −1,725, and equity
−789.7억). REITs with 6-month terms file two 반기보고서 a year under one DART key (that year, 11012); the second one was never read
either (7 REITs, worst 350520: EPS 227 → −46).

**Rule now** (`fetch_data.dart_corr_start` · `dart_corr_scan` · `dart_corr_pick` · `dart_corr_due` · `dart_corr_expire` ·
`DartClient.report` · `dart_corr_end`):
- Once a KST day, the first run that calls DART pages through DART's list of periodic reports (`list.json`, `pblntf_ty=A`,
  `last_reprt_at=Y`, 10-day chunks) from 3 days before the last day it finished (`DART_CORR_OVERLAP`). With no saved state, or one
  older than 50 days, it starts 50 days back (`DART_CORR_BACK`), never more. The state lives in the DART cache's meta
  (`corrScan`: `to`, `day`, `pend`), so it is lost only with the cache. A saved end later than today counts as missing (50 days
  back, loud). A 10-day chunk with more than 45 pages (`DART_CORR_PAGES`; the busiest seen is about 32) is read one day at a
  time; a single day over 45 pages stops the scan loudly and the next run starts from that day.
- Each listed report of a stock in our list maps to a cache key: 사업 → (year, 11011), 반기 → (year, 11012), 분기 → (year, 11013)
  for a period ending January–June, (year, 11014) for July–December (right for December and March year-ends; June and September
  year-ends are the other way round, see below). [첨부정정] and [첨부추가] are skipped (attachments only). An original (not
  [기재정정]) 분기보고서 is never marked: a saved quarterly key never gets a second original, and for June and September
  year-ends the month rule would put their 1Q original on their 3Q key (review of #295, S1). Second originals that do land on a
  saved key are the REIT 반기 and 사업보고서, and those are marked. A quarterly key whose saved or re-read report was filed in or
  before the month the listed report's period ends holds another quarter (`dart_corr_other_q`; a report is always filed after
  its period ends), so it is dropped without an alarm and logged as `다른 분기의 키라 … 뺀 N` (950210 in dry run 1).
- A key is marked for a re-read when its saved entry (000) is older than the filing: the entry's receipt number (`rc`, stored on
  every 000 entry from now on) is lower than the filing's, or, for entries saved before this change, by the saved date: a
  correction counts if the entry was saved before it or up to 3 days after it (`DART_CORR_MARGIN`, because DART's statement API
  can lag a correction; such a key is re-read once and then has `rc`); an original counts only if filed after the save. This
  covers corrections and the REIT second half-year report.
- A marked key is re-read only when the run really uses it (the `fy` statements and dividend table, the `bq` quarter and the same
  quarter a year earlier), at most once a day, up to 60 a run (`DART_CORR_PER_RUN`; the rest carry to the next run). A reply
  that isn't 000 keeps the saved entry. If DART still serves an older receipt number than the list (DART's statement API can lag a
  correction by a day, e.g. 365340 on 12-24), the key stays marked and is tried again the next days. 5 days after it was first
  listed (`DART_CORR_PEND_DAYS`), a key still not read is dropped: loudly if the run used it (`!! … 5일 안에 새 보고서로 읽지 못해
  그만해요`, names and receipt numbers), quietly if no run used it (a quarter the site no longer shows). The 90-day re-check still
  covers it later.
- Off in `dart=full` and empty-cache runs (everything is read anyway), on runs that don't call DART (same-day re-runs) or after
  DART stopped, and when that KST day's DART calls already passed `DART_LATE_DAY_STOP` (10,000). It never bumps the cache version,
  never deletes entries and never runs a full-DART run. Log lines only: no screen text, no gate row, nothing that can stop the publish.

**Budget.** List: 1–3 calls on a normal day, about 20–60 around a filing deadline (a deadline day has about 19 pages), at most 80
a run (`DART_CORR_SCAN_MAX`); about 40 on the first run (50 days with no state). Re-reads: a few a day; the first catch-up after
the merge is about 105–150 keys (23 corrected 2025 사업보고서 × statements and dividend table, about 52–63 corrected 2026.3Q
reports, 7 REITs, plus a few dozen saved within 3 days after a correction), so two or three daily runs at 60 a run. A run whose
list scan cannot connect to DART re-reads nothing (`!! … 목록이 DART 에 연결하지 못해 이번 실행은 다시 읽지 않아요`).

**Log lines** (DART step): `DART 정정 공시 목록 (정기보고서 · list.json pblntf_ty A · 최종본): 2026-11-05 부터 읽은 끝 … · 호출 N회 ·
우리 종목의 정기보고서 R건 (정정 C · 정정이 아닌 보고서 O · 첨부만 바꾼 것 S건 뺌 · 정정이 아닌 분기보고서 Q건 뺌[ · 다른 앞 표시 ·
읽지 못한 줄]) → … 다시 읽을 항목 새로 K건` (`!!` when it could not finish or started from the 50-day floor); `DART 정정 공시 다시
읽기 대상: P건 …`; at the end of the DART step `DART 정정 공시 다시 읽기: 새 보고서로 읽음 A[: names when 20 or fewer] · DART 가 아직
예전 보고서를 줌 B · 연결 문제 · 000 아님 · 읽지 못함 C (저장된 값 그대로) · 한도(60)로 다음 실행에 D · 남은 대상 E건` (`!!` when B, C or
D is above 0); and, only if the dividend checks (DivWhy, share counts) re-read something after that, the same line again with
`(배당 이유 확인까지 합쳐)` and the totals.

**Known limits.** June- and September-year-end companies (a handful: 169330, 334970, 005390, 900120, 900290, 950210 with June; 003610, 008870, 017250,
042520, 084440 with September) number their quarters the other way round. Their original 분기보고서 are never marked (above). A
[기재정정]분기보고서 from one of them can still mark their other quarter's key: if the site uses that key, it costs one re-read,
then the reply shows a report filed before that quarter ended and the key is dropped quietly (above); if not, nothing is called.
Dry run 1 found this for 950210 (a June year-end 1Q correction) and the original-report case for 900120 and 900290, which the
rule above now skips. Restated prior-year figures inside a
newer report are still not used: re-reading only a corrected 사업보고서 leaves the TTM mixing the corrected year with the
prior-year quarter as first reported (after the first run: 412540, 040350, 223310). Follow-up: use the current report's restated
prior-year comparatives.

**Rolling back**: a revert PR. Entries keep their `rc` (unused) and the cache keeps `corrScan` (unused); nothing else to undo.

## Roll back

- **A bad code release** (the app looks broken after a merge): Claude opens the merged pull request, presses
  **Revert**, and merges the revert pull request. The deploy runs by itself after the merge. Ask: "뱁새 마지막 머지를
  되돌려 줘." The same applies to a merge whose deploy was blocked by the deploy check: the site is still fine, but
  `main` is ahead of it until the revert.
- **#184 (the 기록 split count, 2026-11-24): fix forward, don't plain-revert.** After #184 a user's records can come to a state
  only #184's count reads, around a split whose ratio leaves a fraction of a 1/10,000 share. Two ways: a sale only #184's count
  accepts (e.g. 1 + 1 DD shares bought before 2026-06-24 and both sold with a date before it), or any record the user saves for
  a stock whose earlier records main's count reads only without the split: the record stores data.json's split with it
  (`records.withRecord`, so the store's check reads it on today's basis), e.g. 10 DD bought and 5 + 5 sold before 06-24, then a
  DD purchase or dividend recorded today. Main's code before #184 reads such a portfolio as "sold more than held".
  On a plain revert, or in a tab still open from before #184, it sets that portfolio aside: `store.js` readStore (:1710–1711)
  leaves it off every screen, 포트폴리오 says "이전에 저장한 기록을 읽지 못해 따로 보관해 두었어요." (`portfolio.jsx` :244) and
  recording waits for the next save. Nothing is lost: the stored text stays as it is, the first save copies it whole to
  `baepsae2.v1.unreadable.<time>` (`store.js` :1792; main never removes that copy, `readCopy` :929 and `dropCovered` :1455, and
  기록 내보내기 carries it, `setAsideCopies` :1465), and a build with #184's count merges it back on the next start (`restoreMoved`
  :1325). So if #184 must be undone, keep `held.js`'s count (and `lots.withStoredSplitsChecked`) and revert or fix only the part
  that is wrong; a plain revert hides those portfolios until the count is back. The app's automatic split save never stores
  a split main's count would refuse; only a record the user saves (above) does.
- **Bad data** (the numbers are wrong and the gate missed it): Claude reverts the last commit on the `data` branch
  (since v17.6 3b there is no data commit on `main` to revert), then starts **Actions → Deploy → Run workflow**. Users get
  the previous day's data back within about 15 minutes (a deploy started by hand runs the deploy check). Ask: "뱁새 어제
  데이터로 되돌려 줘." A daily run that was already running compared today's files with the bad tip, so its publish step
  refuses the reverted tip ("data 브랜치 끝이 이 실행이 비교한 직전 발행본과 달라요", red run, nothing written); the next run
  compares with the reverted tip and publishes normally. That one red run is expected.
  **Rule: roll back bad data only with a revert commit on `data`, never a force push or a reset**, above all while a run may
  be active. After a revert, a run that started before it refuses to upload, ends red, and the next run starts from the
  reverted state. After a force reset to an older commit, that run's upload would be a fast-forward on top of it, which git
  accepts: the publish step looks at the tip twice (at the start and right before pushing) and refuses, but nothing covers the
  last seconds before the push.

## Where to look

- The issue list on GitHub, label `data-alert` (there is only ever one open).
- Your email: GitHub notifications (the issue mentions you) and healthchecks.io.
- The site's 기준 date, on your phone.
- GitHub → Actions: runs of 시세 데이터 갱신 (daily data), Deploy (puts code and data on the site), Watchdog, ci (tests on
  every pull request).

## How the pieces fit (since v17.6)

- **`main`** holds the code. Every pull request must pass the `ci` check (build, all tests, phone-size smoke tests).
  pytest runs on two machines at once (since #221, 2026-12-07; job `빌드 · pytest · 글자 점검 (1/2)` and `(2/2)`): `tests/conftest.py`
  `--part N/M` gives each machine whole test files, every file to exactly one part, and prints
  `· pytest 몫 N/M: 시험 파일 … · 시험 … · 나눔 지문 …` (the fingerprint must be the same in both parts' logs). The split comes from
  the checked-out test files weighted by size, not from what each machine collects, so a file that collects differently on one
  machine cannot push another file out of both parts; a test from a file outside the split stops the run (`tests/test_pytest_parts.py`).
  `main` has no branch protection yet (v17.6 Part 3c, after 3b): nothing on GitHub itself blocks a merge with red CI. Without `--part` (your own machine) everything runs. If one machine again nears the
  20-minute limit (`tests/test_workflows.py` keeps every CI job at 20 minutes or less), add a part: `"3/3"` and change the
  others to `/3` in `ci.yml`; no test changes.
- **`data`** is a branch that holds only the four data files (`data.json`, `corp.json`, `disc.json`, `macro.json`). Only
  the daily run writes to it, and only after the publication gate and (since 2026-11-12) the screen check passed: each
  leaves a fingerprint (sha256) of the four files it checked, and the upload refuses any file that doesn't match either
  one. It never force-pushes. A run that does not publish (below the backup-day coverage floor, or a same-day run that is not
  better: "Backup days: coverage floor and same-day updates", since #161) writes nothing.
  Since v17.6 3b it is the data's only home: `main` has no data files (their history stays in `main`'s history), and the daily
  run starts from the `data` tip and publishes only on top of it ("The previous publish" below).
- **Deploy** builds the pages from `main`, takes the four files from `data`, runs the gate's `--live` check on exactly the
  folder it is about to publish (and, when the code changes, the three real-data checks: "The deploy check" above), and
  only then publishes. It runs after every merge to `main` and after every daily run
  that published new data. To know whether a daily run published, it reads that run's step "data 브랜치에 올리기"
  (success → deploy; skipped or failure → no deploy unless the site is behind, below; the whole `update` job skipped, as on
  a start that found the data already published → the same). Since 2026-12-09 it waits for that answer: GitHub can report the run finished well
  before the step's result is readable (on 12-09 the deploy asked seconds after the run ended, read nothing, skipped, and
  the site kept the day before's data until the deploy was rerun by hand; the watchdog, asking 40 seconds after, could
  not read it either). While the `update` job is missing or unfinished, has no steps yet though it was not skipped, lacks
  the step, or the step has no result, or when the API call fails, it asks again every 10 seconds, 12 times (about 2
  minutes). If it still can't read it, it deploys with a loud warning ("배포 판단 · 단계 결과 못 읽음"): `data` only ever
  holds files that passed the gate and the screen check, and the deploy checks them again (since #226 that deploy always
  runs the pre-deploy screen checks, `DEPLOY_CATCHUP=1`: the run it read nothing from may not have made that data). Since #226 (2026-12-09), when
  a daily run uploaded nothing it still asks whether the site has the `data` branch tip: it compares the tip commit's time
  with when the newest successful Deploy's step "data 브랜치의 데이터 받기" started (more than 30 seconds later → the
  site has it). If not, it makes a catch-up deploy with the warning "배포 · 사이트가 data 브랜치보다 뒤처짐", and that
  deploy always runs the pre-deploy screen checks (`DEPLOY_CATCHUP=1`). Why: Deploy runs share one queue that keeps only
  one waiting run, so a "nothing new" Deploy can cancel a publish's waiting Deploy (seen 12-03). It does not compare the
  site's own data.json: the Pages CDN ignores query strings and can hand out the old file for a while after a deploy. If
  it can't tell, it doesn't deploy and warns ("배포 판단 · 따라잡기 확인 못 함"; the watchdog checks the site itself). Time
  limits inside the decide job's 5 minutes: 20 s per API call, 60 s to walk back through past Deploys, 60 s for the fetch;
  past them it counts as can't tell. The 30-second margin assumes the daily run pushes the data commit right after making
  it; if a retry or wait is ever added between the two, raise `DEPLOY_CATCHUP_MARGIN`. It catches up data only: a push
  Deploy (a merge) cancelled while waiting still leaves the site on the old code until the next deploy. If a
  published run is ever not deployed anyway, rerun that Deploy run (Actions → Deploy → Re-run all jobs).
  Settings → Pages → Source has been **GitHub Actions** since 2026-11-06. Never switch it back
  to "Deploy from a branch": GitHub would then serve `main` as it is, without the publication gate and with the `docs/`
  folder, whose licensed pictures must not be offered as downloads. Deploy leaves `docs/` out of the site.
  Since 2026-11-12 Deploy also leaves out the development folders and files the site never reads (`tests/`, `tools/`,
  `data/`, `styleguide/` and the build and pipeline files at the top; the two lists are in `tools/assemble_site.py`) and
  refuses to publish if one gets in. A branch deploy would serve them again, including the test data under `tests/`.
- **The previous publish (직전 발행본, since v17.6 3b).** Before it collects anything, the daily run's step "직전 발행본 받기"
  (`tools/prev_data.sh`, no token: the repository is public) reads the `data` branch tip, writes its four files into the
  workspace and records the commit in `$RUNNER_TEMP/prev-data.sha`. That one commit is "the previous publish" everywhere in the
  run: `fetch_data.py` reads the files (disclosure history, listing fallbacks, carried fields, same-day re-runs), the hold
  decision and the gate compare with it (`--prev-ref`), and "data 브랜치에 올리기" publishes only on top of it
  (`tools/push_data_branch.sh`: if the tip changed during the run, it writes nothing and the run ends red with
  "data 브랜치에 올리지 않음"; the next run compares with the new tip). What stops a run, before any download:
  - **No `data` branch, or its tip lacks one of the four files or has an empty one:** "직전 발행본 없음" (red). Do not start a
    bootstrap run to make it green: first find out why the branch or file is gone (a revert, a deleted branch). If the branch is
    gone, push its last good commit back as a new `data` branch; if the branch is there with a bad or empty file, add a revert
    commit on top (never a force push or reset, see "Roll back"). Then rerun. **bootstrap=true** (manual
    run only, never on a timer) is only for a repository that never had a `data` branch: it goes on without the previous
    files (warning "직전 발행본 없이 실행 (bootstrap)"), and the gate skips its comparison rows. One time only.
  - **The remote can't be read three times** (network or GitHub outage): red; the next scheduled run tries again.
  - **`fetch_data.py` started by the daily workflow with the files missing** (for example a run created before 3b merged that
    still uses the old workflow file but checks out the new `main`): "직전 발행본 파일이 작업 폴더에 없어요", red, before any
    download (`fetch_data.prev_files_guard`). Merge 3b when no daily run is waiting or running to avoid it.
  - A branch dry run with `prev_ref` compares with that commit instead of the tip (refused on `main`).
  - Tests that read the current publish (`tests/test_preview.py`'s real names, `tests/test_kr_two_source.py` and others) need the
    four files in the checkout: CI's checks job runs the same `tools/prev_data.sh` right before pytest. In a session, run
    `bash tools/prev_data.sh <file>` in the checkout (it writes the four files; `.gitignore` keeps them out of commits), or copy
    them in from a `data` branch clone.
- **The write token (since 2026-11-13, #113).** The daily run's checkouts no longer leave GitHub's write token in a file
  every later step could read (the credentials file the checkout's git settings point to). git gets it only in the
  publishing step ("data 브랜치에 올리기"; before v17.6 3b also "커밋 & 푸시"), through `tools/git_token_auth.sh`, after the step's
  receipt checks (the gate fingerprint is checked again inside `push_data_branch.sh`). The script runs only on a
  GitHub Actions runner. Its log lines:
  - "· 토큰 확인됨: GitHub 이 받아 줬어요" — normal.
  - "!! GITHUB_TOKEN 이 이 단계의 환경에 없어요" (the workflow file lost the step's `env`) or "… 공백이 있어요" (a broken
    token value); that step pushed nothing. Fix the workflow in a PR.
  - "!! 토큰으로 원격 저장소(origin)를 세 번 다 읽지 못했어요" — nothing was pushed by that step. Read git's own error
    line just above it. A token problem shows "could not read Username" / "terminal prompts disabled", "Authentication
    failed", "error: 401" or "error: 403" (revert, below). The network or a GitHub outage shows "Could not resolve
    host", "Failed to connect", "timed out", the 60-second limit, or "error: 5xx" (don't revert; the next scheduled run
    or a rerun publishes). "unable to access" appears in both, so read the rest of that line. Since v17.6 3b a failed
    "data 브랜치에 올리기" leaves nothing half-done: no data went anywhere, and the next run (or a rerun) publishes.
  - A scheduled run uses the workflow file of the commit it was created on but checks out the latest `main`, so the
    first run that proves #113 is one created after its merge commit (its "커밋 & 푸시" log shows "토큰 확인됨").
  - If a publish fails with a token problem right after #113 merged: revert #113 as a whole (never only
    `persist-credentials`, which would leave two auth headers), but keep `tools/git_token_auth.sh` in the revert for a
    day, so a run created before the revert (new workflow, latest `main`) still finds it. The first run created after
    the revert publishes normally; a manual run on `main` with dart=cache is not a full-DART run as long as the DART
    cache exists (check "DART 캐시: dart-cache-v3-…" in its log).
  The data-collection and gate steps still receive the token for read-only GitHub API calls, so a tampered tool in the
  same job could still reach it: this narrows the exposure, it does not close it. Splitting a read-only job from the
  publishing job is the follow-up.
- **`data/market_holidays.csv`** (v19.1c) lists every weekday the Korean exchange (KR) or the NYSE (US) is closed, for
  whole years (now 2026–2027). From it each publish records `nextPub` (the next morning new data is due: the earlier of
  the two markets' next trading days, plus one day) and `staleAfter` (that day's last scheduled start, 14:47 KST, plus 2
  hours). Once the app part ships (a later PR), the app shows its stale warning when `staleAfter` has passed without a
  newer file; weekends and holidays stay quiet. GitHub starts afternoon runs 7–8 hours late, so at `staleAfter` the
  day's retries may not have run yet: the warning then means "the morning publish was missed".
  Keep the table current:
  - Add a 임시공휴일 or an NYSE special closure (e.g. a national day of mourning) as soon as it is announced. Without it,
    the morning after such a day gets a false stale warning, and the gate's '다음 발행 예정' row warns ("예정일이 오늘 이전").
  - Add the next year's rows every December (KRX publishes its holiday list in late December; the NYSE list is out
    years ahead), with a source in every row and at least 8 weekday closures per market and year. The table only sets
    the warning time, so it never stops a run or a publish (Jack, 2026-11-07): when it is short, missing or broken, the
    run logs it loudly, the gate warns (the 09:13 morning check reads it) and days past the table follow the weekday
    rule, so a warning may come a day early around a holiday, never late. The gate warns from 45 days before the
    table ends.
  - The gate also warns when the last 90 days of index bars disagree with the table (a missed or wrong holiday); the
    index bars are right (one-off holidays and US mourning-day closures come at short notice). Every problem with
    `nextPub`/`staleAfter` warns and never blocks a publish. After a table edit, the live-site check may warn once
    (the published file was computed with the old table) until the next publish.
  - The 2027 KR rows 노동절 대체 휴일 (5/3) and 제헌절 대체 휴일 (7/19) follow the 2026 law changes and still need KRX's
    own notice.
  - The app keeps its own copy of the closed days in `src/v2/tradedays.js` (Jack, 2026-11-19: on late data the daily check
    keeps running on the last close for up to 5 trading days, counted per market). After any edit to the table, copy the
    same rows there and rebuild `app.html` (`bash build-app.sh`) in the same PR: `tests/test_late_check.py` fails while the
    two differ. Days past the app's copy count every weekday, so a missing year can only stop the late check earlier.
- **Exchange-rate history and stock splits** (v19.6a data, for 2.0's 팔았어요 · 배당 받았어요; three gate rows, stricter only):
  - `macro.json` `fxHist` = `{asOf, final, rows: [[date, rate], …]}` from 2016, plus `fxHistSrc` (where the rows come from) and
    `fxHistFresh` (the last day the run read that source itself). A US record dated in the past saves the rate of its own
    date: that date's row, or the last row before it (a weekend or Korean holiday uses the last row before). **Contract,
    for every source: rows speak only for dates on or before `asOf`. The app refuses any later date, except today, which
    uses `data.json` `fx` when the data is fresh.** A date with no row on or before it is refused too (under ECOS:
    2016-01-01 to 01-03, before its first business day). "Today" is Korea's date and, for a dollar record, also the US trade
    date of now (#191, audit 2.1): New York's date, rolled over at 20:00 New York when the overnight session (주간거래) starts
    booking the next trading day (`format.usTradeDay`; it differs from Korea's date from 00:00 to 10:00 KST in winter, 09:00
    in summer).
  - **Temporary rates (Jack, 2026-11-27, #191):** "not at today's rate. Save it right away at the latest available rate,
    marked temporary, and replace it with that date's official rate automatically when the morning data arrives." A dollar
    record dated "today" (either date above) that the history does not have yet is saved at once at `data.json` `fx` (the
    newest rate the data carries, whichever source the run took it from; `fxSrc` says which when present) and marked
    `rateTemp: true` on the record (`records.rateFor` · `ratePart`). From 10:00 to 24:00 KST (09:00 in summer) that is every
    new US record: it stays marked until the next morning's publish. Each start of the app, and each change of the records,
    `records.withOfficialRates` (app.jsx, only when the records can be written, said in the console with counts) replaces the
    rate of every marked record whose date the loaded history covers and drops the mark: its own row; a date that never gets
    one (a weekend, a Korean holiday) once a later row exists, then the last row before it (as above; a Sunday record waits
    until Tuesday morning's publish, which has Monday's row); never while the history ends before the date or ends on it with
    a last row not marked final. A sale of a holding put in by amount keeps its won amount (its dollar price moves with the
    rate). While a record is marked, each screen that counts it says "지금은 최근 환율로 저장했어요. 이 날짜의 환율이 들어오면
    자동으로 바꿔요." once (`rec.rateTemp`): the stock's record sheet (also right after 저장), 팔았어요's form (its 산 가격보다
    counts a saved temporary purchase), the sheet after a full sale, 매수 계획's 기록했어요, 내 수익, 홈 (above the money cards and
    이번 주 정리), 포트폴리오, 연말에 확인할 숫자 and 종목 바꾸기 (where 팔고 빼기 · 팔고 바꾸기 return). Not for the sale being typed
    before 저장 (nothing of it is saved yet), and the CSV export carries the temporary rate without a
    mark (it leaves the app; a known limit). Stale data still refuses a "today" record (`rec.noTodayRate`); any other date
    after `asOf` keeps `rec.rateNotYet`. Records saved before #191 carry no mark and are never touched. Two tabs: a history
    entry is the same entry when its records carry the same ids (store.js `entryKey`), so a replaced record is never counted
    twice; entries of the same records that a build before #191 merged into two are made one on load
    (`store.withoutTwinEntries`, console count). **If #191 is reverted**, marked records keep their temporary rate, the
    older build reads them as ordinary rates (no line, no replacement); once #191 is deployed again it replaces the ones still
    marked.
  - **Which date a record uses (for the app):** the US trading date of the purchase, sale or dividend, as the user typed
    it. The forms open on the US trade date of now for a dollar stock (`records.recordToday`; 매수 계획's 샀어요 dates its
    dollar rows so when its date is left blank) and on Korea's date for every other stock; any date up to Korea's today
    can be typed. Row D of each source means:
    - `ecos_close`: the Seoul 15:30 close on Korean business day D (ECOS 731Y003 · 0000003). ECOS posts it during the
      night (it was there by about 02:00 KST the next day; the exact time is not published). If the 06:40 run finds it
      missing, the history simply ends one business day earlier, the gate warns (holiday-table check below), and that
      date can be saved a day later.
    - `ecos_next`: the 매매기준율 published on the next Korean business day after D (= the average of D's own Seoul
      trading; ECOS 731Y001 · 0000001). The newest one has no row yet, so `asOf` is the business day before it.
    - `ecos`: the 매매기준율 published on D (the average of the previous business day's trading).
    - `yahoo_next`: Yahoo's next-bar open, London midnight at the end of D (08:00 or 09:00 KST the next morning); at the
      06:40 KST publish the last row is the run's live `fx` and `final` is false.
    A weekend or Korean holiday uses the last row before it.
  - The source is one switch in `fetch_data.py`, `FX_HIST_SOURCE`: `ecos_close` (Jack's choice, 2026-11-13). Never
    change it without Jack: rates already saved in users' records would then mix two bases. Measured against the end of the US trading day D (Yahoo's next-bar open), 2,727 US
    trading days 2016-01 → 2026-11; the 06:40 publish columns cover every Tue–Sat publish 2016-02 → 2026-11:

    | Option | Median (record dated D) | p90 | p99 | Max | Days over 1% | Median if the user types the Korean date (D+1) | Yesterday's US session saveable at the next 06:40 publish | Extra wait otherwise (mean · max days) | US days not saveable at a 06:40 publish (mean · max) |
    |---|---|---|---|---|---|---|---|---|---|
    | `ecos_close` | 0.25% | 0.69% | 1.44% | 3.05% | 3.5% | 0.25% | 94.5% | 0.12 · 8 | 0.08 · 6 |
    | `ecos_next` | 0.27% | 0.77% | 1.46% | 3.80% | 5.0% | 0.19% | 0.0% (a Friday-night buy waits until Tuesday) | 1.59 · 11 | 1.10 · 7 |
    | `ecos` | 0.42% | 1.17% | 2.19% | 4.35% | 14.9% | 0.29% | 94.7% | 0.11 · 8 | 0.08 · 6 |
    | `yahoo_next` | (the yardstick) | | | | | | yes, but the last row is unfinished | | 0 |

    The worst publish for every ECOS option was 2017-10-10, after the long Chuseok holiday. ECOS rows are final
    (`final` true). Yahoo's daily series also has one-day spikes (2021-03-02, 2022-12-01, 2024-11-08) that ECOS does not.
  - If the source cannot be read, the run keeps yesterday's `fxHist` exactly as it was, as long as it came from the same
    source (sources are never mixed), however many days pass: its rows are still right for their dates and the app
    refuses dates after `asOf`, so dropping it would only refuse a 2019 purchase too. `fxHistFresh` does not move while
    kept. The one exception: if today's `fx` has moved more than 10% from the kept history's last value (only possible in
    a long ECOS outage), the history is left out, because the gate would otherwise block the publish. The gate row **환율 이력 (fxHist)** warns every day it is kept (with the number of days), when `fxHist` is
    missing (the app then refuses past-dated US records with its approved line, "환율 정보를 불러오지 못해 …", so nothing
    wrong is shown), when `fxHistSrc` is missing or unknown, and when ECOS's last row is older than the Korean holiday
    table says it should be (the business day before the publish, or the one before that for `ecos_next`; 14 days when
    the table does not cover the date). It also warns when a past row changed against yesterday's file (the first five
    dates are named), when `asOf` moved backwards, or when the source changed. **FAIL** means the history is broken: out of order, a gap of more than 14 days
    for ECOS or 7 for Yahoo, a jump of more than 10% between two rows, a value outside 900–2,000, not starting in the first
    week of 2016, `asOf` not the last row, a last row after today (or on today for `ecos_next` and Yahoo), a Yahoo history
    that does not end on `fxDate`, a last value more than 10% from `fx` (the two come from different sources and times;
    unit or currency mistakes are caught by the 900–2,000 range) or, when `fx` is the history's own last row (#192:
    `fxSrc.src` is not `yahoo`), more than 10% from that run's Yahoo value `fxSrc.yahoo.fx` (the same check, comparing the
    two sources again; a file without `fxSrc`, like every publish before #192, is judged exactly as before), `final` not
    true/false, or `fxHistFresh` after the publish date. Every rate saved from it stays in users' records, so never loosen the row; ask Claude to find the cause.
  - **Today's rate, `data.json` `fx` · `fxDate` · `fxSrc`** (2026-11-24, Track 2 audit 3.8, #192). `fx` is the last row of the
    run's `fxHist` and `fxDate` is that row's date, whenever the run read the history's source itself (`fxHistFresh` = the
    run's date; a same-day re-run whose ECOS read failed keeps that day's earlier history, which counts too: its rows are the
    real closes read that morning) and that row is not stale: under `ecos_close`, the Seoul 15:30 close of the last Korean
    business day ECOS has posted (normally the day before the 06:40 publish; one business day earlier on the ~5% of mornings
    ECOS has not posted yet; on a late manual run it can be that day's own close). "Stale" uses the gate's holiday table
    (`validate_data.fx_close_floor`): more than one Korean business day before the day the table expects
    (`_ecos_tail_min`); outside the table's years, more than 14 days before the publish. On a Korean holiday the Seoul market
    is closed and ECOS has no row, so the rate stays at the last Seoul close, with its date shown (추석 2025: 1,400.0 → 1,421.0,
    1.5% over 8 days; the largest 4-day gap since 2016 was 1.8%; the first publish after a long holiday takes the whole move,
    well inside the 5% `환율 변화` row). So "today's rate" and a past date's rate come from one source, and the date shown under a won
    figure ("원화는 {md} 환율 …", the 원/달러 tile) describes the number. US market values and 거래대금 in won, every "약 {won}"
    under a $ price, 내 수익, 연말 and new US records dated today all use it; nothing in the app changed. Before this, `fx` was
    Yahoo's last USD/KRW bar, still open at the 06:40 publish, under a past date: 11-21 showed 1,345.7 under 11-20 (that
    day's close 1,336.2, −0.7%); 11-24 showed 1,340.7 under 11-23 (close 1,345.9: 10 AAPL at $349.08 read 4,680,116원, now
    4,698,268원). How it is built: the US step builds `fxHist` first (Yahoo's value is the cross-check, ±10%, as before),
    takes the rate from it, then prices US stocks in won; `main` puts the same history into `macro.json` (ECOS is asked once
    a run, `ecos_fx_series_once`, failures included, so the two never differ). Yahoo is still used, and said, when the
    history was not read this run (kept from an earlier publish, missing, its last row stale as above, or the choice
    crashed): `fxSrc` = `{src: "yahoo", why: noHist | kept | old | err, yahoo: {d, fx, final}}` and the log has a `!! 환율(data.json fx)`
    line. Its `fxDate` is the bar's own date only once the bar has finished (London midnight, 08:00/09:00 KST); an unfinished
    bar is dated the run's Korean date, never a past close. `fxSrc.yahoo` always records Yahoo's bar (date, value, finished)
    for comparison; when `fx` and Yahoo's value differ by more than 2% (normal days: median 0.25%, 99% 1.44%) the log line
    is `!!`. Gate row **환율 출처 (fx · 경고만)** (warning only, never fails): passes when `fx` equals the `fxHist` row of
    `fxDate` (to one decimal); otherwise it warns and names the source and reason (Yahoo, no row for that date, a mismatch,
    or a file without `fxSrc`, as the 11-24 file was). It also warns when `fx` is more than 2% from `fxSrc.yahoo.fx`, when
    the value is unfinished (`fxSrc.final` false, only possible under `yahoo_next`), and when an ECOS close's date is stale as
    above. The 3-year Yahoo series still feeds US `vol` in won and the won gold and
    silver series (history, not a day's rate); `fetch_data.fx_official`. The 데이터 출처 page names the source as "환율: 한국은행
    경제통계시스템(ECOS)" (Jack, 2026-11-27; `src/info.jsx`).
  - `data.json` `splits` lists every US stock split since 2016-01-01 (`splitsFrom`), `[code, date, ratio]` (ratio = new
    shares per old share; the date is the first US trading day on the new count, or the ex-date for a stock dividend).
    It is "Yahoo plus fixes", not guaranteed complete: a small stock dividend Yahoo leaves out is only there if someone
    added it to the override table. Where the rows come from, every run:
    - the committed seed `data/us_splits_seed.csv` (129 Yahoo splits 2016-01-01 → 2026-11-12, read once on 2026-11-13 and
      reviewed) with `data/us_splits_seed_codes.txt` (the 773 stocks it covers), plus `data/us_splits_seed_more.csv` with
      `data/us_splits_seed_more_codes.txt` (the 28 stocks added by hand on 2026-11-14, read 2016-01-01 → 2026-11-13: AZN,
      BTI, GSK and SONY have a split; see "US stocks added by hand");
    - yesterday's file (every row is carried forward, also for stocks that left the list);
    - what Yahoo shows in the day's regular price download (about three years back, no extra calls);
    - for a stock in neither the seed nor yesterday's file, its history since 2016 (one call per stock, at most 20 stocks
      a run, so at most 40 requests with the one retry; new stocks first, then yesterday's `gap` in order, so a stock
      that keeps failing never blocks the others). Stocks leave and rejoin the US list most days, so expect a few such
      calls a day (about 3–6), not zero. There is no 773-call download on `main`.
    A seed row only appears while its stock is in the day's US list (a seed stock that is out today, like AAON on several
    days in late October, gets its rows the day it rejoins); once published, a row stays even when the stock leaves.
    A split, once published, is never taken out. If Yahoo drops it, changes its ratio, moves its date by up to 10 days
    (same ratio), or lists the same ratio again on a second date within 10 days, the published row stays, the second
    date is not added, and the case is listed in `splitsInfo.diff` (gate warning; if both are real, add the second
    with an override row); those warnings are
    repeated every day until someone settles them with an override row. That also covers a ticker reused by another
    company: the old company's splits stay listed and warn until an "out" row removes them.
    `splitsAsOf` is the last day the run read Yahoo itself; it renews when the split column of even one stock was read
    today, so the 6-day loud warning does not fire during a near-total partial outage: then the warning gives the number of
    stocks not read (`noCol`), which is the thing to watch; `splitsInfo` also holds `noCol` (stocks it could not read
    today), `fixed` (the override table in effect) and `fixedKept` (override rows deleted from the code; see below). On a
    first publish (yesterday's file has no list) the run leaves `splits` out if any of the ten known splits is missing
    or if it could not read Yahoo's split column at all (gate warning "없음"), so a bad first day never blocks the publish.
  - Yahoo also writes spin-offs as "splits" with ratios like 1253:1000 (GE, GE Vernova); those are not share-count
    changes, so only clean ratios are kept (the reduced fraction has a side of 20 or less: 10:1, 1:15, 3:2, 21:20).
    Real events Yahoo writes wrongly or leaves out are in `SPLIT_OVERRIDES` in `fetch_data.py`, each with its source:
    RYAAY 2024-09-30 ×2.5 (ADS ratio change, not a spin-off); UL 2025-12-09 8:9 (a share consolidation on the Magnum Ice
    Cream demerger day; Yahoo writes ×0.888); HLT 2017-01-04 and DD 2019-06-03 1:3 (reverse splits on a
    spin-off day); WTW 2016-01-05 (2.649 → 1) and TRI 2018-11-27 (×0.9079) and 2023-06-23 (×0.963957) share
    consolidations; HON 2026-06-29 1:2 (a reverse split on the Honeywell Aerospace spin-off day, Honeywell 8-K
    2026-06-05; Yahoo writes 1907:2000); CBSH's 5% stock dividends Yahoo misses (2016, 2017, 2019, 2022, 2023). FERG's 2018
    consolidation is left out: the US-traded security then was a different one (FERG is on the NYSE only from 2021-03-08),
    so no FERG record can predate it. GMAB's 2018-05-01 5:1 stays (from Yahoo, in the seed): the Nasdaq ADSs (2019) come from
    the same ADR program that traded over the counter as GMXAY before, so an earlier holder's record is the same security.
  - **To correct a split** (in a small PR): a split that should not be there gets an "out" row (ratio `None`) with its
    source; a wrong ratio gets an override row with the right ratio; a wrong date needs an "out" row for the wrong date
    plus a new row for the right one (if Yahoo already shows the right date, the "out" row alone is enough: the new date
    appears the same day). Never delete an override row: a deleted row stays in effect (taken from yesterday's
    file, listed in `fixedKept`, gate warning) until it is changed to `None` or a new ratio, so the published list never
    jumps by accident. "Out" rows are published in `splitsInfo.fixed`, so the app can remove a split it stored.
  - 2.0 reads the list for every record (a record dated before a split counts at the new share count) and stores a split
    in a portfolio only when that stock's records lie on both sides of it; a stored split then stays even if the list
    changes later.
  - **주식 분할 목록 (splits)** fails on a broken list (shape, a ratio of 1 or outside 0.001–1000 or not clean unless the
    override table gives exactly that ratio, a date before 2016 or after today, the same stock and date twice, a new row
    whose stock is not in today's data unless it is an override row, a row the table says to take out, `splitsFrom` not
    2016-01-01), when one of the ten known splits is missing (AAPL 2020, TSLA 2020 and 2022, NVDA 2021 and 2024, AMZN
    2022, GOOGL 2022, WMT 2024, CMG 2024, HLT 2017), when `splitsAsOf` is missing or after the publish date, and
    when the list is missing although yesterday's file had one. When `splitsAsOf` is more than 5 days before the publish
    date it does not stop the publish (Jack, 2026-11-13: a minor source outage must never hold back everyone's data): the
    row turns into a loud warning that starts with "!!", and the run log prints a "!! 주식 분할:" line. What it means:
    Yahoo's split column has been unreadable for 6 days or more, so a split from those days is not in the list yet and
    a user's records around it would show the old share count. Check whether Yahoo is back; if a real split happened in
    the gap, add it to the override table by hand. It warns when the list is missing on a first day, when
    part was taken over from yesterday (`splitsSrc` kept or part), on any `gap`, `noCol`, `diff` or `fixedKept`, when one
    stock has two splits within 30 days (Yahoo may have written one split twice), on the day a stock first leaves the
    list (later days only list it under "확인할 것"), and for a split dated after the US price date.
  - **주식 분할 목록 변화 (직전 발행본과)** fails when a split from yesterday's file is gone or its ratio changed (the
    pipeline must never do that; an "out" row or a new ratio in the override table only warns). It warns for a new split
    from Yahoo whose ratio is not a whole number or one over a whole number (3:2, 21:20 …: a person checks it against the
    company's notice and, if it is a spin-off, adds an "out" row); rows already reviewed, from the committed seed or the
    override table with the same ratio, do not warn when their stock rejoins the list (AAON 3:2) and for a split dated more than 7 days ago that appears
    for a stock whose history was already read.
- **`logos`** is a branch that holds only `logos/` (company logo pictures plus `index.json`), made once from logo.dev
  Pro on 2026-11-06 and checked by eye. Deploy copies it into the site; if the branch is missing or fails its check,
  Deploy warns and publishes without logos (every company shows its coloured letter mark). Logos never go on `main`.
- **`logos-run`** is a record branch (not on the site) with the checked folder the logo tool works on: the same `logos/`,
  the switched-off pictures in `dropped/`, and the review records (`drops.csv`, `keeps.csv`, `adds.csv`, `review.csv`,
  `run.json`).
  To change one logo later: copy that branch into a new folder, switch a wrong logo to its letter mark with
  `python3 tools/logos/logodev_fetch.py --drop CODE --dir FOLDER` (or bring back a checked one with `--keep CODE`),
  push with `bash tools/push_logos_branch.sh FOLDER/logos`, run Deploy, then save the changed folder back to
  `logos-run` as a new commit. Never push the GitHub artifact of a logo run (`logo-dev-fetch`) as it is: that is the
  unchecked run, from before the review. To fetch one or two companies again (a paid lookup, 2 credits each: only with
  Jack's yes, and only while logo.dev is on a plan that allows it): run the logo job with `only` set to their codes (and `route` = `ticker` to skip the DART homepage), look at its
  artifact, then `python3 tools/logos/logodev_fetch.py --add-from ARTIFACT_FOLDER --dir FOLDER` adds the checked logos
  to the copy of `logos-run`; push and deploy as above.
  To retry every Korean letter mark at once (2026-11-07): run the logo job with `letters_only` (it reads `logos-run`'s
  `logos/`, `review.csv` and `drops.csv`, so pictures already rejected are not asked for again)
  and, if wanted, `extra_routes` (an ISIN lookup, 2 credits, and a brandmark lookup, 3 credits, only for companies whose
  ticker and homepage gave nothing usable; a brandmark wider than 2:1 is dropped). It refuses a cap above 2,000 credits
  ($20) unless `over_20_dollars_ok` is ticked, which needs Jack's yes first. Look at every new logo on its sheet: the
  automatic checks do not catch photos, banners, old logos or another company's logo. Add only the checked ones with
  `--add-from ARTIFACT_FOLDER --dir FOLDER --codes CODE,CODE` (a retry is never added whole), then push and deploy.
- **Group marks** (Jack, 2026-11-07): a company still showing a letter mark may get its group's main mark, only when
  its own website shows that same mark as its logo and the picture used is the group's main mark, never a sister
  company's own logo (e.g. not "SAMSUNG HEAVY INDUSTRIES" for 삼성전기). Look at both first, then
  `python3 tools/logos/logodev_fetch.py --group-mark CODE=FROM,CODE=FROM --dir FOLDER --reason "..."` (an exact copy of
  FROM's picture, flagged `group-mark`; recorded in `groups.csv`).
- **Homepage icons** (Jack, 2026-11-07): the company's own homepage icon from the site-icon survey
  (`tools/logos/site_icons.py` on `claude/logos-site-icons`), 96 px or more, every quality check, never the same picture
  as another company's logo, each looked at first. Jack asked for the largest icon: logos are stored at 128 px, so any
  icon of 128 px or more gives the same picture; for an icon under 128 px, check the site's other icons (link rel=icon,
  apple-touch-icon, manifest) and use the largest:
  `--add-site-icons SURVEY_FOLDER --codes CODE,CODE --dir FOLDER` (route `site`, flagged `homepage-icon`; `sites.csv`).
  Before the first homepage icon goes live, the 데이터 출처 line must read "회사 로고: Logo.dev, 일부는 각 회사 홈페이지.
  로고의 권리는 각 회사에 있어요." (Jack, 2026-11-07).
- After pushing the `logos` branch and running Deploy, check the live `logos/index.json` (its count and a new code).
  On 2026-11-07 a Deploy of the same `main` commit two minutes after another one reported success but the site kept
  the older files; running Deploy once more published them.
- A new paid logo run needs Jack's yes: after this run he moves logo.dev back to the free plan. Never delete the
  logo.dev account, because its terms cover the logos we host.
- GitHub switches off scheduled workflows in public repositories after 60 days without repository activity. Since v17.6 3b
  the daily data commits land only on the `data` branch, so don't count on them as activity; on the 1st of every month the
  watchdog switches both scheduled workflows back on through GitHub's API, which keeps them running. If GitHub Actions stops
  completely, healthchecks.io is the alarm.

## Known limits: 종목 바꾸기 in two tabs (v19.7a)

Each 바꾼 내용 저장 (and 팔고 빼기) saves the portfolio's targets as one set with its time; when two copies of the records
meet, the later set wins whole. One case still leaves the targets adding up to more or less than 100%: **both tabs changed
targets and also added or took out different stocks** (for example 담기 in one tab and − / + in the other gives 120%;
기록 없이 빼기 in one and − / + in the other, 75%; 팔고 빼기 in one and 담기 in the other, 80% or 120%; 담기 of two
different stocks, 120%). Nothing is renormalised behind the user's back. No record is lost, the 합쳤어요 line shows, and
종목 바꾸기 then opens at that 합계 (in the watch colour) with 합계를 100%로 맞추기. Until then the daily check reads each
target over the sum of the held stocks' targets, so the sum alone puts no stock out of its band.

## Known limits: plan weights in 종목 바꾸기 (v19.7a, `planW`)

Every save of a target set (바꾼 내용 저장, 팔고 빼기) writes each holding's plan weight next to it (`planW`). A holding whose
target was not changed keeps its number; the changed ones share between them what they had, so the weights always add up
to the same total. They share it in two pools (review S1): the changed stocks you hold share what they had (with a held
stock taken out), scaled by how their targets changed together; the changed stocks you never bought share the rest. The weight bands measure against that total, so changing some targets does not move the bands of the
stocks you did not touch (Jack, 2026-11-13). Before, the total was the planned share counts (`plannedQty`) added up
again, and rounding the changed stocks' counts could move an untouched band by up to about a point.

**The whole-share allowance stays (final review S2).** A stock's band is still widened by the gap between its whole
planned shares and its target: `plannedQty × planPx` over the stored total, minus the target. So a stock whose single share
is large against the plan (1 share = 27% in a plan that gives it 20%) reads 할 일 없음 after its target is changed too.
The allowance only ever widens a band.

**A changed stock reads as a brand-new plan (verification S-b, `planV`).** Measuring a changed stock's whole planned shares
against the stored total was not enough: a new `plannedQty` changes what the planned values add up to (550만 → 555만), and
on 800 random portfolios × 3 saves, 223 of 4,801 changed held stocks read differently from a brand-new plan with the same
targets, prices and amount — 142 calmer (a hidden warning: 더 안 사요 at 72% where a new plan says 45.9%, 할 일 없음 where it
says 일부 팔아요) and 81 stricter (45 extra 먼저 사요, 14 extra 일부 팔아요), with edges up to 19 points off (55 with one held
stock). So each save also stores, on every held stock whose target it changed, `planV`: the weight that brand-new plan gives
it (read from the planned share counts, as before planW) times the stored weights' total over the held stocks. The band
rule reads `planV` over that total, so the stock reads exactly as the brand-new plan does at that save, until what you
hold changes (the same 800 × 3 again, and 7 more seeds: 0 differ, 0 calmer, 0 new 일부 팔아요 or 먼저 사요; edges within
2.2e-16), and a later save that does not change it leaves it where it is. After a purchase of a stock never bought, or a
sale down to 0, every reading moves with what is held (that comes with measuring against the held stocks' weights), so
it drifts from what a brand-new plan would say by the rounding of the stocks involved. Stocks the save did not change keep their own reading (no `planV`, or the one
they had), so their bands still do not move.

- **A tab of an earlier app** (opened before this version) ignores `planW` and keeps reading `plannedQty`, which is still
  saved as a whole number. In that tab an untouched band can show slightly different edges, as before. Nothing is set
  aside, and the earlier app keeps `planW` when it writes.
- **A portfolio never saved by 종목 바꾸기** has no `planW` and is read exactly as before.
- **`planW` is read only when every held stock has a usable one.** If only some do (two copies met through an earlier
  app, a hand-made file), the bands read `plannedQty` and the console says so. A value that cannot be used (not a number,
  negative, or more than twice the plan's total; the same for `planV`) counts as missing, never as a reason to set the
  portfolio aside. The next save keeps every stored `planW` that exists and works out only the missing ones, with a
  console line. Stored weights are not used either when they add up to next to nothing against the plan's own values, or
  when one is so large that a stock with planned shares would read below a quarter of its target (its 먼저 사요 edge below
  0); the console says which. A save over weights none of which can be used, or that add up to next to nothing, works
  every one out again from the plan and says so.
- **The first save of a portfolio whose plan cannot be read** (a holding without a plan price, a dollar holding without
  the plan's exchange rate) stores no `planW` and the console says why; its bands behave as before this change.
- **Targets are read over the stocks actually held.** When a save moves weight between a stock you hold and one you never
  bought, the held stocks' targets add up to a different number, so every held stock's band moves. That is the existing
  rule for a plan only partly bought, not rounding. A save that changes held and never-bought stocks while the held
  stocks' targets keep their total (weight moved among held stocks, and among never-bought ones) moves no untouched held
  band (review S1: a fuzz of 400 such saves, 0 moved).
- **How exact "does not move" is.** A plan in won, any save after the first: the same to the last digit. The first save
  of an older portfolio (plan read from `plannedQty` before, from `planW` after): the same to the last digit when the old
  sum of the held targets was a clean number, else within about 2e-16 (the old lines keep that sum as it was). A plan
  with a dollar stock: within about 2e-16. Targets that are not whole % (3/7 of the plan): within about 1.5e-12, because
  the band rule takes the sum of the held targets to 12 decimals. No status changes in any of these.

## Known limits: stock splits in 기록 (v19.6a)

A portfolio stores a split from data.json's `splits` as soon as a saved record of that stock is dated before it, and keeps
it for good.

- **A ratio correction does not reach a stored split.** A fixed row with a new ratio (splitsInfo.fixed) changes what the
  screens apply from data.json, but a split already stored in a user's records keeps the ratio it was stored with. Only
  an "out" row (ratio `None`) reaches stored splits: the app takes that stored split out, or moves it to data.json's
  corrected date of the same stock and ratio, whenever the records still read back; otherwise it keeps it and says so in
  the console. When taking out or moving a split changes a stock's share count, that stock's 기록 sheet says "주식 분할
  정보가 바뀌어서 주식 수를 다시 계산했어요." for the rest of that visit (the console names the count before and after).
- **A wrong date corrected more than 10 days away, with a record between the two dates that needs the old one.** The
  stored split stays at the old date (the records need it) and data.json's corrected row is applied too, so those
  records can count the split twice; the console names both dates. Within 10 days (the pipeline's same-event window)
  the two are one split and only the stored one applies.

## Korean stock splits (한국 주식 분할, since #186 — Jack 2026-11-23, Track 1; three checks and splits without a filing, Jack 2026-11-27)

`data.json` `splits` now also holds Korean 액면분할 · 주식병합 rows, in the same shape and meaning as the US rows
(`[code, date, ratio]`: from that date one old share is `ratio` new shares; 10:1 split 10, 5:1 merge 0.2). Korean rows are
the ones whose code starts with a digit (`fetch_data.kr_split_code`). The app reads them with no change (`held.js`): a record
dated before the row reads at the new basis (quantity × ratio, price ÷ ratio, the same won), and the 기록 sheet shows the
Appendix 1 line for it (`split applied` / `merge applied`).

- **The date is the first trading day on the new share count** (신주권상장예정일 = 매매거래 재개일), never the board date or
  the legal effective date (신주의 효력발생일). Checked on the 49 split/merge filings the dividend check (`dvWhy`) had already
  read: 48 match a market event with the same ratio, listed 1–32 days after the legal date (median about 18; merges about 3
  weeks: 시큐브 131090 legal 2025-04-29, listed 05-20); the 49th (동국홀딩스) disagrees and is left out (below).
- **Three checks for every row** (Jack, 2026-11-27, answer 4: "yes, as long as the filing text is cross-checked against the
  change in share count and the price jump on the effective date"; `kr_split_checks`). A row is added only when the DART
  decision and that day's market agree on all three, and its receipt (`splitsKr.rows`, seventh field) names them with their
  values `{dl, shr, px, rule}`:
  - `dl` **filing**: the decision's 신주권상장예정일 is the market's day;
  - `shr` **share count**: that day's listed-share ratio fits the decision's ratio (a split ± 10%, `KR_SPLIT_SHR_TOL`, for a
    same-day issue or cancellation: 영풍 2025-04-25 ×10 had ×10.37; a merge exactly, ± 1% for the dropped fractions);
  - `px` **price jump**: previous official close ÷ that day's KRX base price (`Close − Changes`) — a split's base is the close
    ÷ ratio ± 1% (`rule` "split"); a merge's base is set by KRX's opening auction on the relisting day (알파칩스 117670
    2025-07-09: close 790, base 9,580, ÷ 10 would be 7,900), so it must be within ½ to 2× of close ÷ ratio
    (`KR_SPLIT_AUCTION_BAND`) and move more than 10% (`rule` "auction"; a halted day that repeats the last price is no jump).
  - **Market candidates (KRX):** the listed share count moved by more than 10% that day and the market alone passes the
    share and price checks (`kr_split_event`, in this order): the share count moved by exactly n:1 or 1:n (± 1%) with its
    price check (a split's base at close ÷ n, so a 무상증자 listing day is not one); otherwise the clean fraction closest to
    previous close ÷ base (± 1%) with the share count within 10% of it (5:2 splits). Daily candidates come from the recent final KRX lists (`kr_split_cands` on
    `kr_ref_links`' breaks, in `fetch_korea`, logged `· 한국 주식 분할 후보 …`). A day with no list file hides the base reset,
    so a Korean stock whose listed shares moved more than 10% since the previous publish is also read from Daum's daily rows
    (`kr_split_daum_cands`: one call each, at most 30 stocks, stops after 3 failures in a row or 120 seconds, loud line; the
    stocks not read are carried in `splitsKr.dq` and read on the next runs, for up to 50 days). KONEX stocks are not sent to
    Daum (Daum has no KONEX: HTTP 400), and a 4xx answer counts as read, not as a failure. 2016-01-01 → 2026-11-20 comes
    from the committed seed `data/kr_splits_seed.csv` (586 candidates: Daum's unadjusted daily rows, read once on 2026-11-23 for
    the 2,444 Korean stocks Daum has; the file is the same rule's output and its loader re-runs the rule on every line and
    refuses the whole file if one line disagrees). On 2026-11-27 the merge price check removed 13 seed lines whose share count
    fell exactly 1:n but whose base did not jump that day; of the 374 exact-share merges, the 361 kept have close ÷ base
    between 0.67× and 1.97× the ratio.
  - **Halted merges: two days** (review #186 round 1, Opus S1; `kr_split_pairs`). A halted stock's share count can fall
    exactly 1:n on one day (A) while its price repeats, and its base be reset by the ratio a few days later (B): 043220
    티에스넥스젠 2025-12-09 shares ÷ 10 at 171원, 12-10 base 1,710원. A and B are paired into one candidate when B is within
    `KR_SPLIT_PAIR_DAYS` = 5 trading days after A, the share count stays put in between (± 1%), and B's previous close ÷ base
    passes the price check for A's ratio. It is found the same way in the KRX lists (`kr_split_cands`: a base reset whose
    share change came up to 5 list days earlier), in Daum's daily rows and in the seed (column `price_date`). The candidate is
    dated A (`d`) with `dp` = B; the filing's listing date must be A or B, the row is dated that day, and the receipt adds
    `{dShr: A, dPx: B, dlOn: "shr" | "px"}`. A `nofile` entry adds B as a fifth field (blanking reads the windows from B);
    `pend` carries B as a seventh field. Of the 13 lines removed on 11-27, 6 pass as pairs and are back (000300 · 009310 ·
    011000 · 041590 · 043220 · 074610) and a scan of every stock's Daum history adds 1 candidate, 182400 엔케이젠바이오텍코리아
    2025-07-22 (review round 2, S3: it is **not** a 5:6 merge — shares ×0.8347 on 07-22, base ×1.359 on 07-23, most likely a
    capital reduction plus new shares the same day; the rule's share check snaps ×0.8347 to 5/6 within 1% and the merge band
    lets ×1.359 through). It stays in the seed as a market candidate, not as a split: only a filing that says 5:6 (×0.8333)
    with listing day 07-22 or 07-23 would publish it (a filing at ×0.8347 or any other ratio passes the market checks but is
    not a clean ratio, so it ends `diff`); any other filing, or none, leaves it unconfirmed and the stock's numbers across it
    are blanked with Jack's line, which is right (review round 3). Taking the line out
    would leave the event unseen (no live path reads a 2025 event), so the stock would show numbers computed across the jump;
    7 stay out:
    4 had no base reset by the ratio within 5 days (001230, 007700, 036630 twice: company splits or cancellations), and for 3
    Daum's row has no previous-close field and its change is against the old close, so the base cannot be read (017650,
    101140, 900260). All 12 stocks are live.
    **Two days in two runs** (review round 2, S1): when Daum shows A's share change and B has not come yet, the stock is not
    counted as read: it stays in `splitsKr.dq` (loud `· 한국 주식 분할: {code} 상장주식수가 {A} 에 …` line,
    `kr_split_pair_open`) and Daum is read again on the next runs until the pair completes or 5 trading days pass without a
    reset (B's run would not read Daum otherwise: the share count no longer differs from the previous publish).
    **A stock shown at its last confirmed close** (review round 3, S2): a halted stock is usually carried on backup-source
    days (`pxd`; on 11-27, 5 of the 7 seed pair stocks), so its row keeps the old share count and the change shows only on the
    day it trades again (B). Daum's window then starts at the previous row's `pxd` when that is earlier than the previous
    publish's date, so A is inside it. A stock missing from the previous publish and back today is read from Daum too (window
    from 50 days back, `· 한국 주식 분할: 지난 발행본에 없다가 돌아온 국내 종목 …` line), within the 30-a-run limit (the rest
    wait in `dq`); on days the list swings by a few dozen stocks this uses part of that limit.
  - **DART:** 거래소 수시공시 (I001) 주식분할결정 · 주식병합결정 (final corrected version, withdrawn ones dropped, the list
    paged up to 5 × 100). There is no structured API for them, so the original document is read (`parse_kr_split_doc`, the
    same fixed KRX form `dvWhy` reads): ratio = 1주당 가액 before ÷ after, listing date = 신주권상장예정일. If none matches and
    the candidate is a merge, 주요사항보고서 (B001) 감자결정 (`crDecsn.json`): only a 감자 by merging shares, read as the
    holder's ratio from the method text (`kr_split_cr_ratio`: exactly one "N주를 … M주로" / "N:M" ratio, equal to the 감자비율;
    text with 차등 · 최대주주 · 소각 is refused, code `cr`), and its 신주상장예정일.
  - **Confirmed** when all three checks pass against DART's exact ratio (a cached verdict is checked again on every run). The
    published ratio is DART's.
  - **A document DART does not serve** (status 014, e.g. 삼성전자's 2018 [기재정정]주식분할결정) never confirms a row: the
    event is left out with code `gone`. 800, 900 and any other status are retried next run (`fail`, nothing cached).
    삼성전자 005930 and 삼성전자우 005935 2018-05-04 ×50 are hand-checked rows in the Korean override table
    (`KR_SPLIT_OVERRIDES`, published as `splitsKr.fixed`). Their market evidence is written in `KR_SPLIT_OVERRIDE_EVIDENCE`
    (previous close 2,650,000 and 2,125,000; base 53,000 and 42,500; listed shares 128,386,494 → 6,419,324,700 and
    18,072,580 → 903,629,000, the same numbers as the seed's lines; listing day 2018-05-04; the DART list entry
    20180316800856) and must pass the same three checks on every run, or the row is not added (loud line); its receipt is
    `{dl, shr, px, rule, doc: "list", rc}`. These checks run against numbers typed into the code, not against filing text
    read again: the filing's own text is not available (014).
    NAVER 035420 2018-10-12 ×5 and 카카오 035720 2021-04-15 ×5 are fixed rows too (review round 1, Fable S4: a must-have stock
    must not depend on the first live run's DART answer). Their numbers come from the decision documents DART served on
    2026-11-23 (kept in `tests/fixtures/kr_splits`: 1주당 가액 500 → 100, 신주권상장예정일 2018-10-12 / 2021-04-15) and the
    seed's market lines; receipt `doc: "copy"`. Any Korean row with a ratio in either table (`SPLIT_OVERRIDES` too, review
    N3) needs evidence that passes the three checks (`kr_split_override_checks`), or it is neither added nor changed.
    **19 more fixed rows (2026-12-09, `tests/test_kr_split_hand_checked.py`)**, by the standing procedure ("confirm the filing and add it to
    `KR_SPLIT_OVERRIDES` with its evidence", the must-have section above; Jack 2026-11-27, answer 4: "yes, as long as the filing text is cross-checked against the change in share count and the price jump on the effective date"): 에스앤디 260970 2021-02-01 ×10,
    아시아나항공 020560 2021-01-15 ×1/3, 이지바이오 353810 2021-01-07 ×5, 쿠쿠홈시스 284740 2019-05-07 ×5, 풀무원 017810 2019-05-07
    ×10, 버킷스튜디오 066410 2019-01-10 ×1/5, 메가스터디교육 215200 2018-08-29 ×5, 모트렉스 118990 2018-08-22 ×5, 경동제약 011040
    2018-05-15 ×2, 미스토홀딩스 081660 2018-05-09 ×5, HL만도 204320 2018-05-08 ×5, 한국철강 104700 2018-05-04 ×5, KISCO홀딩스
    001940 2018-05-04 ×5, 보령 003850 2018-04-30 ×5, JW생명과학 234080 2018-04-25 ×2, 한미반도체 042700 2017-05-11 ×5/2, KBI메탈
    024840 2017-01-11 ×1/5, HMM 011200 2016-05-09 ×1/7 and 한온시스템 018880 2016-02-16 ×5. They sat in `splitsKr.nofile` only
    because the reader could not confirm them: 14 decisions DART no longer serves (`gone`, 014), 에스앤디 (KONEX: the split is in
    its 임시주주총회결과, no 주식분할결정: `nodoc`), KBI메탈 (`unread`), and three 감자 the reader took as unequal (`cr`: 아시아나항공,
    버킷스튜디오, HMM; the filings show the same ratio for every holder: 아시아나항공 대주주 3:1 무상균등감자, HMM 보통주 · 우선주 7:1, and 버킷스튜디오's 감자완료 shows 대주주 80% = 소액주주 80%). On 2026-12-08 a
    person read each decision (OpenDART, or DART's web viewer `dart.fss.or.kr/dsaf001/main.do?rcpNo=…` for the 014 ones) and
    matched its ratio, share counts and listing date (the corrected value of a [기재정정]) against Daum's unadjusted daily
    prices (the seed's own lines) and Yahoo's split record. Each row's note names its receipt numbers; evidence `doc: "copy"`
    with `r` = the filing's ratio; the market numbers equal the seed's lines; the previous close is the last close before the
    trading halt. One date is the market's, not the filing's: HMM's filing says 신주상장예정일 2016-05-06, a temporary public
    holiday (no market that day; Daum has no 05-05 or 05-06 line), so the new share count first traded on 2016-05-09 (the
    row's date and `dl`; for this row `dl` is the market's first day on the new count, not the filing's printed 신주상장예정일). Left in `nofile` on purpose: 한화 000880 2026-08-25 (인적분할), 엔케이젠바이오텍코리아 182400 2025-07-22
    (회생 감자 4.75:1 together with new shares to creditors, so the list's 5/6 is not the holders' ratio) and 에브리봇 270660
    2021-07-28 (a KONEX→KOSDAQ move with an IPO: holders' counts did not change). Unlike NAVER and 카카오, the 19 filings' text is not committed: each row's note carries
    the filing's numbers and receipt numbers, so anyone can reopen them on DART. On the 12-09 publish (pxDate 12-08) rebuilt offline, the
    19 rows publish, `nofile` goes 27 → 8, `splitsKr.hold` is unchanged (an override's event is never on it), 2.0 converts a
    holding bought before each event (one bought on the day is unchanged), and the gate adds one warning (**주식 분할 목록 변화**: new non-integer ratio
    042700 ×2.5, which a person has now checked).
    **6 more fixed rows (2026-12-09, second batch, same procedure, same test file):** the 12-09 publish (pxDate 12-08) still had
    11 entries in `nofile`; the 8 the first batch had not checked were read the same way on 12-09 (decision text on OpenDART or
    DART's web viewer, Daum's unadjusted daily lines = the seed's, Yahoo's split record). Rows: 오가닉티코스메틱 900300 2026-06-24
    ×1/50 and 2024-12-04 ×1/10 (Hong Kong company, no-par shares: 주식병합결정, every holder 50 → 1 and 10 → 1, approved at the
    2026-04-30 and 2024-10-28 meetings; its first 10:1 decision of 2026-02-06 was voted down and is not an event), 차AI헬스케어
    025620 2022-12-19 ×1/20 (then 제이준코스메틱: 20:1 무상감자 by 주식병합, same for every holder; the reader found no decision,
    `nodoc`), 한국무브넥스 010100 2018-05-04 ×5, 화승코퍼레이션 013520 2017-05-18 ×10 and 엠에스씨 009780 2016-05-18 ×10 (액면분할;
    `gone`: OpenDART serves the original decision but not the [기재정정] the reader asks for). Each row's `rc` is the last
    decision filing, the one that carries the final numbers and listing date (as in the first batch). 900300's two events are
    inside the 3-year price series, so with the rows `mark_split_nofile` no longer blanks 900300's numbers (52주, beta, 3년 수익률 …);
    the series is Naver's adjusted one and was checked across both events (2024-11-08 34,000 = 68 × 10 × 50; 2026-05-22 4,550 =
    91 × 50), as for every other confirmed row inside the series. Left in `nofile` on purpose: 상상인증권 001290 2018-02-20 (then
    골든브릿지투자증권: a forced paid cancellation, 강제유상소각, of 21.15% of every non-treasury share at 2,300원; each holder kept
    ×0.788492 of their shares plus cash, so the list's 4/5 is not the holders' ratio; 감자결정 20170627000260, last [기재정정]
    20180131000086; Yahoo 0.7885:1) and 엘앤케이바이오 156100 2016-11-30 (a KONEX→KOSDAQ move with a public offering of
    1,053,690 new shares at 15,000원; holders' counts did not change; the 기준가 15,750원 = 105% of the offer price only happens
    to fit 9/8; Yahoo records no split), the same kind as 에브리봇 (156100 leaves `nofile` with #238 through a `SPLIT_OVERRIDES` row with
    ratio `None`, on Jack's yes of 12-13: see **The hold list**). Rebuilt offline from the 12-09 publish: 6 new rows, `nofile`
    11 → 5, `splitsKr.hold` unchanged, `wait` 391 → 385 (their seed candidates no longer wait for DART); through 2.0's modules a
    holding bought the day before each event is converted (900300 10 → 0.2주 across 2026-06-24 and 10 → 0.02주 across both,
    025620 10 → 0.5주, 010100 10 → 50주, 013520 and 009780 10 → 100주) and one bought on the day is unchanged; the gate adds no
    FAIL and no warning once 900300's mark is gone (the offline rebuild cannot recompute the stock's numbers, so that one check
    was made by removing the mark as the run does).
    **4 more fixed rows (2026-12-09, third batch, same procedure, same test file):** the second batch's dry run (48185395292,
    DART on) judged four events that were still waiting for DART on the 12-09 publish (on `splitsKr.hold` as `wait`) and put
    them in `nofile`; they were read the same way on 12-09. All four changed every holder's shares by the same ratio, so all
    four are rows and none is left out: 까뮤이앤씨 013700 2018-05-08 ×10, 한국가구 004590 2018-04-27 ×2 and 셀루메드 049180
    2016-03-04 ×5 (액면분할; `gone`: OpenDART serves the original 주식분할결정 but not the last [기재정정], which moved the listing
    date to the market's day: 05-21 → 05-08, 05-17 → 04-27, 02-23 → 03-04 after 셀루메드's meeting moved to 2016-01-15; each split
    approved at the meeting; Yahoo records the same ratios), and 오성첨단소재 052420 2018-02-27 ×1/7 (then 오성엘에스티: 7:1
    무상감자 by 주식병합; 감자완료 20180209900196 gives 대주주 and 소액주주 the same 85.71%; the reader's `cr` is a misread: the
    method line says '7대 1 무상감자(주식병합)', which its pattern does not parse; the 회사분할 decided the same day was a simple
    물적분할, the new company's shares all going to the company, so holders' counts were untouched; the seed's share count before,
    205,359,736, is 198,411 short of the filing's 205,558,147: warrant shares exercised before the 감자 (added in the last
    [기재정정]) were not yet listed on the day before; 205,558,147 ÷ 7 = 29,365,449 is the listed count after). The three
    events still in the 12-09 publish's `hold` for the same stocks (004590 2019-04-26 ×5, 049180 2017-05-25 ×1/10, 052420
    2026-05-28 ×1/10) are ordinary DART rows the dry run confirmed; a real run publishes them when its DART budget reaches them.
    Rebuilt offline against `main`: from the 12-09 publish, 4 more rows, `splitsKr.hold` 518 → 514 (the four `wait` entries),
    `nofile` 5 as on `main`, `wait` 385 → 381; from the dry run's output, 4 more rows and `nofile` 9 → 5. Through 2.0's modules on the dry-run rebuild a holding of 10 bought the day before each
    event is converted (013700 → 100주, 004590 → 100주 across 2018 ×2 and 2019 ×5, 049180 → 5주 across 2016 ×5 and 2017 ×1/10,
    052420 → 0.1429주 across 2018 ×1/7 and 2026 ×1/10) and one bought on the day is not converted by it. On the 12-09 publish's
    rebuild only 013700 is fully converted; the other three stay left out with #213's line until their later events publish. The
    gate adds no FAIL and no warning.
    **4 more fixed rows (2026-12-13, fourth batch, same procedure, same test file; #237):** the DART-on runs of the 12-11
    (second) and 12-12 publishes judged five events that had been waiting for DART (`splitsKr.hold` `wait`) and put them in
    `nofile`; they were read the same way on 12-13. All five changed every holder's shares by the same ratio; four are rows:
    중앙에너비스 000440 2018-12-06 ×5 (the last [기재정정] only corrected the 명의개서정지 dates), 와이어블 065530 2018-05-08 ×10
    (then 한국전파기지국; the last [기재정정] moved the listing date 05-25 → 05-08; a later [첨부정정] only attached the board
    minutes) and 보락 002760 2017-05-11 ×5 (the last [기재정정] moved it 05-10 → 05-11 for the 5월 9일 election holiday):
    액면분할, `gone` because OpenDART serves the original 주식분할결정 but not the last [기재정정], read on DART's web viewer, each
    approved at the meeting, Yahoo records the same ratios. 페이퍼코리아 001020 2017-09-27 ×1/10: 감자결정 20170705000398
    (OpenDART, no correction) says '10 대 1 무상감자 (주식병합)', 감자비율 90%; the reader's `cr` is a misread (its pattern does
    not parse '10 대 1'); the largest holder ((주)버추얼텍 외 1인) went from 36,716,270 shares (대량보유 20170728000416) to
    3,671,627 (최대주주변경 20171011800106, before its 제3자배정 dilution), the same ×0.1 as everyone; the 주주배정 유상증자 decided
    the same day listed on 2017-12-28 and changes only subscribers' counts. Rebuilt offline from the 12-12 publish (pxDate 12-11)
    on `main` (d2538279, with #229): 4 more rows, `nofile` 10 → 6, `splitsKr.hold` unchanged (991), `wait` 308 → 304, no stock
    entry differs. Through 2.0's modules a holding of 10 bought the day before each event becomes 50 (000440), 100 (065530), 50
    (002760) and 0.0667 (001020, with its published 2020-03-24 ×1/3 and 2026-05-28 ×1/5); one bought on the day is not converted
    by it. The gate adds no FAIL and no warning. Two tests that used 000440 as their example of a seed event no table covers
    (`tests/test_kr_split_seed_carry.py`, which `tests/test_kr_hold_odd.py` reuses) now use 000050 (one seed line, in no table,
    not in the `odd` seed).
    **나노 187790 2018-03-06 ×2/5: confirmed by hand, held for wording (Jack asked 12-14).** Two decisions listed on the same day
    after one halt (2018-01-29 ~ 03-05): a 5:1 주식병합 (주식병합결정 20171113900248, last [기재정정] 20171123900236 with the
    listing date 03-06; 100원 → 500원, 39,269,856 → 7,853,971, approved 2017-12-29, 20171229900307) and a 무상증자 of one new
    share per post-merge share to every holder on 2018-02-13 (무상증자결정 20171113000183, [기재정정] 20171123000088 and
    20180208000241: 7,851,267 new shares; the company's 2,704 treasury shares get none; 거래정지해제 20180305900493). Every
    holder's count went ×1/5 × 2 = ×2/5; listed count 15,705,238 = 7,853,971 + 7,851,267; base 2,990 = 1,195 ÷ 0.4; Yahoo records
    1:5 and 2:1. It is not a row: the table holds one ratio per (code, date), and 2.0 would show the net ×0.4 as "주식 2.5주가
    1주로 합쳐졌어요", which is not what happened, against the rule that the screen says what happened. So it stays in `nofile`
    (`gone`; a 2.0 holding bought before it stays left out with #213's line) until Jack approves a line for a same-day 병합 and
    무상증자. Then it can become the row above (rc 20171123900236, evidence close 1,195 · base 2,990 · shares 39,269,856 →
    15,705,238), with that wording.
    **3 more fixed rows (2026-12-14, fifth batch, same procedure, same test file; #245; Jack 12-13 "old splits by hand: yes"):**
    the 12-14 dry runs (DART on) judged three events that had been waiting for DART (`splitsKr.hold` `wait`) and would have put
    them in `nofile` at the next publish ("이 실행이 새로 판정 3건"). Read the same way on 12-14 (16 OpenDART calls, 3 filings on
    DART's web viewer; Daum's unadjusted rows = the seed's; Yahoo). All three changed every holder's shares by the same ratio, with no
    other decision listed on the day, so all three are rows and none is left out: 서울식품공업 004410 2017-10-25 ×25 (액면분할
    2,500원 → 100원; `gone`: OpenDART serves the original 주식분할결정 20170728800075 but not its same-day [기재정정]
    20170728800103, read on the web viewer, which corrected the share count to 13,496,400 → 337,410,000 = the seed; approved at the
    2017-09-08 meeting; halted 10-11 ~ 10-24; base 279 = 6,990 ÷ 25.05; Yahoo 25:1), 대창솔루션 096350 2018-08-24 ×5 (액면분할
    500원 → 100원; `gone`: the last [기재정정] 20180731900652 only moved the 명의개서정지 start, the [첨부정정] only attached the
    board minutes; decided on 18,608,163 shares, listed on 21,691,063 → 108,455,315 after a 제3자배정 issue and conversions, the
    same ×5; approved 2018-06-19; base 700 = 3,500 ÷ 5; Yahoo 5:1) and 네오이뮨텍 950220 2026-06-10 ×1/5 (a US company listed on
    KOSDAQ as KDRs, 5 KDRs per share: a 5:1 주식병합, 33,527,681 → 6,705,536 shares, and the matching 증권예탁증권(DR)병합,
    167,638,405 → 33,527,680 KDRs, fractions under 5 KDRs paid in cash; `unread` because the form's won par-value cell is 0, the par
    being US$0.0001 → 0.0005; the last [기재정정] 20260423900624 and 20260423900654 moved the listing to 06-10; approved 2026-03-27;
    the 제3자배정 유상증자 decided on 06-10 does not change holders' counts; base 2,505 = 501 × 5; listed KDRs 167,639,400 →
    33,527,880 = the seed; Yahoo 1:5). 2.0's line for each is true: "주식 1주가 25주로 나뉘었어요", "1주가 5주로", and for
    950220 "주식 5주가 1주로 합쳐졌어요" (what is listed and held is the KDR, which 2.0 treats as the stock everywhere; every
    holder's KDRs went 5 → 1). 950220's event is inside the 3-year window, so without the row the next publish would blank its numbers
    through `spNo` (the live 12-12 publish had not); with it they stay shown. Rebuilt offline from the 12-12 publish (pxDate 12-11) on `main` (c7e74b4f): 3 more rows (`splits` 437 → 440),
    `splitsKr.hold` 983 → 980 (exactly the three `wait` entries), `wait` 301 → 298, `nofile` unchanged (5: the three were still
    `wait` in that publish), no stock entry differs; the gate adds no FAIL and no warning. Through 2.0's modules 10 shares bought the
    day before each event: 950220 → 2 (counts); 004410 → 250 and 096350 → 50 but still left out, by their later events (004410
    2026-05-21 ×1/10 and 096350 2025-10-27 ×1/5, both DART-confirmed as new rows in the 12-14 dry runs); with those two rows added
    to the rebuilt file they count: 004410 → 25, 096350 → 10.
    **1 more fixed row (2026-12-14, sixth batch, same procedure, same test file; #246; Jack 12-13 "old splits by hand: yes"):**
    the same 12-14 dry run (49152438277, DART on) judged one more event that had been waiting for DART (`splitsKr.hold` `wait`)
    and would put it in `nofile` at the next publish ("이 실행이 새로 판정 1건"): 경남스틸 039240 2018-05-02 ×5 (`gone`). Read the
    same way on 12-14 (11 OpenDART calls, 5 filings on DART's web viewer; Daum's unadjusted rows = the seed's; Yahoo 5:1). 액면분할
    500원 → 100원, 5,000,000 → 25,000,000 shares: OpenDART serves the original 주식분할결정 20171213900300 (listing 2018-04-26) but
    neither [기재정정], both read on the web viewer: 20180319900712 moved the schedule (listing 04-26 → 05-02) and 20180329900104, the
    last (`rc`), only corrected a typo in the halt start (04-15 → 04-13); approved at the 2018-03-13 정기주주총회 (20180313900549; the
    other items were the accounts with a 350원 cash dividend, the articles, a director and pay limits; the shareholder proposals,
    one of them to buy back and cancel shares, were voted down or lapsed); halted 04-13 ~ 05-01 (20180410900856), trading resumed
    05-02 (20180426901039); base 2,160 = 10,800 ÷ 5. No other decision listed on the day, so it is a row. **Later events:** the
    listed count went 25,000,000 → 26,979,604 on 2022-01-25 with no base reset: (주)포스코 converted the 제1회차 전환사채
    (3,300,000,000원 at 1,667원 = 1,979,604 new shares; 전환청구권행사 20220106900310), which does not change existing holders'
    counts. OpenDART lists no 주요사항보고서 (no 무상증자, 유상증자, 감자 or 합병 decision) from 2018-05-03 to 2026-12-13 (the same
    query for 2016-01-01 ~ 2018-05-02 returns the 2017 전환사채 decision, so the query works), and no split, merge or stock-dividend
    filing in 2026; Daum shows no other listed-share change and no other base reset since 2018. So a holding converted by this row
    counts right today. Rebuilt offline from the 12-12 publish (pxDate 12-11) on `main` (09f7395c): 1 more row (`splits` 440 → 441),
    `splitsKr.hold` 979 → 978 (exactly the `wait` entry), `wait` 298 → 297, `nofile` unchanged (5), no stock entry differs; with the
    entry put in `nofile` as the next publish would have it, `main` keeps it (6) and this branch takes it out (5). The gate adds no
    FAIL and no warning. Through 2.0's modules, 10 shares bought the day before: left out on `main` (#213's line); on this branch
    50, counted (92,600원 at 1,852원); 10 bought on the day stay 10.
    **3 more fixed rows (2026-12-14, seventh batch, same procedure, same test file; #250; Jack 12-13 "old splits by hand: yes"):**
    the 12-14 dry run 49164534390 (`dart=cache`) judged three events that had been waiting for DART (`splitsKr.hold` `wait`) and
    would put them in `nofile` at the next publish ("이 실행이 새로 판정 3건"). Read the same way on 12-14 (14 OpenDART calls, 21
    filings on DART's web viewer; Daum's unadjusted rows = the seed's; Yahoo). All three changed every holder's shares by one ratio,
    with no other decision listed on the day, so all three are rows and none is left out: 흥국에프엔비 189980 2019-10-18 ×5
    (액면분할 500원 → 100원, 7,341,291 → 36,706,455; `gone`: OpenDART serves the original 주식분할결정 20190731900177 (listing
    2019-11-04) but not its [기재정정] 20190916900248, read on the web viewer, which moved the schedule for the new electronic
    securities system: listing 11-04 → 10-18, halt 09-27 ~ 10-17; approved at the 2019-09-16 임시주주총회, whose only other item
    was the matching par-value change to the articles; base 1,705 = 8,520 ÷ 4.997; Yahoo 5:1) and 헝셩그룹 900270 2026-03-20 ×1/10
    and 2026-08-25 ×1/5. 900270 is a Hong Kong company whose no-par ordinary shares are listed on KOSDAQ directly (보통주, 주식병합
    (무액면주식) 주권 변경상장), not as KDRs, so unlike 950220 no DR ratio is involved. It is `unread` because the form's '1주당 가액'
    is the capital per share converted to won and rounded (523 → 5,236 and 5,377 → 26,879), which is not a clean fraction; the
    filings say 10:1 and 5:1, and the share counts are exact (244,047,040 → 24,404,704 and 25,561,441 → 5,112,288; fractions under
    one share paid in cash, as for every merge). The two merges are separate events, each decided, approved, halted and listed on its
    own, so they are two rows: 주식병합결정 20251217900149 and [기재정정] 20260123900339 (meeting 01-26 → 02-09, listing 03-10 →
    03-20), approved at the 2026-02-09 임시주주총회 (other items: the articles and a board mandate to issue securities), halted
    02-23 ~ 03-19, base 1,381 for a close of 138; then 주식병합결정 20260601900511, [기재정정] 20260624900501 (adds the 1,156,737
    shares of the 2026-06-04 bond conversion, listed 07-03) and [기재정정] 20260824900226 (only the per-share capital typo; listing
    date unchanged), approved at the 2026-07-08 임시주주총회 together with a 제3자배정 유상증자 of 5,600,000 shares (paid 07-27,
    listed 09-04; only the subscriber's count changes), halted 07-22 ~ 08-24, base 2,100 = 420 × 5. A holding from before March
    goes 10 → 1 → 0.2. 2.0's lines are true: "주식 1주가 5주로 나뉘었어요", "주식 10주가 1주로 합쳐졌어요" and "주식 5주가 1주로
    합쳐졌어요". **Later events:** 189980's five listed-share increases (2020-09-21 ~ 2022-12-20) are conversions of its
    제2회차 전환사채 at 1,428원 (전환청구권행사 20201202900368, [기재정정] 20201207900544, and 20211213900471; the last, 140,056
    shares, is the bond's remainder), which do not change existing holders' counts. OpenDART's 주요사항보고서 list (type B) for
    2019-10-19 ~ 2026-12-13 has no 무상증자, 유상증자, 감자 or 합병 decision, and its exchange-filing list (type I) for the same
    dates has no split, merge or stock-dividend decision. Daum shows one other base shift, 0.19% on 2024-12-13, with no share change
    and no filing behind it (Daum's own close for 12-12 is 1,574; a Yahoo close of 1,571 was read but not saved). 900270's increases between and after the merges
    (07-03, 09-04, 09-23, 10-15, 10-30) are bond conversions and 제3자배정 issues (only the new holders' counts change); Daum's
    11-10 base shift likewise has no share change and no filing behind it (a Yahoo 11-09 close of 1,754 was read but not saved). **A third merge is decided but has not
    happened:** 2:1 주식병합결정 20261209900261 (meeting 2026-12-24, halt 2027-01-07 ~ 02-03, listing 2027-02-04). It is not a row;
    when it lists, the daily run finds it as a market candidate and asks DART (its per-share capital 6,220 → 12,440 is exactly ×2,
    so the reader should read it; if it lands in `nofile`, it gets this check). 900270's two events are inside the 3-year window:
    the live 12-12 publish had not blanked its numbers (both events were still `wait`), the next publish would have (`spNo`), and
    with the rows they stay shown; Naver's adjusted series, which the pipeline reads, has both merges applied (6,905 on 2026-02-20 =
    138 × 50.04; 2,100 before 08-25 = 420 × 5). Rebuilt offline from the 12-12 publish (pxDate 12-11) on `main` (84d35753): 3 more
    rows (`splits` 441 → 444), `splitsKr.hold` 978 → 975 (exactly the three `wait` entries), `wait` 297 → 294, `nofile` unchanged
    (5), no stock entry differs; with the three put in `nofile` as the next publish would have them, `main` keeps them (8) and this
    branch takes them out (5). The gate adds no FAIL and no warning. Through 2.0's modules: 10 shares of 189980 bought the day
    before → 50, counted; 10 of 900270 bought the day before 03-20 → 0.2, bought on 03-20 or the day before 08-25 → 2, bought on
    08-25 → 10; on `main` each of these but the last is left out with #213's line.
  - Everything else is left out and named by code in `splitsKr.out` (detail in the log only): `nodoc` no decision (company
    splits: 삼성바이오로직스 2025-11-24), `diff` no decision lists that day (동국홀딩스 001230 2026-05-29: DART 5:1, market
    ÷ 4.48), `shr` a decision for that day whose ratio the share count does not fit, `px` one whose ratio the base price does
    not fit, `gone`, `unread` (also a listed 감자결정 that `crDecsn.json` does not give, 013), `cr`, `nocorp` (no DART code: ETFs,
    some KONEX), `pages` (I001 list over 5 pages). A `nocorp` candidate found today is kept in `pend` (round 2), so it is
    asked once a DART code appears; it counts toward `runNew` only on the run that first finds it (a `nocorp|…` mark in the
    DART cache, review round 3). `unread` and `pages` are about our reading, not the company: they are asked again every
    `KR_SPLIT_DOC_RETRY_DAYS` = 30 days whatever the event's age, but only with the budget left after every event never asked
    (review round 3, S3: they go last, and not at all on a run where a never-asked event had to wait), and every run logs
    their count loudly (`!! 한국 주식 분할 — 원문을 읽지 못한 판정 …`, with how many were asked again). `gone` (014) is not asked
    again: DART gives the same answer. When a due re-ask cannot be made (DART down, or the lookup fails), the cached verdict
    and its record stay as they were (review round 3, S4; loud line `다시 물으려던 판정 …`).
    The record keeps the reason: `unread` means a decision filing exists that we could not read, not "no filing"; the log
    line and the gate's summary row count each reason separately (`결정 공시 없음 · 공시를 읽지 못함 · …`). Both are blanked:
    an unconfirmed split is the safe side either way.
  - **Only a real DART answer is a verdict** (review round 1, Fable S4). A connection failure, timeout or empty reply (`net`),
    a throttling or maintenance status (020, 800, 900, a reply without a status, and since round 2 a list or `crDecsn.json`
    reply with status 000 but no list or an empty one — DART says "nothing" with 013: `status`) and an exception in our code
    (`err`) are `fail`: nothing is cached, the candidate waits for the next run, and it never enters `nofile` (so a must-have
    stock can fail the publish only on a real answer without the filing). A cached "no" with an unknown or `err` code is
    asked again. A preferred share's verdict is cached under its own key (`…|{date}|{code}`), since a "no" depends on that
    share's own market numbers.
- **A split without a filing** (Jack, 2026-11-27, answer 11: "A split without a filing stops the publish only for a must-have
  stock (삼성전자, NAVER, 카카오) or when many appear in one run. Any other stock gets its affected numbers blanked with
  '주식 수가 크게 바뀌었는데, 공시로 확인하지 못해서 이 숫자는 비워 두었어요.'"): a market event whose share count moved by a
  clean ratio (n:1, 1:n, and since round 1 also 2:5 · 5:2 and others with both terms ≤ 10, `kr_split_share_clean`: 32 seed
  events have such a non-whole ratio — 3/4, 4/5, 5/2, 2/5, 9/8, 7/6, 5/6 … — among them 한화 000880 2026-08-25 ×3/4, so a
  large stock can show blanks after its lookup; several are likely 무상증자, which the next PR handles) with the
  matching price check (`kr_split_market_whole`) and no decision that confirms it (any `out` code, `nocorp` included) is
  listed in `splitsKr.nofile` `[code, date, ratio, code(, price day)]` (all of them, newest first). An entry not judged today
  (DART off, waiting, a failed lookup, the step stopped, a lost DART cache, a `KR_SPLIT_TAG` bump, or the stock missing from
  today's list: review round 1, B1) keeps yesterday's entry whatever its age (2026-12-07, #220; before that, an entry older
  than 3 years 40 days dropped out on such a run, below). An entry leaves only when the event is confirmed (a published row
  for it), the override table settles it, or a run judges it again with another answer. A candidate carried in `pend` for a
  stock missing today (a market candidate, whatever its verdict; its list entry, if any, is carried separately as above) is
  kept until it is 3 years 40 days old (`KR_SPLIT_NOFILE_KEEP_DAYS`, the price series' span). Because entries no longer leave by
  age, an entry no run will judge again (a seed line removed or its date corrected, a delisted stock, a list-file event past its
  `pend` window) stays for good: editing the seed no longer removes an entry; to drop a wrong one, add an override row
  (`SPLIT_OVERRIDES` `(code, date): (None, why)` or a `KR_SPLIT_OVERRIDES` row), except an `rc` entry (a row that failed its
  three checks), which an override does not remove: it leaves only once a row for it is published (a `KR_SPLIT_OVERRIDES` row
  with a ratio whose `KR_SPLIT_OVERRIDE_EVIDENCE` passes the three checks). An entry dropped by a `(None, …)` row has no
  `splits` row, so the 이어짐 row warns once on that run, as expected. The error runs the safe way: holdings left out, never
  counted at a wrong share count (review N5; round 2 S1). If `kr_splits_step` itself stops, `main` carries the previous
  publish's `splitsKr` (rows, receipts, `nofile`, `pend`, `dq`) with a loud count line (`kr_splits_step_carry`). If even that
  stops, it publishes `splitsKr {v, src: "err", rows}` with today's Korean rows' receipts and, since #220, the previous
  publish's `nofile` (`kr_splits_nofile_salvage`: shape-checked, every entry, `runNew: []`, `read` 0, a loud count line); only
  when it cannot read that list either does the file go out without one (loud log; the 이어짐 row below warns).
  - **Must-have stocks** (`validate_data.KR_SPLIT_MUST`: Jack's 삼성전자 · NAVER · 카카오 plus the gate's must-have list, which
    has SK하이닉스 · 현대차 · 한국전력 · KB금융 · 한화에어로스페이스 and not 카카오; blanking those five would stop the publish
    anyway through `필수 종목 추세 · 저변동 순위`): any date → gate row **필수 종목의 공시로 확인하지 못한 분할 (splitsKr.nofile)**
    FAILs. Their numbers are not blanked. To fix: read the filing; if it confirms the split, add a `KR_SPLIT_OVERRIDES` row with
    `KR_SPLIT_OVERRIDE_EVIDENCE` (the three checks must pass), or fix the reading code. Never loosen the row. The five stocks
    beyond Jack's three make this row stricter than his words only for an event older than the price series (about 3 years
    40 days); inside the series, blanking their 추세 · 저변동 scores would fail `필수 종목 추세 · 저변동 순위` anyway. None of the
    five has a seed event today.
  - **Many in one run** (review round 1: Jack's words "when many appear in one run"; review round 2, B1): gate row **한 실행에
    새로 생긴 공시로 확인하지 못한 분할 (16건 이상이면 실패)** counts `splitsKr.runNew`: the entries this run judged itself and
    that are new (a DART "no" or a decision that fails the three checks, for an event that had no verdict before this run, plus a
    first-found `nocorp`, not in the previous publish's `nofile`), whatever their date. A re-asked event never counts (review
    round 3, S4), and neither does a cached verdict: a run that does not publish still saves the DART cache
    (`update-data.yml` `DART 캐시 저장`, `if: always()`), so counting "new since the last publish" added up the verdicts of runs
    that did not publish and, after one FAIL, failed every run after it. A file with `nofile` but no `runNew` list FAILs (the
    count is unknown); a carried `splitsKr` (`kr_splits_carry`) has `runNew: []`.
    The threshold comes from an offline backfill simulation (no DART calls; the 586 seed events, 50 calls a run, each event
    given a fixed random "no filing" with probability p; the first run with no `splitsKr` in the previous publish): the most new
    entries in one run were 1 · 6 · 9 · 12 · 15 for p = 0 · 0.1 · 0.2 · 0.3 · 0.5 (first run 1 · 3 · 6 · 8 · 12), and 16–30 per
    run (first run 26) when every lookup answers "no" because no filing exists (1–2 calls each). So half the filings missing does
    not stop the backfill. **A broken document reader is not stopped by this row** (review round 3, S1): when a filing exists and
    we fail to read it, a split costs 2 calls and a merge 3–4, so a run asks only 13–20 events. Simulated (Fable's `broken.py`,
    no DART calls): every lookup `unread` → 5 of 41 runs stop, 36 pass with 10–18 new each, and all 546 records publish over the
    backfill; only the merge reading broken → no run stops in 41, 375 records. The first run after merge with the reader broken
    (`first.py`): 15 lookups, 14 new, PASS, and in-series stocks such as LS ELECTRIC, 에이피알 and 에코프로 are blanked. A partly
    broken reading likewise blanks up to 15 stocks a run with yellow rows only. Warning-only row **이 실행에 새로 물은 DART 판정
    대부분이 분할을 확인하지 못함 (8건 이상 · 80% 이상 · 경고만)** (`splitsKr.read {n, no, doc}`) turns yellow, with a loud log
    line and a GitHub warning, when 8 or more of this run's fresh lookups were made and 80% or more of them did not confirm a
    split (`unread` · `gone` · `pages` · any other "no"). In the same simulation it is yellow on every run when the whole reader
    is broken (41 of 41; 52 of 52 when every merge also asks `crDecsn.json`) and on 21 of 41 runs when only the merge reading is
    broken (the first runs ask mostly splits). Whether it should stop the publish is
    Jack's call (asked in the build session). When it is yellow, open three or four of the run's lookups on DART: if decisions
    exist that we did not read, fix the reader and bump `KR_SPLIT_TAG` (the way out below). The
    KRX lists of 11-21 to 11-27 add no candidate (3 share changes over 10% — 코나아이 ×1.50, 삼성FN리츠 ×1.21, 풍전약품 ×1.12 —
    with the base unchanged).
    **When it FAILs (the way out):** the run log's `!! 한국 주식 분할 — 공시로 확인하지 못한 분할 …` line and the row list the
    entries (`runNew`). Open three or four of them on DART: (a) if the companies really have no split decision (a wave of
    company splits or 무상증자, a market-wide event), nothing is wrong — the next run clears the row by itself, because those
    verdicts are now cached and no longer this run's own, and it publishes them (their stocks are blanked with Jack's line);
    (b) if the decisions exist and our reading missed them (a changed DART form, the 감자 path broken), fix the reading in a PR
    and bump `KR_SPLIT_TAG` in it, so the cached wrong verdicts are asked again with the fixed code (still at most 50 calls a
    run, so it is not a full-DART run; the backfill simply restarts). Until that PR merges,
    the next run would publish the wrong verdicts as blanks (numbers hidden with Jack's line, never wrong numbers shown); to
    keep them out, merge the fix before the next scheduled start. Never raise `KR_SPLIT_NOFILE_RUN_FAIL` or clear the cache by
    hand to get past the row.
    Warning-only row **공시로 확인하지 못한 분할 · 이번 실행 (경고만)** shows this run's own count, the entries new since the
    previous publish (verdicts of runs that did not publish land here) and the number of blanked stocks; yellow when there
    are new ones since the previous publish. Warning-only row **공시로 확인하지 못한 분할 기록 이어짐 (경고만)** names
    previous-publish entries that disappeared without being confirmed (a Korean `splits` row on the event's day, its price day
    or within 10 days), whatever their age (2026-12-07, #220: age is no longer a reason, since the run now keeps old entries;
    until then an old entry could vanish here with no warning), including a day whose file has no `splitsKr` or no `nofile`.
    It stays warning-only (Jack, 2026-12-03, answer 4: "(c) warns").
  - **Any other stock:** `mark_split_nofile` (in `main`, right after the Korean split step, before the scores and corp.json)
    blanks the numbers whose calculation window holds the event, with the same fields and windows as the price-history hide
    (`pxBad`, #128: the whole-series fields always, 52주 · 1년 · 추세 when the event is in the last 252 bars, 3개월 in 64, 1개월
    in 22; nothing when the event is before the series' first bar; everything when the stock has no window, e.g. one shown at
    its last confirmed close), and marks it `spNo` (latest such date) · `spNoF` (fields) in data.json and corp.json. A stock
    that also has `pxBad` gets `pxBadF` widened to the union (the pxBad gate row requires a blank 52주 to be in `pxBadF`).
    2.0 shows Jack's line in the places the price-history lines go, once per section (company page header in the 52주 bar's
    place when the 52주 range is blank; otherwise under each blanked number), the split's line winning on a stock with both
    marks; the old app shows "–" only and never fills the built-in beta or volatility. Per-share dividend history is guarded
    separately by the dividend basis check (`dvWhy`, `divSt`).
    **Holdings** (Jack, 2026-12-03, answer 9 to PR #186 question 2: "yes, without the comma: "주식 수가 크게 바뀌었는데 공시로
    확인하지 못한 종목 {n}개({종목명})는 빼고 계산했어요." Drop the comma in the matching 비워 두었어요 line too."): no `splits`
    row is published for such an event, so 2.0's records stay on the old share count. A Korean holding whose records held shares
    over the mark's day or over the day of any `splitsKr.nofile` entry of the stock (#213 follow-up, 2026-12-07: the mark exists
    only for an event inside the price series, and only with the latest such day, so older events had no mark: 13 of the 15
    entries on the 12-05 publish; `src/v2/spheld.js` `spDays` · `spHeldDays`, each day on its own; an entry's day is the one
    `mark_split_nofile` gives the mark, its price day when that is later, else its date) (`heldOver`: the records dated before
    that day, an undated 가진 종목 row on the day the portfolio was made, add up to at least half a 1/10,000 share; an unreadable
    mark, or an entry with a code and an unreadable day, counts every holding of the stock, said in the console) has its value
    and gain blanked: "–" in that number's own place (홈 가진 종목 and a 가진 종목 넣기 portfolio's
    rows: the weight; a built portfolio's rows on 포트폴리오: the return; the company page's 내 포트폴리오 row: the value; #213
    review, as `co.pxBadOne`), with `co.spNo` (now without the comma) under it. It is left out of every total that holds it (value, 원금 · 수익, 오늘, the KOSPI comparison, 내 수익 with its sales and dividends, 이번 주 정리) and named
    with `missing.spNo` where the missing-stock line goes (홈 card, 오늘, 포트폴리오, 내 수익; 이번 주 정리 names it with its own
    left-out line). Its weights wait as for a missing stock (the `missing.paused` line), and its row on 포트폴리오 (both kinds of
    portfolio) carries the missing row's 포트폴리오에서 빼기 button (Jack, 2026-12-07, answer 3 on #213: "Keep the pause only if the
    same PR adds the remove button to that row; the screen already promises it."). It is the same removal (`withRemoval`: the
    holding, its purchases and its imported row go, its sales and dividends move to the portfolio's history, a removal mark and a
    "뺌" change-log entry are kept); then the pause and both lines end (`missing.spNo` stays only for a sale kept in history, below)
    and the totals are the portfolio's without it. 내 수익 keeps the stock left out and named while its history holds records that
    held shares over the day (all or nothing per stock); with no sale or dividend nothing of it is left there. 포트폴리오's 내
    포트폴리오 · 코스피 reads the same rule (#213 review, 2026-12-07: `spheld.js` `spSet` · `spStocks`, `track.js` `spOut` ·
    `withoutAbsent`): after that tap or 종목 바꾸기's 빼기, a history entry held over the day stays out of the comparison with the
    rest of the stock, `missing.spNo` keeps naming it on the card while the two boxes show (name only, one line with the held ones:
    `tracking.jsx` `spLine`), and the notes under the boxes count only the records compared (#214's `deck.vsFlow` too: such a sale is no flow). Next (not built): typing the shares
    held now ("지금 갖고 있는 주식 수", Jack 12-07) to bring the stock back. A holding bought only on or after that
    day, or sold out before it, counts as before. Rare case (review 12-07): a stock sold after the day, taken out with 빼기, then bought
    again after the day: the card's totals count the new position, while the comparison and 내 수익 still leave the stock out and the
    `missing.spNo` line names it (it reads as if the totals left it out too). 내 수익 and 이번 주 정리 leave a stock out whole: when any set of its records
    held shares over the day, every set of it leaves, including a position bought again after the day once the old one was taken
    out (#213 review). 팔았어요's result card keeps its 산 가격보다 row with "–" for a sale dated on or after the day, the line under it.
    The list is the one of the load on screen (`setNofile`, set by `src/v2/load.js` `resolveLoad` and `keepGlobals` like
    `fix.js` `setEpsBasis`). A file without a readable list (no `splitsKr` or no `nofile`: an old file, or a day the Korean split step stopped, could not carry the last publish's record, and could not read its list either (since #220 `kr_splits_step_carry`'s second fallback carries the last publish's list whenever it can read it; otherwise it publishes `splitsKr {v, src: "err", rows}` with no `nofile`, or no `splitsKr`; the gate passes both and warns that day); or a `nofile` that is not a list, which the gate fails)
    falls back to the marks alone, as before this follow-up, said in the console each time such a file is read (`[v2] data.json has no splitsKr …`; `resolveLoad` only, not when `keepGlobals` sets the on-screen load again):
    with no list there is no stock to tie a blank to, and leaving every Korean holding out would put Jack's line on stocks that
    had no such event. An entry with no code is skipped and counted in the console. **Entries no longer leave by age**
    (2026-12-07, #220, closing the gap #219's review found): until then an entry older than `KR_SPLIT_NOFILE_KEEP_DAYS` (3 years
    40 days, 1,135 days; all 13 unmarked entries of the 12-05 publish) stayed only while each run judged it again from the DART
    cache. A run that did not (the Korean split step stopped and carried, the run after a lost DART cache, a `KR_SPLIT_TAG` bump,
    the stock missing from that day's list) dropped it, the gate's 이어짐 row counted that as an age reason (no warning), and from
    that publish the holding counted at the old share count again, with no line, until a later run brought the entry back; the
    second fallback dropped every unmarked entry at once. Now every run keeps such entries (`kr_splits_carry`, a run that judges
    nothing, the second fallback, stocks missing from the day's list), and the 이어짐 row warns if one vanishes without being
    confirmed. Blanking is unchanged: `mark_split_nofile` still marks and blanks only events inside the price series (an old
    entry blanks nothing, except on a stock with no window, blanked whole as on any day the run judges the entry again), and
    `kr_split_hide_guard` only events within 3×365 days. Only a file with no readable list at all (the second fallback could
    not read the last publish's list either) still falls back to the marks, loudly.
    **The hold list** (`splitsKr.hold`, since 2026-12-08, the follow-up to #219 after the 12-08 audit of every unresolved Korean share
    event): until then only `splits` rows and `nofile` reached 2.0, so a holding bought before any other event the pipeline knows
    about but has not confirmed counted at the old share count with no line (on the 12-08 publish: 414 split candidates waiting for
    their DART turn, 136 무상증자 candidates waiting, 6 left-out events whose share ratio is not clean, 2 무상증자 held for review, 2
    stocks whose share count moved and were not read yet). The pipeline now publishes every such event as `[code, date, source]`
    (`fetch_data.kr_hold_build`, built every run from the pipeline's **full** lists, not the published samples: `waitT` shows 10 of
    `wait`, `out` the latest 30 of `outN`, `bonus.wait` only a count), sorted and once per (code, date). Sources (`KR_HOLD_SRC`):
    split side `wait`, `late`, `fail`, `held`, `out` (only those not in `nofile`: a non-clean ratio such as 036630 세종텔레콤 2022-05-25
    ×0.46617 or a spin-off such as 207940 2025-11-24), `pend` (stocks not in today's list); 무상증자 side `bwait`, `blate`, `bfail`,
    `bheld`, `bout`, `bpend`; `dq` (the day is the stock's own price day; **only a stock whose share count really moved**: its
    listed shares moved more than 10% against the previous publish in this run, it is a halted merge (shares moved by a clean
    ratio, base not reset yet), or it is a queue entry carried from such a run. `kr_splits_step` records where each queue entry came
    from, and a carried entry counts as moved when the previous publish's `hold` has it as `dq`, or when that publish has no
    readable record (no `hold`, or `holdErr`), the safe side, said in the log. A stock that was only missing from the previous
    publish and came back is still read on Daum but never listed: a split during its absence is found by the KRX list-file
    candidates, which cover every code in today's list file over the last 19 sessions (`kr_ref_links` with
    `set(listing["Code"])`), not only the previous publish's stocks. The one gap: a list file missing on the event day (that link is
    `unknown`) while the stock did not fit in that run's 30 Daum reads; the queue drops it the next day (its `since` is older than
    the 50-day cut), the audit's 6g, as before this list); `reset` (a base reset with no listing yet, from Daum inside the step
    and from the KRX lists added right after it by `kr_hold_add_resets`; carried for `KR_HOLD_RESET_DAYS` = 120 days, so a rights
    issue's 권리락 over 10% also leaves holdings out for up to 120 days, the safe side; a day the list-file resets cannot be read
    sets `holdErr`); `manual` (`KR_HOLD_MANUAL`: events no list ever had, each checked by hand on Daum's unadjusted rows with its
    evidence in the code: 017670 SK텔레콤 2021-11-29 5:1 split plus SK스퀘어 spin-off, 001230 동국홀딩스 2023-06-16 and 031980
    피에스케이홀딩스 2019-05-10 spin-offs, 223310 2017-05-10 ×10 shares with the base ÷5 (not a spin-off), and, since 2026-12-09,
    the six other events the seed header removed on 11-27, also checked against DART: 007700 F&F홀딩스 2021-05-21 spin-off (F&F
    383220), 017650 대림제지 2020-07-08 and 900260 로스웰 2022-12-29 5:1 merges, 101140 인바이오젠 2023-10-23 20:1 merge, 036630
    세종텔레콤 2025-04-04 and 2025-11-12 감자 with cash for the cancelled shares (holders ×0.5265 and ×0.5004). The numbers are
    constants a person copied: `kr_hold_manual_ok` only checks that those constants show a share-count move (and the base move, or
    a clean ratio where Daum's row has no base column); it does not read Daum again, so it cannot catch a wrongly copied number. The
    tests check every entry; a run lists an entry that fails anyway, with a loud line); `odd` (since 2026-12-09, the seed of events on no
    list, below). `out` and `bout` entries are also carried
    from the previous publish's `hold` (a non-seed candidate leaves `out` 120 days after its event; its holdings are still on the old
    count). An event that becomes a `splits` row, a `nofile` entry or an override leaves the list (`kr_hold_rows`; a carried or
    reset entry within ±10 days of one counts as the same event; an `odd` entry leaves only on its own days, below). **Events that do not change holders' share counts**
    (`KR_HOLD_NO_EFFECT`, since 2026-12-09) are left off too: a KONEX stock's move to KOSDAQ with a public offering gives the new
    shares to new investors, but the seed rule saw a share and base move and DART has no split filing, so the seed candidate stayed
    in `out` for good. Thirteen are in the table, each with its DART evidence (유상증자결정 일반공모 with its new-share count, 증권발행실적보고서,
    the KONEX 상장폐지결정 (코스닥시장 이전상장)) and Daum's share counts: 126340 비나텍 2020-09-23, 211050 인카금융서비스 2022-02-16,
    232680 라온로보틱스 2021-06-17, 314130 지놈앤컴퍼니 2020-12-23, 228760 지노믹트리 2019-03-27, 101360 에코앤드림 2020-07-30, and
    since 2026-12-13 (Jack's yes to the 12-10 question 13) the seven the 12-09 audit found still waiting for DART: 063760 이엘피
    2017-04-06, 123010 MSDI 2016-07-20, 186230 그린플러스 2019-08-07, 197140 디지캡 2018-09-07, 225220 제놀루션 2020-07-24, 277880
    티에스아이 2020-07-22, 393210 토마토시스템 2023-04-27 (since #229 each of the seven also has a later 무상증자 from the 2016 seed
    waiting for DART, `bwait`, so a holding bought before the move stays left out until DART confirms that 무상증자). **Three
    `SPLIT_OVERRIDES` rows with ratio `None` (#238; Jack's yes to the 12-09 question 7 and the 12-10 questions 13 and 14)**: an
    override, so the event is never asked of DART, never becomes a row, and leaves `nofile` and the hold list as `fixed`; the row is
    also published in `splitsInfo.fixed` (so its note must pass the gate's word check, no nan · None · null · undefined, which a test
    checks for every row), where 2.0 only uses it to take out a stored split of that stock on that day, and there is none. They are
    005070 코스모신소재 2018-05-16 (the same board
    meeting's 5:1 주식병합, 감자결정 20180212000262, and 1:5 주식분할, 주식분할결정 20180212800559, both listed on 05-16, so holders kept
    their count apart from fractions under 5 shares paid in cash; the seed's ×5/4 and Daum's ×1.1763 include converted shares listed
    the same day) and 156100 엘앤케이바이오 2016-11-30 (a KONEX move with a public offering of 1,053,690 shares, the exact rise in
    listed shares; it was in `nofile` because its 기준가 happened to fit 9/8; later on DART: no 무상증자 or 감자 decision in its
    주요사항보고서 list (2016-11 to 2026-12) and no 주식분할결정, 주식병합결정 or 주식배당결정 in its exchange-disclosure list (type I,
    2016-11-01 to 2026-12-13, 236 filings); the first publish without it warns once in **공시로 확인하지 못한 분할 기록 이어짐**,
    "까닭 없이 사라진 줄 1: 156100 2016-11-30", expected: that row counts only a `splits` row as a reason; its 2020-05-06 `odd` line,
    #232 `unclear`, was a separate entry, cleared on 2026-12-15: that rise is converted preferred shares), and 197140 디지캡 2018-09-07, which is
    also in `KR_HOLD_NO_EFFECT`: its seed line fits a clean 9/8 like 156100's (shares ×1.1197, close 15,000 → base 13,250,
    `kr_split_market_whole` 1.125), so a DART `nodoc` answer would put it into `nofile`, which `KR_HOLD_NO_EFFECT` does not touch,
    and 2.0 would leave its holdings out again (found in #238's review). **Rule:** a `KR_HOLD_NO_EFFECT` entry whose seed line has a
    clean ratio also needs a `None` row; `tests/test_kr_hold_odd.py` checks every entry.
    `kr_hold_no_effect_ok` checks the constants (shares rose more than 10%, the offering's new shares are more than 90% of the rise
    and no more than all of it); an entry that fails is not used and the run says so loudly (the holdings stay left out, the safe
    side). **Clearing a false positive** (an entry that leaves holdings out although holders' share counts did not change): 1. find
    the event's filings on DART (공시 목록 for the company, a few months before the date) and Daum's unadjusted rows around the day;
    2. clear it only when a filing shows what happened and that holders kept their shares (a public offering, a listing transfer, a
    conversion, a cancellation of treasury shares alone), never on the price pattern alone; 3. add `(code, date): (shares before,
    after, new shares, evidence text with the rcept_no of each filing and "다음 일별 시세 <KST date>")` to `KR_HOLD_NO_EFFECT` (or, for
    another kind of evidence or an event in `nofile`, a `SPLIT_OVERRIDES` row with ratio `None` and the receipts in its note, as for
    005070, 156100 and 197140 above; both when a no-effect entry's seed line has a clean ratio) in its own PR with a test that ties
    the numbers to the seed; 4. an event that did change
    holders' counts but no list has goes into the `odd` seed with `tools/kr_hold_seed.py` (below), or into `KR_HOLD_MANUAL` the same
    way when Daum's row has no base to record. 156100 엘앤케이바이오 2020-05-06 (`odd`, `unclear`, from #232) was cleared on 2026-12-15
    (Jack's yes to the 12-14 question 6): the rise is 1,426,531 common shares from preferred shares converted on 2020-04-07 (반기보고서
    20200814002833, 증자(감자)현황: 우선주 1,144,818 → 보통주 1,426,531, exactly the seed's 10,778,736 → 12,205,267), listed after the
    실질심사 halt of 2019-03-20 → 2020-04-29 (trading resumed 2020-05-04 at the 동시호가 reopening price, 7,010 → 5,790, the 17% base
    move that flagged the day; KRX notice 20200429901248, the same pattern as 080530 2020-05-25), so common holders kept their count; its seed line is deleted and the event is in `tools/kr_hold_seed_no.csv`.
    **Known false positives that stay on the list:** every 무상증자 held for the treasury-share τ review (`bheld`:
    003690 코리안리's two and, since 12-09, 192080 더블유게임즈 2024-01-17; DART confirmed them, so the screen's "공시로 확인하지 못한"
    is inaccurate for them, reported to Jack; the 2016 seed adds about 40 more as DART reaches them, **The 2016 seed** below).
    005070 코스모신소재 2018-05-16 was one until #238 (cleared above).
    The day is the first day on the new count (a halted pair's later day, as `mark_split_nofile` gives the mark).
    **Events on no list (`odd`, since 2026-12-09, `data/kr_hold_seed.csv`).** The 12-09 audit read Daum's unadjusted daily rows for
    every stock in that day's list (2016-01-01 to 2026-12-08) and found 131 events that changed holders' share counts and were on no
    list: 63 spin-offs (인적분할: 003550 LG 2021-05-27, 012450 한화에어로스페이스 2024-09-27, 001800 오리온홀딩스 2017-07-07 …), 37
    capital reductions in 회생 or a workout (often an uneven 차등감자 plus debt-for-equity), 24 other 감자 or merges with odd ratios or in
    stocks the split seed never read, and 7 splits combined with another change. The split seed's rule takes clean ratios only, so a
    holding bought before one of them counted at the old count with no line (오리온홀딩스: −97%). The seed holds them, plus (from the
    12-09 review) 4 events where the shares fell after a halt but KRX left the base almost unchanged (`flat` below: 005300 롯데칠성
    2017-10-30 분할합병, 008060 대덕 2020-05-21 and 035810 이지홀딩스 2020-06-05 인적분할, 036630 세종텔레콤 2023-09-08 유상감자, all
    pro rata), 5 주식배당 (stock dividends: 028300 HLB 2022, 038620 위즈코프 2017, 067990 도이치모터스 2020, 238090 앤디포스 2018, 000670
    영풍 2024), 4 무상증자 the bonus pairing missed (one is 109610 에스와이's 무상 part of 2020; the line first seeded for it was its
    rights 권리락 of 2020-09-03, which leaves holders' counts alone, so it moved to the judged-no list) and 4 events nobody could judge
    (kept, the safe side: 003380 하림지주 2017-06-30 and 198940 한주라이트메탈 2023-01-19 are listings after years without trading whose
    earlier share counts changed, unknown how): 148 lines in 127 stocks (spin 66 · restructure 37 · reduce 17 · merge 8 · split 7 ·
    bonus 9 · unclear 4). **Since 2026-12-23 (#290): 170 lines in 137 stocks — reduce 24, merge 15, split 10, bonus 15** (18 events in 9 stocks that joined the publish after the 12-08 file the 12-09 audit scanned: 009620 · 011090 · 018700 · 032080 · 065060 · 078860 · 118000 · 123840 · 196700; each with its first DART decision as `rcept_no`; the seed's header lists them). **Since 2026-12-23 (#288): 152 lines in 128 stocks, merge 9, bonus 13**, with four events of 018620 우진비앤지 that no list had: 2016-12-28 a 주식배당 (0.05 per share, 주식배당결정 20161212900115, 536,272 new shares = 0.05 × (10,725,897 − 457 treasury) listed 2017-04-21, base 7,150 → 6,810; from #286's list: 12c's reader skips its 3-digit treasury count and reads the filing as 'tie'); 2018-02-06 the 무상 part of a 유무상증자 (0.1 per share, 20171120000529, base 5,120 → 4,655, listed 2018-02-28; the ×1.2 of 2018-02-20 is the 유상 part); 2026-05-21 a 주식병합 5 → 1 (20260311900646, base 746 → 3,730 on reopening); 2026-06-12 a 무상증자 (0.2 per share, 20260529000302, base 3,135 → 2,615, listed 2026-07-06). The last three were missed because 018620 joined the publish after the audit's 12-08 file (21 other stocks joined after it too; #290). The other 10 주식배당 on #286's list (145270 케이탑리츠 2016 · 2017 · 2018 · 2019 · 2021, 900110 딥커머스 2016 · 2017, 900120 씨엑스아이 2016, 900140 엘브이엠씨홀딩스 2018, 900250 크리스탈신소재 2016) cannot be seed lines: in Daum's rows the base equals the previous close on their 배당락 (the 전일 대비 there is measured from the previous close, though the up/down mark says the base moved on at least six), so the loader's check below refuses the line and the whole file with it (`tests/test_kr_hold_odd.py` pins that); a kind for them would change that check (Jack decides). **Since 2026-12-15 (#259): 148 lines in 127 stocks, unclear 3 (156100 2020-05-06 cleared, above). Since 2026-12-14 (#258): 149 lines in 128 stocks, bonus 10**, with 090150 아이윈 2021-12-29, a 무상증자
    (1 new share per share, 주요사항보고서(무상증자결정) 20211217000406, 16,677,159 new shares listed 2022-01-20) and a 주식배당 (0.1 per
    share, 주식배당결정 20211206900457, corrected 20211224900781, 1,667,715 new shares listed 2022-04-26) with the same 권리락/배당락
    day (KRX notice 권배락(무상증자 및 배당) 20211228900755): the base 10,200 → 4,960 is the two together (10,200 × 17,358,393 ÷
    (17,358,393 + 16,677,159 + 1,667,715) ≈ 4,959, one tick; holders ×2.1, the market ×2.06 as treasury shares get nothing). Neither
    had a row or a list entry: 12c (`data/kr_sdiv_seed.csv`) left the 주식배당 out because the base drop is the pair's, and the bonus
    pairing never saw the 무상증자. Only the later `wait` entry of its 2026-08-18 merge hid it, and only for holdings 2.0 still counts as held that
    day (it adds buys and sales at the old count, so one whose recorded sales by then reach its recorded buys, fully sold or more than
    about half sold after the ×2.1, counted, its buys and sales in different share counts); once that resolves, a holding from before
    2021-12-29 would have read about half its real count with no line. A check of all 298 주식배당 12c looked at found no other: its
    280 `kr_sdiv_seed` lines all pass the loader's price check (the 배당락 base drop matches the 주식배당 alone), and so do 16 of the
    18 it left out (15 in 12c's proof file; 앤디포스 2018 from its line here, 14,600 → 14,400 with x 0.015); the other two are 아이윈
    and CJ 2018, paid in preferred shares (common counts unchanged). A line is
    code, date (the day the listed shares changed), price_date (the day the base moved when it is another row, else empty), close
    (official close the trading day before the base day), base (the KRX base), shares before and
    after, kind, and the DART rcept_no where known (the first decision when there are corrections; 3 lines have none). For a
    주식배당 the price_date is the 배당락 (December) and the date is the listing the rule paired with it, often other new shares in the
    same week; 영풍's new shares listed on 2025-04-25, the day of its ×10 split row (that row knows nothing of the dividend), so its
    line pairs the two days by hand. `load_kr_hold_odd` re-checks every line (code shape; dates from 2016-01-01 to today and the two
    days within 31 days of each other, 160 for `bonus`; a known kind; shares moved 3% or more and the base moved 0.5% or more from the
    close, or, for spin · restructure · reduce only, shares fell 3% or more with the base unmoved; whole positive numbers of sane
    size; no (code, date) twice; a receipt of 14 digits dated no later than today) and refuses the whole file on one bad line. Every
    run (`kr_splits_step` with `bonus`, as `main` calls it) adds one `odd` entry per line for a stock in today's list
    (`kr_hold_odd_add`, after `kr_hold_build`), on the first day on the new count: the later of the two days, and for `bonus` the
    권리락/배당락 day (shares bought before it got the new shares, however late they listed). **Exact matching (12-09 review):** a line
    drops only when the same stock has a `splits` row, a `nofile` entry (its base-day column too), an override or a `KR_HOLD_NO_EFFECT`
    entry on one of the line's own days (date, price_date, the entry's day; for `bonus` the entry's day only), never because of one a
    few days away, which may be another event (오리온홀딩스: a ×2 row a week after its 2017-07-07 spin-off would not drop it); each
    dropped line is named, code, day and reason, in a `!! … 어느 목록에도 없는 사건 (odd) 중 뺀 줄` log line, and stocks not in
    today's list are only counted (`unlisted`). Since 2026-12-23 the step's own line (`· 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd ·
    data/kr_hold_seed.csv) N 중 M줄을 더했어요 …`) ends with `· 그중 bonus (무상증자 · 주식배당) K: 코드 날짜, …`, the `bonus` entries added
    today (up to `KR_SPLIT_SHOW` names, then `… (모두 K)`); on the 12-22 data K is 11, 018620 2016-12-28, 2018-02-06 and 2026-06-12, 009620 2017-12-14 and 196700 2018-09-10 among them. **Expected every run once the 주식배당 rows publish (12c, from the switch-on PR,
    `claude/kr-sdiv-switch-on`):** that line names 028300 2022-12-28, 038620 2017-12-27 and 067990 2020-12-29, each `(row)`: they are
    주식배당 events (HLB, 위즈코프, 도이치모터스) and their rows, with `sdiv` receipts, then publish on the same day, so the seed lines drop. Do not delete those three seed lines: they put the
    holdings back on the hold list if a 주식배당 row ever stops publishing. The line's "시드에서 지울지 사람이 보세요" does not apply to
    them; it still does to any other code it names. Today's entry with the same (code, day) from another source stays instead; entries on
    other days are not compared. A day the list is carried (`kr_hold_carry`) handles the previous `odd` entries the same way, apart from
    the other sources: they are neither dropped as near-duplicates of another source's entry nor drop one. `odd` never resolves on its
    own, like `manual`: many of these events cannot be written as one ratio (the new company's shares in a spin-off, 차등감자). On the
    12-09 publish rebuilt offline (DART off) the list goes from 518 entries in 397 stocks to 666 in 502 (all 148 lines added, 105
    stocks newly affected), nothing else in data.json changes, and through 2.0's own modules 10 LG shares bought 2021-05-26 are left
    out with #213's line while 10 bought 2021-05-27 count (the same for 오리온홀딩스, 영풍 2024-12-26 / 12-27, HLB, 에스와이).
    **How an entry leaves:** it becomes a row, `nofile` entry, override or no-effect entry on its own day (automatic); a person deletes
    the line in its own PR, only with a DART filing that shows holders kept their shares, and adds the event to
    `tools/kr_hold_seed_no.csv`; or the stock leaves today's list (the entry is back if the stock returns). **A seed that cannot be
    read** (missing file, one bad line): the run carries the previous publish's `odd` entries (stocks in today's list only, with the
    same exact drops), sets `holdErr` and logs `!! 보유 종목 빼기 목록의 시드 … 를 읽지 못했어요` and `!! 보유 종목 빼기 목록: 어느 목록에도
    없는 사건 (odd) — 시드를 읽지 못했어요 … 이어 N줄`; a stop while adding does the same; if carrying also stops, today's list goes out
    without `odd` (`holdErr`, loud). The whole step or the build stopping carries the previous `hold`, `odd` entries included, as
    before. `holdErr` has its own gate row since 12-09 (`보유 종목 빼기 목록 · 오늘 만들지 못한 몫`, warn only, it can never fail the
    publish): the hold row itself warns every day for 012450 한화에어로스페이스, a must-have stock with an `odd` entry, which would hide it.
    **Adding an event** (`tools/kr_hold_seed.py`, in a session, never in the workflow): `python tools/kr_hold_seed.py --data
    DIR/data.json --cache DIR/daum` reads Daum once per stock (cached in `DIR/daum`, which must be outside the repo — the tool refuses
    a folder inside it; at most 2 requests a second; the same cache as `tools/kr_bonus_seed.py`), runs the pipeline's rule
    (`fetch_data.kr_hold_odd_find`) and prints the candidates no list has (the publish's lists, the pipeline's tables, the bonus
    seeds, the split seed, this seed and the judged-no list; the publish's passing `dq` and `reset` entries do not count as listed,
    and with `--ignore-seed` neither do its `odd` entries). For each, look up the company's DART filings a few months around the day
    (회사분할결정 · 분할합병결정, 감자결정 with its 감자방법, 주식병합결정, 주식분할결정, 무상증자결정, 주식배당결정, 주식소각결정) and decide:
    holders' counts changed → `--accept CODE:DATE:KIND[:RCEPT]` (writes the line from Daum's numbers and re-reads the file before
    replacing it; refuses a date that is not today's candidate or an event already listed); counts unchanged → a line in
    `tools/kr_hold_seed_no.csv` (code, date, verdict, note); unsure → `unclear` (the safe side). A 주식배당 whose two days are far apart
    is written by hand (the tool checks such a `bonus` line against both of Daum's rows). **Two events on one 권리락/배당락 day** (a
    무상증자 and a 주식배당, as 아이윈 2021-12-29): one `bonus` line, since the list keeps one entry per (code, day) and a second line
    would only count as `dup`. Its date, shares and rcept_no are those of one listing (the larger one, 아이윈's 무상증자), its price_date
    the shared day, and its close and base that day's (both events together); the other filing goes in the seed header. Check that
    the base matches both filings together and that neither event has a row, a list entry or another seed line. `--all` also
    shows candidates outside the halt rule; `--ignore-seed --halt 0 --all --bonus-seed <#229's data/kr_bonus_seed_2016.csv>` redoes
    the audit: the 197 candidates
    of 12-09 plus 13 `flat` ones (4 in the seed, 9 judged no). The tool also re-reads every seed line against Daum (12-09: 0 not
    found again, 0 with other numbers). **What the rule catches** (`kr_hold_odd_find`): listed shares moved 3% or more and the KRX
    base moved 0.5% or more from the previous close (on the same row, on a base-only row within 5 rows, or with the close beyond ±30%
    where Daum hides the base), with at least 3 zero-volume rows (a trading halt) right before the share-count row and no
    KONEX→KOSDAQ-like volume jump; and `flat`: shares fell 3% or more after such a halt with no base move and no base row nearby.
    **What still needs a person:** every candidate — the rule cannot tell a real 감자 from a treasury-only one (004150 한솔홀딩스
    2020-05-22: shares ×0.89, base moved, a 14-row halt, holders kept their shares) or from 차등감자 that cut only the largest holder
    and related parties (002780 진흥기업 2017-03-31, 073010 케이에스피 2017-04-11, 418250 시큐레터 2025-07-16: `flat` candidates, judged
    no; read the 감자결정's 감자방법); and events the rule does not see at all: those with no trading halt (most 주식배당 and 무상증자),
    two days more than 5 rows apart (a 주식배당's 배당락 in December and its new shares in March or April), moves under 3%, events
    before a stock's Daum rows begin (856 stocks: listings, KONEX years) and events after 2026-12-08 (the next PR runs the rule daily).
    **Known gap (12-09):** a DART check of every base-only drop on no list (1,202 rows in 699 stocks where the base fell 0.5% or more
    with the listed shares unchanged, each against the company's filings from 40 days before to 5 after; a keyword check, not judged
    one by one) found 289 likely 주식배당 in 95 stocks (167 with KRX's 배당락(주식배당) notice; 셀트리온, DI동일, 서린바이오 …) and 113
    likely 무상증자 in 46 stocks (24 with KRX's 권리락(무상증자) notice; mostly small yearly ones the bonus pairing does not take:
    유한양행, 종근당, 한미약품, JW중외제약 …; also 232830 아이티센피엔에스 2020-09-04 ×5), plus 39 유상 · 무상 mixes to sort out. None is
    on a list or in the seed yet: holdings bought before them still count at the old number with no line, until a person judges them
    (§ 0 of HANDOFF; lists in the session scratchpad, not committed). Also: the screen's line says "공시로 확인하지 못한" although most
    `odd` events have a DART filing (as for `bheld`, for Jack).
    2.0 reads the list exactly as `nofile` (`spheld.js` `readHold`, joined in `setNofile`): the same `co.spNo` · `missing.spNo` lines,
    the same 포트폴리오에서 빼기 button, imported portfolios by their made-on day; a holding bought on or after the day counts.
    **Holdings only:** the stock's own numbers are not blanked (`mark_split_nofile` and the guard read `nofile` alone; prices come
    adjusted from Daum and Naver). A file without `hold` (published before this) reads as before, quietly; a `hold` that is not a
    list is said in the console. Most entries resolve on their own once DART answers: a confirmed one becomes a row that converts the
    holding. On a rebuild of the 12-09 publish with the 2016 seed (#229) that is `wait` 391 (about 13 DART-on runs, about three weeks
    at today's call budget) and `bwait` 561 (about 40 DART-on runs, about two months, unless the separate 무상증자 budget #228 lands),
    except about 40 old 무상증자 (about 9%) whose treasury share τ is above 5%: DART answers those `tau`, they stay `bheld` until a
    person checks them and Jack approves publishing them (category 2; **The 2016 seed** below). Until then the screen shows #213's line
    and the 포트폴리오에서 빼기 button, so a user who presses it deletes a holding that would have fixed itself. **When the build fails** it never stops the
    run: the bonus side stopping, or a 무상증자 seed file that cannot be read (since 2026-12-09), carries the previous publish's
    bonus-side entries; the previous publish's list that cannot be read
    leaves today's list without the carried entries; the whole build or the Korean split step stopping carries the previous `hold`
    (plus the manual table); each with a loud `!! 보유 종목 빼기 목록` line and `splitsKr.holdErr: true`. A malformed entry in the
    previous list (for example a source that is not a string) is dropped and counted, never the whole list.
    A split seed `data/kr_splits_seed.csv` that cannot be read (`seedErr`; one bad line rejects the whole file) carries the previous
    publish's split-side entries (`KR_HOLD_SEED`: `wait`, `late`, `fail`, `held`, `out`) for stocks in today's list, one at a time
    (`kr_hold_seed_carry`, #230, 2026-12-09): an entry whose event became a row, a `nofile` entry (or its price day), an override or a
    no-effect event on the same day leaves and is named in the log; a row or `nofile` entry a few days away does not remove it (it may be
    a different event, e.g. 210120's split 2025-01-24 and 무상증자 2025-01-31; the cost is that an event settled today under another date
    keeps its holdings out one more day, the safe side); an entry on today's list for the same day keeps today's source; other days are
    not merged. `holdErr` and a loud `이어 둠 N건` line. If that comparison stops, `kr_hold_seed_add` adds the previous entries for listed
    stocks unchecked (safe side); if that stops too, today's list goes out alone, loudly. Before, those entries were dropped silently (a
    rebuild of the 12-09 publish, pxDate 12-08, with a broken seed: 151 entries instead of 518; with the carry the same 518 (code, date)).
    Entries of a stock missing from today's list are not carried (as on a day the seed reads).
    `kr_splits_step_carry`'s last fallback writes `{v, src: "err", rows, hold, holdErr}` when the previous publish had a list,
    alongside #220's `nofile` carry (the carried entries are matched against that `nofile`; if it cannot be read, they are not
    matched, said loudly). #218's last check before writing (`kr_split_last_rows`) runs after the list is built and does not touch
    it: a new row it drops goes to `nofile` (code `rc`), which 2.0 reads the same way, so a holding bought before that event stays
    left out. The
    run log has one line with counts by source (`· 보유 종목 빼기 목록 (splitsKr.hold …): 570 (wait 414 · out 6 · bwait 136 · bheld 2
    · dq 2 · manual 10) · 종목 432 · 뺀 것: noeffect 6 · nofile 18` on a rebuild of the 12-08 publish (538 in 410 stocks on the 12-09
    one: wait 385 · bwait 132 · bheld 3; on an offline rebuild of it with DART off, 538 in 410 on main after #227 and 964 in 721 with
    the 2016 seed: wait 391 · bwait 561 · dq 2 · manual 10), plus a `·` line naming the
    queue entries left off as only back in the list: 424760, 444530, 464500 that day). Gate row **보유 종목 빼기 목록 (splitsKr.hold ·
    경고만)** shows the counts by source and warns on a list that is not a list, bad or duplicate entries, an entry that equals a
    published Korean `splits` row, a must-have stock on the list, or `holdErr`; it never fails (a FAIL row would be category 2,
    Jack's call). Not covered yet: 무상증자 before 2016 (the 2016 seed covers A from 2016-01-01 since 2026-12-09, so 270660
    2022-09-06 is on the list now), 무상증자 and
    주식배당 under 10%, spin-offs that no list or the manual table has, KONEX and pre-2016 events.
    The old app is unchanged (its holdings read the old count there as before). Gate row **공시로 확인하지 못한 분할의 숫자 비움 (spNo ·
    경고만)** warns when a mark, a blank or a date does not fit `nofile`, now also checking the windows against `pxDate`
    (review N5). Since 2026-12-03 the run blanks such a stock itself before writing (next bullet); a number still left in the
    file only warns here, with or without the record. Since 2026-12-07 (Jack's answer 5) the row **분할 검사로 비운 종목** below
    also counts that stock when the file has the record (FAIL for a must-have stock or more than 5 with the others).
  - **The check blanks the stock itself** (Jack, 2026-12-03, answer 4, verbatim: "(a) and (b): the check blanks that stock
    itself and warns. Stop the publish only for a must-have stock or more than 5 in one run. (c) warns." The question: "(a) a new
    split row that fails its three-way check; (b) a stock that should have been blanked but wasn't; (c) a record of an
    unconfirmed split that vanished overnight"). Before data.json is written, the pipeline applies the gate's two tests with
    the same numbers in separate code (`tests/test_kr_split_blank.py` checks they agree on thousands of random cases):
    - (a) `_kr_splits_fields` re-checks each of today's new Korean rows (`splitsKr.new`) with `kr_split_rc_pass` (the gate's
      `kr_split_receipt_ok`; `KR_SPLIT_RC_MOVE` and `KR_SPLIT_RC_PAIR_SPAN` name the gate's last two literals, values unchanged).
      A row with no receipt, another ratio or a failing check is not published (no row, no receipt, so the app does not apply
      it): its event goes into `nofile` with code `rc` (also `out` code `rc`; a recent market candidate stays in `pend` and is
      looked at again next run), so `mark_split_nofile` blanks the stock like any unconfirmed split, and the run logs
      `!! 한국 주식 분할 — 세 확인이 관문의 확인과 맞지 않아 싣지 않은 새 줄 n …`. A row already published is never taken out
      (the rule above), so a carried row with a bad receipt still only warns in **한국 주식 분할 (splitsKr · 경고만)**. An
      `rc` entry is not counted in `runNew` (the 16 row); the 5-stock limit below counts it. Because the row is not published,
      the app does not apply that split to holdings recorded before it (the same as any unconfirmed split: the open 11-28 item
      in HANDOFF § 0). An `rc` entry whose event is older than the stock's series is listed and counted although nothing was
      left to blank.
    - (b) `kr_split_hide_guard` (in `main`, after the bonds and funds are fetched, before the scores and corp.json, which copies
      the rows) finds every stock the blanking row would call a leftover: a non-must-have stock (`cls` kr, funds included)
      with a `nofile` event 0–3×365 days before `pxDate` and no `spNo` that late (`nf`: marked with that date and blanked as
      `mark_split_nofile` would, plus the gate's calendar windows `PX_BAD_WIN_IN`; it may blank a stock whose event is before
      its own series, which `mark_split_nofile` leaves alone), or a marked stock with a value left in its blanked fields (`left`:
      those are blanked, all of `PX_BAD_DATA` when `spNoF` is malformed). `pxBadF` is widened as above.
    - **The rarer cases** (Jack, 2026-12-07, answer 5, verbatim: "Only the check itself failing stops the publish. A number left
      behind, a bad row or a broken record: the check blanks or drops that stock, warns loudly, and stops only above 5 in one run
      or for a must-have."). Just before (b), `kr_split_last_rows` looks once more at what is about to be written:
      - `row`: a new Korean row still in `splits` whose receipt is missing, has another ratio or fails `kr_split_rc_pass` (the
        gate's `kr_split_new_bad`, same three) is taken out of `splits`, `splitsKr.new` and its receipt out of `splitsKr.rows`
        (`n`, `out` code `rc` and `outN` follow); its event goes into `nofile` code `rc` (dated like (a): the share-count day,
        with the base-price day when paired) and the stock is blanked. A ratio that is not a positive number is never written to
        `nofile` (no ratio is invented): the stock is blanked for this run only. A 무상증자 row is also written to
        `splitsKr.bonus` (out of `new`, held `rc` with its receipt), as (a) does since #205. A row already in the previous
        publish is never taken out (the rule above); the gate still counts it.
      - `link`: an `rc` entry of this run whose event is not in `nofile`. The stock is marked with that date and blanked for
        this run (no ratio known, so no `nofile` row), and the record says `link` instead of `rc`. The entry never leaves the
        record, even when a published Korean row of the same stock lies within `SPLIT_SAME_EVENT_DAYS`: without the ratio the
        check cannot tell whether it is the same event (#218 review S2), so the stock is counted as `main`'s record would count
        it. (The `_rc` hand-over itself only passes events that are in `nofile`, as in #211, so this path is a guard.)
      - `rec`: `kr_split_blank_rec` checks every record entry (a stock code, a known reason, a real date); an entry it cannot
        trust is rewritten `[code, rec, today]`, so the stock is still counted. An entry with no stock code is dropped with a loud
        log line and counted in the record's `drop` (Jack, 2026-12-08, answer 2: a single row naming a stock with no code is
        dropped with a loud warning, under the standing rule); each dropped row counts as one stock toward the same total.
      - (a)'s re-check erroring on one row drops the row as before and now also sets `err` (`_rcErr`, taken out by `main`).
      One log line, loud when anything changed: `!! 분할 검사 — 쓰기 앞 마지막 확인: 세 확인이 맞지 않아 뺀 새 줄 n · nofile 에 없어
      비운 rc 줄 m — …` (`· … 고칠 것 없음` on a clean day). When `splitsKr` has no `nofile` field (the Korean step and its carry
      both stopped and only the receipts were salvaged, #205 review N2 — a failed download step, not the check) the last check
      has nothing to do, like the guard, and the day publishes with the `splitsKr` warning (#218 review B1); a missing `splits`
      field is not an error either. If `nofile` is there but is not a list, or the last check crashes, `main` logs it loudly
      and records `err`.
    - Both go into data.json **`splitBlank`** `{v: 1, n: distinct stocks, rows: [[code, rc · nf · left · row · link · rec, date]],
      err: true only when a check stopped, drop: n ≥ 1 only when n rows had no stock code}` (this run only; `main` takes `_rc` out of `splitsKr` before writing) and one log line,
      loud when not empty: `!! 분할 검사로 비운 종목: n — 코드 이름 (이유 · 날짜) …` (`· 분할 검사로 비운 종목: 0` on a clean day).
      `err` is set when handing over `_rc`, the last check, the guard or (a)'s re-check stopped; `drop: n` (n ≥ 1) when n record
      entries had no stock code and were dropped;
      the run logs it loudly.
    - Gate row **분할 검사로 비운 종목 (splitBlank · 필수 종목이거나 6종목 이상이거나 검사가 멈추면 실패)**: WARN naming each stock
      from one. It counts, as distinct stocks, the record's stocks together with every stock the file still shows a problem
      for: a number left behind (the blanking row's leftovers in data.json or corp.json), a new row with a bad receipt (or none)
      still in the file, an `rc`/`row` entry whose event is not in `nofile`, and a malformed record entry whose stock code can be
      read (the record's own `n` is used when it is larger). A code is read (`blank_row_code`) from a list row's first cell when it
      is a non-empty string, as on `main` (1 to 5 digits are padded to 6: `"5930"` → `005930`); from any other shape — a row that is
      just the code (`"005930"`), `{"t": code}`, a number that lost its leading zeros (`5930` or `5930.0` → `005930`), one more level
      of nesting — only when it has a Korean stock code's form (`KR_SPLIT_CODE_RE`; #218 review B1 · S1 and round 2 S-1: a string
      like `"rec"` or spaces is not a stock, so six of them count as six rows with no code, not one stock). The pipeline rewrites
      such a row `[code, rec, today]` by the same rule (`_kr_blank_code`, separate code). It FAILs for Jack's two: one of those stocks is in `KR_SPLIT_MUST`,
      or more than `KR_SPLIT_BLANK_MAX` = 5 distinct stocks (this run's file only, never history). It also FAILs when the check
      itself failed: `err` in the record, a record it cannot read (not an object, or `rows` not a list), or the row stopping
      while it reads. A record row with no stock code (or the record's `drop` count) does not stop the publish by itself: it is
      dropped with a loud `!! 종목 코드가 없는 기록 줄 n` warning and each such row counts as one stock toward the more-than-5 total
      (Jack, 2026-12-08, answer 2). A `drop` that is not a whole number of 1 or more is a shape warning and still counts (#218
      review S2: the pipeline writes `drop` only when it dropped a row): a string of ASCII digits as its number when that is 1 or
      more, a positive finite number rounded up, a positive infinity as 6 (FAIL), anything else (0, `"0"`, negative, true, a list,
      `"²"` …) as 1. The site check (`--live`, deploy and watchdog) only warns for all of these,
      since the file is already out. The blanking row above still only warns on a number left behind, the same with or without
      the record; the `splitsKr` row (including `src` `err`: the fetch step stopped and yesterday's rows were carried), the DART
      reader row and (c) stay warn-only, also when they stop reading (their leftover and bad-row checks are repeated in this row,
      which fails if it stops). Jack's two are counted before any part that can stop (#211 review).
    - **A file without `splitBlank`** (published before #211: the site's file the deploy and watchdog check right after the
      merge): the new row passes ("splitBlank 없음 …"), the blanking row warns as before, nothing crashes. A leftover in such a
      file is not counted by this row (the pipeline always writes the record since #211).
    - (c) **공시로 확인하지 못한 분할 기록 이어짐 (경고만)** is unchanged (Jack: "(c) warns"). Answer 5: the DART reader row stays
      a warning.
    - **When it FAILs:** a must-have stock → read the filing as for the must-have row above (the stock is not blanked: fix the
      reading or add a `KR_SPLIT_OVERRIDES` row with its evidence). More than 5 → a check or the DART reading probably broke
      (the log line and the run's `out` rows name them); fix the code. Never raise `KR_SPLIT_BLANK_MAX` or clear the record to
      get past the row. **When it FAILs because the check stopped** (`!! 검사가 멈췄어요: …`): read the run's loud log line (which
      step stopped and why) and fix the code; never clear `err` or the record to get past it. **When it warns with `!!`** (a
      number left behind, a bad new row in the file, an unlinked `rc` row, a malformed record): the file is published with those
      stocks counted, but the pipeline step that should have blanked or dropped them missed them (the log says which); fix it in
      a PR the same day.
  - **A share-count change without a price jump is never a split** (Jack, 2026-12-03, 한화: "Make #186 treat a share-count
    change as a split only when the price also jumps on that date; a change without a jump is a cancellation."). Every path
    needs the base price to move by the ratio on that date (`kr_split_event`, `kr_split_market_checks`, `kr_split_market_whole`,
    `kr_split_pairs`); `tests/test_kr_split_blank.py` pins it end to end (no candidate, no `nofile`, no `spNo`) on 한화's real
    share counts and pre-halt close with the base price held flat, and checks the real base price as a control. 한화 000880
    2026-08-25 did jump (Naver and Yahoo daily prices, read 2026-12-03: last close before the 7/30–8/24 halt 83,800원, base
    100,600원 on 8/25, +20%; Yahoo records a 0.756 split that day; DART 2026-01-14 회사분할결정 and 감자결정), shares ×3/4: a
    company split with 감자, not a treasury-share cancellation, so its blanks stay. A plain 3:4 병합 would move the base about
    +33%; the 병합 check accepts ½–2× of the ratio because the re-listing day's opening auction sets the base
    (`KR_SPLIT_AUCTION_BAND`), and here part of the company was split off as well.
- **data.json carries codes, never text** (#186 review): the gate's text row fails on words like "None" or "nan" anywhere in
  the file, and a cached reason would repeat every day. `out`, `fail`, `held` and `late` keep the 30 most recent rows, with
  the full counts in `outN`, `failN`, `heldN`.
- **Rows that leave a fraction of a share publish** (`KR_SPLIT_FRACTION_ROWS_ON = True`, Jack 2026-11-27, answer 11:
  "팔았어요 accepts fractions (same unit as the spec, 1/10,000 share)"). A merge (r < 1) or a non-whole split (5:2) leaves a
  holder a fraction the company pays in cash (단주 대금): 2.0 shows it as it is (1.4주) and 팔았어요 takes it in 1/10,000 shares
  when a split left the holding with part of a share on the sale date (`held.js` `fracHeld`, `records.js` `fracSaleOk`; the
  store checks the same with the split it saves with the record, `store.js`; a Korean holding of whole shares and a date
  before the split still take whole shares). Won amounts are never rounded in the ledger: proceeds are quantity × price, a
  sale takes its exact share of the cost, and the costs taken plus the cost left always equal the money put in. Turning the
  switch off again holds such events (`held`, logged `확인했지만 싣지 않은 몫이 남는 사건`); rows already published are always
  carried.
- **DART calls.** Only in DART-on runs that are not full-DART (`dart=cache`, a cache that was not empty at start, and not a
  rerun for the same price date that skips DART, `no_call`), at most `KR_SPLIT_DART_PER_RUN` = 50 new calls a run (무상증자 lookups
  have their own 100 since #228, see 무상증자 → DART calls). Order:
  today's candidates (KRX lists, Daum), candidates carried from earlier runs (`splitsKr.pend`, so a new event is never lost
  after the KRX list window or the one Daum look: candidates with no verdict yet, held fraction rows so they publish when the
  switch is turned on, and "no" verdicts under 120 days old so the 14-day re-ask still happens; at most 500, loud line if
  more) and any event of the last 30 days first; then the seed, biggest market cap
  first. A candidate takes 2 calls (list + document), 3–4 for a 감자. Verdicts are cached under `{corp}|krsplit|v2|{date}` (a
  preferred share reuses its common's; v2 since #186, so v1 verdicts are asked again), so a candidate is asked once; a "no"
  is asked again after 14 days while the event is under 120 days old (a late correction). **Expected:** the first runs each
  use the full 50 (about 20 candidates); the seed's 586 candidates need about 1,280 calls, so about 26 DART-on runs. After
  that, 0 on most days and 2–4 when a new event appears.
- **Never taken out, never blocks.** Every Korean row of yesterday's file is carried, whatever fails (DART down, an error in
  this step, the stock leaving the list). A failed lookup is retried next run. The step never stops the run. An event dated
  after the stock's own price date (`pxDate`, or its `pxd` when it is shown at its last confirmed close) waits for the next
  publish (`late`): the price would still be the old basis while the app already counts the new shares.
- **Gate.** The two existing rows check Korean rows exactly as US rows (shape, clean ratio, a new row's stock must be in
  today's list, a row may never disappear or change ratio); nothing was loosened. A new row,
  **한국 주식 분할 (splitsKr · 경고만)**, never fails and warns only on a new problem: a failed lookup, a new `diff` (or `shr` ·
  `px`), an event of the last 30 days left out, an error or DART-off run, an unreadable seed, a Korean row without a receipt,
  a receipt whose three checks are missing or do not fit (`kr_split_receipt_ok`, the gate's own copy of the thresholds; since
  2026-12-03 such a row is not published when it is new, see "The check blanks the stock itself"), or a
  count that does not add up. While the backfill simply waits it passes, naming today's new rows and the waiting count. The rows of
  "A split without a filing" and "The check blanks the stock itself" (which fails only for a must-have stock or more than 5) are
  above.
- **`splitsKr`** in data.json: `v` 2, `src` (dart · cache · off · err), `n`, `prev`, `new`, `rows` (receipts: code, date,
  ratio, kind split/merge/reduce/fixed, rcept_no, read from doc/cr/fixed, the three checks `{dl, shr, px, rule}` — six fields
  for a `SPLIT_OVERRIDES` correction), `wait`/`waitT`, `out`/`outN`, `fail`/`failN`, `held`/`heldN`, `diffNew`, `late`, `pend`,
  `dq`, `fixed` (the Korean override rows), `calls` (the split loop's own, as before #205), `cap`, `seed`, `cand`, `seedErr`, `nofile`/`nofileN`
  (`out` and `nofile` code `rc` since 2026-12-03), `hold` `[code, date, source]` and `holdErr` (since 2026-12-08: the hold list,
  Holdings above; `holdErr` only on a day part of it was carried),
  and since #205 `bonus` (무상증자: `v` 1, `on`, `src`, `new` (only rows actually published in `splits` today), `held`/`heldN` `[code, A, r, off | tau | frac | rc | dup]`
  (`odd` until 2026-12-03; `rc` and `dup` since 2026-12-04), `rec` (their receipts),
  `out`/`outN` `[code, A, reason, B]`, `fail`/`failN`, `wait`, `late`, `calls` (the bonus loop's), `cap` (the bonus loop's budget that run: 100, or what the split loop left of its 50 on a busy DART day; since #228),
  `read {n, no}`, `pend` `[code, A, close, base, B, shares before, after, next
  trading day, the one after]`, `seed`, `cand`). Stocks: `spNo` · `spNoF` (data.json and corp.json). Top level since 2026-12-03:
  `splitBlank` (above).
- **무상증자 (bonus issues, since #205 — Jack 2026-11-27, answer 11: "무상증자 is the next PR right after #186, not later"; answer 4's
  three checks; reworked after review round 1).** A bonus issue moves the market on two days: on the **권리락 day A** (the trading
  day before the 신주배정기준일; T+2 settlement, so a share bought on A gets no new shares) KRX lowers the base to the previous close ÷ m
  with the listed share count unchanged, and on the **listing day B** (a few weeks later) the listed shares grow × m with the base
  unchanged. `kr_split_event` (one day) never takes it. The pipeline pairs the two days (`kr_bonus_pairs`: A's base reset over 10%,
  shares flat ± 1%; the first share jump over 10% within 60 trading days that fits A's ratio ± 2% — `KR_BONUS_MKT_TOL`; a share change
  that does not fit, such as a 유무상증자's paid shares listing first, is skipped; a second base reset ends the search) from the KRX
  lists (`kr_bonus_cands`), from the Daum rows already read for a share change (`kr_split_daum_cands(bonus=True)`; its listing day is
  not held in `dq` as an open halted merge — the one change to #186's `dq`; a stock with a KRX bonus candidate is still read from Daum
  for splits, and an error in the bonus pairing is caught per stock with a loud count line, so #186's split candidates and the rest of
  `dq` are as on main) and from the seed `data/kr_bonus_seed.csv` (144 events with A from 2023-10-19, the price series' first day,
  to 2026-11-27; Daum's unadjusted rows of all 2,475 Korean stocks, read once on 2026-11-28; the loader re-runs the rule on every line)
  and, since 2026-12-09, the 2016 seed `data/kr_bonus_seed_2016.csv` (438 events in 393 stocks with A from 2016-01-01 to 2023-10-18;
  **The 2016 seed** below).
  **Nothing that does not pair is silent** (review round 1, Fable S3): every run logs, with counts, the base resets that have no
  listing yet (waiting, or a rights issue or 주식배당) and the share jumps that pair with nothing (rights listings, conversions); a jump
  within 10% of the reset before it but outside the 2% band is logged loudly (`!! 한국 무상증자 (… ): … 짝이 안 된 것 n …`) — it may be a
  무상증자: open its filing.
  - **Three checks** (`kr_bonus_checks`, DART 무상증자결정 `fricDecsn` or the bonus part `fric_*` of a 유무상증자 `pifricDecsn`, final
    corrected version, withdrawn ones dropped): `dl` the filing's 신주상장예정일 is B and its 신주배정기준일 makes A the 권리락 day
    (A's next trading day ≤ 기준일 < the one after: 티엘비's 기준일 2026-07-20 follows the 07-17 holiday, so its 권리락 is 07-16);
    `px` previous close ÷ A's base = m ± 1%; `shr` B's listed shares ÷ the day before = m ± 1%. **The three checks confirm m**, the
    filing's company ratio 1 + new shares ÷ shares before (both from the filing; treasury shares count in "before") — **not** the
    holder's ratio r = 1 + x (x = 1주당 신주배정 주식수) that the row carries. Treasury shares get no new shares, so KRX divides by m and
    m ≤ r (대한제강 2026-01: x 0.6616554, r 1.6617, m 1.5000, KRX ÷ 1.4996; 코미코 2026-05: r 2, m 1.9640, ÷ 1.9634). **r is trusted
    from the filing only within a bound** (review rounds 1 and 2, S1): the treasury share the filing's numbers imply, τ = 1 − (m − 1) ÷ x,
    must be between 0 (`KR_BONUS_TAU_MIN` −1e-6, arithmetic only) and 5% (`KR_BONUS_TREASURY_MAX`; 14 of the 15 filings read are at
    4.4% or less) for the event to be confirmed. Outside that it is held as `tau` (with the switch on too), logged loudly with x, the new
    and the old share counts, m, τ and the filing number (`!! 한국 무상증자 — 세 확인은 맞는데 자기주식 몫이 …`) for a person to check the
    company's treasury shares in its annual report: 대한제강 (τ 24.4%) is held this way, and so is a negative τ — a holder's ratio is
    never below m, so a filing that writes x with too few decimals (알테오젠-like: x "0.3" while its counts and both market days say
    ×1.34) has the wrong r. τ below 0 by more than the filing's own rounding of x (`kr_bonus_tau_floor`: half a unit of the last decimal
    written) means the counts contradict x: `diff`. Held events (`tau`) are listed first in `bonus.held` and `bonus.rec`, so they never
    drop out of the 30 kept. Tolerances from the 15
    real filings read on 2026-11-28 (7 from the dividend proof's fixtures, 8 fetched, 19 DART calls in all): the base ratio ÷ m − 1 from
    −0.575% (씨케이솔루션 2026-02-27, the KRX base 3,530 against 3,510) to +0.003%, 14 of 15 within 0.15%; the listing-day ratio ÷ m − 1
    exactly 0 for 14, +0.661% for 씨케이솔루션 (107,725 treasury shares cancelled the day before the listing). A 단주 is paid in cash, so
    the count can be a little under; none of the 15 was.
  - **The row** is `[code, A, r]` with r the filing's exact 1 + x (rounded to 7 decimals, as the dividend proof does): a record dated
    before A reads at quantity × r and price ÷ r (same won) and a record on or after A as it is — right for a share bought on A or
    between A and B (it gets no new shares); the holder's entitlement is fixed on A even though the new shares list on B. Naver's adjusted
    series also rescales the bars before A. **The row exists only once B has passed** (the share check needs B) and the next DART-on run
    has asked: for those 2–4 weeks a holding bought before A reads the old count × the new-basis price (about −33% at ×1.5, −50% at ×2)
    with no line — a question for Jack (PR #205, Q8c; still open when the switch went on on 2026-12-03). Receipt `[code, A, r, "bonus", rcept_no, fric | pifric,
    {rule: "bonus", dx: A, dl: B, dr: 기준일, x, m, tau, px, shr}]`. Non-whole r (×1.3 · ×1.5) leaves part shares, which 팔았어요
    takes in 1/10,000 shares (#186, tested with 99 × 1.3 and 7 × 1.6616554).
  - **유무상증자**: only the bonus part is an event (`fric_*`); the paid part is a rights issue a holder may or may not take, so
    whoever subscribed records it as a purchase (disc.json `issue` rights rows, `bonus: true`, are a filing card only and never
    change a share count, so nothing is counted twice). When the paid part's 권리락 falls on the same day as the bonus one, the base
    reflects both and `px` does not fit: no row. A subscription recorded on or after A is not scaled, although the paid shares of
    이노스페이스 2025-11 did receive bonus shares (the bonus 기준일 came before they listed) — record a subscription on its payment day.
  - **Switch `KR_BONUS_ROWS_ON` (True since 2026-12-03, PR #205; Jack's answer 8 approved the 기록 line).** Every confirmed
    event becomes a row `[code, A, r]` in `splits`, with its receipt (kind `bonus`) in `splitsKr.rows`. The 2.0 기록 sheet tells a
    무상증자 row from a split by that receipt (`src/v2/splitline.js`: same code, date and ratio, kind `bonus`) and shows `C.rec.bonus`,
    Jack's words of 2026-12-03 (answer 8): "{date} 무상증자로 1주당 {x}주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰
    계산했어요." ({date} = A in `rec.split`'s form, {x} = r − 1 exactly as the row holds it, with no trailing zeros and up to 10
    decimals: 0.3 for ×1.3, 1 for ×2, 0.023 for ×1.023, 0.0644504 for ×1.0644504. Before 2026-12-14 (#257) it had at most two decimals,
    and three significant digits below 0.1 since #240, which still rounded 0.0209218 to "0.0209"). It never says
    "1주가 …주로 나뉘었어요" for a bonus row; a split or merge keeps `rec.split` / `rec.merge`, whose {r} (r, or 1 / r for a merge) is
    written the same exact way (`ratioText` in `src/v2/splitline.js`: ×1.025 reads "1.025", not "1.03"; a 1:3 merge reads "3"). The old app (`baepsae.html`) never
    reads `splits`, so it shows no line and no adjustment for a 무상증자 (as for every split). **To turn it off:** set
    `KR_BONUS_ROWS_ON = False` in `fetch_data.py` (a PR). New confirmations are then held in `bonus.held` (`off`) with their
    receipts in `bonus.rec`, no DART call is lost (verdicts stay cached), but **rows already published stay** (a published split
    row is never dropped: the FAIL row **주식 분할 목록 변화** fails on a vanished row), and the gate warns every day
    "!! 스위치가 꺼졌는데 실린 무상증자 줄 n" on **한국 주식 분할 (splitsKr · 경고만)**. To take a published bonus row out, add it
    to `SPLIT_OVERRIDES` with ratio `None` and the reason (the fixed table; the gate's change row only warns "고정 표가 뺌", and
    the app takes the stored split out with `rec.splitFixed`). `tests/test_kr_bonus.py` pins it ON (`test_switch_pinned_on_with_jacks_bonus_line`)
    and tests the off path with a monkeypatch.
  - **Ratios that are not clean fractions (Jack 2026-12-03, answer 3: "yes" — asked: "may the '주식 분할 목록 (splits)' FAIL row
    accept an exact 무상증자 ratio that the three checks confirm, e.g. 대한제강 ×1.6616554, 폰드그룹 ×1.780175?")** are rows too
    (no more `odd`). The FAIL row **주식 분할 목록 (splits)** still refuses a ratio whose reduced fraction has min(p, q) > 20
    (`simple_ratio`, not changed), with one narrow exception (`validate_data.kr_bonus_exact`): a Korean code whose row has exactly
    one receipt in `splitsKr.rows` (same code and date), of kind `bonus`, that passes the bonus three checks `kr_bonus_receipt_ok`
    (automatic τ bound, 5%), with the same ratio (`same_ratio`). A split receipt, no receipt, a receipt only in `bonus.rec`, two
    receipts, a different ratio or date, a receipt that fails a check, τ over 5%, a US code, or an error while reading the
    receipts: the row fails as before (`tests/test_kr_bonus_on.py`). On the 11-28 data this lets 폰드그룹 ×1.780175 through;
    대한제강 ×1.6616554 stays held as `tau` (τ 24.4%) for a person, as before. Listed under 안전 규칙 변경 in PR #205.
    On the first publish after switch-on, **주식 분할 목록 변화 (직전 발행본과)** warns "새 줄 정수 아닌 배율 n" for the non-whole
    rows (×1.3, ×1.5, ×1.780175 …): expected, warning-only, it clears the next day.
  - **No confirming filing** (a rights issue or 주식배당 that looks like a bonus, no decision, or one that does not fit): no row, the
    numbers are not blanked, and it never enters `nofile`, `runNew` or the must-have row (that would make a publish stop stricter —
    Jack's call); it is logged loudly with counts by reason (`!! 한국 무상증자 — 공시로 확인하지 못한 권리락 …`) and listed in
    `bonus.out` as `[code, A, reason, B]`. A DART error, timeout or throttling is never a "no" (`bonus.fail`, nothing cached, kept in
    `bonus.pend`). A missing field in DART's answer is `unread` (asked again every 30 days), never "no new shares" (review round 1, S5);
    only a field written "-" means the class gets none.
  - **DART calls**: list.json B001 (≤ 2 pages) + fricDecsn and/or pifricDecsn, usually 2 a candidate (`KR_BONUS_ONE_MAX` 4), cache
    entry `{corp}|krbonus|v1|{A}` (a preferred share: `|{code}`, read from the 기타주식 fields). It reuses the dividend proof's filing
    reader (`dvwhy_filings`, `dvwhy_drop_withdrawn`, the same r = 1 + x reading as `parse_dvwhy_bonus`) and the same client and cache
    file, but not its cache entry, which does not keep the listing date or the share counts. **The split loop is exactly #186's** (review
    round 1, B1: a reserve for bonus lookups cut the split verdicts a run sees and so weakened the FAIL row "한 실행에 새로 생긴 …
    (16건 이상이면 실패)"): it may use all 50, with the same calls in the same order and the same stopping point whether or not there
    are bonus candidates. **Since #228 (2026-12-09, Jack's Q1) the bonus loop has its own budget**, `KR_BONUS_DART_PER_RUN` = 100 new
    calls a run, counted from 0 after the split loop has finished (`splitsKr.calls` and `cap` are the split loop's, as before;
    `bonus.calls` and `bonus.cap` the bonus loop's; a lookup is asked only while `KR_BONUS_ONE_MAX` = 4 calls are left; a `late`
    candidate holds nothing). Until then it used only what the split loop left: 6–8 calls (3–4 lookups) a run, so the 132 bonus
    candidates waiting on the 12-09 publish needed about 33 DART-on runs; at the 12-09 rate of 2 calls a lookup it now judges about 49 a
    run (97 at 1 call, 33 at 3, 25 at 4) and that queue clears in about 3 (offline run of both versions on the 12-09 publish; the split
    loop's calls were identical). Run conditions are unchanged: only in DART-on cache runs (`can_call`, the same as the splits), so it
    never turns a cache run into a full-DART run, and when DART stops during the step (status 020 daily limit or another `DART_FATAL`
    status, or the connection lost) both loops ask nothing more and the rest waits (not a verdict); a fatal status still fails the run
    later in the same script, before the gate, so nothing publishes (`raise_if_fatal` in the disclosure step, as before). **A bonus
    verdict never enters `nofile` or `runNew`**, so the extra lookups cannot move the FAIL row "한 실행에 새로 생긴 … (16건 이상이면
    실패)". The log prints both budgets on one line after the bonus line, e.g.
    `· 한국 분할 · 무상증자 DART 새 호출 (두 한도는 따로 세요): 분할 40 / 한도 50회 · 무상증자 98 / 한도 100회 · 합 138 / 150회`
    (`!!` and the reason when DART stopped during the step). At most 150 new calls a run from the two loops, about 300 a day on two
    DART-on runs, against OpenDART's 20,000 a day (`DART_DAY_LIMIT`). The gate's text row is unchanged (it shows the split loop's
    calls/cap).
    - **Busy DART day (#228 review round 1, M1):** a full-DART day uses about 16,000 calls before any cache run, and the bonus
      lookups run before the disclosure step, so the extra calls of later cache runs could reach the daily limit (status 020 →
      `raise_if_fatal` → nothing publishes that KST day). So when today's DART count for this cache (`client.day_calls()`, the
      same count the late-filing window checks against `DART_LATE_DAY_STOP` = 10,000) is above 10,000 when the split loop has
      finished, the bonus loop gets only main's share: what the split loop left of its 50 (`kr_bonus_day_cap`; never more than
      its own 100). The log says so loudly (`!! 한국 무상증자: 오늘 DART 호출이 많아 무상증자는 분할이 남긴 만큼만 물어요 — …` with the
      day's count, the split calls and the budget used), `bonus.cap` shows that budget, and the rest waits for the next run (not
      a verdict). If the count cannot be read, the same safe side, with its own loud line. At or below 10,000: the full 100. The
      split loop is not touched either way.
    - **Time limit (#228 review round 1, M4):** the bonus loop stops asking after `KR_BONUS_DART_MAX_SEC` = 600 seconds from its
      start (normally 100 calls take 1–2 minutes; one DART request may take up to 25 seconds). The candidates not yet asked wait
      for the next run, as when the budget runs out (not a verdict), with a loud line `!! 한국 무상증자 — DART 확인이 시간 상한
      600초를 넘어 (…초) 그 뒤로는 묻지 않았어요: …` giving the elapsed time, the lookups and calls made, and how many wait.
    - **What the bigger budget does not do:** a candidate that is checked leaves `splitsKr.hold` only if it becomes a row.
      Confirmed events held for a person (`bheld`, e.g. τ above 5%: on 12-09, 3 of the 6 confirmed) and events the filings do not
      confirm (`bout`, kept by `KR_HOLD_KEEP`) stay on the hold list, so the list falls only by the new bonus rows, the
      held-for-a-person count grows, and those hand checks pile up (the τ check above; there is no path yet to publish one after
      a person checks it, see "Publishing a held `tau` event" below). Users see no change from those: such holdings are still
      left out with #213's line.
    - History: #205's numbers on the 11-28 data with every DART answer "없음" (the reviewer's simulation): `runNew` and
      `nofile` identical to main's run by run (run 1: 26 on both), the split backfill the same 24 runs, the bonus lookups 6–7 calls
      a run.
    - Re-asks follow #186's rules (a "no" after 14 days while the listing is under 120 days old; `unread` · `pages` every 30 days,
      and only behind every candidate never asked).
    - The 2016 seed (since #229, 2026-12-13) adds about 440 older 무상증자 to ask behind the newer ones: **The 2016 seed** below.
  - **Errors stay inside the bonus step**: if it stops on an error of ours, the split step goes on as usual, today's KRX and Daum
    bonus candidates and the previous publish's are carried in `bonus.pend` (`bonus.src` err, loud log line), and the calls it made
    before stopping are counted in `bonus.calls`.
  - **If the whole Korean step and then its carry stop** (fresh-eyes review 2026-12-04, N2): main's last fallback,
    `kr_splits_step_carry`, used to write no `splitsKr` at all. Since #205 that would stop the publish: the FAIL row **주식 분할
    목록 (splits)** accepts a non-clean bonus ratio (폰드그룹 ×1.780175) only with its receipt in `splitsKr.rows`, and the row stays in
    `splits` (the US step carries every published row). Now that fallback writes `splitsKr` = `{v: 2, src: "err", rows}` with the
    previous publish's receipts of the Korean rows still in today's `splits` (same code, date and ratio; `kr_splits_salvage`, the
    shape `kr_prev_splits` keeps), loudly (`!! 한국 주식 분할: 지난 발행본의 splitsKr 을 잇지도 못했어요 — 오늘 splitsKr 에는 … 영수증 n건만
    실어요`). The gate is not changed and checks those receipts as usual. With no `nofile` field, everything else is as on a day
    without `splitsKr`: main blanks numbers from the previous publish's `nofile` list, the two nofile FAIL rows pass ("확인할 목록이
    없어요"), and candidates (`pend`, `dq`, `bonus.pend`) are not carried that day; **한국 주식 분할 (splitsKr · 경고만)** warns
    "!! 확인하다 오류로 멈춰 지난 줄만 이었어요" (and "영수증 없는 한국 줄" for any row whose receipt could not be carried), and
    **공시로 확인하지 못한 분할 기록 이어짐** warns that today's file has no `nofile` list. As after any day without `splitsKr`, the next
    run starts without this publish's `nofile` list and queues: seed events are judged again from the cached verdicts, others come
    back only when they are found again.
    **Residual risk:** if the previous publish's `splitsKr.rows` cannot be read at all (`kr_prev_splits` itself fails), no receipt
    can be carried and the 폰드그룹 row stops the publish on **주식 분할 목록 (splits)**. On the normal error path that same failure
    already drops every Korean row and stops the publish on **주식 분할 목록 변화** (a stop that existed before #205). The way out is a
    code fix in a PR (the reader, or the data that broke it), never a looser gate.
  - **Publishing a held `tau` event (대한제강 ×1.6616554) after a person checks it** (review N6): there is no table or switch for it
    today. `SPLIT_OVERRIDES` and `KR_SPLIT_OVERRIDES` add a Korean row only with `KR_SPLIT_OVERRIDE_EVIDENCE` that passes the **split**
    three checks (`kr_split_override_checks` → `kr_split_checks`: the filing's listing day must be the row's date and the base ratio
    must be r ± 1%). A bonus row's date is A, not B, and 대한제강's base ratio is m (×1.4996), 10% under r: it fails on either date
    (`date` on A, `px` on B — checked on its real numbers, 2026-12-04). And the FAIL row **주식 분할 목록 (splits)** accepts the
    non-clean ×1.6616554 only through a bonus receipt with τ ≤ 5% (answer 3's exception). So once a person has confirmed the treasury
    shares (사업보고서: about 24.4% of the shares before the issue), publishing it needs a code change (for example a checked-bonus
    table the bonus loop accepts with the τ the person verified) **and** a gate change to accept its receipt above 5%. That widens
    what a FAIL row accepts — category 2: ask Jack first. Until then it stays held (loud every run, first in `bonus.held`), and a
    대한제강 record dated before 2026-01-05 reads at the old count against the new-basis price.
  - **Gate**: a bonus receipt (kind `bonus`) in `splitsKr.rows` is read only by the bonus three checks (`kr_split_receipt_ok` sends
    it to `kr_bonus_receipt_ok`, 2026-12-03) — the split rule (dl = the row's date) never fits a bonus row, whose date is A and whose
    `dl` is B. That is what the warning row, #211's new-row check `kr_split_new_bad` and #211's pipeline re-check
    `kr_split_rc_pass` (→ `kr_bonus_rc_pass`, its own code, the gate's numbers) all use: without it #211 would have refused every
    bonus row as `rc` and blanked the stock (the merged branch did exactly that before the fix). Split and merge receipts keep
    #186's rule exactly. The one FAIL-row change is answer 3's narrow exception (above).
    **The pipeline judges the receipt it publishes** (fresh-eyes review 2026-12-04, N1): `kr_bonus_checks` compares unrounded m, τ
    and the two market ratios, but the receipt carries them rounded to 6 decimals, and at an edge the gate can refuse what the loop
    confirmed (τ exactly 5% with an x of 7 decimals: m 1.475000095 is stored 1.475, the gate's τ 5.00002%; m 1.1000001 stored 1.1;
    a base ratio 0.99996% from m that is 1.00000…% from the stored m). So `_kr_bonus_fields` builds the receipt first and checks it
    with `kr_bonus_rc_pass` (the gate's line) before the event becomes a row. A receipt that fails is **held as `rc`**: no row, the
    numbers are not blanked (like every other hold: the row never existed), it is logged loudly with x, m, τ as the gate computes
    it, both ratios, the three dates and the filing number (`!! 한국 무상증자 — 세 확인은 맞았는데 싣는 영수증 … 싣지 않은 것 n`), the
    receipt goes to `bonus.rec` (the warning row then warns on it: it does not fit), and a candidate that is not from the seed stays
    in `bonus.pend`, so a later run asks again (the seed gives its own events every run). Nothing becomes a row the gate would refuse.
    **#211's final re-check stays as a guard**: if it still refuses a bonus row (it cannot today — the same function on the same
    receipt — unless the receipt and the row's ratio differ or the check errors), the row is not published, the event goes to
    `nofile` (code `rc`, date A), the stock's numbers are blanked and `splitBlank` records it, as for a split (a must-have stock or
    more than 5 stops the publish); since 2026-12-04 (review S1) it is also written to `bonus.held` as `rc` with its receipt, taken
    out of `bonus.new`, and a non-seed candidate under 120 days old goes back to `bonus.pend` (the bonus queue: 9 fields, not the
    split one), so the next run asks it again — before, it stayed in `nofile` with an empty queue and never came back unless the
    seed had it. **A split row on the same code and day wins** (review N3): the bonus row is not added, only receipts of the bonus
    rows actually added go into `splitsKr.rows` (before, the bonus receipt replaced the split row's receipt and #211 could refuse a
    good split row and blank the stock), and the bonus event is written to `bonus.held` as `dup` with a loud line
    (`!! 한국 무상증자 — 같은 종목 · 같은 날의 분할 줄이 있어 싣지 않은 무상증자 n`) for a person; it is not queued (the published
    split row keeps `_kr_bonus_todo` from asking it again).
    **한국 주식 분할 (splitsKr · 경고만)** also reads `splitsKr.bonus` and warns on: a lookup failure; an event no filing confirms whose
    listing day is in the last 30 days; a malformed record or `src` err; a receipt in `bonus.rec` missing a check or not fitting
    (`kr_bonus_receipt_ok`, the gate's own copy of the thresholds: record date within 15 days of A, the longest KRX closure being 추석
    2017 at 11; τ from 0 to 5%, or anything for one held as `tau`); a malformed bonus row (counted, never a crash of the row); and a
    bonus receipt in `splitsKr.rows` while the switch is off.
    Held events (`off`, `tau`, `rc`, `dup`; `odd` before 2026-12-03) are a note (an `rc` one also warns, because its receipt does not
    fit). New warning-only row **이 실행에 새로 물은 무상증자 판정 대부분이 확인되지 않음 (3건 이상 ·
    80% 이상 · 경고만)** (`splitsKr.bonus.read`, the bonus copy of #186's row; the pipeline also logs it loudly with a GitHub warning).
    Its minimum is 3, not #186's 8 (review round 2, S3): while the split backfill runs, a run has 6–7 bonus calls, so 3–4 fresh bonus
    verdicts, and with 8 the row could never fire during the backfill, when nearly every seed event is judged. Bonus pairs are tight, so
    a run where every fresh verdict is "no" is rare unless the reader broke; all 15 real filings confirm.
  - **On the 11-28 data, offline** (the fresh data-branch copy, pxDate 11-27; DART answered from the 15 real filings, every other
    company unreachable, so it waits): run 1 confirms all 15 (32 calls); with the switch OFF none is a row (14 `off`, 1 `tau`);
    with it ON (since 2026-12-03) 14 become rows (현대글로비스 2024-07-12 ×2, 알테오젠 2026-08-05 ×1.3, 가온전선 2026-06-30 ×1.8,
    엘앤씨바이오, 티엘비, 코미코, 대동금속, 씨케이솔루션 ×3, 이노스페이스 ×1.5 and ×1.2, 퓨쳐켐 ×1.2, 아이퀘스트, 티이엠씨, and 폰드그룹
    2026-01-02 ×1.780175 under answer 3), 대한제강 stays `tau`, none is held or refused as `rc`, and run 2 makes no calls.
  - **#186's 32 non-whole seed events**: none is a 무상증자 this PR confirms — a bonus never moves the base and the share count on
    the same day, which #186's rule needs. The 2.5 · 0.4 ones are par-value changes (200 ↔ 500원) and 5/6 · 3/4 ones reductions or
    company splits; the four bonus-like ratios (156100 2016-11-30 ×9/8, 197140 2018-09-07 ×9/8, 007120 2019-05-17 ×5/4 — a trading
    halt across the 권리락 and the listing — and 270660 2021-07-28 ×7/6) are older than the price series and stay "without a filing".
  - **The 2016 seed** (`data/kr_bonus_seed_2016.csv`, `tools/kr_bonus_seed.py`; 2026-12-09, #223's end-to-end check, #229). The first
    seed starts on 2023-10-19, so a 무상증자 with A before that had no candidate and 2.0 counted a holding bought before it at the old
    share count with no line (270660 에브리봇 2022-09-06 ×2: 10 shares bought 2022-09-05 read as 10). The 2016 seed is the pipeline's
    own `kr_bonus_pairs` run once on Daum's unadjusted daily rows of every Korean stock in the publishes it is given (KONEX left out:
    Daum has none), with 005930's dates as the trading calendar, keeping A from 2016-01-01 (`SPLITS_FROM`) to 2023-10-18. Daum leaves
    `prevClosingPrice` empty before about 2024-06, so the base is close − change (`daum_base`, as the pipeline already reads it). One
    rule the daily run does not have: a pair whose listing day is more than 30 trading days after its 권리락 (`MAX_GAP`) is not taken,
    and is logged loudly with the stock and both days (reading eight years at once, a far pair can be a coincidence: 090370 메타랩스
    2016-11-01 → 2017-01-03, 44 trading days, three unpaired share jumps between, no Yahoo record; the 2016–2023 events are 9–24
    trading days apart, the first seed's 11–22 and one foreign company, 900290, 57). Read on 2026-12-09 (KST) for the union of the 15
    publishes from 11-21 to 12-09 (stocks near the market-cap cut move in and out of the list from day to day: 76 stocks are in an
    earlier one but not in 12-09's), 2,521 Daum stocks, one request each, 2,887 rows back to 45 days before 2016-01-01, at most 2 a
    second: 438 events in 393 stocks (A by year: 2016 37 · 2017 53 · 2018 53 · 2019 40 · 2020 45 · 2021 102 · 2022 70 · 2023 38;
    12 of them in 11 stocks that are not in the 12-09 publish, which the daily run asks about only when the stock is back in the list).
    Same header, rule and loader as the first seed (`load_kr_bonus_seed` re-runs the rule on every line); the daily run reads both with
    `load_kr_bonus_seeds`, which also refuses the 2016 file if it repeats a (code, A) of the first. The events go through the same DART
    lookup and three checks, and while they wait their holdings are left out (`bwait`), so nothing reaches the screen as a row until
    DART confirms it. **Checked before commit:** DART on 10 old events picked by hand (2016–2023, 21 calls): 9 confirmed (095610 ×1.5
    as a 유무상증자, 263720, 196170, 141080, 290650, 270660 twice, 247540, 403870) and 060250 2021-11-25 held as `tau` (τ 6.0%); their
    answers are the test fixtures, and with them the 9 confirmed rows pass the gate on the rebuilt 12-09 file and 2.0 converts the
    holdings bought before them. Yahoo's split records (a second source, read once per stock) have 433 of the 438 on the same day
    (± 3 days): 390 with the same ratio (± 2%) and 43 with a ratio 2.0–10.3% higher, all on the holder's side (Yahoo writes 1 + x; the
    market moves by m, since treasury shares get no new shares); 5 have no Yahoo record. Yahoo's 31 records over 1.1 that the seed
    lacks (on the 12-09 list) are 10 year-end 주식배당, 5 무상증자 the rule does not pair (a paid and a bonus part listed together, a near
    miss such as 361390 제노코 2021-11-29 ×3 listed ×3.07, and 37550K DL이앤씨우 2022-04-08, whose share count Daum never updated; the
    tool logs them as unpaired 권리락), 2 from a stock's KONEX years (before its Daum rows) and 14 with no 권리락 in Daum's rows (trading
    halts, ratios of 10% or less, splits Yahoo dates at a halt's start, one 권리락 day whose share count also moved 1.5%: 256940 킵스파마
    2020-05-20). The same tool on the first seed's window, with the same 15 publishes, gives 143 of the first seed's 144 lines
    character for character; the 144th, 900290 GRT 2024-10-02 → 2024-12-24 (57 trading days), is left out by the 30-day cap (the first
    seed itself is unchanged), and it finds one event the first seed lacks, 200230 텔콘RF제약 2025-08-22 ×3: that stock was not in the
    11-28 publish the first seed was read from (a follow-up for the first seed).
    **About 40 of these events will be held, not confirmed (the treasury-share τ):** DART confirms a 무상증자 automatically only when
    the treasury share it implies, τ = 1 − (m − 1) ÷ x, is at most 5% (`KR_BONUS_TREASURY_MAX`); above that the verdict is `tau`, the
    event goes to `bonus.held` and the hold list as `bheld`, is cached, and stays there until a person checks the company's treasury
    shares **and** Jack approves the code and gate change that publishing a held `tau` event needs (review N6 above, category 2).
    Estimated before any DART call, with Daum's share ratio for m and Yahoo's holder ratio for 1 + x, 40 of the 438 (9%) are above 5%
    (5.4% to 18.6%; the ones near 5% may fall either way, and 5 have no Yahoo record): 000220 유유제약 2021-03-30 (7.2%), 003690 코리안리
    2022-12-12 (15.0%), 006740, 036200, 038620, 050860, 052460 아이크래프트 2018-10-29 (18.6%), 054450, 054950, 060250 (6.0%, confirmed
    by DART), 063760, 067000, 075130, 078600, 080160, 089140 (two), 093190, 094170, 094940 (two), 097870, 101240, 109860, 114630,
    114810, 121890, 139670, 181710 NHN 2021-12-29 (8.2%), 194700, 204620, 205470, 216050, 219420, 225220, 245620, 255220, 260930,
    263860, 299030 (#229's description has the table). A holding bought before one of them is left out of the totals for good, and
    the screen's line for it, "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 …", is inaccurate for these: DART did find and match the
    filing; it is held for the treasury-share review (the same known inaccuracy as 코리안리's two `bheld` above).
    **DART pace (rough):** the bonus loop gets what the 50-call split loop leaves: 6–8 calls a run while the split backlog lasts (385
    waiting on 12-09, about 30 fewer a run, so about 13 more runs), then most of the 50; an event takes about 2. The 2016 seed adds
    about 20 DART-on runs (about a month of daily publishes): the bonus queue goes from 135 to 561 and takes about 40 runs instead of
    about 18. **Order** (review round 1, #229): today's and recent candidates first, then every event of the first seed, then the 2016
    seed's (`load_kr_bonus_seeds` tags each with its file's place, `sf`), each by market cap, so the first seed's recent events, which
    more users hold, are asked as soon as before (on the 12-09 data: positions 0–134 of 561; without the file order, half of them sat
    after position 243). Until each is confirmed, a holding bought before it shows #213's line and the 포트폴리오에서 빼기 button (the
    hold list's known cost). A separate 무상증자 budget (#228) would shorten this.
    **If a seed file cannot be read** (a bad line, a repeated event, a missing file), only that file's candidates are left out, with a
    loud `!! 한국 무상증자 시드(data/…)를 읽지 못했어요` line, and the hold list adds the previous publish's bonus-side entries (`bwait` `blate`
    `bfail` `bheld` `bout` `bpend`) to today's, with `splitsKr.holdErr` (the gate warns), so a holding bought before an event waiting in
    that file is not suddenly counted at the old share count. (Before, a seed that could not be read dropped its `bwait` entries
    quietly. The split seed `kr_splits_seed.csv` failing the same way still drops its `wait` entries: not fixed here.) **Carried
    bonus-side entries match only their own day** (review round 1, #229; `kr_hold_prev_part`): on every path that carries them (the
    bonus step stopping, a seed that cannot be read, `bout` carried from the previous list, the whole build stopping), an entry is
    dropped only by a row or `nofile` entry on its own 권리락 day, as today's bonus-side entries are; before, a carried entry was
    dropped by any row of the same stock within 10 days (002900 TYM: a merge row 2023-05-22 would have dropped the carried
    2023-05-31 ×1.48 무상증자, and holdings bought before 05-31 would have counted without ×1.48 and with no line). Carried split-side
    entries keep the ± 10 days (their other day is not known).
    **Not covered** (as for the first seed): a stock in none of the 15 publishes the seed was read from; for a stock whose Daum rows
    start after 2016-01-01, the years before its first row (880 stocks: mostly listings since 2016, but also a stock's KONEX years,
    since Daum has no KONEX, and any older rows Daum lacks; the tool names every one with its first day, `!! 다음 줄이 시작일 … 뒤에야
    시작하는 종목`, and the file's header gives the count); and everything the rule does not pair (above).
    **Small 무상증자 the rule cannot see, measured (2026-12-09; Jack said yes on 12-13, answer 12b: now handled, see **Small 무상증자** below):** a scan of every day since 2016
    whose base fell with the share count flat, checked against DART's filing list, found 113 무상증자 in 46 stocks, each with a
    decision on DART, that no list has (this seed and the first included); a holding bought before one counts at the old share count
    with no line. 108 are inside the 10% band (a base drop of ×1.10 or less, `SHARE_SAME`): the yearly 2–5% issues of 유한양행, JW중외제약,
    JW홀딩스, JW신약, 한미약품, 한미사이언스, 종근당, 대원제약 and others, 셀트리온 2025-06-09 ×1.04, and every 0.1주-a-share issue of a
    company that holds treasury shares, since its m = 1 + 0.1 × (1 − τ) is then under 1.10 (041960 코미팜 2023-08-17 is out on its base
    alone: ×1.0997 against DART's m 1.1000). 88 of the 108 have A on or before 2023-10-18; 20 are later (the first seed's and #205's
    window, the same rule). 5 more miss the 2% band because other shares listed on the listing day: 232830 2020-09-04 ×5 listed ×5.79,
    361390 제노코 2021-11-29 ×3 listed ×3.07, 417840 2025-12-30 ×3 listed ×3.11, and the 유무상증자 033310 2021-09-13 and 109960 2018-06-15,
    whose paid and bonus shares listed together; DART answers `shr` for all five, so they need a person either way. **Why the tool
    alone cannot widen it:** it runs the pipeline's own rule; the loader re-runs that rule on every seed line and refuses the whole
    file on one line below the band (checked: one 001060 2017-12-27 line makes the run refuse all 438 events); DART's three checks
    answer `diff` for m ≤ 1.10 (105 of the 108 when asked on 12-09; 2 `unread`, below; 041960 2023-08-17 would pass); and a row
    needs the gate's receipt check (`KR_BONUS_RC_MOVE`, pinned with `SHARE_SAME` by `tests/test_kr_bonus_on.py`, and
    `tests/test_kr_bonus.py` pins the market rule's 10%) to accept m ≤ 1.10: loosening, category 2. With the band lowered in a throwaway experiment (nothing committed), DART's three checks match 104 of the
    108 (89 with τ ≤ 5%; 15 above, such as 유한양행's eight at 6.8–7.9%), the bonus part of the 유무상증자 028300 HLB 2020-06-05 and 234300
    2021-12-27 matches when paired with DART's listing day (the rule's first fit takes HLB's paid listing of 06-19), and 001060
    2016-12-28 and 206640 2017-04-05 have a decision the API does not return (`unread`). The same lowered band on every stock (A to
    2023-10-18) also pairs 14 events outside the 113, among them two rights issues (017180 2020-05-14, 073640 2017-05-26) and a 주식배당 (115450 2022-12-28)
    inside the 2% band, so a widened rule needs a 무상증자 filing check when the seed is made and a band scaled to the ratio.
    **Small 무상증자 (Jack's answer 12b, 2026-12-13: "yes, including the daily run").** The question, verbatim: "Small 무상증자 (10% or
    less): may DART-confirmed ones become exact rows, so those holdings are converted? That means lowering the 10% line in three places
    (the record loader, DART's three checks and the publish check's receipt rule), only for events with a 무상증자 filing on DART, and
    changing two tests that pin it. 113 events; DART confirms 104 today. It would cover the daily run too, so new ones like 셀트리온
    2025 convert as they happen." What changed: a candidate can carry `sm`, the receipt number of its own DART 무상증자 decision
    (14 ASCII digits, dated from 200 days before its 권리락 to 30 days after its listing: `kr_bonus_sm_ok`). Only such a candidate is
    judged with the new line, 1.5% (`KR_BONUS_SMALL_MOVE` = `validate_data.KR_BONUS_RC_SMALL_MOVE`), in the three places:
    (1) the record loader: the market rule (`kr_bonus_market(move=…)` via `_kr_bonus_cand(sm=…)`), used by the new seed file, the
    carried `pend` rows (a tenth column holds `sm`) and the daily run's filing-first path; (2) DART's three checks
    (`kr_bonus_checks`): m must be over 1.015 instead of over 1.10. These checks always compare against a DART 무상증자 decision, so
    the line is one number there; a candidate without `sm` still had to move over 10% in the market rule first, and px and shr still
    hold m to ± 1%; (3) the gate's receipt rule (`kr_bonus_receipt_ok`, mirrored by `kr_bonus_rc_pass`): a 무상증자 receipt whose fifth
    field is a DART receipt number is accepted with m over 1.015; one without (`-`) still needs over 1.10. The receipt matters to the
    stopping "주식 분할 목록 (splits)" row only for a ratio that is not a clean fraction (46 of the 93 seed rows, e.g. ×1.02 or
    ×1.0209218, accepted through `kr_bonus_exact`); a clean small ratio (×1.05 = 21:20, ×1.1, ×1.0625: 47 of the 93) passes that row
    as a simple ratio with no receipt at all, as every clean ratio always has, so for those only the warn rows (the change row's "!!"
    and "한국 주식 분할") look at the receipt (#240 review). **Unchanged:**
    `SHARE_SAME` and `KR_BONUS_RC_MOVE` stay 0.10 and so does every rule that sees no filing: the market-only pairing
    (`kr_bonus_pairs`, `kr_bonus_cands`), the 권리락 resets, the hold list's resets, the splits. 1.5%, not lower: px and shr hold m to
    ± 1%, so an m of 1.0101 or less would match a day on which nothing moved (px = shr = 1); the smallest real values since 2016 are m
    1.0194 (한미사이언스 2022-12) and a base ratio of 1.0182 (한미약품 2022-12). **The small seed** (`data/kr_bonus_seed_small.csv`,
    header `…,n2,rcept_no`, 108 lines in 40 stocks, A from 2016-02-18 to 2026-03-12): made by `python tools/kr_bonus_seed.py --small
    <receipts.csv> --cache <Daum cache> --out data/kr_bonus_seed_small.csv` from a list of (code, 권리락 day, listing day, receipt
    number) taken from the 12-09 measurement above. The tool reads both days from Daum's rows exactly as the daily run does
    (`kr_bonus_small_at`, the days anchored on the filing, so 028300 HLB 2020-06-05 and 234300 2021-12-27 pair with their bonus
    listing, not the paid one) and writes the file only if every line reads back through the loader. **Counts reconciled:** the
    12-09 research list has 120 small events in 48 stocks; the measurement above has 113 in 46. The 7 extra are the two JW 2021-12-29
    events (001060 and 096760, filed as 유무상증자-plus-rights and so first sorted as "other"; DART returns a 무상증자 decision for
    both) and 5 events of 014100 and 035200, which are not in today's list. Of the 113: 108 are inside the 10% band and 5 miss the 2%
    pairing band (large ratios such as 232830 ×5; they need a person, unchanged). The seed has 106 of the 108 (the 2 `unread`, 001060
    2016-12-28 and 206640 2017-04-05, have no decision the API returns) plus the 2 JW events = 108. 유한양행우 (000105) also had 8
    small issues, but Daum never updates its share count, so neither the seed nor the daily run can build them; its holdings stay at
    the old count with no line. **Offline proof** (2026-12-13, the published 12-11 data, the daily step with only the small seed, DART
    answers from the 12-09 research cache plus 14 real calls): all 108 asked, 216 calls; 93 become rows (89 with τ ≤ 5%, the 2 HLB /
    234300 bonus parts and the 2 JW events; e.g. 셀트리온 2025-06-09 ×1.04, 한미약품 and 한미사이언스 ×1.02 a year); 15 are held as
    `tau` (τ over 5%: 유한양행's eight 2016–2023 issues at 6.8–7.9%, 삼일제약 2023-03-24, 보령 2020-12-29, 위즈코프 ×3, 프로텍 2019-07-05,
    하이로닉 2023-02-03); their verdicts are cached and listed in `splitsKr.bonus.held` for a person, but they are not put on the hold
    list (below), so holdings bought before them keep the old share count until a person checks them; none out, failed or waiting. On
    the gate: every new row is accepted by the splits row (a simple ratio, or the exact receipt), the 무상증자 rows warn only
    ("새 줄 정수 아닌 배율 93" on the change row, expected), the Korean splits row passes. **A small event is never put on the hold
    list** — not while it waits (DART budget, a failed call, no match, a stock off today's list) and not when it is confirmed but held
    for a person (`tau`, `rc`, `dup`): Jack's answer 12a "no" (don't leave these holdings out; they keep the old share count, as
    before) is his later and narrower answer for small issues, so it wins over the 12-03 `bheld` rule here (session lead, 2026-12-14).
    A big event's `tau` still goes to the hold list as `bheld` (Jack 12-03), unchanged. "Small" here means `kr_bonus_is_small`: `sm`
    present and the old 10% market rule not met, so a 10–12% event found through its filing keeps the old hold behaviour. **New ones in the daily run** (`kr_bonus_scan`, inside the 무상증자 budget, before the bonus loop): the run reads
    DART's list of every company's 주요사항보고서 (B001, no corp code, 100 a page) from 2 days before the last day it read
    (`splitsKr.bonus.small.to`; 150 days back the first time) to today, in 10-day pieces, and reads each new 무상증자 or 유무상증자
    decision of a listed company (not 종속회사, not withdrawn; a withdrawal deletes the company's earlier decision; a correction
    replaces it). A decision with m ≤ 1.12 is written to `splitsKr.bonus.small.dec` [code, receipt no., record date, listing date]
    (bigger ones are left to the market rule). Once the listing date has passed, the next run reads Daum's last 90 trading days of
    that stock, finds the 권리락 day from the record date (`kr_bonus_small_day`) and builds the candidate (`kr_bonus_small_cands`,
    no DART); from there it is an ordinary candidate (three checks, `pend` while waiting). A decision that still cannot be built 40
    days after its listing date is dropped with a loud line naming it (the event then stays without a row, as before). The scan does
    not write a decision it would drop (#240 review): one with m ≤ 1.015 (the three checks refuse it) or whose listing date is already
    more than 40 days ago; it counts them (`small.tiny`, `small.old`) and names them in its log line, and such a later decision still
    removes the company's earlier written one. When a later decision replaces an earlier written one for the same stock (a
    correction), the log line names both receipt numbers. The mark moves only past a piece read in full; a failed call, a 9th page,
    the per-run limit (min(무상증자 budget, 20)) or the 무상증자 time cap stops it there (logged, next run resumes). **Budget and time
    (#240 review):** the scan runs before the bonus loop, so it keeps up while the seeds use the whole budget for some weeks after
    the merge; on a day `kr_bonus_day_cap` cuts the budget (DART calls over 10,000 that day), the scan gets at most a fifth of the
    cut budget (`KR_BONUS_SCAN_CUT_SHARE`; under 5 calls it rests, logged) and the big events get the rest. Its time counts inside
    the 무상증자 time cap of 600 seconds: it stops when the cap is reached, and the bonus loop gets only what is left. **Calls:** a normal day about 1–2 list pages a run plus one read per new decision (about 25 B001 filings a day
    market-wide, a few 무상증자 a week), then about 2 per candidate in the bonus loop; a catch-up after a long gap or a lost state
    reads 150 days in about 16 pieces (1–3 pages each), so up to 20 calls a run for 2–4 runs. The first runs after the merge also ask
    the 108 seed events (about 216 calls: about 3 runs of the 100-call budget, after today's candidates and the first seed, before
    the 2016 seed). **The gate** warns (never fails) when `splitsKr.bonus.small` is malformed or its last-read day (or, before the
    first full piece, the day the state was first written) is more than 7 days old (`KR_BONUS_SMALL_STALE`). **On 12-13** the scan
    of 12-02 to 12-12 (9 calls) found 024850 ×1.05 (record date 2026-12-18, listing 2027-01-08) and 348210 ×1.0975, whose filing gives
    a record date of 2026-01-04 for a 2027-01-27 listing (likely a typo in the filing): it cannot be built and will be dropped loudly
    40 days after 2027-01-27 (a person should look). **Not covered:** a 무상증자 of 1.5% or less; 유한양행우 (above); KONEX stocks (the
    scan skips them: Daum has no KONEX rows to build from); a decision filed
    while the scan was stopped for more than 150 days; a stock not in today's list when its decision is filed (the scan keeps only
    listed companies).
    **Rerunning the tool** (only when the rule changes; a changed file is its own PR with the counts): `python tools/kr_bonus_seed.py
    --data <the newest publish's data.json> <earlier publishes' data.json …> --cache <a folder outside the checkout> --end 2023-10-18
    --out data/kr_bonus_seed_2016.csv` (`--start` defaults to 2016-01-01; the first `--data` is the one the header and log compare
    against; earlier publishes come from `git show <commit>:data.json` of the daily run's commits, read-only). It caches every answer
    (about 250 MB gzipped), so a rerun after a stop fetches only what is missing, and it stops after 5 failures in a row or 3 HTTP
    429s. Only HTTP 400 and 404 count as "not on Daum" (written without that stock, named in the log); any other 4xx (a 403 block, for
    example), 5xx or connection error counts as a failure. It writes nothing (exit 2) when a stock could not be read, a stock's rows
    do not reach the start day although Daum sent every row asked for, or the pairing stops on a stock, and it logs per-year counts of
    the rows, the rows read with close − change, the rows with no base or share count, the events found, every pair over the 30-day
    cap, every stock whose rows start late, and every unpaired reset or share jump (`kr_bonus_miss_log`). The file is written only
    after it reads back through `load_kr_bonus_seed` unchanged.
  - **주식배당 (stock dividends; 12c, Jack 2026-12-13 "12c yes, after b"; branch `claude/kr-stock-dividend`, 2026-12-14).** A
    주식배당 gives each holder x new shares per share (x as filed: 0.05, 0.025, 0.0644504 …), so a record bought before its 배당락 is
    converted by **r = 1 + x**, dated the 배당락 day (like a 무상증자's 권리락 day). The company's own treasury shares get nothing, so
    the market factor is m = 1 + D/N ≤ r (D new shares, N issued) and τ = 1 − (m − 1)/x is the treasury share. **Source:** the
    board's KRX filing 주식배당결정 (I001; no OpenDART structured API covers it): `list.json` (corp, I001, `last_reprt_at=N`, 60 days
    before to 30 after the 배당락) → `document.xml` of the newest version DART serves (newest first, at most 3; DART returns 014 for 32
    of the 44 corrections since 2016, then the version before is read and must still tie out with the listed numbers).
    `parse_kr_sdiv_doc` reads 1주당 배당주식수 (보통주), 배당주식총수 D, 발행주식총수 N, 배당기준일 dr and the treasury line under 6. 기타
    (B = N − treasury, or N). The form has no 배당락 or listing day: the 배당락 is `kr_bonus_small_day(cal, dr)` (12b), the listing day
    the first day within 160 days on which Daum's listed shares rise by D ± 3%. **Checks** (`kr_sdiv_check` → `kr_sdiv_rc_pass`,
    the gate's twin `validate_data.kr_sdiv_receipt_ok`, same `KR_SDIV_RC_*` constants): 0 < x ≤ 1; |x·B − D| ≤ 1.5 + 10⁻⁶·D, B ≤ N;
    τ in [−0.00001, 0.5]; the 배당락 base ÷ the day before's close within min(1%, half the move) of m; the listing day's share ratio
    m ± 1% and its increase D ± 3%; 0 < dr − 배당락 ≤ 15 days, and (Jack's answer F1 of 2026-12-16: the filing must match the row on
    both the date and the ratio) the 배당락 is exactly dr's 배당락 day under T+2 settlement (`kr_sdiv_day_ok`, one function for both
    checks: the 배당락 is a trading day and its next trading day n1 ≤ dr < the trading day after n1; trading days are weekdays minus
    KRX's closed weekdays from the 주식배당 calendar, below; a date the calendar cannot tell is refused, never accepted loosely, #263
    review S1); the listing ≤ 160 days after;
    the receipt dated 90 days before the 배당락 to the listing. The ratio match is exact: the row's ratio = the receipt's within 10⁻⁹
    (the 9-decimal rounding of 1 + x), and the receipt's = 1 + the filed x within 10⁻⁹. The receipt is `[code, 배당락, 1+x, "sdiv", rcept_no, "seed"|"doc", {rule, dx, dr, dl, x, D, N, B, m, tau,
    px, shr, dD}]`. **Not a row** (one per (stock, day)): another row of the stock on the same day (`dup`) or between the 배당락 and
    the listing (`near`: multiplied rows would overstate, e.g. 아이윈 2021-12-29 with a 무상증자 the same day); a 우선주 (no listed
    preferred paid one since 2016; 종류주식 ratios are ignored); CJ 2018 (paid in 신형우선주, no 보통주 ratio). **Past events = seed**
    `data/kr_sdiv_seed.csv` (280 events in 93 stocks, 2016-06 to 2026-03; made once on 12-14 from the 12a evidence, every filing read
    from DART, prices and shares from Daum; since 2026-12-23, 281: NHN KCP 060250 2021-12-29 ×1.12, filing 20211220900417, which 12a's
    candidate search had dropped as 'already on a list' because its 2021-11-25 무상증자 listed new shares on 2021-12-20, within
    `KR_HOLD_NEAR_DAYS` (10) of the 배당락; the line was built the same way, with the same functions; 282 with 서부T&D 006730
    2017-12-27 ×1.1, filing 20171204900032, the same cause: its 2017-11-20 무상증자 listed on 2017-12-19): each line carries the receipt's inputs and re-runs the same check when loaded (src
    `seed`); one bad line refuses the whole file loudly and the run publishes no new seed row that day (published rows stay). The 18
    events the checks refuse stay without a row (Jack's 12a "no"; listed in the 12c PR): 15 at the old count with no line, and three
    on the hold list through `data/kr_hold_seed.csv` (영풍 2024 and 앤디포스 2018 since #232; 아이윈 2021, whose 무상증자 went ex
    the same day, since #258). **New events in the
    daily run:** `kr_sdiv_triggers` takes the list files' KRX base resets (base below the previous close by over 0.5%, at most ×2,
    listed shares unchanged, not a preferred code, not a 무상증자 candidate) and asks DART once per (stock, day) (cached verdict
    `{corp}|krsdiv|v1|{day}`; 1–5 calls), after the 무상증자 loop and 12b's scan, inside the 무상증자 budget: at most
    `KR_SDIV_DART_PER_RUN` = 30 and what the 100 leaves, within the same 600 s from the start of the 무상증자 step. A confirmed filing
    waits in `splitsKr.sdiv.dec` until Daum shows the listing (from 20 days after the 배당락, 10 stocks a run); then it is checked like
    a seed line (src `doc`); one not listed within 170 days, or that does not tie out, is dropped with a loud line (`gone`).
    DART errors, the budget and the time cap are not verdicts (`wait` / `fail`): the trigger is kept in `splitsKr.sdiv.wq` (at most
    300, until 170 days after the 배당락; the list files show a 배당락 for only 19 trading days) and asked on a later run with budget left;
    one dropped from that queue is a gate warning (`wqDrop`). **Cost:** a trigger with no 주식배당결정 (most are a 유상증자 권리락)
    costs 1 call, a 주식배당 2 (up to 5 when DART does not serve a correction); a normal run has none; the last days of December
    bring about 15–30 events (17 in 2025), about 40–70 calls over two or three runs; about 150–200 calls a year. A December 주식배당 thus
    converts only at its listing (about April); until then its 배당락 is an unpaired 권리락 in the list files, so the 12-08 rule
    (unchanged) keeps holdings bought before it on the hold list (`reset`, up to 120 days), and that entry drops once the row publishes.
    **Switches (both in `validate_data.py`, both ON since the switch-on PR, branch `claude/kr-sdiv-switch-on`;
    `tests/test_kr_sdiv.py::test_switches_are_on_after_jacks_yes` pins them on, its other tests set the switches themselves, and its
    `test_off_` tests run the off path, as a later switch-off would):** #243 shipped them off. #256 (the reader) kept them off and made
    2.0 count a published 주식배당 in whole shares (Jack's answer 20 of 2026-12-15, relayed by Jack from the design chat: "Yes. Count
    whole shares only, and keep it off until it's built."). The switch-on PR turns both on; it is category 2 (two gate loosenings,
    below; Jack's "8. Covered under 20" for question 8 of the 12-14 update, 8a and 8b) and merges **at least one day after the reader
    is live** (#256 review S1: a tab or home-screen app opened
    before the reader merged keeps its old code until it reloads; on the first publish with rows it would read them as ×(1 + x) splits,
    fractional and with no line, and could store them and record a sale of shares the reader does not count).
    `KR_SDIV_ROWS_ON` (Q1) makes the pipeline publish confirmed rows and makes the gate's receipt check (`kr_split_receipt_ok`, the
    `bad_chk` warning and the blank row's count of bad new rows) and the pipeline's re-check (`kr_split_rc_pass`) read a kind `sdiv`
    receipt with the 주식배당 checks; off: no row, verdicts and decisions kept (held `off`), and an `sdiv` receipt passes neither check
    (as on main). `KR_SDIV_EXACT_ON` (Q2) covers only the splits FAIL row's ratio rule: a ratio that is not a simple fraction, e.g.
    ×1.0644504, passes only with exactly one good `sdiv` receipt; off: the pipeline publishes only simple ratios such as ×1.05 = 21:20 and
    holds the rest `exact`. With both off the step's output equals main's before #243 except `splitsKr.sdiv` (12-11 data: splits 437,
    hold 982, nofile 5, all identical; `splitsKr.sdiv` 1.3 KB). **What the switch-on loosens (category 2):** (1) the splits FAIL row
    accepts a ratio that is not a simple fraction when that (code, date) has exactly one receipt, of kind `sdiv`, passing
    `kr_sdiv_receipt_ok`, with the row's ratio (`kr_sdiv_exact`); (2) splitBlank no longer counts a new row whose `sdiv` receipt passes
    those checks as a bad new row (`kr_split_receipt_ok` → `kr_split_new_bad`). Both only when the receipt matches the row on the date
    (row date = receipt date = its 배당락 = the filing's 배당기준일's T+2 배당락, above) and the ratio (above): Jack's answer F1 of
    2026-12-16, "Yes (Jack's decision: this loosens a publish check). Conditions: the DART 주식배당 filing must match on both the date
    and the ratio; both changes are listed by name under 안전 규칙 변경, with two reviewers; every run logs the count". **The count,
    every run:** the pipeline logs `· 주식배당으로 설명된 비율 변경: n건 — 깨끗한 분수가 아닌 배율 k건 · 오늘 처음 싣는 줄 m건 (…)` right after
    the splitBlank line (`kr_sdiv_explained_line`, the gate's own count), and the gate prints the same line and adds
    `주식배당으로 설명된 비율 변경 n건 (…)` to the '주식 분할 목록 (splits)' row's value: n rows whose ratio a matching receipt explains,
    k of them not simple fractions (loosening 1), m new today (loosening 2). Expected: 0 before the first publish with rows, 280 · 177 ·
    280 on it, 280 · 177 · 0 after (more when new 주식배당 publish); 281 · 178 · 1 on the first publish with NHN KCP's 2021 line
    (2026-12-24, 06:40 run), 281 · 178 · 0 after; 282 · 178 · 1 on the first publish with 서부T&D's 2017 line (282 · 178 · 2 if both lines
    first publish the same day), 282 · 178 · 0 after. A line `!! 주식배당으로 설명된 비율 변경: 세지 못했어요 (…)` means
    the count stopped, with the reason: in the pipeline log, the gate counts again; in the gate report (and the splits row's value), no
    `sdiv` receipt's exact ratio is accepted that run, so a non-simple 주식배당 row fails the splits row (fail-safe).
    **The 주식배당 calendar (#263 review S1: the date must match for every row, not only in the holiday table's years):**
    `validate_data.kr_sdiv_cal` joins `data/krx_closed_past.csv` (KRX's closed weekdays 2016-01-01 … 2025-12-31, 157 days; Naver's
    KOSPI daily bars, Naver's 005930 bars and exchange_calendars XKRX agree on all 157; Yahoo's ^KS11 also lacks four trading days,
    2017-09-22, 2017-12-20, 2022-01-03 and 2022-05-09, which are not in the file) with the KR days of `data/market_holidays.csv` (2026 →
    its last day, now 2027-12-31). The two must join without a gap and start by 2016-01-01, or the calendar counts as unreadable. Past
    years stay out of `market_holidays.csv` on purpose: that table needs KR and US rows for every year it covers (`load_holidays`), and
    nextPub, staleAfter and their tests use its first and last day. `tests/test_kr_sdiv.py` pins the file to its own copy of the 157
    days and all 280 seed rows to the calendar. A date the calendar cannot tell (before 2016, a 배당기준일 after the table's last day,
    or the calendar unreadable) is **refused by the gate** (`kr_sdiv_day_check` → None; `kr_sdiv_day_ok` is true only for a definite
    yes) and **held by the pipeline**: `kr_sdiv_check` returns `cal`, the decision stays in `splitsKr.sdiv.dec`, and the run logs
    `!! 한국 주식배당: … 날짜를 확인할 달력이 없어 싣지 않고 다시 볼 결정 n (…)`; it publishes once the calendar covers its days. So each
    December, add next year's rows to `market_holidays.csv` (the '휴장일 표' row warns 45 days before the table ends) and confirm the
    two 2027 rows marked 「KRX 2027 휴장일 공지(12월)로 확인할 것」 (2027-05-03, 2027-07-19). A decision refused `date` (its 배당기준일
    does not give that 배당락 on the calendar) is kept and checked again each run until 170 days after its 배당락 (a holiday-table error
    then only delays it; logged loudly as `… 배당기준일이 그 배당락 날을 말하지 않아 다시 볼 결정 n`), then dropped (`gone`, loud). If the
    calendar cannot be read (a broken file; the tests catch it before a merge), the gate prints `!! 주식배당 날짜 달력 … 을 읽지 못했어요
    (…)`, the seed load stops with `주식배당 날짜 달력을 읽지 못해 시드 n줄을 싣지 않아요`, and, once rows have published, their receipts
    fail too, so the splits row fails the publish until the file is fixed (fail-safe; the site keeps the last good data with its
    stale banner). A correct edit to the 2026–2027 KR rows cannot make a published row fail; a wrong one (a KR holiday missing or added
    near a 배당기준일) can make that row's receipt fail and stop the publish at '주식 분할 목록 (splits)'; the gate's '휴장일 표' row
    checks the table against the index's daily bars. `kr_sdiv_receipt_ok` checks the receipt's shape and
    dates, x × B ≈ D (±1.5 shares), r = 1 + x, the treasury share τ = 1 − (m − 1) ÷ x within −0.00001 … 0.5 (a wide window: DI동일 is
    about 27%), and the market (price ±1%, listed shares ±1%, new shares ±3%); it cannot look the receipt number up offline.
    **The switch-on (offline on the 12-11 publication, no DART, no Daum):**
    the first run publishes the 280 seed rows (103 simple ratios such as ×1.05, 177 exact ones such as ×1.0644504; 93 stocks, all in
    today's list, none a must-have stock), every receipt passing both the gate's and the pipeline's check; data.json grows by about
    94 KB; the hold list loses exactly the three seed lines below and nothing else changes (nofile, other rows, ratios). The gate
    gives no new FAIL; that day only, '주식 분할 목록 변화 (직전 발행본과)' warns "새 줄 정수 아닌 배율 280" (a first-day note, as for any
    new non-integer ratio). **Rollback (#256 review B1):** published rows stay published whatever the switches say: the pipeline carries
    a published 주식배당 row forward (`_kr_sdiv_fields` place → `pub`) and its receipt with it (`rec_of`), dropping one fails '주식 분할 목록', and 2.0
    stores a published 주식배당 in the user's portfolio (`deck.sdivs`, `lots.js` withStoredSdivsChecked) as soon as a saved record lies
    before its 배당락. So: (a) **reverting the switch-on PR alone is safe, except in one window (#263 review S2): between the first
    publish with rows and the publish after it.** On that day all 280 rows are in `splitsKr.new`, and the reverted gate's `--live` check
    (deploy and the watchdog run `main`'s code on the published files) keeps only rows that are not new, so it fails '주식 분할 목록
    (splits)' on the 177 non-simple rows: the site does not deploy and the watchdog alarms until the next publish, and a revert that
    merges while the first-publishing run is still going would hold that day's data off the site until the next trading day's run.
    So revert only after the next publish (never while the first-publishing run is in progress), or, if a revert did land in the
    window, re-run Deploy after the next publish. Outside that window: the next run publishes no new 주식배당 row (new
    events are held `off`, their holdings keep the old count as before #243); the rows and receipts already published stay; the gate
    keeps passing them (a non-simple ratio through `kr_sdiv_exact`'s already-published path: not new today and in the previous publish
    at the same ratio; splitBlank judges only today's new rows) and warns `!! 스위치 KR_SDIV_ROWS_ON 이 꺼졌는데 실린 주식배당 줄 N` each
    run; and the reader keeps counting those rows in whole shares with their `rec.sdiv` lines (`test_off_rows_published_while_on_stay_counted_after_the_switches_go_off`).
    (b) **Reverting the reader (#256) alone is safe only while the switch-on PR is not merged.** If the switch-on is merged but has
    not published yet, revert the switch-on first (otherwise the next run publishes the rows into `main`'s code), then the reader.
    **Once a row has published, never revert the reader:** `main`'s code before #256 reads each published 주식배당 row as a ×(1 + x)
    split, fractional and with no line (셀트리온 100 shares bought in 2016 → 130.3173주), for every holder, and a revert cannot take the
    rows back. Fix forward instead, or take a wrong row out with a `SPLIT_OVERRIDES` line with ratio None (an `out` row in
    `splitsInfo.fixed`): 2.0 then removes the stored 주식배당 where the records allow (`lots.js` withoutOutSdivs; a split an older app
    stored for it goes the same way, withoutOutSplits). Off later: `KR_SDIV_ROWS_ON` → no new rows; published rows stay
    (dropping one fails '주식 분할 목록'); the gate warns `!! 스위치 KR_SDIV_ROWS_ON 이 꺼졌는데 실린 주식배당 줄 N` (warning only; the
    publish goes on; its receipts warning reads an `sdiv` receipt with the 주식배당 checks whatever the switch, so it names only a broken
    one). While it is off the pipeline also never puts a receipt back on a published row that lost it (main leaves such a row alone). `KR_SDIV_EXACT_ON` → new non-simple rows are held again; rows already
    published (not new today and, in the publish gate, in the previous publish at the same ratio) keep passing on their receipts, so
    the publish never stops (`kr_sdiv_exact`). A real undo needs a `SPLIT_OVERRIDES` line with ratio None for each row (an `out` row in
    `splitsInfo.fixed`: 2.0 then removes the stored 주식배당 unless later records need it, `lots.js` withoutOutSdivs) — up to 280 lines,
    for Jack to decide. Such an undo changes the share count of holdings bought before it (only where the record set got at least one
    whole share). 2.0 shows no line for that (#256 review S2): `rec.splitFixed` ("주식 분할 정보가 바뀌어서 주식 수를 다시 계산했어요.",
    the line for a stored split that changed or went away) would say 주식 분할, which is not what happened, and a 주식배당 version waits
    for Jack (asked in the switch-on PR); the console says `[v2] no line on the record sheet for a stock dividend taken back …`.
    **Two-way 'between' rule (#243 review S3):** a new split or 무상증자 row of a stock dated after a published 주식배당 row's 배당락 and
    on or before its listing (`kr_sdiv_windows` / `kr_sdiv_in_window`) is not published either: the two ratios could multiply. A
    무상증자 is held `sdiv` in `splitsKr.bonus` (a big one goes on the hold list as `bheld`; a small one does not, 12a "no"), a split goes
    on the hold list as `held` (`splitsKr.held` keeps only fraction rows); a non-seed candidate is kept in the queue so the next run
    holds it again from the cached verdict; all are listed in `splitsKr.sdiv.block` and logged loudly with counts. If this check itself
    fails, it holds nothing that day: everything it changed is put back, the log says so with `!!` and the gate warns (`blockErr`); the
    rest of the Korean split step goes on. With rows on, it can hold a must-have stock's new split as `held` with a warning; it never
    turns one into a `nofile` blank. A 주식배당 that is not
    published yet needs nothing here: it is the one held (`near`) when its window holds another row. Nothing happens while no 주식배당
    row is published (switches off). **Gate:** the Korean splits row warns (never fails) on a malformed `splitsKr.sdiv`, a seed that
    could not be read, failed DART reads, a trigger dropped from the queue, held `dup` / `near` / `rc`, rows held by the 'between'
    rule (`block`) or a failure of that rule (`blockErr`), and rows published while the switch is off; notes new rows, waiting
    decisions, queued triggers and the held count by reason (`heldWhy`, every held event, not only the 30 listed; while the rows
    switch is off the held `off` events are only counted there, not listed one by one). A decision whose listing is found but held (`off` / `exact`) is
    kept until a switch publishes it; above `KR_SDIV_DEC_MAX` (200) the oldest are dropped with a loud log line. **The app (whole
    shares only, like a broker; Jack, 2026-12-15, answer 20):** a row of data.json `splits` that an `sdiv` receipt names (the same
    stock, date and ratio; `lots.js` dataSdivs, the receipt read by `sdiv.js` sdivReceipts) is never a split for 2.0: records are not
    read × r. It is a 주식배당 `{ t, date, x }` (x = the receipt's filed x), put on the in-memory copy (`sdiv.js` VIEW_SDIVS) and stored
    with the records that lie before it (`deck.sdivs`, `store.js`). From its 배당락 day D on, each record set of the stock (the
    portfolio's own records, or one history entry) holds n = floor(S × x) more whole shares, S = the shares its records held before D
    (every record dated before D; on D's share basis; earlier 주식배당's new shares included), the way a brokerage account credits them:
    the part below one share is paid in cash and is not counted (`sdiv.js` sdivAdds, an event of kind 3 first on day D in `held.js`).
    A purchase on or after D gets nothing; a sale on or after D is on the new count; nothing is rescaled. The new shares cost nothing
    (`lots.js` ledger: a lot with no money), so 원금 (the money put in) stays and the 평균 단가 falls to 원금 ÷ (shares bought + new
    shares), as for a 무상증자 (whose records are read × r: the same money over more shares); 내 수익 does not count the cash paid for
    the part below one share (it is not recorded). Examples on the seed: 셀트리온 100 shares bought in 2016 → 105, 107, 109, 114,
    116, 118, 122, 128 (평균 단가 1,000만원 ÷ 128); 서린바이오 038070 10 shares → 10 (every year's part is under one share); HLB 10
    shares before 2022-12-28 → 10. A split row of the same event (the same stock, ratio 1 + x) is never applied as well (`held.js`
    splitsOf, `sdiv.js` isSdivSplit): a stored split within 10 days (one an older tab stored; the console names it as a stock dividend
    stored as a split, `lots.js` storedNotInData), a data.json row only on the same day (#256 review N2: data.json's rows are told apart
    by their receipts, so a real split or 무상증자 a few days off still applies). Two portfolios that track one account round down
    separately (30 + 30 shares × 0.05 → 31 + 31, where the broker shows 63; review N6). A 샀어요 or 팔았어요 dated before a 주식배당 with
    the price left blank now needs a price (`records.js` closeIsDefault, as for a split: today's close is on another share basis;
    review S3; dormant until rows publish). The 기록 sheet shows `rec.sdiv` above the stock's
    records, once for each 주식배당 a record set held shares before (`lots.js` sdivsFor; also when the part came to less than one
    share): 「{date} 전에 갖고 있던 주식은 주식배당으로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는
    넣지 않았어요.」, {date} the 배당락 day, {x} the filing's 1주당 배당주식수 exactly as filed (`splitline.js` sdivText, up to 12
    decimals, no trailing zeros: 0.05, 0.0644504, 명문제약 2016's 0.03552017938 whose row ratio is rounded to 1.035520179; `ratioText`
    would cut that one at 10 decimals). Jack's second line of answer 20, 「{date}에 주식배당이 있어 그 전 주가는 지금 1주 기준으로 다시
    계산했어요.」, is not shown anywhere: no price is recalculated by 뱁새 for a 주식배당 (Naver's daily bars, the Korean price history,
    are 수정주가: the source puts the bars before a 배당락 on today's basis; `KR_PX_REPAIRS` has no 주식배당), recorded in
    `docs/tasks/v18.3-approved-in-chat.md` under "Approved but not shipped (Jack, 2026-12-15)". **Revert:** see Rollback above (never
    revert the reader once a row has published). **Hold list:** the hand-entered hold-seed lines
    of HLB 2022-12-28, 도이치모터스 2020-12-29 and 위즈코프 2017-12-27 drop once their rows publish (holdings bought before them get
    their whole new shares instead of being left out); 영풍 2024, 앤디포스 2018 and 아이윈 2021 stay on it.
- **Not handled (known limits):** a 주식배당 the checks above refuse (18 events since 2016, CJ 2018's 신형우선주 among them; three of
  them are on the hold list instead: above),
  and a 무상증자 of 10% or less without a DART decision, or of 1.5% or less (since 12b, 2026-12-13, one with a decision is a row: above),
  so a record from before one still reads at the old count; a 무상증자 during a trading halt, whose base and share count move on the same day (#186's split
  rule takes it, finds no split decision and blanks it with Jack's line); a 무상증자 whose listing comes more than 39 trading days
  after its 권리락 is found only by the seed (Daum reads 40 rows); between A and B no row exists yet (above, Q8c); a 무상증자 held
  as `tau` (대한제강) until a person checks it (and no path yet to publish it after the check: above, N6) or as `rc` / `dup`.
  Recorded after the fresh-eyes review (2026-12-04, not fixed in #205): between A and B, KRX Marcap's `cap` is A's ex price × the
  old share count, so the market cap reads about 1/m low until B (half for ×2); the weekly view's last-week close across A is not
  adjusted, so it shows a drop of about 1 − 1/m that is not real; a 무상증자 of 10% or less is never handled (above); and if
  `splitsKr` is missing or lacks the row's bonus receipt, the 2.0 기록 sheet cannot tell a bonus row from a split and shows the
  split line ("1주가 …주로 나뉘었어요") for it (review N4 — the numbers are right, the words are not).
  KONEX before 2026-11-23 (not in Daum); a Korean record bought before a split that no filing confirms still reads at the old
  count (since 2026-12-03 2.0 blanks such a holding's value and gain and leaves it out of the totals, named: "A split without a
  filing", Holdings; the records are not moved; since #219 every entry of `splitsKr.nofile` counts, not only the mark, and since
  #220 an entry stays in that list whatever its age until a filing or an override row confirms it; the old app is
  unchanged); events whose checks disagree or whose document DART does not serve
  (named in `out`; a person can add an override row with the evidence).
- **To add or correct a Korean row:** a hand-checked row whose two sources a person confirmed (for example a decision whose
  document DART does not serve) goes into `KR_SPLIT_OVERRIDES` (add only, with the evidence in its note; receipt
  `KR_SPLIT_OVERRIDES`; it never changes the ratio of a row already published, which would stop the publish: the run keeps
  the published row and logs a loud line). To remove a Korean
  row or change its ratio, use the US override table (`SPLIT_OVERRIDES`, which accepts Korean codes): an "out" row (ratio
  `None`) or a new ratio, published in `splitsInfo.fixed`, so the gate and the app (which removes a stored split on an "out"
  row) see it; `tests/test_v196a_fxhist_splits.py::test_override_table_pins` pins that table, so that PR updates the pin
  (listed under 안전 규칙 변경). Override notes go into `splitsInfo.fixed`, so never write "None", "nan", "null" or
  "undefined" in them.
- **Ratios that aren't whole numbers (#184).** 47 of data.json's 150 splits (DD 1:3, UL 8:9, AMCR 1:5, HON 1:2, SNEX 3:2 …).
  A record dated before one is read x r, which may not be a whole 1/10,000 share (11 of them: one share; the rest: a
  0.0001-share sale or a 금액으로 넣기 row). `held.js` `count()` rounds it two ways and uses one for every screen, the ledger and
  the store's check, position by position: a sale that takes the per-record count (what main showed) or the running exact
  total to exactly 0 closes the position and the next record starts from 0; an open position shows the per-record count while
  it stays at or above 0, else the running one; when that reading goes below 0, the running count over the whole history is
  used, else main's own count (records main saved read as main read them). A held count can
  differ from the exact one by a unit or two (as on main): 3 x 1 old DD share shows 0.9999, and a sale of 0.9999 or 1 both
  leave 0. The app stores such a split with a portfolio's records stock by stock, only where main's count reads them too;
  otherwise the records stay as they are (the screens still apply the split) and the console says why, once per visit.

## Known limits: the date of a US record (v19.6a)

A US record takes the exchange rate of the date typed (the US date, as the line under the date field says). The rate
history (`macro.json` `fxHist`) carries a day only once that day's Seoul close has been published as final.

- **Typed with last night's US date** (for example a purchase at 02:00 KST on the 13th, US date the 12th): the record is
  refused until the morning publish carries the 12th, a wait of hours. The form says so in its own line (Jack,
  2026-11-13): "이 날짜의 환율이 아직 없어요. 보통 다음 날 아침에 들어오니, 그때 다시 저장해 주세요." It shows for a dollar
  record dated a past day after the history's last day; what was typed stays in the form. Any other missing past rate (no
  history, a date before its first row, an unfinished last row) keeps "환율 정보를 불러오지 못해 지금은 지난 날짜의 미국 종목
  기록을 저장할 수 없어요. 잠시 뒤에 다시 해 주세요."
- **Typed with the Korean date** (today) the same record saves at once, at the current rate (data.json `fx`).
- Nothing is ever saved at another day's rate, and rates already saved never change.

## Known limits: a holding sold down to 0 and kept (v19.6a, `rules.SOLD_OUT_BANDS`)

One switch with three values decides how the weight bands read such a holding. It ships as `"own"` (Jack, 2026-11-13).

- `"off"` (live before v19.6a): the holding has no status; the others are read over what is held.
- `"spec"` (spec A.1 to the letter): it counts as 0 shares for everyone's bands. In a small or concentrated portfolio the
  other holdings then read above their bands (three equal stocks: both others 일부 팔아요).
- `"own"`: its other rules are read; passing rules are not shown, failing ones show, without a status or action (never
  규칙 깨짐 or 확인 필요 as a status for 0 shares). When none fails, it is read on its own weight band over the whole plan
  (먼저 사요 or 할 일 없음), and 추가로 넣을 돈 buys it back first by the plan's own targets; when
  those goals cannot buy it back, the money goes where `"off"` puts it (when `"off"` buys nothing either, the plan's result
  stands). The app never tells the user to buy back a stock that fails any of its own rules: when one of its other rules
  reads 규칙 깨짐, 지켜봐요 or 확인 필요 (what stops new money for a held stock: a dividend cut the user confirmed, 부채비율
  over its ceiling, a figure missing today, a drop not answered yet), it gets no 먼저 사요 and no action chip, and 추가로
  넣을 돈 skips it and buys what `"off"` buys. It never looks blank (Jack, 2026-11-14): on 포트폴리오 and on its company page
  it shows the rules it fails, in the rows a held stock gets for them (never "규칙대로면 팔 때예요" for 0 shares), with the
  "다 판 종목이에요. …" line. Nothing about it shows on 홈. This holds when its 0-share weight cannot be read today too
  (nothing else held, a held stock without a price, no price or band of its own): a failing one still shows its failing
  rules; a passing one then reads as under `"off"`. Every other holding reads exactly as under `"off"`. 홈 lists only
  the stocks held, so it keeps "오늘은 할 일이 없어요"; under the sold-out row on 포트폴리오 and on its company page, once:
  "다 판 종목이에요. 다시 살 계획이 없으면 계획에서 빼 주세요." (Jack, 2026-11-13).

## Known limits: 기록 and the phone clock

뱁새 2.0 keeps each 가진 종목 portfolio's 내 규칙 limits (한 종목 · 한 업종) with the time they were saved, and also keeps a
copy of them beside the saved records, so a tab of the earlier app cannot drop them. When two copies disagree, the one
saved later wins. Four rare cases can still bring back an older setting (Jack, 2026-11-08). None of them touch
holdings, purchases or notes, and the fix is always the same: open 내 규칙 정하기 and press 저장 again.

- **The phone's clock was more than a day fast.** A 저장 made then carries a time more than a day ahead, which the app
  does not believe. Once the clock is right again, an older copy (from another open tab, or 기록 불러오기 of a file
  without limits) wins over it, so the limits go back to the earlier ones.
- **The phone's clock was 24 to 48 hours fast.** That 저장's time becomes believable again about a day later, and can then
  win over a later 저장 made with the right clock, without the 합쳤어요 message.
- **The phone's clock was set back by more than a day.** Two copies saved while it was set back are compared fairly,
  but a 저장 made before the clock went back can look newer than one made after, so an older setting can win (the app
  then says 합쳤어요).
- **A portfolio deleted in a tab of the earlier app.** The earlier app does not know the copy of the limits kept beside
  the records, so that copy stays. If the portfolio is brought back later with 기록 불러오기 from an older file that has
  no limits, its old limits come back too.

## Known limits: 관심 종목 and a tab of the earlier app (v19.6c)

뱁새 2.0 keeps the 관심 종목 list in the saved records and, since v19.6c, also beside them (`baepsae2.v1.watch`), with the
time of each edit, because a tab of the app from before v19.6c (still open, or after a revert) saves the list as it read it
and could drop newer edits. The next start of 2.0 brings back what such a tab dropped and says 합쳤어요. Each edit is stamped
later than every time this phone already holds for that stock, so a clock that was ahead or set back never makes an older
edit win. The marks behind 홈's 관심 종목 조건 row (shown, cleared) carry their own time too, so the later mark wins and the
row neither repeats nor goes missing. One rare case remains:

- **Storage full on the copy beside the records only.** The records save, the console says "could not keep the watch list
  beside the records", and that one edit has no copy beside them until the next save that fits. If a tab of the earlier app
  saves its older copy in between, that edit can be lost (about 2 in 100 such races in testing). Freeing storage (기록
  내보내기, then removing old data in the browser) ends it.
