# Test 02 · how each company that left the market is classified

Written 2026-12-17, before any outcome was computed or read, as spec.md "Changes before results (2026-12-17)" asks:
companies that left the market are either **failed** (counted at −100%) or **merged / taken over** (counted at the
last traded price); C5 runs on failed companies only; a delisting with no known reason counts as failed; the original
rule (every company that left at −100%, C5 on all of them) stays as one robustness table.

What was read: Step 0's `universe.csv` (who was in the universe at each start date, still listed today or not, and
KRX's delisting date and reason, taken from KRX's delisting list, Step 0's copy `step0/src/krx_delisting_2026-12-16.csv`),
and, only where the KRX reason alone does not say whether holders were paid, DART filings received before the
delisting date. **No price, return or outcome was read.** (The delisting date and reason are themselves after the
start dates; they are the thing being classified, and Step 0 published them already.)

## Rules (first match wins)

| Rule | KRX delisting reason | Class | Source |
|---|---|---|---|
| R1 | contains 피흡수합병 (absorbed by another company) | merged | KRX reason |
| R2 | contains 완전자회사 (became a wholly owned subsidiary: a share swap into the parent, or a buy-out) | taken over | KRX reason |
| R3 | contains 해산 and 파산 (dissolved by bankruptcy) | failed | KRX reason |
| R4 | contains 해산 without 파산 (dissolved) | merged if the company itself filed a 회사합병 결정 (DART `cmpMgDecsn`) or a 회사분할합병 결정 (`cmpDvmgDecsn`) received in the 3 years up to the delisting date, or its 해산사유 발생 report (`dsRsOcr`) gives a merger as the reason; otherwise failed | DART: that filing (its receipt number) |
| R5 | delisted on the company's own request (상장폐지 신청, 신청에 의한 상장폐지) | taken over if DART lists a 공개매수 (tender offer) filing for the company received in the 2 years up to the delisting date (`list.json`, type D004; if none, every 지분공시 searched for 공개매수 in the title, up to 5 pages); otherwise failed | DART: that filing |
| R6 | any other KRX reason: audit opinion, KRX's going-concern and transparency review, default, market value or capital below the minimum, missed filings | failed | KRX reason |
| R7 | no KRX reason | failed (no known reason) | none |

Why R4 and R5 need DART: "해산 사유 발생" is how KRX words both a company dissolved by a merger and one being wound up,
and a delisting on request says nothing by itself about what holders received. A 회사합병 결정 filed by the dissolved
company, or a tender offer for its shares, is the documented reason that holders were paid; without one, the spec's
"no known reason counts as failed" applies.

Merged and taken over are one class for the tables ("merged / taken over"); the detail column keeps which.

## Counts (235 companies that left the market; DART lookups: 21, of which 21 new calls this run and 0 from the cache)

| Class | Detail | Rule | Source | Companies |
|---|---|---|---|---:|
| failed | failed | R3 | KRX reason | 3 |
| failed | failed | R6 | KRX reason | 155 |
| merged_or_taken_over | merged | R1 | KRX reason | 27 |
| merged_or_taken_over | taken over | R2 | KRX reason | 29 |
| merged_or_taken_over | merged | R4 | DART merger decision filed by the company | 14 |
| merged_or_taken_over | taken over | R5 | DART tender-offer (공개매수) filing | 7 |
| **total** | | | | **235** (failed 158, merged / taken over 77) |

Counted as failed because no reason for a payout is known: **0**.

Different from Step 0's grouping (merger_or_takeover vs failure_or_forced / voluntary): 7 — 한국유리 (002000) voluntary -> merged_or_taken_over; 신성통상 (005390) voluntary -> merged_or_taken_over; 대양제지 (006580) voluntary -> merged_or_taken_over; 한일네트웍스 (046110) voluntary -> merged_or_taken_over; 오스템임플란트 (048260) voluntary -> merged_or_taken_over; 맘스터치 (220630) voluntary -> merged_or_taken_over; 비올 (335890) voluntary -> merged_or_taken_over

Per start date (companies in that date's universe that have since left the market):

| Start date | Failed | Merged / taken over |
|---|---:|---:|
| 2017-04-03 | 143 | 67 |
| 2018-04-02 | 140 | 67 |
| 2019-04-01 | 134 | 61 |
| 2020-04-01 | 130 | 56 |
| 2021-04-01 | 117 | 53 |
| 2022-04-01 | 97 | 42 |
| 2023-04-03 | 82 | 36 |

Files: `step1/delisting_classes.csv` (one row per company: rule, class, source, evidence), `step1/delisting_dart.csv` (every DART lookup, its status and what it found).
