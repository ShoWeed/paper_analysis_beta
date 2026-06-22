"""中間表現(IR)。DocTags パーサと HTML レンダラを疎結合にするための共通データ構造。

このモジュールは DocTags の文法も HTML のタグも知らない。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class NodeKind(str, Enum):
    TITLE = "title"
    SECTION_HEADER = "section_header"
    PARAGRAPH = "paragraph"
    LIST_ITEM = "list_item"
    CAPTION = "caption"
    FOOTNOTE = "footnote"
    CODE = "code"
    FORMULA = "formula"
    TABLE = "table"
    PICTURE = "picture"
    UNKNOWN = "unknown"


@dataclass
class TableCell:
    text: str
    row_span: int = 1
    col_span: int = 1
    is_empty: bool = False


@dataclass
class Table:
    rows: list[list[TableCell]] = field(default_factory=list)


@dataclass
class Node:
    kind: NodeKind
    text: str = ""
    level: int = 1
    table: Table | None = None
    raw_tag: str = ""
