"""DocTags トークン列を中間表現(IR)のノード列へ変換する。

NOTE: 実機サンプル未検証の仮実装(lexer.py 参照)。タグ名は IBM Docling /
SmolDocling の公開仕様を根拠にしている。未対応タグは UNKNOWN ノードとして
可視化し、握りつぶさない。
"""

from __future__ import annotations

import re

from paper2html.doctags.lexer import Token, TokenType, tokenize
from paper2html.doctags.otsl import parse_otsl
from paper2html.document import Node, NodeKind

_SECTION_HEADER_RE = re.compile(r"^section_header_level_(\d+)$")

_SIMPLE_KIND_MAP = {
    "title": NodeKind.TITLE,
    "text": NodeKind.PARAGRAPH,
    "paragraph": NodeKind.PARAGRAPH,
    "list_item": NodeKind.LIST_ITEM,
    "caption": NodeKind.CAPTION,
    "footnote": NodeKind.FOOTNOTE,
    "code": NodeKind.CODE,
    "formula": NodeKind.FORMULA,
    "picture": NodeKind.PICTURE,
}

_SKIP_CONTAINER_TAGS = {"doctag", "page_header", "page_footer"}


def parse(doctags: str) -> list[Node]:
    return _parse_tokens(tokenize(doctags))


def _parse_tokens(tokens: list[Token]) -> list[Node]:
    nodes: list[Node] = []
    i = 0
    n = len(tokens)
    while i < n:
        token = tokens[i]
        if token.type != TokenType.OPEN or token.name.startswith("loc_"):
            i += 1
            continue

        name = token.name
        if name in _SKIP_CONTAINER_TAGS:
            i += 1
            continue

        if name == "otsl":
            end = _find_matching_close(tokens, i, name)
            table, unsupported = parse_otsl(tokens[i + 1 : end])
            nodes.append(Node(kind=NodeKind.TABLE, table=table, raw_tag=name))
            for tag in sorted(unsupported):
                nodes.append(Node(kind=NodeKind.UNKNOWN, raw_tag=f"otsl:{tag}"))
            i = end + 1
            continue

        section_match = _SECTION_HEADER_RE.match(name)
        if section_match or name in _SIMPLE_KIND_MAP:
            end = _find_matching_close(tokens, i, name)
            text = _collect_text(tokens[i + 1 : end])
            if section_match:
                nodes.append(
                    Node(
                        kind=NodeKind.SECTION_HEADER,
                        text=text,
                        level=int(section_match.group(1)),
                        raw_tag=name,
                    )
                )
            else:
                nodes.append(Node(kind=_SIMPLE_KIND_MAP[name], text=text, raw_tag=name))
            i = end + 1
            continue

        end = _find_matching_close(tokens, i, name)
        text = _collect_text(tokens[i + 1 : end])
        nodes.append(Node(kind=NodeKind.UNKNOWN, text=text, raw_tag=name))
        i = end + 1

    return nodes


def _find_matching_close(tokens: list[Token], start: int, name: str) -> int:
    depth = 0
    for j in range(start, len(tokens)):
        token = tokens[j]
        if token.type == TokenType.OPEN and token.name == name:
            depth += 1
        elif token.type == TokenType.CLOSE and token.name == name:
            depth -= 1
            if depth == 0:
                return j
    return len(tokens)


def _collect_text(tokens: list[Token]) -> str:
    return "".join(token.text for token in tokens if token.type == TokenType.TEXT).strip()
