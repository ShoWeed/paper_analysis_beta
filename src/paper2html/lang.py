"""言語判定(ja/en)。HTML の lang 属性やフォント選択に使う。"""

from __future__ import annotations

import re

_CJK_PATTERN = re.compile(
    r"[぀-ゟ゠-ヿ一-鿿]"  # ひらがな/カタカナ/漢字
)

JA_RATIO_THRESHOLD = 0.05


def detect_language(text: str, override: str = "auto") -> str:
    """テキスト中の CJK 文字比率から "ja" か "en" を判定する。

    override に "ja"/"en" が指定された場合はそれを優先する。
    """
    if override in ("ja", "en"):
        return override

    stripped = text.strip()
    if not stripped:
        return "en"

    cjk_count = len(_CJK_PATTERN.findall(stripped))
    ratio = cjk_count / len(stripped)
    return "ja" if ratio >= JA_RATIO_THRESHOLD else "en"
