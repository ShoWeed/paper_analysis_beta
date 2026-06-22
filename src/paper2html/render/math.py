"""数式(LaTeX)の HTML への埋め込み。MathJax のインライン/ブロック記法でラップする。"""

from __future__ import annotations


def wrap_formula(latex: str, display: bool = True) -> str:
    latex = latex.strip()
    if display:
        return f"\\[{latex}\\]"
    return f"\\({latex}\\)"
