"""エントリポイント: PDF(またはフォルダ) -> HTML。

現在の実装段階: ページ画像のレンダリングとモデル推論を通し、
生 DocTags をページごとに output/<pdf名>/pages/page_NNNN.doctags へダンプする。
DocTags パーサ/HTML レンダラは観察結果を踏まえて後続で実装する。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from paper2html.doctags.parser import parse
from paper2html.document import Node
from paper2html.lang import detect_language
from paper2html.model import DoclingModel
from paper2html.pdf_render import DEFAULT_BATCH_SIZE, DEFAULT_SCALE, iter_page_batches, page_count
from paper2html.render.html import render


def parse_pages_arg(value: str | None, total_pages: int) -> tuple[int, int] | None:
    if value is None:
        return None
    start_str, _, end_str = value.partition("-")
    start = int(start_str) - 1
    end = int(end_str) if end_str else int(start_str)
    return max(start, 0), min(end, total_pages)


def default_batch_size(device_is_cuda: bool) -> int:
    return 4 if device_is_cuda else DEFAULT_BATCH_SIZE


def process_pdf(
    pdf_path: Path,
    output_dir: Path,
    model: DoclingModel,
    scale: float,
    batch_size: int,
    pages: tuple[int, int] | None,
    resume: bool,
    lang_override: str,
) -> None:
    total_pages = page_count(pdf_path)
    page_range = pages if pages is not None else (0, total_pages)

    out_dir = output_dir / pdf_path.stem
    pages_dir = out_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)

    all_nodes: list[Node] = []

    for batch in iter_page_batches(pdf_path, scale=scale, batch_size=batch_size, pages=page_range):
        doctags_by_page: dict[int, str] = {}
        pending = []
        for page_index, image in batch:
            cache_path = pages_dir / f"page_{page_index + 1:04d}.doctags"
            if resume and cache_path.exists():
                doctags_by_page[page_index] = cache_path.read_text(encoding="utf-8")
            else:
                pending.append((page_index, image))

        if pending:
            doctags_list = model.pages_to_doctags(image for _, image in pending)
            for (page_index, _), doctags in zip(pending, doctags_list):
                cache_path = pages_dir / f"page_{page_index + 1:04d}.doctags"
                cache_path.write_text(doctags, encoding="utf-8")
                doctags_by_page[page_index] = doctags
                print(f"[{pdf_path.name}] page {page_index + 1}/{total_pages} done", file=sys.stderr)

        for page_index, _ in batch:
            all_nodes.extend(parse(doctags_by_page[page_index]))

    text_sample = " ".join(node.text for node in all_nodes if node.text)
    lang = detect_language(text_sample, override=lang_override)
    html_doc = render(all_nodes, lang=lang)

    html_path = out_dir / f"{pdf_path.stem}.html"
    html_path.write_text(html_doc, encoding="utf-8")
    print(f"[{pdf_path.name}] -> {html_path}", file=sys.stderr)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="paper2html")
    parser.add_argument("input", type=Path, help="単一 PDF もしくは PDF を含むフォルダ")
    parser.add_argument("-o", "--output-dir", type=Path, default=Path("output"))
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--scale", type=float, default=DEFAULT_SCALE)
    parser.add_argument("--pages", type=str, default=None, help="例: 1-10")
    parser.add_argument("--lang", choices=["auto", "ja", "en"], default="auto")
    parser.add_argument("--resume", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_arg_parser().parse_args(argv)

    if args.input.is_dir():
        pdf_paths = sorted(args.input.glob("*.pdf"))
    else:
        pdf_paths = [args.input]

    model = DoclingModel()
    batch_size = args.batch_size or default_batch_size(model.device == "cuda")

    for pdf_path in pdf_paths:
        total_pages = page_count(pdf_path)
        pages = parse_pages_arg(args.pages, total_pages)
        process_pdf(
            pdf_path,
            args.output_dir,
            model,
            scale=args.scale,
            batch_size=batch_size,
            pages=pages,
            resume=args.resume,
            lang_override=args.lang,
        )


if __name__ == "__main__":
    main()
