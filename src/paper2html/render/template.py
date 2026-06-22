"""HTML 骨格 + CSS(日英フォント対応)。Web フォントは使わずシステムフォントに任せる。"""

from __future__ import annotations

_FONT_STACK = (
    '"Helvetica Neue", Arial, "Hiragino Kaku Gothic ProN", '
    '"Yu Gothic", "Meiryo", sans-serif'
)

_MONO_FONT_STACK = '"Cascadia Code", "Source Code Pro", "MS Gothic", monospace'

_CSS = f"""\
body {{ font-family: {_FONT_STACK}; line-height: 1.7; max-width: 860px; margin: 2rem auto; padding: 0 1rem; }}
pre, code {{ font-family: {_MONO_FONT_STACK}; }}
table {{ border-collapse: collapse; margin: 1rem 0; }}
td {{ border: 1px solid #ccc; padding: 0.4rem 0.6rem; }}
.footnote {{ font-size: 0.85em; color: #555; }}
.picture-placeholder {{ border: 1px dashed #999; padding: 2rem; text-align: center; color: #888; }}
"""

_MATHJAX_SCRIPT = (
    '<script>window.MathJax = {tex: {inlineMath: [["\\\\(", "\\\\)"]], '
    'displayMath: [["\\\\[", "\\\\]"]]}};</script>\n'
    '<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>'
)


def render_page(lang: str, body_html: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>paper2html</title>
<style>{_CSS}</style>
{_MATHJAX_SCRIPT}
</head>
<body>
{body_html}
</body>
</html>
"""
