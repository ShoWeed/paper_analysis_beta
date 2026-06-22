"""PDF -> ページ画像のバッチストリーミングレンダリング。

長い論文でも全ページ画像を同時にメモリへ載せないよう、
batch_size 枚ずつジェネレータで yield する。
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

import fitz
from PIL import Image

DEFAULT_SCALE = 2.0
DEFAULT_BATCH_SIZE = 1

PageImage = tuple[int, Image.Image]


def iter_page_batches(
    pdf_path: Path,
    scale: float = DEFAULT_SCALE,
    batch_size: int = DEFAULT_BATCH_SIZE,
    pages: tuple[int, int] | None = None,
) -> Iterator[list[PageImage]]:
    """PDF を開き、(ページ番号, PIL.Image) のバッチを順次 yield する。

    pages は 0 始まりの半開区間 [start, end)。None なら全ページ。
    """
    doc = fitz.open(pdf_path)
    try:
        start, end = pages if pages is not None else (0, doc.page_count)
        matrix = fitz.Matrix(scale, scale)
        batch: list[PageImage] = []
        for page_index in range(start, end):
            pixmap = doc[page_index].get_pixmap(matrix=matrix)
            image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
            batch.append((page_index, image))
            if len(batch) >= batch_size:
                yield batch
                batch = []
        if batch:
            yield batch
    finally:
        doc.close()


def page_count(pdf_path: Path) -> int:
    doc = fitz.open(pdf_path)
    try:
        return doc.page_count
    finally:
        doc.close()
