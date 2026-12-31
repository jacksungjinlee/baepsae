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
