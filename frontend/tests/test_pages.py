import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

FRONTEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FRONTEND))


@pytest.mark.parametrize(
    "page",
    [
        "app.py",
        "pages/1_Progress.py",
        "pages/2_Equipment.py",
        "pages/3_QA.py",
        "pages/4_Library.py",
        "pages/5_Chat.py",
    ],
)
def test_page_loads(page):
    app = AppTest.from_file(str(FRONTEND / page))
    app.run(timeout=10)

    assert not app.exception
