"""OTSL(Open Table Structure Language)のセル列を表グリッドへ復元する。

NOTE: 実機サンプル未検証の仮実装。公開仕様の解釈は次の通り:
- fcel: 内容ありセル / ecel: 空セル / ched: 列ヘッダセル / rhed: 行ヘッダセル
- lcel: 左のセルとの水平結合の継続(自身は内容を持たない)
- ucel: 上のセルとの垂直結合の継続
- xcel: 上下左右の結合の継続(上方向の結合を優先して解釈する近似実装)
- nl: 行の区切り
未知のセルトークンは空セルとして扱い、握りつぶさず呼び出し側で可視化できるよう
otsl_unsupported_tags で収集する。
"""

from __future__ import annotations

from dataclasses import dataclass

from paper2html.doctags.lexer import Token, TokenType
from paper2html.document import Table, TableCell

CONTENT_CELL_TAGS = {"fcel", "ched", "rhed"}
EMPTY_CELL_TAGS = {"ecel"}
LEFT_MERGE_TAGS = {"lcel"}
UP_MERGE_TAGS = {"ucel"}
CROSS_MERGE_TAGS = {"xcel"}
ALL_CELL_TAGS = CONTENT_CELL_TAGS | EMPTY_CELL_TAGS | LEFT_MERGE_TAGS | UP_MERGE_TAGS | CROSS_MERGE_TAGS
ROW_BREAK_TAG = "nl"


@dataclass
class _RawCell:
    tag: str
    text: str = ""


def _split_rows(tokens: list[Token]) -> tuple[list[list[_RawCell]], set[str]]:
    rows: list[list[_RawCell]] = [[]]
    pending = False
    unsupported: set[str] = set()

    for token in tokens:
        if token.type == TokenType.OPEN and token.name.startswith("loc_"):
            continue
        if token.type == TokenType.OPEN and token.name == ROW_BREAK_TAG:
            rows.append([])
            pending = False
            continue
        if token.type == TokenType.OPEN and token.name in ALL_CELL_TAGS:
            rows[-1].append(_RawCell(tag=token.name))
            pending = True
            continue
        if token.type == TokenType.TEXT and pending:
            rows[-1][-1].text += token.text
            continue
        if token.type == TokenType.OPEN:
            unsupported.add(token.name)

    if rows and not rows[-1]:
        rows.pop()
    return rows, unsupported


def parse_otsl(tokens: list[Token]) -> tuple[Table, set[str]]:
    raw_rows, unsupported = _split_rows(tokens)

    owner: list[list[tuple[int, int]]] = [
        [(r, c) for c in range(len(raw_rows[r]))] for r in range(len(raw_rows))
    ]
    cells: list[list[TableCell]] = [
        [TableCell(text=raw.text, is_empty=raw.tag in EMPTY_CELL_TAGS) for raw in row]
        for row in raw_rows
    ]

    for r, row in enumerate(raw_rows):
        for c, raw in enumerate(row):
            if raw.tag in LEFT_MERGE_TAGS and c > 0:
                owner_r, owner_c = owner[r][c - 1]
                owner[r][c] = (owner_r, owner_c)
                cells[owner_r][owner_c].col_span += 1
            elif raw.tag in UP_MERGE_TAGS and r > 0 and c < len(owner[r - 1]):
                owner_r, owner_c = owner[r - 1][c]
                owner[r][c] = (owner_r, owner_c)
                cells[owner_r][owner_c].row_span += 1
            elif raw.tag in CROSS_MERGE_TAGS:
                if r > 0 and c < len(owner[r - 1]):
                    owner_r, owner_c = owner[r - 1][c]
                    owner[r][c] = (owner_r, owner_c)
                    cells[owner_r][owner_c].row_span += 1
                elif c > 0:
                    owner_r, owner_c = owner[r][c - 1]
                    owner[r][c] = (owner_r, owner_c)
                    cells[owner_r][owner_c].col_span += 1

    table = Table()
    for r, row in enumerate(raw_rows):
        out_row = [cells[r][c] for c in range(len(row)) if owner[r][c] == (r, c)]
        table.rows.append(out_row)
    return table, unsupported
