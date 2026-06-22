"""DocTags 文字列をトークン列に分解する字句解析器。

NOTE: 実機の granite-docling-258M 出力をまだ観察できていない(このセッションの
ネットワーク制限により huggingface.co へアクセスできなかったため)。ここでの
実装は IBM Docling / SmolDocling の公開仕様(DocTags, OTSL)を根拠にした仮実装
であり、実サンプルでの検証・調整が前提。CLAUDE.md の「観察駆動」の方針に従い、
実際の DocTags サンプルが手に入ったら最初にこのファイルと parser.py / otsl.py
を見直すこと。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class TokenType(str, Enum):
    OPEN = "open"
    CLOSE = "close"
    TEXT = "text"


@dataclass
class Token:
    type: TokenType
    name: str = ""
    text: str = ""


_TAG_PATTERN = re.compile(r"<(/?)([a-zA-Z_][a-zA-Z0-9_]*)>")


def tokenize(doctags: str) -> list[Token]:
    """`<tag>`/`</tag>` をタグトークンに、それ以外をテキストトークンに分解する。

    `<loc_123>` のような座標タグもタグ名に数字を含む OPEN トークンとして
    そのまま得られる(対応する CLOSE は存在しない)。
    """
    tokens: list[Token] = []
    pos = 0
    for match in _TAG_PATTERN.finditer(doctags):
        if match.start() > pos:
            text = doctags[pos : match.start()]
            if text:
                tokens.append(Token(TokenType.TEXT, text=text))
        is_close, name = match.group(1), match.group(2)
        tokens.append(Token(TokenType.CLOSE if is_close else TokenType.OPEN, name=name))
        pos = match.end()
    if pos < len(doctags):
        text = doctags[pos:]
        if text:
            tokens.append(Token(TokenType.TEXT, text=text))
    return tokens
