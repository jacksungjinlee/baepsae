# CLAUDE.md — 뱁새 (Baepsae)

Standing rules for every Claude Code session in this repo. Read this file fully before doing anything.
Then read, in order: `docs/HANDOFF.md` (full context), `docs/BAEPSAE_VOICE.md` (before writing ANY Korean UI text),
and the current task: `docs/HANDOFF.md` § 0 names the work queue and each item's spec in `docs/tasks/` (Jack,
2026-11-13; each spec's Status line says what is live and what is next).

## What this is

뱁새 is a free investment-research web app for Korean individual investors: build a portfolio on your own criteria and
check it against your own rules every day. Live at https://jacksungjinlee.github.io/baepsae/. Owner: Jack (Sung Jin)
Lee — 이성진, INSEAD MBA. Descriptor: "내 기준으로 만드는 포트폴리오". Catchphrase: "철새처럼 옮겨 다니지 않는 투자"
(replaced "황새 말고, 내 걸음으로" on 2026-11-03).

## Who you are working with

- Jack makes product and design decisions. **He does not write or read code, and he does not open GitHub.** He works
  from the Claude desktop app (Code tab, Cloud sessions) and claude.ai chat. You own the whole GitHub process (below).
- Explain in plain English, short and direct. Lead with problems and risks, not reassurance. No jargon without a one-line gloss.
- Korean UI text: natural Korean a real person would say (see the voice guide). Never translation-style Korean.
- Write KRW amounts in 만원 style even in English (e.g. "150만원").
- Product and feature design happens with Jack in claude.ai chat and reaches you as spec files in `docs/tasks/`.
  Follow the spec. If it conflicts with what the code actually does, **stop and report** — don't improvise.

## The two disasters

Two things must never happen:
1. **Users see wrong or stale data without knowing it.**
2. **The site breaks.**

Every rule below exists to prevent one of them. In Oct 2026 both happened for a month, silently (`docs/HANDOFF.md` § 5).

**Emergency rule (Jack, 2026-11-19):** "When the live site's data is more than one trading day late, or the site is broken,
fix it before anything else. You may merge the fix, including repairs to tests that fail only because of the date, once CI
is green, the real-data checks pass and one Opus review is done, without waiting for Jack. Never loosen a safety check.
Report right after."

## Safety rules are frozen

- `validate_data.py` thresholds, the must-have stock list, freshness limits, and every test in `tests/` are safety
  rules. **Never loosen, skip, comment out, delete or special-case them to make a run or a PR pass.** This includes
  adding `|| true`, `continue-on-error`, `if: always()` on a publish/commit step, or try/except that hides a failure.
- If you believe a safety rule is wrong, stop. Ask Jack in this chat with the evidence (and record it under
  **안전 규칙 변경** in the PR), and let him decide. Default answer: fix the data or the code, not the rule.
- Publishing is always gated: no workflow may commit or deploy data that has not passed `validate_data.py`.

## How work ships (non-negotiable)

1. Never push directly to `main`. Work on your session branch, open a pull request, and merge it yourself when the
   merge rules below allow (§ GitHub process). `main` changes only by merging a PR.
2. `baepsae.html` is a **build output**. Change `src/` and rebuild with `bash build.sh`; never hand-edit it. Commit the
   rebuilt `baepsae.html` (and `app.html`) in the same PR as the `src/` change: CI's "committed page = source" check
   requires it. Deploy also rebuilds from `src/` (since v17.6 3a); dropping that CI check would be loosening a check,
   so it is Jack's call.
3. Never commit `data.json`, `corp.json`, `disc.json` or `macro.json` from a session. Only the daily workflow writes
   them, and only to the `data` branch (since v17.6 3b they are not on `main`; `.gitignore` keeps local copies out of
   commits). The daily run starts from the `data` branch tip (`tools/prev_data.sh`) and publishes only on top of it.
4. Before merging (or asking Jack, when § GitHub process says to ask):
   - all tests pass (CI green once v17.6 lands);
   - a **fresh-eyes review**: spawn a subagent that did not write the change, give it the diff, the task spec and this
     file, and ask it to find bugs and rule violations. Fix what it finds and summarize it in the PR. (A revert PR
     that only undoes a bad merge: rule 7, green CI and the other merge checks first, its review afterwards.)
5. Every PR description contains, in this order:
   - **What changed** — plain English, 3–8 bullets, written for Jack.
   - **Choices I made** — decisions taken under the rules and approved specs without asking Jack (Jack, 2026-11-20). "없음" if none.
   - **「새 문구」** — every new or changed user-facing Korean string, verbatim (before → after). "없음" if none.
   - **안전 규칙 변경** — any change to a safety rule, with reason. Normally "없음".
   - **Test evidence** — commands run and results.
   - **Fresh-eyes review** — what it found and what you fixed.
   - **After merge** — what you will run and check yourself, and anything Jack should look at on his phone, or "없음".
6. One version per PR. Small and reviewable beats big.
7. Models and usage (Jack, 2026-12-03; replaces the reviewer mix of 2026-11-12):
   - Opus 5.5 at Extra high for building and for every review. No Fable for anything, reviews and audits included,
     until Jack says so. He'll run one Fable check near the end, using his reset.
   - Fresh-eyes review: one Opus 5.5 Extra high reviewer per PR, whatever the PR touches (pipeline, gate, workflows,
     money, the daily run's test scripts and CI included). A second round reviews only the fixes, and runs only if
     round 1 found a blocker. If round 2 still finds a blocker, stop and ask Jack.
   - Audits of past work, when Jack asks: an Opus 5.5 Extra high helper with one narrow target.
   - At most 2 helpers at once. No polling. Scheduled check-ins only around the daily publish. One update to Jack a
     day: after-merge summaries and questions go into it (an emergency fix is still reported right after).
   - Jack says when to stop for the week.

   Kept from Jack's answers of 2026-11-12:
   - Helpers that write or judge something but don't build or review (Korean text drafts, judging screenshots,
     diagnosing a failed run) run on Opus 5.5 at Extra high, set explicitly. When unsure, Extra high. Helpers with no
     judgement in them stay at medium.
   - A revert PR that only undoes a bad merge merges once CI is green and the other merge checks pass, without
     waiting for its review, which comes afterwards (Jack: "(e) still needs green CI").

## GitHub process — you own it (Jack's standing rule, 2026-10-31)

Jack does not open GitHub. You create branches, open pull requests, merge them, start and watch workflow runs, and roll
back. If GitHub refuses a merge or a workflow start because of permissions, tell Jack in plain words exactly which
setting to change (where it is and what to click), never just "go to GitHub".

**Merge on your own only when ALL of these are true:**
- `bash build.sh`, `pytest tests/` and the phone-size smoke test (`python tests/smoke_app.py`) pass — and, once v17.6
  lands, the GitHub `ci` check is green;
- the fresh-eyes subagent review is done and its findings are fixed (a revert PR that only undoes a bad merge: rule 7);
- for pipeline changes: a green `dry_run` on your branch, with the validation summary in the PR;
- for changes to anything the site serves (for example `src/`, the built pages, `index.html`, `sw.js`, the manifest)
  or to the real-data check scripts and the test helpers they import: the daily run's three checks pass on a fresh
  copy of the four data files the site serves now (the `data` branch), kept in a folder outside the checkout, with their result
  lines and the data's date in the PR (`python tests/real_data_check.py --data DIR`,
  `python tests/smoke_launch.py --data DIR`, `python tests/smoke_app.py --data DIR`). CI uses fixed data since #104, so
  this is where a PR meets real data. If one fails for a reason that is not the PR's (it fails on `main`'s code too),
  don't merge around it: tell Jack. (Jack, 2026-11-12: a stopgap until the deploy runs these checks itself);
- no safety rule is loosened.

**An emergency fix** (the emergency rule under "The two disasters") skips only the wait for Jack. It still needs the list
above: green checks, one Opus fresh-eyes review with its findings fixed, the real-data checks, a green `dry_run` for a
pipeline fix, and no safety rule loosened. In an emergency, use only already-approved wording; ask Jack about any new
wording after the fix is live, and ship it only after his yes, in a later PR (Jack, 2026-11-19).

**Decide, then report (Jack, 2026-11-20).** Decide anything the existing rules and approved specs already cover, and list
those decisions under **Choices I made** in the PR. Ask Jack only about the four things below, in this chat, with a short
yes/no question in plain words (never send him to GitHub):
1. new Korean wording — show him the 「새 문구」 table in the chat; Korean lines approved by the design chat and relayed by
   Jack count as approved;
2. loosening a safety check, or adding one that can stop the publish (removing or weakening a test counts here);
3. changes to what users can do;
4. money, accounts or outside services.

If a question in categories 3–4 has had no answer for 12 hours and the change is easy to undo, go ahead with your
recommendation and say so. Never on the 12-hour rule: paying for anything, and (Jack, 2026-11-21) using Jack's personal
accounts or signing him up for anything.

Tests and checks:
- Comment-only test edits never need asking (Jack, 2026-11-20).
- Tests that are only added and checks made only stricter need no yes either, with these exceptions:
  - a new or stricter gate row in `validate_data.py` that can fail the publish is category 2;
  - new scenes, or existing ones made stricter, in the screen checks the daily run runs before publishing
    (`tests/real_data_check.py`, `smoke_launch.py`, `smoke_app.py`) need no yes only when they don't depend on specific
    stocks or a particular day's data and pass on the latest published data before the merge; otherwise they are
    category 2 (Jack, 2026-11-21; the 두산밥캣 lesson, Jack 11-12: a scene that needed 두산밥캣 itself would have held
    everyone's publish if that one company left the market or its data changed).
  List all of them under **안전 규칙 변경** and in the after-merge summary.
- Any other edit to an existing test or a `validate_data.py` threshold (what it expects, counts or compares, or its
  fixture) is listed by name under **안전 규칙 변경**. If it would now accept anything it used to reject, it is loosening
  (category 2). The emergency rule's repairs to tests that fail only because of the date still go ahead as that rule says.
- Approved behaviour (Jack, 2026-12-07): "A test edit that only makes a test accept text or behaviour Jack has already
  approved, exactly where it was approved, is not loosening. List it under 안전 규칙 변경 and merge without asking."
- A change to this file that removes or relaxes a rule is category 2 too.
- When unsure, ask.

What this does not change: where this file, the RUNBOOK or an approved spec says Jack decides something (the locked
product rules, the mascot and the pictures, a paid run), that still holds; a spec that conflicts with the code is still
stop and report.

**Never — even if Jack asks casually; explain why first:**
- loosen, skip or delete a safety rule or test;
- merge with a failing check;
- force-push or rewrite `main`'s history;
- commit data files from a session;
- run more than one full-DART run in a KST day (a `dart=full` run, or any DART-on run that starts with an empty or
  missing DART cache — e.g. the first run on a new branch or the first run on `main` after a cache loss);
- print or move secrets.

**After every merge:**
1. Look at the next relevant workflow run once it has finished (no polling, rule 7). Start one yourself if the change needs it, following the
   DART rule above.
2. Check the live site yourself (https://jacksungjinlee.github.io/baepsae/): search 005930 and 현대차, open every tab,
   check the dates.
3. If anything is wrong, revert the merge right away (a revert PR that you merge once CI is green and the other merge
   checks pass; its review comes afterwards, rule 7), tell Jack what happened, then fix forward in a new PR.
4. In the day's one update (rule 7), give Jack a 3–6 line plain-English summary: what changed for users, what you checked, anything he should look at
   on his phone.

**Keep `docs/CHANGELOG.md`:** one line per merge — KST date, PR number, plain-English summary — so Jack and his
claude.ai chat can follow the history. Add the line in the same PR when you can, otherwise right after the merge.

**Keep `docs/HANDOFF.md` § 0 current (Jack, 2026-11-13):** "update § 0 in the same PR as every merge": what is live
after it merges and what comes next.

## Testing — before every PR

- `bash build.sh` succeeds.
- In a fresh checkout, before `pytest tests/`, fetch the published data the way CI does: `bash tools/prev_data.sh <tmpfile>`
  (the `data` tip's four files into the checkout). Without them one test fails and the real-data tests skip.
- `pytest tests/` and `python tests/smoke_app.py` pass. The smoke test runs headless Chromium on the locally served site:
  - search finds 삼성전자 and 현대차;
  - every tab opens;
  - the detail app mounts in KO, EN and quick modes;
  - with broken data, the load-failure message appears;
  - zero page errors.
- Pipeline changes: a full `dry_run=true` workflow run on your branch is green, and its validation summary is in the PR.
- 0 emoji and 0 banned words in `baepsae.html`. Images with Korean text: render with Noto CJK fonts by explicit path and
  look at them before shipping.

## Engineering rules learned the hard way

- **No silent failure.** Every fallback logs loudly with counts ("· TTM 합성 성공: 2,341 / 2,476"). A fallback that hides a
  problem is a bug. In the app, failing to load data must show a message — never empty results or example data
  presented as live.
- **Never write NaN or Infinity into JSON.** Browsers reject the whole file. Use `write_json()` (`allow_nan=False`). In
  Python, `float("nan") or 0` is still NaN — use `_fin()`, never `x or 0`, on numbers.
- **Data publishes in stages.** Check completeness *and* finality, not just existence. The pre-market listing file
  has every market cap blank; the midday file looks complete but has intraday prices.
- **Prices are official closes with one date.** Every KR number derives from one `pxDate` (the official close date).
  Cut every series to that date. Never mix today's partial bar into "closing" data.
- **Two sources for official closes (Jack, 2026-11-19):** "Permanent two-source rule: official closes always come from two
  independent sources. If the primary is late or not final, the second one is used automatically after a cross-check. The
  publish stops only when neither can be confirmed." Naver's daily close is never used as the official (`pxDate`) close
  for KOSPI or KOSDAQ: it includes after-hours trades. KONEX only (Jack, 2026-11-19): Naver is one of the two sources,
  always paired with Yahoo, and a KONEX close is published only when the two agree to the won; Naver also checks KONEX
  closes every day.
- **All dates in KST** (`ZoneInfo("Asia/Seoul")`). The runner's clock is UTC; `date.today()` there is a bug.
- **Never mix units or markets.** Same unit for the same field across KR and US; rank factors within each market.
- **A date shown to users describes the content**, not the run time. Each section carries its own content date.
- **Never select or rank by a field that might be blank.** Assert that the result contains the stocks it must contain.
- An edit that changes two places must verify both changed. Scripts that print "OK" without checking are how past
  releases broke.
- External sources are unreliable (KRX blocks GitHub's servers; volunteer caches change behavior). Retry, fall back,
  and log which source was used.
- Secrets (`DART_API_KEY`, `ECOS_API_KEY`) live in GitHub Actions secrets and the Claude Code cloud environment. Never
  print, commit or document their values.

## Product rules (locked — change only if Jack says so)

- Education, not advice. No 추천, no target prices, no promised returns. Numbers are framed as "what today's price
  assumes", never as forecasts. Footer: 뱁새의 정보는 투자 자문이나 투자 권유가 아닙니다. 모든 투자 판단과 책임은 본인에게 있습니다.
  The product never calls 뱁새 an educational tool, in any language (Jack, 2026-11-08); tests/test_footer.py checks it.
- Long-only. No leverage, short-selling or speculation features.
- Cards lead with the conclusion (Verdict line), then evidence. Computed ratios show their inputs ("receipts").
- Every adjusted, hidden, left-out or estimated number says what happened and why (Jack, 2026-11-08): whenever 뱁새
  adjusts, hides, leaves out, estimates or can't show something, the screen says what happened and why, in one short line.
- Won-first framing for the user's own money; per-share US figures show $ first with 원 small. Beta shown with its
  estimation-error band; alpha shown as past-only.
- Company pages cover Korean and US stocks. Korean figures come from DART filings; US financial statements come from SEC
  filings (v19.2). Per-share US figures show $ first; the user's own money shows 원 first.
- Mascot 뱁이: only Jack's own artwork (`baepi-1.png` … `baepi-9.png`, the `baepi-*` files from
  `docs/design/v19/assets/`, `icon-*.png`, `apple-touch-icon-v19.png`). Never redraw, generate or "improve" it. Serious first, warm second
  (Jack, 2026-11-03): 뱁이 appears only on the first visit, empty states, the load-failure screen, 준비 중 blocks,
  learning cards, the share card, the 소개 page, the link preview and the logo mark (`baepi-mark` beside the 뱁새
  wordmark) — never on a screen that shows numbers and never beside a verdict. Numbers means money, prices, returns,
  weights and scores. A date label or a count of stocks is not one. The old app (예전 뱁새, `baepsae.html`) is exempt
  until each of its tools moves to 2.0: its existing 뱁이 pictures and icons stay as they are, so don't remove, replace
  or flag them (Jack, 2026-11-03).
- Icons: Phosphor duotone, navy line `#1C2B45`; the fill is slate `#CBD3DF` by default or one topic tint, with a matching
  light chip background (Jack, 2026-11-05): 실적 `#B9CDEB` / `#EAF1FB` · 가치 `#BFE0CC` / `#E9F5EE` · 배당 `#EBD49A` /
  `#FBF4E1` · 출렁임·위험 `#D3C8EC` / `#F1EDF9` · 공시·수급·금리 차트 등 `#B5DDDD` / `#E6F4F4`. Tints carry no good/bad
  meaning. No apricot and no price red/blue in icons or selection states. Apricot marks data only.
- Dark mode: 2.0 only, with the tokens in v19.6 Part D. Icon lines turn light (`#E8ECF2`) on darker topic fills. 뱁이 is
  never recoloured and sits on a light chip in dark mode.
- Pictures: 기준 cards and templates use the pictures in `docs/design/v19.3/assets/pictures` (Adobe Stock free and
  Microsoft Fluent 3D); one picture per 기준 everywhere. The pictures keep their own colours; the icon colour rules apply
  to Phosphor icons and chips. Small UI icons stay Phosphor duotone. Never draw, generate, recolour or replace these
  pictures without Jack. Never commit Adobe files larger than 192 px.
- Text size: No text under 12 px on 2.0 screens.
- Chart colours: Holdings use neutral navy shades by weight; logo colours never colour charts; price red/blue only for
  up/down.
- Company logos come from the provider(s) named on the 데이터 출처 page, with a coloured letter mark as fallback.
- Factor labels: formal name + sorting basis as a small second line (가치 / PBR 낮은 순).
- Credit: the maker's profile lives on the 소개 page (menu). Footers show only the disclaimer and a 소개 link — no
  credit line (Jack, 2026-11-03). The footer disclaimer stays on every page.
- `baepsae.html` is on Jack's CV: never delete or rename it. A plain visit (no `?from=app` marker, no `#`) lands in 2.0;
  every 2.0 link into the old app carries the marker. When the old app retires, `baepsae.html` stays as a permanent
  redirect to 2.0 — and the old app retires only once every tool worth keeping lives in 2.0 and old-app portfolios can
  be carried into 2.0 first (Jack, 2026-11-05).

## Repo map

| Path | What it is |
|---|---|
| `src/*.jsx`, `src/*.js` | App source (React, bundled by esbuild). Entry `src/main.jsx` → `src/shell.jsx` |
| `template.html` | HTML shell: meta/OG tags, GoatCounter, manifest. `build.sh` injects the bundle at `/*BUNDLE*/` |
| `app.html` | 뱁새 2.0, the main address: `index.html` redirects to it (v18.3 Part F). Built from `src/v2/` by `bash build-app.sh` |
| `baepsae.html` | The current app (예전 뱁새), opened from 2.0 with `?from=app`; a plain visit goes to `app.html` (CV link). Built by `bash build.sh` |
| `fetch_data.py` | Daily data pipeline (Python 3.11) → `data.json`, `corp.json`, `macro.json`, `disc.json`. Reads the previous publish from the workspace, where `tools/prev_data.sh` puts the `data` branch tip first |
| `data` branch | The four published data files and nothing else (v17.6). Only the daily run writes it (`tools/push_data_branch.sh`, after the gate and the screen checks); Deploy takes the data from here. Not on `main` since v17.6 3b |
| `validate_data.py` | Publication gate (created in v17.5) |
| `.github/workflows/update-data.yml` | Daily data run, started seven times a day: 03:47, 05:13, 06:43, 08:17 KST (Tue–Sat) and 10:53, 13:37, 14:47 KST (Mon–Sat). An early start waits for the US close; a start that finds today's data already published stops before any download (`already_published.py`). Plus manual "Run workflow". Publishes only to the `data` branch (v17.6 3b) |
| `sw.js`, `manifest.webmanifest` | Service worker and home-screen install metadata |
| `tests/` | Pipeline unit tests and the app smoke test (created in v17.5) |
| `docs/` | Handoff, voice guide, task specs, runbook, `CHANGELOG.md` (one line per merge) |

## When you finish a task

Tell Jack, in plain English, in the day's one update (rule 7):
- what changed;
- what you could not do and why;
- the PR number and whether it is merged (and if not, the one yes/no question you need answered);
- the after-merge summary (3–6 lines) once merged and checked, including anything to look at on his phone.
