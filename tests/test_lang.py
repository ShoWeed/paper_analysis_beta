from __future__ import annotations

from paper2html.lang import detect_language


def test_detects_japanese_text():
    assert detect_language("これは日本語の論文です。実験結果について述べる。") == "ja"


def test_detects_english_text():
    assert detect_language("This paper presents a novel method for image classification.") == "en"


def test_override_takes_priority():
    assert detect_language("This is English text.", override="ja") == "ja"
    assert detect_language("日本語のテキストです。", override="en") == "en"


def test_empty_text_defaults_to_en():
    assert detect_language("") == "en"
