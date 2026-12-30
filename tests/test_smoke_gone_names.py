# -*- coding: utf-8 -*-
"""2026-12-30: 만든 사람 이름 검사(smoke_app 의 GONE)와 공시 속 같은 이름.

12-30 엠플러스(259630) 전무 '이성진' 의 내부자 거래 공시가 disc.json 에 들어오자, 예전 앱 공시·수급 탭의 '이름 · 직위' 칸에 그 이름이
보여 smoke_app 의 '탭: 공시·수급' 이 실패했어요 (만든 사람 줄이 아니라 다른 사람의 공시). 예전 앱은 그 칸에 data-insider-name 표시를
붙이고(disc.jsx · corp.jsx), 검사는 표시가 붙고 화면에 보이며 글자가 그날 disc.json 내부자 거래 줄의 칸과 같은 칸만 숨기고 읽어요.
아래는 smoke_app.about_footer 를 그대로 불러, 그 밖의 경우가 예전처럼 걸리는지 확인해요 (#306 리뷰 B1 · S1 · S2 · S4 · N1)."""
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
    spaced = {**ROW, "rc": "x4", "pos": "상  무"}
    assert S.insider_name_cells(files_with(ROW, other)) == {"이성진 · 전무"}
    assert S.insider_name_cells(files_with(nopos)) == {"이성진"}
    assert S.insider_name_cells(files_with(spaced)) == {"이성진 · 상 무"}      # 빈칸 두 개는 하나로 (리뷰 S2)
    assert S.insider_name_cells(files_with()) == set()
    assert S.insider_name_cells({}) == set()
    assert S.insider_name_cells({"disc.json": {"insider": [None, "x", {"nm": 3}]}}) == set()


def test_the_old_app_marks_both_insider_name_cells():
    for rel in ("src/disc.jsx", "src/corp.jsx"):
        src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        assert src.count('data-insider-name="1"') == 1, rel
        assert src.count('<span data-insider-name="1" ') == 1 and "{x.nm}{x.pos ? ` · ${x.pos}` : \"\"}</span>" in src, rel
    # 리뷰 2차 N-1: 표시는 이 두 칸에만 있어요. 다른 곳(만든 사람 줄 등)에 붙으면 검사가 그 줄을 빼고 보게 되니, 늘어나면 실패해요.
    marked = []
    for base, _dirs, names in os.walk(os.path.join(ROOT, "src")):
        for n in names:
            path = os.path.join(base, n)
            if "data-insider-name" in open(path, encoding="utf-8", errors="ignore").read():
                marked.append(os.path.relpath(path, ROOT))
    assert sorted(marked) == ["src/corp.jsx", "src/disc.jsx"], marked
    assert open(os.path.join(ROOT, "baepsae.html"), encoding="utf-8").read().count("data-insider-name") == 2
    assert "data-insider-name" not in open(os.path.join(ROOT, "app.html"), encoding="utf-8").read()


ABOUT = "<footer>뱁새의 정보는 투자 자문이나 투자 권유가 아닙니다. · <a data-about-link href='./app.html#about'>소개</a></footer>"
CELL = "<div><span>엠플러스</span><span data-insider-name='1' style='display:block'>{t}</span></div>"


@pytest.fixture(scope="module")
def page():
    with pw.sync_playwright() as p:
        b = p.chromium.launch(executable_path=S.chromium_path())
        pg = b.new_page()
        yield pg
        b.close()


def gone_check(page, html, cells):
    """smoke_app.about_footer 를 그대로 불러요: 통과하면 None, 걸리면 걸린 말의 목록."""
    page.set_content(f"<html><body>{html}{ABOUT}</body></html>")
    saved = set(S.DATA_NAME_CELLS)
    S.DATA_NAME_CELLS.clear()
    S.DATA_NAME_CELLS.update(cells)
    try:
        S.about_footer(page)
        return None
    except AssertionError as e:
        return e.args[0] if e.args else ["?"]
    finally:
        S.DATA_NAME_CELLS.clear()
        S.DATA_NAME_CELLS.update(saved)


def test_the_marked_insider_cell_alone_passes(page):
    assert gone_check(page, CELL.format(t="이성진 · 전무"), {"이성진 · 전무"}) is None


def test_without_that_days_rows_the_cell_still_fails(page):
    assert gone_check(page, CELL.format(t="이성진 · 전무"), set()) == ["이성진"]       # 그날 공시에 없는 이름이면 예전처럼 걸려요


def test_an_unmarked_cell_with_the_same_text_still_fails(page):
    assert gone_check(page, "<span style='display:block'>이성진 · 전무</span>", {"이성진 · 전무"}) == ["이성진"]


def test_a_maker_line_beside_the_cell_still_fails(page):
    html = CELL.format(t="이성진 · 전무") + "<p>만든 사람 이성진 · INSEAD MBA</p>"
    assert gone_check(page, html, {"이성진 · 전무"}) == ["INSEAD", "이성진"]


def test_a_bare_name_credit_still_fails_when_a_filer_has_no_position(page):
    # 리뷰 B1: 직위가 없는 공시면 칸 글자가 '이성진' 하나뿐 — 푸터의 <b>이성진</b> 은 표시가 없어 그대로 걸려요
    assert gone_check(page, "<p>만든 사람 <b>이성진</b></p>", {"이성진"}) == ["이성진"]
    assert gone_check(page, CELL.format(t="이성진") + "<p>만든 사람 <b>이성진</b></p>", {"이성진"}) == ["이성진"]
    assert gone_check(page, CELL.format(t="이성진"), {"이성진"}) is None


def test_both_cells_on_screen_pass_in_any_order(page):
    # 리뷰 S1: '이성진' 과 '이성진 · 전무' 두 칸이 함께 보여도 (긴 칸이 먼저 와도) 통과해요
    for first, second in (("이성진 · 전무", "이성진"), ("이성진", "이성진 · 전무")):     # 리뷰 2차 N-3: 두 순서 모두
        html = CELL.format(t=first) + CELL.format(t=second)
        assert gone_check(page, html, {"이성진", "이성진 · 전무"}) is None, (first, second)


def test_a_position_with_two_spaces_passes(page):
    # 리뷰 S2: DART 의 '상  무' (빈칸 두 개). 화면 글자는 빈칸이 하나로 줄어요
    cells = S.insider_name_cells(files_with({**ROW, "pos": "상  무"}))
    assert gone_check(page, CELL.format(t="이성진 · 상  무"), cells) is None


def test_hidden_cells_do_not_hide_anything_else(page):
    html = ("<span data-insider-name='1' style='display:none'>이성진 · 전무</span>"
            "<span data-insider-name='1' style='visibility:hidden'>이성진 · 전무</span><p>이성진 · 전무 님이 만들었어요</p>")
    assert gone_check(page, html, {"이성진 · 전무"}) == ["이성진"]     # 리뷰 N1: 보이는 줄의 이름은 그대로 걸려요


def test_a_marked_cell_joined_with_other_words_is_not_hidden(page):
    assert gone_check(page, CELL.format(t="이성진 · 전무 님이 만들었어요"), {"이성진 · 전무"}) == ["이성진"]


def test_the_page_is_left_as_it_was(page):
    page.set_content(f"<html><body>{CELL.format(t='이성진 · 전무')}{ABOUT}</body></html>")
    got = page.evaluate(S._TEXT_WITHOUT_CELLS_JS, ["이성진 · 전무"])
    assert got["hidden"] == 1 and "이성진" not in got["text"]
    assert page.locator("[data-insider-name]").evaluate("e => e.style.display") == "block"    # 숨긴 칸은 다시 보여요
    assert "이성진 · 전무" in page.locator("body").inner_text()
