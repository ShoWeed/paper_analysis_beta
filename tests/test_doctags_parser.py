from __future__ import annotations

from paper2html.doctags.parser import parse
from paper2html.document import NodeKind


def test_parses_title_and_paragraph():
    doctags = (
        "<doctag>"
        "<title><loc_10><loc_10><loc_400><loc_30>My Paper Title</title>"
        "<text><loc_10><loc_40><loc_400><loc_60>Some body text.</text>"
        "</doctag>"
    )
    nodes = parse(doctags)
    assert [n.kind for n in nodes] == [NodeKind.TITLE, NodeKind.PARAGRAPH]
    assert nodes[0].text == "My Paper Title"
    assert nodes[1].text == "Some body text."


def test_parses_section_header_level():
    doctags = "<section_header_level_2><loc_0><loc_0><loc_1><loc_1>Methods</section_header_level_2>"
    [node] = parse(doctags)
    assert node.kind == NodeKind.SECTION_HEADER
    assert node.level == 2
    assert node.text == "Methods"


def test_parses_consecutive_list_items():
    doctags = (
        "<list_item><loc_0><loc_0><loc_1><loc_1>first</list_item>"
        "<list_item><loc_0><loc_0><loc_1><loc_1>second</list_item>"
    )
    nodes = parse(doctags)
    assert [n.kind for n in nodes] == [NodeKind.LIST_ITEM, NodeKind.LIST_ITEM]
    assert [n.text for n in nodes] == ["first", "second"]


def test_unknown_tag_is_visible_not_swallowed():
    doctags = "<some_future_tag><loc_0><loc_0><loc_1><loc_1>content</some_future_tag>"
    [node] = parse(doctags)
    assert node.kind == NodeKind.UNKNOWN
    assert node.raw_tag == "some_future_tag"


def test_parses_simple_otsl_table_without_spans():
    doctags = (
        "<otsl><loc_0><loc_0><loc_1><loc_1>"
        "<fcel>A<fcel>B<nl>"
        "<fcel>C<ecel>"
        "</otsl>"
    )
    [node] = parse(doctags)
    assert node.kind == NodeKind.TABLE
    assert [[c.text for c in row] for row in node.table.rows] == [["A", "B"], ["C", ""]]
    assert node.table.rows[1][1].is_empty is True


def test_otsl_lcel_extends_colspan_of_left_neighbor():
    doctags = "<otsl><fcel>merged<lcel><nl></otsl>"
    [node] = parse(doctags)
    row = node.table.rows[0]
    assert len(row) == 1
    assert row[0].text == "merged"
    assert row[0].col_span == 2


def test_otsl_ucel_extends_rowspan_of_cell_above():
    doctags = "<otsl><fcel>merged<nl><ucel><nl></otsl>"
    [node] = parse(doctags)
    assert len(node.table.rows) == 2
    assert node.table.rows[0][0].row_span == 2
    assert node.table.rows[1] == []
