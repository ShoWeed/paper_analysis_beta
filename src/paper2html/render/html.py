"""中間表現(IR) -> HTML レンダラ。DocTags の文法を一切知らない。"""

from __future__ import annotations

import html as html_lib

from paper2html.document import Node, NodeKind, Table
from paper2html.render.math import wrap_formula
from paper2html.render.template import render_page


def render(nodes: list[Node], lang: str = "en") -> str:
    body_parts: list[str] = []
    list_buffer: list[Node] = []

    def flush_list() -> None:
        if not list_buffer:
            return
        items = "".join(f"<li>{html_lib.escape(item.text)}</li>" for item in list_buffer)
        body_parts.append(f"<ul>{items}</ul>")
        list_buffer.clear()

    for node in nodes:
        if node.kind == NodeKind.LIST_ITEM:
            list_buffer.append(node)
            continue
        flush_list()
        body_parts.append(_render_node(node))

    flush_list()
    return render_page(lang=lang, body_html="\n".join(part for part in body_parts if part))


def _render_node(node: Node) -> str:
    if node.kind == NodeKind.TITLE:
        return f"<h1>{html_lib.escape(node.text)}</h1>"
    if node.kind == NodeKind.SECTION_HEADER:
        level = min(node.level + 1, 6)
        return f"<h{level}>{html_lib.escape(node.text)}</h{level}>"
    if node.kind == NodeKind.PARAGRAPH:
        return f"<p>{html_lib.escape(node.text)}</p>"
    if node.kind == NodeKind.CAPTION:
        return f"<figcaption>{html_lib.escape(node.text)}</figcaption>"
    if node.kind == NodeKind.FOOTNOTE:
        return f'<aside class="footnote">{html_lib.escape(node.text)}</aside>'
    if node.kind == NodeKind.CODE:
        return f"<pre><code>{html_lib.escape(node.text)}</code></pre>"
    if node.kind == NodeKind.FORMULA:
        return f'<p class="formula">{wrap_formula(node.text)}</p>'
    if node.kind == NodeKind.TABLE:
        return _render_table(node.table) if node.table else ""
    if node.kind == NodeKind.PICTURE:
        return '<div class="picture-placeholder">[picture]</div>'
    if node.kind == NodeKind.UNKNOWN:
        return f"<!-- unsupported doctag: {html_lib.escape(node.raw_tag)} -->"
    return ""


def _render_table(table: Table) -> str:
    rows_html: list[str] = []
    for row in table.rows:
        cells_html: list[str] = []
        for cell in row:
            attrs = ""
            if cell.row_span > 1:
                attrs += f' rowspan="{cell.row_span}"'
            if cell.col_span > 1:
                attrs += f' colspan="{cell.col_span}"'
            cells_html.append(f"<td{attrs}>{html_lib.escape(cell.text)}</td>")
        rows_html.append(f"<tr>{''.join(cells_html)}</tr>")
    return f"<table>{''.join(rows_html)}</table>"
