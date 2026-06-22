from __future__ import annotations

from PIL import Image

from paper2html.pdf_render import iter_page_batches, page_count


def test_page_count(make_pdf):
    pdf_path = make_pdf(5)
    assert page_count(pdf_path) == 5


def test_batches_are_chunked_by_batch_size(make_pdf):
    pdf_path = make_pdf(5)
    batches = list(iter_page_batches(pdf_path, batch_size=2))
    assert [len(b) for b in batches] == [2, 2, 1]


def test_batches_preserve_page_order_and_yield_images(make_pdf):
    pdf_path = make_pdf(3)
    batches = list(iter_page_batches(pdf_path, batch_size=10))
    assert len(batches) == 1
    page_indices = [index for index, _ in batches[0]]
    assert page_indices == [0, 1, 2]
    for _, image in batches[0]:
        assert isinstance(image, Image.Image)
        assert image.width > 0 and image.height > 0


def test_scale_increases_image_resolution(make_pdf):
    pdf_path = make_pdf(1)
    [small_batch] = list(iter_page_batches(pdf_path, scale=1.0, batch_size=1))
    [large_batch] = list(iter_page_batches(pdf_path, scale=2.0, batch_size=1))
    _, small_image = small_batch[0]
    _, large_image = large_batch[0]
    assert large_image.width > small_image.width
    assert large_image.height > small_image.height


def test_pages_range_restricts_output(make_pdf):
    pdf_path = make_pdf(5)
    batches = list(iter_page_batches(pdf_path, batch_size=10, pages=(1, 3)))
    [batch] = batches
    page_indices = [index for index, _ in batch]
    assert page_indices == [1, 2]
