from __future__ import annotations

from pathlib import Path

import fitz
import pytest


@pytest.fixture
def make_pdf(tmp_path: Path):
    """指定ページ数のテキスト入り PDF を作って Path を返すファクトリ。"""

    def _make(num_pages: int, text_prefix: str = "page") -> Path:
        doc = fitz.open()
        for i in range(num_pages):
            page = doc.new_page()
            page.insert_text((72, 72), f"{text_prefix} {i + 1}")
        path = tmp_path / "sample.pdf"
        doc.save(path)
        doc.close()
        return path

    return _make
