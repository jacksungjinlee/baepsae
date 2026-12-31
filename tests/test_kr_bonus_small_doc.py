# -*- coding: utf-8 -*-
"""작은 무상증자의 1주당 신주 수를 공시 원문에서 읽어요 (#316 뒤 · 틀린 숫자 11 · 2026-12-31 · 새 시험 파일) — fetch_data.py 의 parse_kr_bonus_doc ·
kr_bonus_small_doc_fill · src/v2/sdivwait.js 의 ex 'doc' 칸.

#316 은 적어 둔 결정 (splitsKr.bonus.small.dec) 의 1주당 신주 수 x 를 DART 의 표 (fricDecsn · pifricDecsn) 에서 다시 읽어요. 12-31 의 시험 실행
(dry run 52924074709) 에서 그 표에는 HLB이노베이션 (024850 · 20261203000107) 과 넥스틴 (348210 · 20261214000468 · 정정 공시) 의 결정이 없었어요
('nodoc') — 그래서 권리락 전에 산 그 보유 종목은 주식 수가 적게 읽히는데 2.0 의 줄 (rec.bonusWait) 이 없었어요. 이제 표에 없으면 그 공시의 원문
(document.xml) 을 읽어요. 여기서 보는 것 (가짜 DART · 진짜 DART 를 부르지 않아요 · 원문은 두 공시의 진짜 원문을 줄인 고정 파일
tests/fixtures/kr_bonus_small_doc/ — 표지 (회사 주소 · 임원 이름 · 전화) 만 뺐어요 · 읽는 칸과 넥스틴의 정정 표는 그대로):
 1. 두 진짜 원문: x · 새 주식 · 증자 전 주식 · 신주배정기준일 · 상장예정일 · 정정 공시는 정정 전 · 후 표를 빼고 고친 양식만 (넥스틴의 정정 전 날
    2026-01-04 를 읽지 않아요) · 우선주 칸은 '-' (없음)
 2. 매일 단계 그대로 (kr_splits_fields · 진짜 DartClient 에 zip 을 주는 가짜 HTTP): 표 다시 읽기가 'nodoc' → 같은 실행에 원문 → ex [코드, 접수번호, x,
    권리락 날, 'doc'] · 권리락 날 12-17 · 12-30 · 다음 실행은 다시 읽지 않아요 · JSON 에 NaN 없이 · 2.0 이 권리락 전에 산 보유 종목에 줄을 보여요
 3. 원문에 x 가 없음 · 양식의 칸이 글과 다름 · 유무상증자 원문 · zip 에 본 파일이 없음 → 'docno' (다시 묻지 않아요 · 크게)
 4. 원문의 신주배정기준일 · 상장예정일이 적어 둔 결정과 다름 → 'docdate' (다시 묻지 않아요 · 크게)
 5. 자기주식 몫 τ 가 5% 넘음 (#316 과 같은 확인 kr_bonus_small_self) → 'tau' (줄 없음 · 크게)
 6. 원문을 받지 못함 (연결 실패 · 014 · 빈 zip) → 'unread' · 다음 실행에 표부터 다시 · 그다음 원문
 7. 실행당 6건 (KR_BONUS_SMALL_DOC_MAX) · 무상증자 한도 · 시간 상한 · DART 가 멈추면 멈춰요 (남은 것은 'nodoc' 그대로 다음 실행에)
 8. 한 번 읽은 원문은 다시 읽지 않아요 (ex 가 그 판정을 이어요)
 9. ex 칸의 모양 (파이프라인 = 2.0): x 가 있는 다섯 칸은 'doc' 만 · 'docno' · 'docdate' 는 x 가 null 인 칸만
10. 상장 뒤: DART 의 표에 아직 그 결정이 없으면 ex 'doc' 의 후보는 그 공시의 원문을 한 번 더 읽어 그 수로 같은 세 확인 (날짜 · 수 · 기준가 · 상장일 주식
    수 · τ · 관문의 영수증 확인 그대로) — 맞으면 새 줄 (2.0 의 줄이 사라지고 주식 수가 세어져요) · 기준가가 다르면 'px' (예전과 같은 거절 · 그 줄만) ·
    접수번호 · 권리락 날 · 상장일 · 1주당 수가 다르거나 공시 목록에 그 결정이 없거나 철회됐거나 표에 있으면 쓰지 않아요 (예전 그대로) · 원문을 받지 못하면
    판정이 아니에요 (ex 를 이어 다음 실행에) · 후보마다 호출 KR_BONUS_ONE_MAX + 1 · 원문은 실행당 모두 6건
11. #317 1차 리뷰: 원문을 계속 받지 못한 후보의 ex 는 상장예정일 뒤 KR_BONUS_SMALL_KEEP 일까지만 (그 뒤 줄 없음 · 실행마다 크게 · 보유 종목 빼기 목록에는
    넣지 않아요 · S1) · 같은 회사의 더 늦은 결정 공시를 표가 주지 않으면 앞 결정의 원문 x 를 쓰지 않아요 ('docno' · S2) · 표가 결정을 주지 않으면 물은
    그대로 크게 (S3) · 문서 이름이 없는 원문은 읽지 않아요 (N2) · 소수점 쉼표는 x 로 적히지 않아요 (N4)
"""
import datetime as dt
import io
import json
import os
import sys
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402  (관문의 영수증 확인 · 상장 뒤 시험)
import test_kr_splits as K  # noqa: E402  (Log · kr_rows)
import test_kr_bonus_small as SM  # noqa: E402  (가짜 DART · 결정 줄)
import test_v2_bonus_wait as BW  # noqa: E402  (2.0 의 sdivwait.js 를 Node 로)

FIX = os.path.join(ROOT, "tests", "fixtures", "kr_bonus_small_doc")
HLB, HLB_RC = "024850", "20261203000107"            # HLB이노베이션 · 주요사항보고서(무상증자결정) · 1주당 0.05주
NXT, NXT_RC = "348210", "20261214000468"            # 넥스틴 · 정정 공시 (신주배정기준일 2026-01-04 → 2027-01-04) · 1주당 0.1주
HLB_DEC = [HLB, HLB_RC, "2026-12-18", "2027-01-08"]
NXT_DEC = [NXT, NXT_RC, "2027-01-04", "2027-01-27"]
CMAP = {HLB: "C024850", NXT: "C348210"}
TODAY = dt.date(2026, 12, 31)
PX = "2026-12-30"


@pytest.fixture
def log(monkeypatch):
    return K.Log(monkeypatch)


def raw(rc):
    with open(os.path.join(FIX, f"{rc}.xml"), "rb") as f:
        return f.read()


def edit(rc, *pairs):
    """그 원문의 글을 바꾼 bytes (old → new · 모두 바꿔요 · 바꿀 것이 없으면 시험이 틀린 것)."""
    s = raw(rc).decode("utf-8")
    for old, new in pairs:
        assert old in s, old
        s = s.replace(old, new)
    return s.encode("utf-8")


def text_of(rc, data=None):
    t, miss = F.issue_doc_main({f"{rc}.xml": data if data is not None else raw(rc)}, rc)
    assert miss is None
    return t


def small(dec, ex=None):
    sm = {"to": "2026-12-30", "since": "2026-12-15", "dec": dec, "seen": []}
    if ex is not None:
        sm["ex"] = ex
    return sm


def nodoc(*decs):
    """#316 의 표 다시 읽기가 남긴 상태: 그 결정마다 [코드, 접수번호, null, null, 'nodoc']."""
    return small([list(d) for d in decs], [[d[0], d[1], None, None, "nodoc"] for d in decs])


class Doc(SM.Dart):
    """tests/test_kr_bonus_small.py 의 가짜 DART 에 get_zip (document.xml) 을 더해요 — docs {접수번호: 원문 bytes 또는 {파일 이름: bytes}} ·
    said {접수번호: 원문 대신 오는 상태 (014 · 예외)} · down_after: 그만큼 받은 뒤 DART 가 멈춘 것처럼 (client.down)."""

    def __init__(self, docs=None, said=None, down_after=None, **kw):
        super().__init__(**kw)
        self.docs, self.said, self.down_after = dict(docs or {}), dict(said or {}), down_after

    def get_zip(self, ep, params):
        rc = params["rcept_no"]
        self.calls.append((ep, dict(params)))
        if self.down_after is not None and len([c for c in self.calls if c[0] == "document.xml"]) > self.down_after:
            self.down = "ConnectionError"
        if rc in self.said:
            self.status[self.said[rc]] += 1
            return None
        d = self.docs.get(rc)
        if d is None:
            self.status["예외"] += 1
            return None
        self.status["000"] += 1
        return dict(d) if isinstance(d, dict) else {f"{rc}.xml": d}

    def zips(self):
        return [p["rcept_no"] for ep, p in self.calls if ep == "document.xml"]


# ── 1. 두 진짜 원문 ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_two_real_filings_read_from_their_documents():
    """HLB이노베이션: 1주당 0.05주 · 새 주식 1,731,906 · 증자 전 34,645,068 · 기준일 2026-12-18 · 상장 2027-01-08 (τ 0.02%). 넥스틴 (정정 공시): 1주당
    0.1주 · 1,021,597 · 10,477,005 · 기준일 2027-01-04 · 상장 2027-01-27 (τ 2.5%) — 정정 표의 정정 전 날 '2026년 01월 04일' 이 아니라 고친 양식의 날.
    두 결정 모두 #316 의 확인을 지나요. 우선주 칸 (기타주식) 은 '-'."""
    hlb, why = F.parse_kr_bonus_doc(text_of(HLB_RC), HLB_RC)
    assert why is None and hlb == {"k": "bonus", "src": "doc", "rc": HLB_RC, "x": 0.05, "xp": 2, "r": 1.05, "n": 1731906.0, "b": 34645068.0,
                                   "dr": "2026-12-18", "dl": "2027-01-08"}
    nxt, why = F.parse_kr_bonus_doc(text_of(NXT_RC), NXT_RC)
    assert why is None and nxt == {"k": "bonus", "src": "doc", "rc": NXT_RC, "x": 0.1, "xp": 1, "r": 1.1, "n": 1021597.0, "b": 10477005.0,
                                   "dr": "2027-01-04", "dl": "2027-01-27"}
    tau = lambda p: 1 - (p["n"] / p["b"]) / p["x"]          # noqa: E731
    assert round(tau(hlb), 4) == 0.0002 and round(tau(nxt), 3) == 0.025
    assert F.kr_bonus_small_self(hlb) is None and F.kr_bonus_small_self(nxt) is None
    t = text_of(NXT_RC)
    assert "<CORRECTION>" in t and "2026년 01월 04일" in t                     # 고정 파일에 정정 표가 남아 있어요
    for rc in (HLB_RC, NXT_RC):
        assert F.parse_kr_bonus_doc(text_of(rc), rc, pref=True) == (None, "이 주식 (기타주식) 에 주는 신주가 없어요 ('-')")


def test_a_correction_filing_is_read_from_its_corrected_form_not_from_the_correction_table():
    """정정 공시의 맨 앞 정정 표 (<CORRECTION> · 항목 · 정정 전 · 정정 후) 는 읽지 않아요 — 고친 양식만. 넥스틴의 정정 표는 '4. 신주배정기준일 | 단순오기 |
    2026년 01월 04일 | 2027년 01월 04일'. 정정 사유 칸이 없는 정정 표 (항목 바로 뒤에 정정 전 값) 도 읽지 않아요: 그 표를 남기고 읽으면 같은 칸이 둘이고
    값이 달라 읽지 못해요 (짐작하지 않아요)."""
    fix = ('<CORRECTION><TABLE><TBODY><TR><TD>4. 신주배정기준일</TD><TD>2026년 12월 11일</TD><TD>2026년 12월 18일</TD></TR>'
           '<TR><TD>5. 1주당 신주배정 주식수</TD><TD>보통주식 (주)</TD><TD>0.04</TD><TD>기타주식 (주)</TD><TD>-</TD></TR></TBODY></TABLE></CORRECTION>')
    d = edit(HLB_RC, ('<BODY ATOCID="2">', '<BODY ATOCID="2">' + fix))
    p, why = F.parse_kr_bonus_doc(text_of(HLB_RC, d), HLB_RC)
    assert why is None and (p["x"], p["dr"]) == (0.05, "2026-12-18")
    kept = d.replace(b"CORRECTION>", b"KEPT>")
    p, why = F.parse_kr_bonus_doc(text_of(HLB_RC, kept), HLB_RC)
    assert p is None and "칸이 2개인데 값이 달라요" in why
    p, why = F.parse_kr_bonus_doc(text_of(NXT_RC), NXT_RC)
    assert why is None and p["dr"] == "2027-01-04"


# ── 2. 매일 단계 그대로 ──────────────────────────────────────────────────────────────────────────────────────────────

class _Reply:
    def __init__(self, content, j=None):
        self.content, self._j, self.status_code = content, j, 200

    def json(self):
        if self._j is None:
            raise ValueError("not json")
        return self._j


def dart_http(monkeypatch, docs):
    """진짜 DartClient 의 HTTP 만 가짜로 (fetch_data.requests.get): 표 (fricDecsn · pifricDecsn) · 공시 목록은 늘 013 · document.xml 은 docs 의 원문을
    zip 으로 (DartClient.get_zip 이 그대로 풀어요) · 없으면 014. 부른 것을 [(끝점, 인자 · 열쇠 없이)] 로 남겨요."""
    calls = []

    def get(url, params=None, timeout=None):
        ep = url.rsplit("/", 1)[-1]
        calls.append((ep, {k: v for k, v in (params or {}).items() if k != "crtfc_key"}))
        if ep == "document.xml":
            d = docs.get(params["rcept_no"])
            if d is None:
                return _Reply(json.dumps({"status": "014", "message": "파일이 존재하지 않습니다."}).encode(), {"status": "014"})
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr(f"{params['rcept_no']}.xml", d)
            return _Reply(buf.getvalue())
        return _Reply(b"{}", {"status": "013", "message": "조회된 데이타가 없습니다."})
    monkeypatch.setattr(F.requests, "get", get)
    return calls


def real_client(tmp_path):
    cl = F.DartClient("test-key-not-real", today=TODAY, path=str(tmp_path / "dart_cache.json"))
    cl.started_empty = False                     # 보관본이 있는 매일 실행처럼 (빈 보관본이면 kr_splits_fields 가 DART 를 부르지 않아요)
    return cl


def test_the_daily_fields_read_both_filings_from_their_documents_and_the_next_run_keeps_them(log, monkeypatch, tmp_path):
    """kr_splits_fields (매일 단계): 표 다시 읽기 (#316) 가 두 결정 모두 표에 없다고 ('nodoc') → 같은 실행에 원문 (그 결정의 접수번호 그대로 · 결정마다
    1회) → ex [코드, 접수번호, x, 권리락 날, 'doc'] (권리락 날은 휴장일 표: 12-18 의 앞 거래일 12-17 · 2027-01-04 의 앞 거래일 12-30 — 12-31 · 01-01 은
    휴장) · 호출은 splitsKr.bonus.calls 에 · 수는 small 에 (xDocAsk 2 · xDoc 2) · 크게 남겨요 (원문은 표의 대신이에요). 다음 실행은 표도 원문도 다시 읽지
    않아요. NaN 없이."""
    calls = dart_http(monkeypatch, {HLB_RC: raw(HLB_RC), NXT_RC: raw(NXT_RC)})
    prev = {"splitsKr": {"bonus": {"small": small([HLB_DEC, NXT_DEC])}}}
    kr = K.kr_rows(HLB, NXT)
    _rows, info = F.kr_splits_fields(prev, kr, [], real_client(tmp_path), TODAY, seed=[], cmap=CMAP, px_date=PX, bseed=[],
                                     bsmall=F.kr_prev_bonus_small(prev))
    sm = info["bonus"]["small"]
    assert sm["dec"] == [HLB_DEC, NXT_DEC]
    assert sm["ex"] == [[HLB, HLB_RC, 0.05, "2026-12-17", "doc"], [NXT, NXT_RC, 0.1, "2026-12-30", "doc"]]
    assert [p["rcept_no"] for ep, p in calls if ep == "document.xml"] == [HLB_RC, NXT_RC]
    assert sorted(ep for ep, _p in calls if ep.endswith("Decsn.json")) == ["fricDecsn.json"] * 2 + ["pifricDecsn.json"] * 2
    assert sm["xNo"] == 2 and sm["xDocAsk"] == 2 and sm["xDoc"] == 2 and info["bonus"]["calls"] == len(calls)
    assert log.has("!!", "공시 원문", "DART 의 표에 결정이 없던 2", "원문에서 x 를 적음 2", "024850 1주당 0.05주 (새 주식 1,731,906 ÷ 증자 전 34,645,068",
                   "348210 1주당 0.1주 (새 주식 1,021,597 ÷ 증자 전 10,477,005", "자기주식 몫 τ 2.49%")
    assert log.has("한국 무상증자 (작은 · 기다리는 사건)", "둘 다 있는 것 2", "024850 권리락 2026-12-17 1주당 0.05주 (공시 원문) 상장 2027-01-08")
    assert json.loads(json.dumps(info, allow_nan=False)) == info
    nxt = {"splitsKr": {"bonus": info["bonus"]}}
    calls2 = dart_http(monkeypatch, {HLB_RC: raw(HLB_RC), NXT_RC: raw(NXT_RC)})
    _rows, info2 = F.kr_splits_fields(nxt, kr, [], real_client(tmp_path), TODAY + dt.timedelta(days=1), seed=[], cmap=CMAP, px_date=PX, bseed=[],
                                      bsmall=F.kr_prev_bonus_small(nxt))
    assert info2["bonus"]["small"]["ex"] == sm["ex"] and [ep for ep, _p in calls2 if ep != "list.json"] == []
    # 2.0: 권리락 전에 산 보유 종목에 줄 (새 주식 5주 · 10주) · 권리락 날이나 뒤에 산 것은 없어요
    data = {"pxDate": PX, "splits": [], "splitsKr": {"rows": [], "hold": [], "nofile": [], "bonus": {**info["bonus"], "on": True}}}
    got = BW.run("const data = " + json.dumps(data, ensure_ascii=False) + """;
      W.setSdivWait(data);
      out = { hlb: ['2026-12-01', '2026-12-16', '2026-12-17'].map((d) => waits(at('024850', 100, d), '024850', row('024850'))),
              nxt: ['2026-12-01', '2026-12-29', '2026-12-30'].map((d) => waits(at('348210', 100, d), '348210', row('348210'))) };
    """)
    assert got["hlb"] == [[["bonus", "2026-12-17", 0.05, 5]], [["bonus", "2026-12-17", 0.05, 5]], []]
    assert got["nxt"] == [[["bonus", "2026-12-30", 0.1, 10]], [["bonus", "2026-12-30", 0.1, 10]], []]


def test_the_document_step_reads_only_what_the_table_did_not_have(log):
    """표에서 읽은 결정 (x 가 있는 네 칸) · 'tau' · 'unread' (표부터 다시) 는 원문을 읽지 않아요 — 'nodoc' (다섯 칸이든 예전 네 칸의 null 이든) 만.
    원문은 적어 둔 결정이 말하는 그 공시만 (접수번호 그대로)."""
    dec = [HLB_DEC, NXT_DEC, ["111110", "20261201000100", "2026-12-18", "2027-01-08"], ["222220", "20261202000200", "2026-12-24", "2027-01-15"]]
    ex = [[HLB, HLB_RC, None, None], [NXT, NXT_RC, None, "2026-12-30", "nodoc"], ["111110", "20261201000100", 0.05, None],
          ["222220", "20261202000200", None, None, "unread"]]
    cl = Doc(docs={HLB_RC: raw(HLB_RC), NXT_RC: raw(NXT_RC)})
    used, st2, n = F.kr_bonus_small_doc_fill(cl, small(dec, ex), 100)
    assert used == 2 and cl.zips() == [HLB_RC, NXT_RC] and n["xDoc"] == 2
    assert st2["ex"] == [[HLB, HLB_RC, 0.05, None, "doc"], [NXT, NXT_RC, 0.1, "2026-12-30", "doc"], ex[2], ex[3]]
    for e in (ex[2], ex[3]):
        cl = Doc(docs={HLB_RC: raw(HLB_RC)})
        assert F.kr_bonus_small_doc_fill(cl, small(dec[2:], [e]), 100) == (0, small(dec[2:], [e]), {}) and cl.calls == []


# ── 3. 원문에서도 읽지 못함 ───────────────────────────────────────────────────────────────────────────────────────────

def test_a_document_without_the_ratio_or_with_cells_that_disagree_gets_no_ratio_and_is_not_asked_again(log):
    """원문의 '5. 1주당 신주배정 주식수' 칸이 빔 · 양식의 표시 칸 (AUNITVALUE) 이 글과 다름 · 유무상증자결정 원문 · zip 에 본 파일 ('{접수번호}.xml') 이
    없음 → x null · 'docno' (크게 · 다음 실행은 표도 원문도 다시 묻지 않아요)."""
    cases = {
        "ratio": edit(HLB_RC, ('ACODE="NEW_ASN_CST">0.05<', 'ACODE="NEW_ASN_CST"><')),
        "unit": edit(HLB_RC, ('AUNITVALUE="20261218"', 'AUNITVALUE="20261219"')),
        "form": edit(HLB_RC, ("주요사항보고서(무상증자결정)</DOCUMENT-NAME>", "주요사항보고서(유무상증자결정)</DOCUMENT-NAME>")),
        "nofile": {"attach_1.xml": raw(HLB_RC)},
    }
    want = {"ratio": "'1주당 신주배정 주식수' 칸이 없어요", "unit": "양식의 칸 ALL_BS_DT (20261219", "form": "무상증자결정 원문이 아니에요",
            "nofile": "zip 에 본 파일(20261203000107.xml)이 없어요"}
    for k, d in cases.items():
        log.lines.clear()
        cl = Doc(docs={HLB_RC: d})
        used, st2, n = F.kr_bonus_small_doc_fill(cl, nodoc(HLB_DEC), 100)
        assert used == 1 and st2["ex"] == [[HLB, HLB_RC, None, None, "docno"]] and n["xDocNo"] == 1, k
        assert log.has("!!", "원문에서도 결정을 읽지 못함 1", "다시 묻지 않아요", f"024850 ({HLB_RC} · {want[k]}"), (k, log.lines)
        cl2 = Doc(docs={HLB_RC: raw(HLB_RC)})
        assert F.kr_bonus_small_doc_fill(cl2, st2, 100)[0] == 0 and F.kr_bonus_small_x_fill(cl2, CMAP, st2, 100)[0] == 0 and cl2.calls == [], k


# ── 4. 날이 다름 ──────────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_record_or_listing_date_that_disagrees_gets_no_ratio(log):
    """적어 둔 결정의 신주배정기준일 · 상장예정일 중 하나라도 원문과 다르면 x null · 'docdate' (크게 · 다시 묻지 않아요 — 다른 결정일 수 있어요 · 정정은
    새 접수번호라 공시 찾기가 새 결정으로 적어요)."""
    for dec in ([HLB, HLB_RC, "2026-12-21", "2027-01-08"], [HLB, HLB_RC, "2026-12-18", "2027-01-11"]):
        log.lines.clear()
        cl = Doc(docs={HLB_RC: raw(HLB_RC)})
        used, st2, n = F.kr_bonus_small_doc_fill(cl, nodoc(dec), 100)
        assert used == 1 and st2["ex"] == [[HLB, HLB_RC, None, None, "docdate"]] and n["xDocDate"] == 1
        assert log.has("!!", "원문의 두 날이 적어 둔 결정과 달라 x 를 적지 않음 1", f"원문 기준일 2026-12-18 · 상장 2027-01-08 ≠ 적어 둔 기준일 {dec[2]} · 상장 {dec[3]}")
        cl2 = Doc(docs={HLB_RC: raw(HLB_RC)})
        assert F.kr_bonus_small_doc_fill(cl2, st2, 100)[0] == 0 and cl2.calls == []


# ── 5. #316 과 같은 확인 ──────────────────────────────────────────────────────────────────────────────────────────────

def test_the_filing_check_holds_a_treasury_share_over_five_percent_and_numbers_that_disagree(log):
    """원문의 수만으로 상장 뒤 줄이 스스로 실리지 않을 것을 알면 (kr_bonus_small_self): 새 주식 1,600,000 (τ 7.6% > 5%) → 'tau' · 새 주식이 x 몫보다
    많음 (τ < 0) → 'tau' · 1주당 0.01주 (m ≤ 1.015) → 'diff'. 모두 x null (줄 없음 · 크게)."""
    cases = {"tau": (edit(HLB_RC, ("1,731,906", "1,600,000")), "tau", "자기주식 몫 τ 7.6% (> 5%)"),
             "neg": (edit(HLB_RC, ("1,731,906", "1,800,000")), "tau", "(0 보다 작아요)"),
             "diff": (edit(HLB_RC, (">0.05<", ">0.01<"), ("1,731,906", "346,450")), "diff", "")}
    for k, (d, why, words) in cases.items():
        log.lines.clear()
        used, st2, n = F.kr_bonus_small_doc_fill(Doc(docs={HLB_RC: d}), nodoc(HLB_DEC), 100)
        assert used == 1 and st2["ex"] == [[HLB, HLB_RC, None, None, why]] and n["xDocTau"] == 1, k
        assert log.has("!!", "원문의 수로 보아 상장 뒤 줄이 자동으로 실리지 않아 x 를 적지 않음 1", f"024850 ({HLB_RC} · {why}: ", words), (k, log.lines)


# ── 6. 받지 못한 원문 ─────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_document_that_could_not_be_fetched_is_tried_again_next_run(log):
    """연결 실패 · DART 가 원문을 주지 않음 (014) · 빈 zip · 글자로 바꾸지 못한 본 파일 → x null · 'unread' (크게). 다음 실행: 표 다시 읽기가 'unread' 를
    다시 묻고 (#316 · 표에 없으면 'nodoc') → 원문을 다시 받아요 → 'doc'."""
    cases = {"net": Doc(), "014": Doc(said={HLB_RC: "014"}), "empty": Doc(docs={HLB_RC: {}}), "bytes": Doc(docs={HLB_RC: b"\xff\xfe\x00\x00" * 4})}
    want = {"net": "원문 조회 실패 (예외)", "014": "DART 가 원문을 주지 않음 (014)", "empty": "받은 zip 이 비었어요", "bytes": "본 파일이 비었거나 글자로 바꾸지 못했어요"}
    for k, cl in cases.items():
        log.lines.clear()
        used, st2, n = F.kr_bonus_small_doc_fill(cl, nodoc(HLB_DEC), 100)
        assert used == 1 and st2["ex"] == [[HLB, HLB_RC, None, None, "unread"]] and n["xDocUnread"] == 1, k
        assert log.has("!!", "원문을 받지 못함 1", "다음 실행에 표부터 다시", f"024850 ({HLB_RC} · {want[k]}"), (k, log.lines)
        cl2 = Doc(docs={HLB_RC: raw(HLB_RC)})
        used, st3, n = F.kr_bonus_small_x_fill(cl2, CMAP, st2, 100)
        assert used == 2 and st3["ex"] == [[HLB, HLB_RC, None, None, "nodoc"]], k
        used, st4, n = F.kr_bonus_small_doc_fill(cl2, st3, 100 - used)
        assert used == 1 and st4["ex"] == [[HLB, HLB_RC, 0.05, None, "doc"]] and cl2.zips() == [HLB_RC], k


def test_a_reader_error_or_a_stop_mid_run_writes_nothing_wrong(log, monkeypatch):
    """원문 해석이 예외를 내면 'unread' (실행은 이어요 · 크게) · 받는 중 DART 가 멈추면 (client.down) 그 결정은 'unread' 로 · 나머지는 'nodoc' 그대로
    다음 실행에 (멈춤을 크게)."""
    def boom(*_a, **_k):
        raise KeyError("x")
    monkeypatch.setattr(F, "parse_kr_bonus_doc", boom)
    used, st2, n = F.kr_bonus_small_doc_fill(Doc(docs={HLB_RC: raw(HLB_RC)}), nodoc(HLB_DEC), 100)
    assert used == 1 and st2["ex"] == [[HLB, HLB_RC, None, None, "unread"]] and log.has("!!", "해석 오류 (KeyError)")
    monkeypatch.undo()
    K.Log(monkeypatch)
    cl = Doc(said={HLB_RC: "예외"}, down_after=0, docs={NXT_RC: raw(NXT_RC)})
    used, st2, n = F.kr_bonus_small_doc_fill(cl, nodoc(HLB_DEC, NXT_DEC), 100)
    assert used == 1 and cl.zips() == [HLB_RC] and n["note"] == "stop"
    assert st2["ex"] == [[HLB, HLB_RC, None, None, "unread"], [NXT, NXT_RC, None, None, "nodoc"]]


# ── 7. 한도 ───────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_at_most_six_documents_a_run_inside_the_bonus_limit_and_the_clock(log):
    """결정 9개가 표에 없으면: 이 실행에 6건 (KR_BONUS_SMALL_DOC_MAX) · 남은 3 은 'nodoc' 그대로 다음 실행에 (크게) · 다음 실행에 나머지 3. 무상증자 한도
    (cap: 공시 찾기 · 표 다시 읽기가 쓴 다음) · 시간 상한 (같은 시계) · 이미 멈춘 DART 에서 멈춰요."""
    many = [[f"{i}{i}{i}{i}{i}0", f"2026120300{i:04d}", "2026-12-18", "2027-01-08"] for i in range(1, 10)]
    docs = {d[1]: raw(HLB_RC) for d in many}
    cl = Doc(docs=docs)
    used, st2, n = F.kr_bonus_small_doc_fill(cl, nodoc(*many), 100)
    assert F.KR_BONUS_SMALL_DOC_MAX == 6 and used == len(cl.zips()) == 6 and n["xDoc"] == 6 and n["note"] == "max"
    assert [F.kr_bonus_small_ex_why(e) for e in st2["ex"]].count("nodoc") == 3 and log.has("!!", "다음 실행에 3", "멈춤: 실행당 6건")
    cl = Doc(docs=docs)
    used, st3, n = F.kr_bonus_small_doc_fill(cl, st2, 100)
    assert used == 3 and n["xDoc"] == 3 and all(e[2] == 0.05 and e[4] == "doc" for e in st3["ex"]) and not n["note"]
    cl = Doc(docs=docs)
    used, st2, n = F.kr_bonus_small_doc_fill(cl, nodoc(*many), 2)
    assert used == 2 and n["note"] == "limit" and log.has("멈춤: 이 실행의 한도 2회")
    cl = Doc(docs=docs)
    assert F.kr_bonus_small_doc_fill(cl, nodoc(*many), 0)[0] == 0 and cl.calls == []
    ticks = iter(range(0, 10 ** 6, 400))
    used, st2, n = F.kr_bonus_small_doc_fill(Doc(docs=docs), nodoc(*many), 100, clock=lambda: next(ticks), max_sec=600)
    assert used == 1 and n["note"] == "time"
    cl = Doc(docs=docs)
    cl.down = "ConnectionError"
    used, st2, n = F.kr_bonus_small_doc_fill(cl, nodoc(*many), 100)
    assert used == 0 and cl.calls == [] and n["note"] == "stop" and log.has("멈춤: DART 가 이 실행 중 멈췄어요")


def test_the_daily_fields_give_the_document_step_what_the_table_left_of_the_limit(log, monkeypatch, tmp_path):
    """kr_splits_fields: 원문 읽기는 이 실행의 무상증자 한도 안 (공시 찾기 · 표 다시 읽기가 쓴 다음) — 한도가 표 다시 읽기만큼이면 원문은 다음 실행에
    ('nodoc' 그대로 · 크게)."""
    calls = dart_http(monkeypatch, {HLB_RC: raw(HLB_RC)})
    prev = {"splitsKr": {"bonus": {"small": small([HLB_DEC])}}}
    cl = real_client(tmp_path)
    # 한도 3: 공시 찾기 (list.json 1회) · 표 다시 읽기 (2회) 가 다 써요
    _rows, info = F.kr_splits_fields(prev, K.kr_rows(HLB), [], cl, TODAY, seed=[], cmap=CMAP, px_date=PX, bseed=[], bonus_per_run=3,
                                     bsmall=F.kr_prev_bonus_small(prev))
    assert [ep for ep, _p in calls] == ["list.json", "fricDecsn.json", "pifricDecsn.json"]
    assert info["bonus"]["small"]["ex"] == [[HLB, HLB_RC, None, "2026-12-17", "nodoc"]] and log.has("!!", "공시 원문", "다음 실행에 1: 024850", "멈춤: 이 실행의 한도")


# ── 8. 한 번 읽은 원문 ────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_document_read_once_is_not_read_again(log):
    """읽은 판정 ('doc' · 'docno' · 'docdate' · 'tau') 은 ex 에 남아요 — 다음 실행은 표도 원문도 다시 묻지 않아요 (원문은 바뀌지 않아요)."""
    cl = Doc(docs={HLB_RC: raw(HLB_RC), NXT_RC: raw(NXT_RC)})
    _u, st2, _n = F.kr_bonus_small_doc_fill(cl, nodoc(HLB_DEC, NXT_DEC), 100)
    for _ in range(2):
        cl2 = Doc(docs={HLB_RC: raw(HLB_RC), NXT_RC: raw(NXT_RC)})
        assert F.kr_bonus_small_x_fill(cl2, CMAP, st2, 100)[0] == 0 and F.kr_bonus_small_doc_fill(cl2, st2, 100) == (0, st2, {}) and cl2.calls == []
        st2 = F.kr_bonus_small_ex(F.kr_prev_bonus_small({"splitsKr": {"bonus": {"small": F.kr_bonus_small_out(st2, {}, TODAY)}}}), F.load_market_holidays(), set())
    assert st2["ex"] == [[HLB, HLB_RC, 0.05, "2026-12-17", "doc"], [NXT, NXT_RC, 0.1, "2026-12-30", "doc"]]


# ── 9. ex 칸의 모양 ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_doc_marker_is_read_the_same_by_the_pipeline_and_by_2_0():
    """파이프라인 (kr_bonus_small_ex_ok): x 가 있는 다섯 칸은 'doc' 만 · 'docno' · 'docdate' 는 x 가 null 인 칸만. 2.0 (sdivwait.js okBonusEx): 같은
    모양 — 'doc' 은 줄 (네 칸처럼) · 'docno' · 'docdate' 는 줄 없음 (x 가 없다고 콘솔에) · 틀린 칸은 읽을 수 없는 칸."""
    A, RC = "2026-12-29", "20261201000100"
    good = [["123450", RC, 0.05, A, "doc"], ["123450", RC, None, A, "docno"], ["123450", RC, None, A, "docdate"], ["123450", RC, 0.05, None, "doc"]]
    bad = [["123450", RC, None, A, "doc"], ["123450", RC, 0.05, A, "nodoc"], ["123450", RC, 0.05, A, "docno"], ["123450", RC, 0.05, A, 1],
           ["123450", RC, None, A, ["docno"]]]
    assert all(F.kr_bonus_small_ex_ok(e) for e in good) and not any(F.kr_bonus_small_ex_ok(e) for e in bad)
    got = BW.run("""
      const d = at(T, 100);
      const cases = { doc: [T, RC, 0.05, A, 'doc'], docno: [T, RC, null, A, 'docno'], docdate: [T, RC, null, A, 'docdate'],
                      nullDoc: [T, RC, null, A, 'doc'], xNodoc: [T, RC, 0.05, A, 'nodoc'], xDocno: [T, RC, 0.05, A, 'docno'] };
      out = {};
      for (const [k, e] of Object.entries(cases)) {
        WARN.length = 0;
        W.setSdivWait(fileOf([bdec(T)], [e]));
        out[k] = { w: waits(d, T, row(T)), l: lines(d, T, row(T)), warn: WARN.join(' | ') };
      }
    """)
    assert got["doc"]["w"] == [["bonus", BW.A, 0.05, 5]] and got["doc"]["l"] == [BW.fill("12월 29일", "0.05")] and got["doc"]["warn"] == ""
    for k in ("docno", "docdate"):
        assert got[k]["w"] == [] and "without the filing's ratio (123450)" in got[k]["warn"] and "cannot be read" not in got[k]["warn"], k
    for k in ("nullDoc", "xNodoc", "xDocno"):
        assert got[k]["w"] == [] and "cannot be read" in got[k]["warn"], k


# ── 10. 상장 뒤: DART 의 표에 아직 결정이 없으면 원문의 수로 같은 세 확인 ─────────────────────────────────────────────────
# 2.0 의 줄 「새 주식은 상장되면 주식 수에 넣을게요」 는 상장 뒤 그 줄 (splits · bonus 영수증) 이 실려야 참이에요. 상장 뒤 확인 (kr_bonus_dart) 은 예전에
# DART 의 표만 읽어서, 표에 그 결정이 아직 없으면 ('unread') 줄을 거절했어요. 이제 상장 전에 원문에서 x 를 읽은 후보 (ex 'doc') 는 그 공시의 원문을 한 번
# 더 읽어 그 수로 세 확인 (그대로) 을 해요 — 다음 일별 시세는 이 파일의 고정 값 (HLB이노베이션의 진짜 시세가 아니에요 · 공시의 수에 맞춘 값).

HLB_CORP = CMAP[HLB]
A_HLB, DL_HLB = "2026-12-17", "2027-01-08"
LIST_DAY, LIST_PX = dt.date(2027, 1, 8), "2027-01-08"


def daum_of(a, b, n, before, base, listed, until):
    """다음 일별 시세 (고정 값 · 2026-10-01 ~ until 평일 · 12-25 · 12-31 · 01-01 휴장): 권리락 날 a 앞날 종가 before · 그날 기준가 base (뒤로는 base) ·
    상장주식수는 증자 전 b → 상장일 listed 부터 + 새 주식 n (원문의 수 그대로)."""
    off = {"2026-12-25", "2026-12-31", "2027-01-01"}
    d, rows = dt.date(2026, 10, 1), []
    while d.isoformat() <= until:
        s = d.isoformat()
        if d.weekday() < 5 and s not in off:
            px = before if s < a else base
            rows.append({"date": f"{s} 00:00:00", "tradePrice": px, "prevClosingPrice": base if s == a else px, "changePrice": 0.0,
                         "listedSharesCount": b + (n if s >= listed else 0)})
        d += dt.timedelta(days=1)
    return {"data": rows[::-1]}


def hlb_daum(before=10500.0, base=10000.0):
    """HLB이노베이션 (권리락 12-17 · 상장 01-08 · 증자 전 34,645,068 · 새 주식 1,731,906 · m 1.04999)."""
    return daum_of(A_HLB, 34645068, 1731906, before, base, DL_HLB, LIST_PX)


NXT_CORP = CMAP[NXT]
A_NXT, DL_NXT = "2026-12-30", "2027-01-27"


def nxt_daum(before=11000.0, base=10023.0):
    """넥스틴 (권리락 12-30 · 상장 01-27 · 증자 전 10,477,005 · 새 주식 1,021,597 · m 1.09751)."""
    return daum_of(A_NXT, 10477005, 1021597, before, base, DL_NXT, DL_NXT)


def dart_after(filings, table=None, docs=None, said=None):
    """상장 뒤 실행의 가짜 DART: 회사별 공시 목록 (B001 · 최종 정정본) filings {기업코드: [줄]} — 그 창 (접수일) 안의 것만 (없으면 013) · 표 (fricDecsn)
    는 table {기업코드: 답} (없으면 013 = 표에 없음) · 원문 docs (없으면 두 진짜 원문)."""
    cl = Doc(docs={HLB_RC: raw(HLB_RC), NXT_RC: raw(NXT_RC)} if docs is None else docs, said=said,
             corp={k: {"fricDecsn.json": v} for k, v in (table or {}).items()})
    cl.meta["corpMap"] = {**SM.CMAP, **CMAP}
    base = cl.get

    def get(ep, params):
        if ep == "list.json" and params.get("corp_code") in filings:
            cl.calls.append((ep, dict(params)))
            got = [r for r in filings[params["corp_code"]] if params["bgn_de"] <= r["rcept_no"][:8] <= params["end_de"]]
            return cl._ret({"status": "000", "total_page": 1, "list": got} if got else None)
        if ep == "fricDecsn.json" and params.get("corp_code") not in cl.corp:
            cl.calls.append((ep, dict(params)))
            return cl._ret(None)
        return base(ep, params)
    cl.get = get
    return cl


def hlb_dart(table=None, listing=True, extra=(), docs=None, said=None):
    """HLB 의 공시 목록에 그 무상증자결정 (listing) 과 extra · 표는 table (없으면 013)."""
    rows = ([SM.filing(HLB_RC, HLB_CORP, "주요사항보고서(무상증자결정)")] if listing else []) + list(extra)
    return dart_after({HLB_CORP: rows}, table={HLB_CORP: table} if table is not None else None, docs=docs, said=said)


def step(prev, today, px, client, daum_js=None):
    sp = {"splits": [], "splitsFrom": F.SPLITS_FROM}
    return F.kr_splits_step(dict(sp), prev, K.kr_rows(HLB, cap=30.0), client, today, [], px_date=px, daum=lambda c, n: (daum_js or hlb_daum()) if c == HLB else 1 / 0,
                            bonus=True, bseed=[], oseed=[], sdseed=[])


def before_listing():
    """12-31 (#316 의 시험 실행 그대로): 표 다시 읽기가 'nodoc' 로 남긴 HLB 결정 → 원문 → ex [HLB, 접수번호, 0.05, 12-17, 'doc']."""
    cl = hlb_dart(listing=False)
    out = step({"pxDate": PX, "splitsKr": {"bonus": {"small": nodoc(HLB_DEC)}}}, TODAY, PX, cl)
    assert out["splitsKr"]["bonus"]["small"]["ex"] == [[HLB, HLB_RC, 0.05, A_HLB, "doc"]] and cl.zips() == [HLB_RC]
    return {"pxDate": PX, "splits": out["splits"], "splitsKr": out["splitsKr"]}


def app(cases):
    """2.0: {이름: data.json} → {이름: [12-01 에 산 100주의 기다리는 줄 [kind, date, x, n], 세어진 주식 수]}."""
    return BW.run("const cases = " + json.dumps(cases, ensure_ascii=False) + """;
      out = {};
      for (const [k, data] of Object.entries(cases)) {
        W.setSdivWait(data, { quiet: true }); Sp.setNofile(data, { quiet: true });
        const pub = appView({ v: 2, decks: [at('024850', 100)] }, data, TODAY).decks[0];
        out[k] = [waits(pub, '024850', row('024850')), (H.heldUnits(pub).get('024850') || 0) / UNIT];
      }
    """)


def test_after_listing_with_the_table_still_empty_the_document_confirms_the_row_and_the_holding_is_counted(log):
    """두 실행 (매일 단계 그대로 · kr_splits_step): 12-31 원문에서 x → 2027-01-08 (상장일) 다음 일별 시세로 후보 → DART 의 표에 그 결정이 아직 없어요 (013) →
    같은 공시의 원문을 한 번 더 읽어 그 수로 세 확인 (날짜 · 수 · 기준가 · 상장일 주식 수 · τ · 관문의 영수증 확인 · 스위치 그대로) → 새 줄 ×1.05 · 영수증
    (접수번호 · fric · 원문의 x · 기준일) 이 관문의 세 확인과 '주식 분할 목록' 의 정확한 배율 · '한국 주식 분할' 줄 (PASS) 을 지나요 · 크게 남겨요 (접수번호와
    함께) · ex 는 버려요. 2.0: 12-01 에 산 100주 — 상장 전에는 줄 (5주) · 100주, 상장 뒤에는 줄 없음 · 105주."""
    prev = before_listing()
    cl = hlb_dart()
    out = step(prev, LIST_DAY, LIST_PX, cl)
    sk = out["splitsKr"]
    b = sk["bonus"]
    assert b["new"] == [[HLB, A_HLB, 1.05]] and [HLB, A_HLB, 1.05] in out["splits"] and b["held"] == [] and b["out"] == []
    rec = [x for x in sk["rows"] if x[0] == HLB]
    assert len(rec) == 1 and rec[0][:6] == [HLB, A_HLB, 1.05, "bonus", HLB_RC, "fric"]
    assert rec[0][6]["x"] == 0.05 and rec[0][6]["dr"] == "2026-12-18" and rec[0][6]["dl"] == DL_HLB and rec[0][6]["m"] == round(1 + 1731906 / 34645068, 6)
    assert V.kr_bonus_receipt_ok(rec[0]) and V.kr_split_receipt_ok(rec[0]) and F.kr_bonus_rc_pass(rec[0])
    data = {"pxDate": LIST_PX, "splits": out["splits"], "splitsKr": sk}
    assert V.kr_bonus_exact(data) == {(HLB, A_HLB): 1.05}
    rep = V.Report()
    V.check_kr_splits(rep, data, LIST_DAY)
    row = [r for r in rep.rows if r[0] == V.KR_SPLITS_ROW][0]
    assert row[3] == "PASS", row
    # 이 후보의 호출 (권리락 200일 앞 ~ 오늘): 공시 목록 · 표 · 원문 1회씩 (그 밖의 호출은 공시 찾기 · 분할 시드의 024850 2026-05-04 병합 확인)
    mine = [ep for ep, p in cl.calls if p.get("rcept_no") or (p.get("corp_code") == HLB_CORP and p.get("bgn_de") == "20260531")]
    assert mine == ["list.json", "fricDecsn.json", "document.xml"]
    assert cl.zips() == [HLB_RC] and b["calls"] + sk["calls"] == sum(cl.status.values()) and b["calls"] <= b["cap"]     # 원문도 무상증자 한도에서 세요
    assert "ex" not in b["small"] and b["small"]["dec"] == [] and "_smallWait" not in b
    assert log.has("!!", "상장 뒤 · 공시 원문", "DART 의 표에 결정이 없어 공시 원문의 수로 세 확인 1 → 맞음 1 (새 줄 1", HLB_RC, "새 줄 · ×1.05",
                   "새 주식 1,731,906 ÷ 증자 전 34,645,068", "원문 읽음 1")
    v = [e["d"] for k, e in cl.entries.items() if "|krbonus|v1|" in k]
    assert len(v) == 1 and v[0]["v"] == "ok" and v[0]["src"] == "doc" and v[0]["rc"] == HLB_RC
    assert json.loads(json.dumps(out["splitsKr"], allow_nan=False)) == out["splitsKr"]
    got = app({"before": prev, "after": data})
    assert got == {"before": [[["bonus", A_HLB, 0.05, 5]], 100], "after": [[], 105]}


def test_after_listing_a_price_that_does_not_match_the_document_is_refused_as_today(log):
    """같은 두 실행인데 권리락 날 기준가가 원문의 배율과 1% 넘게 달라요 (앞날 종가 10,650 ÷ 기준가 10,000 = 1.065 · m 1.04999) → 'px' 로 싣지 않아요
    (표의 결정이 맞지 않을 때와 같은 부호 · out · 줄 없음) · ex 는 버려요 (2.0 의 줄도 없어요 · 주식 수 100 그대로). 크게 (접수번호 · 'px')."""
    prev = before_listing()
    cl = hlb_dart()
    out = step(prev, LIST_DAY, LIST_PX, cl, hlb_daum(before=10650.0))
    b = out["splitsKr"]["bonus"]
    assert b["new"] == [] and [x for x in out["splits"] if x[0] == HLB] == [] and [HLB, A_HLB, "px", DL_HLB] in b["out"]
    assert not [x for x in out["splitsKr"]["rows"] if x[0] == HLB] and cl.zips() == [HLB_RC]
    assert "ex" not in b["small"]
    assert log.has("!!", "상장 뒤 · 공시 원문", "세 확인 1 → 맞음 0", "맞지 않아 싣지 않음 1", HLB_RC, "'px'")
    v = [e["d"] for k, e in cl.entries.items() if "|krbonus|v1|" in k]
    assert v == [{"v": "no", "code": "px", "note": v[0]["note"]}] and "공시 원문과 다름 (px" in v[0]["note"]
    data = {"pxDate": LIST_PX, "splits": out["splits"], "splitsKr": out["splitsKr"]}
    assert app({"after": data}) == {"after": [[], 100]}


def cand_of(daum_js=None):
    seq = [(r["date"][:10], r["tradePrice"], r["prevClosingPrice"], r["listedSharesCount"]) for r in (daum_js or hlb_daum())["data"]][::-1]
    c = F.kr_bonus_small_at(HLB, seq, A_HLB, (daum_js or {}).get("dl") or DL_HLB, HLB_RC, "daum")
    assert c is not None
    return c


def fields(cl, cands, ex, doc_left=None, today=LIST_DAY, per_run=100):
    return F._kr_bonus_fields(cands, [], cl, CMAP, today, True, per_run, 0, {HLB: today.isoformat()}, lambda x: f"{x[0]} {x[1]}", "2026-01-01",
                              small_ex=ex, doc_left=doc_left)


def test_a_doc_entry_for_another_receipt_or_other_dates_is_not_used(log):
    """원문의 수를 쓰는 것은 ex 의 종목 · 접수번호 · 권리락 날이 후보와 같고, 원문의 기준일 · 상장일이 후보의 날과 맞을 때만 — 아니면 예전 그대로 (표의 판정
    'unread' · 줄 없음): 다른 접수번호의 ex (원문을 읽지 않아요) · 권리락 날이 다른 ex (읽지 않아요 · 크게) · 상장일이 원문과 다른 후보 (01-11 · 읽었지만
    쓰지 않아요 · 크게) · 1주당 수가 다른 ex (쓰지 않아요). 공시 목록에 그 접수번호의 무상증자결정이 없거나 (정정 · 다른 공시) · 철회됐거나 · 표의 답에 그
    접수번호가 있으면 (그 칸이 '-' 여도) 쓰지 않아요."""
    c = cand_of()
    doc = [HLB, HLB_RC, 0.05, A_HLB, "doc"]

    def one(ex, cl=None, cand=None, today=LIST_DAY):
        cl = cl or hlb_dart()
        _u, new, _r, info, _c = fields(cl, [dict(cand or c)], ex, today=today)
        return cl, new, info
    cl, new, info = one([doc])
    assert new == [[HLB, A_HLB, 1.05]] and cl.zips() == [HLB_RC]                     # 같은 것이면 써요 (아래의 비교)
    cl, new, info = one([[HLB, "20261203000999", 0.05, A_HLB, "doc"]])
    assert new == [] and info["out"] == [[HLB, A_HLB, "unread", DL_HLB]] and cl.zips() == []
    cl, new, info = one([[HLB, HLB_RC, 0.05, "2026-12-16", "doc"]])
    assert new == [] and info["out"] == [[HLB, A_HLB, "unread", DL_HLB]] and cl.zips() == []
    assert log.has("!!", "ex 의 권리락 날이 후보와 달라 원문을 쓰지 않음 1", HLB_RC)
    c11 = {**c, "dl": "2027-01-11"}                                         # 새 주식이 원문의 상장예정일 (01-08) 뒤에 상장된 후보
    cl, new, info = one([doc], cand=c11, today=dt.date(2027, 1, 11))
    assert new == [] and info["out"] == [[HLB, A_HLB, "unread", "2027-01-11"]] and cl.zips() == [HLB_RC]
    assert log.has("!!", "원문을 쓰지 않음 1", "원문의 기준일 · 상장일이 후보의 날과 달라요", HLB_RC)
    cl, new, info = one([[HLB, HLB_RC, 0.04, A_HLB, "doc"]])
    assert new == [] and info["out"] == [[HLB, A_HLB, "unread", DL_HLB]] and log.has("원문의 1주당 신주 수가 적어 둔 수와 달라요")
    cl, new, info = one([doc], cl=hlb_dart(listing=False))
    assert new == [] and info["out"] == [[HLB, A_HLB, "nodoc", DL_HLB]] and cl.zips() == []
    fixed = SM.filing("20261210000300", HLB_CORP, "[기재정정]주요사항보고서(무상증자결정)")
    cl, new, info = one([doc], cl=hlb_dart(listing=False, extra=[fixed]))
    assert new == [] and info["out"] == [[HLB, A_HLB, "unread", DL_HLB]] and cl.zips() == [] and log.has("공시 목록 (최종 정정본) 에 그 접수번호의")
    gone = SM.filing("20261220000400", HLB_CORP, "주요사항보고서(무상증자결정)철회")
    cl, new, info = one([doc], cl=hlb_dart(extra=[gone]))
    assert new == [] and info["out"] == [[HLB, A_HLB, "unread", DL_HLB]] and log.has("그 결정이 철회됐어요")
    cl, new, info = one([doc], cl=hlb_dart(listing=False, extra=[SM.filing(HLB_RC, HLB_CORP, "주요사항보고서(무상증자결정)", rm="철")]))
    assert new == [] and info["out"] == [[HLB, A_HLB, "nodoc", DL_HLB]] and cl.zips() == []          # 비고 '철': 그 공시는 철회됐어요
    dash = {"status": "000", "list": [{"rcept_no": HLB_RC, "corp_code": HLB_CORP, "nstk_ascnt_ps_ostk": "-", "nstk_ostk_cnt": "-", "bfic_tisstk_ostk": "-",
                                       "nstk_asstd": "2026년 12월 18일", "nstk_lstprd": "2027년 01월 08일"}]}
    cl, new, info = one([doc], cl=hlb_dart(table=dash))
    assert new == [] and cl.zips() == [] and info["out"][0][2] == "nodoc" and log.has("DART 의 표에 그 결정이 있어요")


def nxt_cand(daum_js=None):
    seq = [(r["date"][:10], r["tradePrice"], r["prevClosingPrice"], r["listedSharesCount"]) for r in (daum_js or nxt_daum())["data"]][::-1]
    c = F.kr_bonus_small_at(NXT, seq, A_NXT, DL_NXT, NXT_RC, "daum")
    assert c is not None
    return c


def test_one_row_the_checks_refuse_rejects_only_that_row(log):
    """한 실행에 원문의 수로 보는 후보 둘 (2027-01-27): 넥스틴 (정정 공시 · 세 확인이 맞음) → 새 줄 ×1.1 · HLB (기준가가 원문과 1% 넘게 다름) → 'px' 로
    그 줄만 싣지 않아요. 원문은 후보마다 1회 · 크게 (둘 다 접수번호와 함께)."""
    nxt_filing = SM.filing(NXT_RC, NXT_CORP, "[기재정정]주요사항보고서(무상증자결정)")
    cl = dart_after({HLB_CORP: [SM.filing(HLB_RC, HLB_CORP, "주요사항보고서(무상증자결정)")], NXT_CORP: [nxt_filing]})
    ex = [[HLB, HLB_RC, 0.05, A_HLB, "doc"], [NXT, NXT_RC, 0.1, A_NXT, "doc"]]
    c_bad = cand_of(hlb_daum(before=10650.0))
    used, new, recs, info, _c = F._kr_bonus_fields([c_bad, nxt_cand()], [], cl, CMAP, dt.date(2027, 1, 27), True, 100, 0, {HLB: DL_NXT, NXT: DL_NXT},
                                                  lambda x: f"{x[0]} {x[1]}", "2026-01-01", small_ex=ex)
    assert new == [[NXT, A_NXT, 1.1]] and info["out"] == [[HLB, A_HLB, "px", DL_HLB]] and [r[4] for r in recs] == [NXT_RC]
    assert F.kr_bonus_rc_pass(recs[0]) and V.kr_bonus_receipt_ok(recs[0]) and recs[0][6]["x"] == 0.1 and recs[0][6]["dr"] == "2027-01-04"
    assert cl.zips() == [HLB_RC, NXT_RC] and used == sum(cl.status.values()) == 6
    assert log.has("!!", "상장 뒤 · 공시 원문", "세 확인 2 → 맞음 1 (새 줄 1", "맞지 않아 싣지 않음 1", f"{HLB} {A_HLB} ({HLB_RC} · 'px'",
                   f"{NXT} {A_NXT} ({NXT_RC} · 새 줄", "원문 읽음 2")


def test_a_document_that_could_not_be_fetched_after_listing_is_no_verdict_and_is_tried_again(log):
    """상장일에 원문을 받지 못함 (연결 실패) → 판정이 아니에요: '조회 실패' (pend 에 이어 둬요) · ex 도 이어요 (버리면 다음 실행에 원문의 수가 없어 표의 판정으로
    거절돼요) · 2.0 의 줄도 그대로 (100주). 다음 실행 (01-11) 에 다시 물어 원문의 수로 맞음 → 새 줄 · 105주."""
    prev = before_listing()
    cl = hlb_dart(docs={})
    out = step(prev, LIST_DAY, LIST_PX, cl)
    b = out["splitsKr"]["bonus"]
    assert b["new"] == [] and [HLB, A_HLB, "net"] in b["fail"] and [x for x in b["pend"] if x[0] == HLB and len(x) == 10 and x[9] == HLB_RC]
    assert b["small"]["ex"] == [[HLB, HLB_RC, 0.05, A_HLB, "doc"]] and cl.zips() == [HLB_RC]
    assert not [k for k in cl.entries if "|krbonus|v1|" in k]                     # 판정이 아니에요 (보관하지 않아요)
    assert log.has("!!", "상장 뒤 · 공시 원문", "원문을 쓰지 않음 1", "원문을 받지 못함 (판정이 아니에요 · 다음 실행에 다시)", HLB_RC)
    mid = {"pxDate": LIST_PX, "splits": out["splits"], "splitsKr": out["splitsKr"]}
    cl2 = hlb_dart()
    out2 = step(mid, dt.date(2027, 1, 11), "2027-01-11", cl2)
    b2 = out2["splitsKr"]["bonus"]
    assert b2["new"] == [[HLB, A_HLB, 1.05]] and cl2.zips() == [HLB_RC] and "ex" not in b2["small"]
    got = app({"mid": mid, "after": {"pxDate": "2027-01-11", "splits": out2["splits"], "splitsKr": out2["splitsKr"]}})
    assert got == {"mid": [[["bonus", A_HLB, 0.05, 5]], 100], "after": [[], 105]}


def test_the_document_read_after_listing_stays_inside_the_limits(log):
    """원문의 수로 볼 후보는 호출을 KR_BONUS_ONE_MAX + 1 회 남겨 두고 물어요 (한도가 그보다 적으면 묻지 않고 기다림 · 원문이 없는 후보는 예전처럼
    KR_BONUS_ONE_MAX) · 원문은 이 실행에 doc_left 건까지 (적어 둔 결정의 원문 읽기와 합쳐 KR_BONUS_SMALL_DOC_MAX · 넘으면 묻지 않고 기다림 · ex 를 이어요 ·
    크게) · 보관본의 판정이 있는 후보는 원문을 읽지 않아요."""
    c = cand_of()
    doc = [[HLB, HLB_RC, 0.05, A_HLB, "doc"]]
    for per_run, asked in ((F.KR_BONUS_ONE_MAX, False), (F.KR_BONUS_ONE_MAX + 1, True)):
        cl = hlb_dart()
        _u, new, _r, info, _c = fields(cl, [dict(c)], doc, per_run=per_run)
        assert (new == [[HLB, A_HLB, 1.05]]) is asked and (info["wait"] == 1) is not asked and (cl.zips() == [HLB_RC]) is asked
        assert (("024850", HLB_RC) in info["_smallWait"]) is not asked
    cl = hlb_dart()
    _u, new, _r, info, _c = fields(cl, [dict(c)], [], per_run=F.KR_BONUS_ONE_MAX)              # 원문이 없는 후보: 예전 그대로 물어요 (표 → 'unread')
    assert info["out"] == [[HLB, A_HLB, "unread", DL_HLB]] and cl.zips() == []
    cl = hlb_dart()
    _u, new, _r, info, _c = fields(cl, [dict(c)], doc, doc_left=0)
    assert new == [] and info["wait"] == 1 and cl.calls == [] and info["_smallWait"] == [(HLB, HLB_RC)]
    assert log.has("!!", "상장 뒤 · 공시 원문", "이 실행의 원문 읽기를 다 써 기다림 1 (다음 실행에)", HLB_RC)
    # 원문 1건까지: 앞의 후보 (HLB) 만 읽고 넥스틴은 기다림 (ex 를 이어요)
    cl = dart_after({HLB_CORP: [SM.filing(HLB_RC, HLB_CORP, "주요사항보고서(무상증자결정)")],
                     NXT_CORP: [SM.filing(NXT_RC, NXT_CORP, "[기재정정]주요사항보고서(무상증자결정)")]})
    _u, new, _r, info, _c = F._kr_bonus_fields([dict(c), nxt_cand()], [], cl, CMAP, dt.date(2027, 1, 27), True, 100, 0, {HLB: DL_NXT, NXT: DL_NXT},
                                               lambda x: f"{x[0]} {x[1]}", "2026-01-01", small_ex=doc + [[NXT, NXT_RC, 0.1, A_NXT, "doc"]], doc_left=1)
    assert new == [[HLB, A_HLB, 1.05]] and cl.zips() == [HLB_RC] and info["wait"] == 1 and info["_smallWait"] == [(NXT, NXT_RC)]
    assert not [p for ep, p in cl.calls if p.get("corp_code") == NXT_CORP]
    # 보관본의 판정 (원문으로 맞음) 이 있으면 다시 묻지 않아요 — 세 확인은 그대로 다시 (#186 과 같아요)
    cl2 = hlb_dart()
    cl2.entries = dict(cl.entries)
    _u, new, _r, info, _c = fields(cl2, [dict(c)], doc, doc_left=0)
    assert new == [[HLB, A_HLB, 1.05]] and cl2.calls == []


def test_the_daily_fields_give_the_listing_check_what_the_document_step_left(log, monkeypatch):
    """_kr_splits_fields: 상장 뒤 원문 읽기는 이 실행에 KR_BONUS_SMALL_DOC_MAX 에서 적어 둔 결정의 원문 읽기 (xDocAsk) 를 뺀 수까지."""
    seen = {}
    real = F._kr_bonus_fields

    def spy(*a, **kw):
        seen.update(kw)
        return real(*a, **kw)
    monkeypatch.setattr(F, "_kr_bonus_fields", spy)
    cl = hlb_dart(listing=False)
    step({"pxDate": PX, "splitsKr": {"bonus": {"small": nodoc(HLB_DEC, NXT_DEC)}}}, TODAY, PX, cl)
    assert cl.zips() == [HLB_RC, NXT_RC] and seen["doc_left"] == F.KR_BONUS_SMALL_DOC_MAX - 2
    assert seen["small_ex"] == [[HLB, HLB_RC, 0.05, None, "doc"], [NXT, NXT_RC, 0.1, None, "doc"]]


# ── 11. #317 1차 리뷰 (S1 · S2 · S3 · N2 · N4) ────────────────────────────────────────────────────────────────────────────

def data_of(out, px):
    return {"pxDate": px, "splits": out["splits"], "splitsKr": out["splitsKr"]}


def test_after_listing_a_document_that_keeps_failing_keeps_its_line_only_for_the_keep_days(log):
    """S1: 상장 뒤 원문을 계속 받지 못하면 (DART 가 원문 대신 013 · 판정이 아니에요) 후보는 '조회 실패' 로 이어 두고 ex 도 이어요 — 상장예정일 뒤
    KR_BONUS_SMALL_KEEP 일 (#316 이 상장 뒤 두 날을 찾지 못한 결정을 버리는 그 날수) 까지만. 40일째 (02-17): ex · 2.0 의 줄 그대로 (100주). 41일째 (02-18):
    ex 를 버려요 (줄 없음 · 100주 · 크게: 종목 · 접수번호 · 'ex 를 버림'). 그다음 실행 (02-19): 원문은 읽지 않고 표의 판정 ('unread') — 그 줄이 또 크게
    (실행마다). 보유 종목 빼기 목록 (splitsKr.hold) 에는 어느 날도 넣지 않아요 (Jack 답 12a · 사용자가 보는 것을 바꾸지 않아요)."""
    assert F.KR_BONUS_SMALL_KEEP == 40
    prev = before_listing()
    cur = data_of(step(prev, LIST_DAY, LIST_PX, hlb_dart(said={HLB_RC: "013"})), LIST_PX)
    seen = {}
    for days in (F.KR_BONUS_SMALL_KEEP, F.KR_BONUS_SMALL_KEEP + 1, F.KR_BONUS_SMALL_KEEP + 2):
        day = LIST_DAY + dt.timedelta(days=days)
        log.lines.clear()
        cl = hlb_dart(said={HLB_RC: "013"})
        out = step(cur, day, day.isoformat(), cl)
        b = out["splitsKr"]["bonus"]
        assert b["new"] == [] and not [h for h in out["splitsKr"].get("hold") or [] if h[0] == HLB or (len(h) > 1 and h[1] == HLB)], days
        seen[days] = (b, cl, [ln for ln in log.lines if "실리지 않은 것" in ln])
        cur = data_of(out, day.isoformat())
        seen[days] += (cur,)
    b, cl, lines, d40 = seen[40]
    assert [HLB, A_HLB, "net"] in b["fail"] and b["small"]["ex"] == [[HLB, HLB_RC, 0.05, A_HLB, "doc"]] and cl.zips() == [HLB_RC] and lines == []
    b, cl, lines, d41 = seen[41]
    assert [HLB, A_HLB, "net"] in b["fail"] and "ex" not in b["small"] and cl.zips() == [HLB_RC]
    assert len(lines) == 1 and all(w in lines[0] for w in ("!!", "상장예정일 뒤 40일이 지나도 실리지 않은 것 1", "이 실행에 ex 를 버림 1", HLB_RC,
                                                          f"상장 {DL_HLB} · 조회 실패 · ex 를 버림", "보유 종목 빼기 목록에는 넣지 않아요"))
    b, cl, lines, d42 = seen[42]
    assert b["fail"] == [] and [HLB, A_HLB, "unread", DL_HLB] in b["out"] and cl.zips() == [] and "ex" not in b["small"]
    assert len(lines) == 1 and HLB_RC in lines[0] and "결정을 읽지 못함" in lines[0] and "ex 를 버림" not in lines[0]
    assert app({"d40": d40, "d41": d41, "d42": d42}) == {"d40": [[["bonus", A_HLB, 0.05, 5]], 100], "d41": [[], 100], "d42": [[], 100]}


def test_the_keep_days_after_listing_count_from_the_candidates_listing_day(log):
    """S1 (함수 하나로): 원문을 받지 못한 'doc' 후보의 ex 는 오늘이 상장일 + 40일 이하면 이어요 (_smallWait) · 41일부터는 버려요 · 그 줄은 40일 안에는
    없어요. 원문이 없는 후보 (표로만 보는 것) 는 #316 그대로 조회 실패에 ex 를 버려요 (40일 안에도)."""
    c = cand_of()
    doc = [[HLB, HLB_RC, 0.05, A_HLB, "doc"]]
    for days, kept in ((0, True), (F.KR_BONUS_SMALL_KEEP, True), (F.KR_BONUS_SMALL_KEEP + 1, False)):
        log.lines.clear()
        today = LIST_DAY + dt.timedelta(days=days)
        cl = hlb_dart(docs={})
        _u, new, _r, info, _c = fields(cl, [dict(c)], doc, today=today)
        assert new == [] and info["fail"] == [[HLB, A_HLB, "net"]] and cl.zips() == [HLB_RC], days
        assert (info["_smallWait"] == [(HLB, HLB_RC)]) is kept and (info["_smallWait"] == []) is not kept, days
        assert log.has("!!", "상장예정일 뒤 40일이 지나도 실리지 않은 것", HLB_RC) is not kept, days
    cl = hlb_dart()
    base = cl.get

    def net(ep, params):                                        # 표를 받지 못함 (연결 실패)
        if ep == "fricDecsn.json":
            cl.calls.append((ep, dict(params)))
            cl.status["예외"] += 1
            return None
        return base(ep, params)
    cl.get = net
    _u, new, _r, info, _c = fields(cl, [dict(c)], [])
    assert info["fail"] and info["fail"][0][:2] == [HLB, A_HLB] and info["_smallWait"] == [] and cl.zips() == []


def scan_of(st, filings, today=TODAY):
    cl = Doc(filings=filings)
    return F.kr_bonus_scan(cl, {HLB_CORP: [HLB]}, today, st, 100), cl


def test_a_later_filing_the_table_cannot_read_takes_the_document_ratio_off(log):
    """S2: 같은 회사의 더 늦은 무상증자 결정 공시 ([기재정정] 이 비율을 바꿨을 수 있어요) 를 DART 의 표가 주지 않으면 (013) 공시 찾기가 앞 결정의 x 를
    원문으로 쓰지 않아요 — 원문에서 읽은 x ('doc') · 앞으로 원문을 읽을 결정 ('nodoc' · 'unread' · ex 없음) 모두 [코드, 접수번호, null, 권리락 날, 'docno']
    (2.0 의 줄 없음 · 표도 원문도 다시 읽지 않아요 · 크게: 두 접수번호). 상장 뒤 확인을 기다리는 후보의 'doc' 도 같아요. 표에서 읽은 x 는 그대로 (예전
    그대로) · 더 이른 공시 · 다른 회사의 공시는 아무것도 바꾸지 않아요."""
    fixed = SM.filing("20261231000500", HLB_CORP, "[기재정정]주요사항보고서(무상증자결정)")
    for e0, want in (([HLB, HLB_RC, 0.05, A_HLB, "doc"], [HLB, HLB_RC, None, A_HLB, "docno"]),
                     ([HLB, HLB_RC, None, None, "nodoc"], [HLB, HLB_RC, None, None, "docno"]),
                     ([HLB, HLB_RC, None, None, "unread"], [HLB, HLB_RC, None, None, "docno"]),
                     (None, [HLB, HLB_RC, None, None, "docno"]),
                     ([HLB, HLB_RC, 0.05, None], [HLB, HLB_RC, 0.05, None])):
        log.lines.clear()
        st = small([HLB_DEC], [e0] if e0 else None)
        (used, st2, rec), cl = scan_of(st, [fixed])
        assert st2["dec"] == [HLB_DEC] and st2["ex"] == [want] and rec["unread"] == 1 and "20261231000500" in st2["seen"], e0
        assert log.has("!!", "더 늦은 결정 공시를 DART 의 표가 주지 않아", f"{HLB} {HLB_RC}", "→ 20261231000500") is (want[4:] == ["docno"]), e0
        if want[4:] == ["docno"]:
            cl2 = Doc(docs={HLB_RC: raw(HLB_RC)})
            assert F.kr_bonus_small_x_fill(cl2, CMAP, st2, 100)[0] == 0 and F.kr_bonus_small_doc_fill(cl2, st2, 100)[0] == 0 and cl2.calls == [], e0
    # 상장 뒤 확인을 기다리는 후보 (적어 둔 결정은 없어요) 의 'doc' 도
    log.lines.clear()
    st = {**small([]), "ex": [[HLB, HLB_RC, 0.05, A_HLB, "doc"]]}
    (used, st2, rec), cl = scan_of(st, [fixed])
    assert st2["ex"] == [[HLB, HLB_RC, None, A_HLB, "docno"]] and log.has("!!", f"{HLB} {HLB_RC} (상장 뒤 · 원문의 x 0.05) → 20261231000500")
    # 더 이른 공시 · 다른 회사 · 표가 읽은 늦은 결정이 아닌 공시 종류 (유상증자) 는 그대로
    for other in (SM.filing("20261231000500", "C999990", "[기재정정]주요사항보고서(무상증자결정)"),
                  SM.filing("20261231000500", HLB_CORP, "주요사항보고서(유상증자결정)")):
        st = small([HLB_DEC], [[HLB, HLB_RC, 0.05, A_HLB, "doc"]])
        (used, st2, rec), cl = scan_of(st, [other])
        assert st2["ex"] == [[HLB, HLB_RC, 0.05, A_HLB, "doc"]] and rec["unread"] == 0
    early = {**small([[HLB, "20261231000100", "2027-01-20", "2027-02-10"]]), "to": "2026-12-30"}
    early["ex"] = [[HLB, "20261231000100", 0.05, None, "doc"]]
    (used, st2, rec), cl = scan_of(early, [SM.filing("20261231000050", HLB_CORP, "주요사항보고서(무상증자결정)")])
    assert st2["ex"] == [[HLB, "20261231000100", 0.05, None, "doc"]] and rec["unread"] == 1
    # 2.0: 그 앞에는 줄 · 그 뒤에는 줄 없음
    prev = before_listing()
    st = prev["splitsKr"]["bonus"]["small"]
    (used, st2, rec), cl = scan_of({**st, "to": PX}, [fixed])
    after = {**prev, "splitsKr": {**prev["splitsKr"], "bonus": {**prev["splitsKr"]["bonus"], "small": st2}}}
    assert app({"before": prev, "after": after}) == {"before": [[["bonus", A_HLB, 0.05, 5]], 100], "after": [[], 100]}


def test_the_re_read_says_what_it_asked_when_the_table_does_not_give_the_decision(log):
    """S3: 표 다시 읽기가 그 결정을 찾지 못하면 결정마다 물은 그대로 크게 — 종목 · 오늘 기업코드 표의 기업코드 · 접수번호 · 두 날 · 그 접수일 하루 · 표마다
    상태와 받은 줄 수 (받은 줄의 접수번호 · 읽은 결정의 두 날). 찾으면 그 줄은 없어요."""
    other = {"20261203000999": ("fricDecsn.json", SM.dec_row("20261203000999", HLB_CORP, 0.05, 1731906, 34645068, "2026-12-21", "2027-01-08"))}
    _u, st2, _n = F.kr_bonus_small_x_fill(Doc(decs=other), CMAP, small([HLB_DEC]), 100)
    assert st2["ex"] == [[HLB, HLB_RC, None, None, "nodoc"]]
    assert log.has("!!", "DART 의 표가 그 결정을 주지 않은 1", f"{HLB} (기업코드 {HLB_CORP} · 접수 {HLB_RC} · 기준일 2026-12-18 · 상장 2027-01-08 · 그 접수일 하루 "
                   "20261203", "fricDecsn.json 000 1줄 [20261203000999] 읽은 결정 20261203000999 기준일 2026-12-21 상장 2027-01-08",
                   "pifricDecsn.json 013 0줄")
    log.lines.clear()
    mine = {HLB_RC: ("fricDecsn.json", SM.dec_row(HLB_RC, HLB_CORP, 0.05, 1731906, 34645068, "2026-12-18", "2027-01-08"))}
    _u, st3, _n = F.kr_bonus_small_x_fill(Doc(decs=mine), CMAP, small([HLB_DEC]), 100)
    assert st3["ex"] == [[HLB, HLB_RC, 0.05, None]] and not log.has("DART 의 표가 그 결정을 주지 않은")


def test_a_document_without_its_name_or_with_a_decimal_comma_gets_no_ratio(log):
    """N2: 문서 이름 (DOCUMENT-NAME) 이 없는 원문은 양식을 알 수 없어 (유무상증자일 수 있어요) 읽지 않아요 → 'docno' (줄 없음 · 다시 묻지 않아요 · 크게).
    N4: 1주당 신주 수 칸의 소수점이 쉼표 ('0,05') 면 수가 5 로 읽혀 공시의 수만으로 보는 확인이 거절해요 → x null ('diff' · 줄 없음 · 크게) · 상장 뒤에도 그
    원문의 수는 적어 둔 x 와 달라 쓰지 않아요."""
    nameless = edit(HLB_RC, ('<DOCUMENT-NAME ACODE="11307">주요사항보고서(무상증자결정)</DOCUMENT-NAME>', ""))
    assert F.parse_kr_bonus_doc(text_of(HLB_RC, nameless), HLB_RC) == (None, "원문에 문서 이름 (DOCUMENT-NAME) 이 없어 무상증자결정 원문인지 알 수 없어요")
    used, st2, n = F.kr_bonus_small_doc_fill(Doc(docs={HLB_RC: nameless}), nodoc(HLB_DEC), 100)
    assert used == 1 and st2["ex"] == [[HLB, HLB_RC, None, None, "docno"]] and log.has("!!", "원문에서도 결정을 읽지 못함 1", "문서 이름 (DOCUMENT-NAME) 이 없어")
    comma = edit(HLB_RC, ('ACODE="NEW_ASN_CST">0.05<', 'ACODE="NEW_ASN_CST">0,05<'))
    p, _bad = F.parse_kr_bonus_doc(text_of(HLB_RC, comma), HLB_RC)
    assert p is None or p["x"] != 0.05
    log.lines.clear()
    used, st3, n = F.kr_bonus_small_doc_fill(Doc(docs={HLB_RC: comma}), nodoc(HLB_DEC), 100)
    assert used == 1 and st3["ex"][0][2] is None and st3["ex"][0][4] in F.KR_BONUS_SMALL_X_WHY and n.get("xDoc", 0) == 0
    assert log.has("!!", "x 를 적지 않음 1", HLB_RC)
    log.lines.clear()
    cl = hlb_dart(docs={HLB_RC: comma})
    _u, new, _r, info, _c = fields(cl, [cand_of()], [[HLB, HLB_RC, 0.05, A_HLB, "doc"]])
    assert new == [] and info["out"] == [[HLB, A_HLB, "unread", DL_HLB]] and cl.zips() == [HLB_RC] and log.has("원문의 1주당 신주 수가 적어 둔 수와 달라요")
