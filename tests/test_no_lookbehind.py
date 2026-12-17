# -*- coding: utf-8 -*-
"""만든 페이지에 앞쪽 보기(lookbehind) 정규식이 없어야 해요.

Safari 16.4 전(예전 아이폰)은 `(?<=…)` · `(?<!…)` 를 읽지 못해서, 하나만 있어도 스크립트 전체가 멈추고 불러오기 실패 안내도 뜨지 않아요.
engine.js 는 tests/test_pipeline.py 가 따로 보고, 여기서는 사람들이 여는 만든 페이지 전체를 봐요. `(?<` 는 이름 붙은 묶음
(`(?<이름>…)`)도 잡지만, 지금 만든 페이지에는 둘 다 없어요 — 있으면 그때 하나씩 봐요.
"""
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ("app.html", "app-preview.html", "baepsae.html")


@pytest.mark.parametrize("name", PAGES)
def test_built_page_has_no_lookbehind(name):
    path = os.path.join(ROOT, name)
    assert os.path.exists(path), f"{name} 이 없어요 (bash build-app.sh · bash build.sh)"
    with open(path, encoding="utf-8") as f:
        html = f.read()
    at = html.find("(?<")
    assert at < 0, f"{name} 에 앞쪽 보기 정규식이 있어요 (예전 아이폰에서 앱 전체가 멈춰요): …{html[max(0, at - 60):at + 40]}…"
