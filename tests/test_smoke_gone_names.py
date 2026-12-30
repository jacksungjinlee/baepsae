# -*- coding: utf-8 -*-
"""2026-12-30: 만든 사람 이름 검사(smoke_app 의 GONE)와 공시 속 같은 이름.

12-30 엠플러스(259630) 전무 '이성진' 의 내부자 거래 공시가 disc.json 에 들어오자, 예전 앱 공시·수급 탭의 '이름 · 직위' 칸에 그 이름이
보여 smoke_app 의 '탭: 공시·수급' 이 실패했어요 (만든 사람 줄이 아니라 다른 사람의 공시). 검사는 그날 disc.json 내부자 거래 줄의 이름 칸과
글자가 똑같은, 화면에 보이는 칸만 그 개수만큼 빼고 봐요. 아래는 그 밖의 경우가 예전처럼 걸리는지 확인해요."""
import os
import sys

import playwright.sync_api as pw
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import smoke_app as S  # noqa: E402

ROW = {"rc": "20261230000942", "d": "20261230", "t": "259630", "nk": "엠플러스", "nm": "이성진", "pos": "전무", "role": "임원"}


def files_with(*rows):
    return {"disc.json": {"insider": list(rows)}}


def test_only_insider_names_that_hold_a_gone_word_are_taken():
    other = {**ROW, "rc": "x2", "nm": "최형섭", "pos": "이 사"}
    nopos = {**ROW, "rc": "x3", "pos": None}
    assert S.insider_name_cells(files_with(ROW, other)) == {"이성진 · 전무"}
    assert S.insider_name_cells(files_with(nopos)) == {"이성진"}
    assert S.insider_name_cells(files_with()) == set()
    assert S.insider_name_cells({}) == set()
    assert S.insider_name_cells({"disc.json": {"insider": [None, "x", {"nm": 3}]}}) == set()


def test_strip_cells_removes_only_as_many_as_were_seen():
    body = "푸터 이성진\n이성진 · 전무\n"
    assert S.strip_cells(body, {"이성진 · 전무": 1}) == "푸터 이성진\n\n"
    assert S.strip_cells(body, {"이성진 · 전무": 0}) == body
    assert S.strip_cells("이성진\n이성진", {"이성진": 1}) == "\n이성진"      # 칸이 하나면 하나만 빼요: 다른 '이성진' 은 남아요


PAGE_CELL = "<div><span>엠플러스</span><span style='display:block'>이성진 · 전무</span></div>"


@pytest.fixture(scope="module")
def page():
    with pw.sync_playwright() as p:
        b = p.chromium.launch(executable_path=S.chromium_path())
        pg = b.new_page()
        yield pg
        b.close()


def gone_found(page, html, cells):
    """smoke_app.about_footer 의 이름 검사 부분을 그대로: 칸을 빼고 남은 글자에서 GONE 의 말을 찾아요."""
    page.set_content(f"<html><body>{html}</body></html>")
    saved = set(S.DATA_NAME_CELLS)
    S.DATA_NAME_CELLS.clear()
    S.DATA_NAME_CELLS.update(cells)
    try:
        body = page.locator("body").inner_text()
        if S.DATA_NAME_CELLS and any(w in body for w in S.GONE):
            body = S.strip_cells(body, page.evaluate(S._CELL_COUNT_JS, sorted(S.DATA_NAME_CELLS)))
        return [w for w in S.GONE if w in body]
    finally:
        S.DATA_NAME_CELLS.clear()
        S.DATA_NAME_CELLS.update(saved)


def test_the_insider_cell_alone_passes(page):
    assert gone_found(page, PAGE_CELL, {"이성진 · 전무"}) == []


def test_without_that_days_rows_the_cell_still_fails(page):
    assert gone_found(page, PAGE_CELL, set()) == ["이성진"]          # 그날 공시에 없는 이름이면 예전처럼 걸려요


def test_a_maker_line_beside_the_cell_still_fails(page):
    html = PAGE_CELL + "<footer>만든 사람 이성진 · INSEAD MBA</footer>"
    assert gone_found(page, html, {"이성진 · 전무"}) == ["INSEAD", "이성진"]


def test_the_bare_name_in_the_footer_still_fails_beside_the_cell(page):
    assert gone_found(page, PAGE_CELL + "<footer>이성진</footer>", {"이성진 · 전무"}) == ["이성진"]


def test_a_hidden_cell_does_not_count(page):
    html = "<span style='display:none'>이성진 · 전무</span><p>이성진 · 전무 님이 만들었어요</p>"
    assert gone_found(page, html, {"이성진 · 전무"}) == ["이성진"]     # 숨은 칸은 세지 않아요: 보이는 줄의 이름은 그대로 걸려요


def test_a_cell_joined_with_other_words_is_not_removed(page):
    html = "<div>이성진 · 전무 님이 만들었어요</div>"
    assert gone_found(page, html, {"이성진 · 전무"}) == ["이성진"]     # 다른 글자와 한 칸에 붙어 있으면 빼지 않아요
