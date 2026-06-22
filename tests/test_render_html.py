from __future__ import annotations

from paper2html.document import Node, NodeKind, Table, TableCell
from paper2html.render.html import render


def test_renders_title_and_paragraph_with_lang_attr():
    nodes = [
        Node(kind=NodeKind.TITLE, text="My Title"),
        Node(kind=NodeKind.PARAGRAPH, text="Body text."),
    ]
    out = render(nodes, lang="en")
    assert '<html lang="en">' in out
    assert '<meta charset="utf-8">' in out
    assert "<h1>My Title</h1>" in out
    assert "<p>Body text.</p>" in out


def test_escapes_html_special_characters():
    nodes = [Node(kind=NodeKind.PARAGRAPH, text="<script>alert(1)</script> & co")]
    out = render(nodes, lang="en")
    assert "<script>alert(1)</script>" not in out
    assert "&lt;script&gt;" in out


def test_groups_consecutive_list_items_into_ul():
    nodes = [
        Node(kind=NodeKind.LIST_ITEM, text="first"),
        Node(kind=NodeKind.LIST_ITEM, text="second"),
        Node(kind=NodeKind.PARAGRAPH, text="after list"),
    ]
    out = render(nodes, lang="en")
    assert "<ul><li>first</li><li>second</li></ul>" in out
    assert out.index("</ul>") < out.index("<p>after list</p>")


def test_renders_table_with_spans():
    table = Table(
        rows=[
            [TableCell(text="merged", row_span=1, col_span=2)],
            [TableCell(text="C"), TableCell(text="", is_empty=True)],
        ]
    )
    nodes = [Node(kind=NodeKind.TABLE, table=table)]
    out = render(nodes, lang="en")
    assert '<td colspan="2">merged</td>' in out
    assert "<td>C</td>" in out


def test_unknown_node_becomes_html_comment_not_silently_dropped():
    nodes = [Node(kind=NodeKind.UNKNOWN, raw_tag="weird_tag")]
    out = render(nodes, lang="en")
    assert "<!-- unsupported doctag: weird_tag -->" in out


def test_japanese_lang_attribute():
    nodes = [Node(kind=NodeKind.PARAGRAPH, text="日本語の本文です。")]
    out = render(nodes, lang="ja")
    assert '<html lang="ja">' in out
    assert "日本語の本文です。" in out
