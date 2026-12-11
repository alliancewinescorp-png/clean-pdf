"""Automated tests for ClearPDF Desktop engine & zero-network guarantee."""

from __future__ import annotations

import ast
from pathlib import Path

from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter

from clearpdf_app.engine import (
    CropMargins,
    OrganizedPage,
    PageAnnotation,
    RedactionRect,
    ScanPageSpec,
    apply_annotations,
    apply_true_redactions,
    build_organized_pdf,
    build_pdf_from_scans,
    compress_pdf,
    read_metadata,
    render_page_image,
    render_typed_signature,
    strip_metadata_only,
)


def _create_text_pdf(path: Path, pages_text: list[str], author: str = "Secret Author") -> None:
    """Create a real PDF with selectable text streams using pure pypdf."""
    writer = PdfWriter()
    for text in pages_text:
        page = writer.add_blank_page(width=400, height=600)
        # Attach a minimal Type1 Helvetica font and draw selectable text
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

        font_dict = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        font_ref = writer._add_object(font_dict)
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref})}
        )
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 18 Tf 50 500 Td ({text}) Tj ET".encode("latin-1"))
        page[NameObject("/Contents")] = writer._add_object(stream)

    writer.add_metadata({"/Title": "Confidential", "/Author": author, "/Creator": "TestApp"})
    with open(path, "wb") as fh:
        writer.write(fh)


def test_zero_network_imports_in_app_code() -> None:
    forbidden = {"socket", "http", "urllib", "requests", "webbrowser", "ftplib", "ssl", "httpx", "aiohttp"}
    app_dir = Path(__file__).resolve().parent.parent / "clearpdf_app"
    for py_file in app_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in forbidden, f"Forbidden network import {root} in {py_file.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                root = node.module.split(".")[0]
                assert root not in forbidden, f"Forbidden network import {root} in {py_file.name}"


def test_merge_rotate_and_strip_metadata(tmp_path: Path) -> None:
    p1 = tmp_path / "a.pdf"
    p2 = tmp_path / "b.pdf"
    out = tmp_path / "merged.pdf"
    _create_text_pdf(p1, ["Page A1", "Page A2"], author="Alice")
    _create_text_pdf(p2, ["Page B1"], author="Bob")

    build_organized_pdf(
        [
            OrganizedPage(str(p2), page_index=0, rotation=90),
            OrganizedPage(str(p1), page_index=1, rotation=180),
        ],
        str(out),
        strip_metadata=True,
    )

    reader = PdfReader(str(out))
    assert len(reader.pages) == 2
    assert reader.pages[0].rotation == 90
    assert reader.pages[1].rotation == 180
    meta = read_metadata(str(out))
    assert meta.author == ""
    assert meta.title == ""


def test_true_redaction_destroys_selectable_text_and_burns_black_pixels(tmp_path: Path) -> None:
    src = tmp_path / "ssn.pdf"
    out = tmp_path / "redacted.pdf"
    _create_text_pdf(src, ["SSN 123-45-6789", "Safe Page 2"])

    # Verify original page 1 text is extractable before redaction
    assert "123-45-6789" in (PdfReader(str(src)).pages[0].extract_text() or "")

    apply_true_redactions(
        str(src),
        {1: [RedactionRect(x=0.05, y=0.05, width=0.90, height=0.30)]},
        str(out),
        dpi=150,
        strip_metadata=True,
    )

    reader = PdfReader(str(out))
    assert len(reader.pages) == 2
    # Page 1 text layer is completely gone!
    assert "123-45-6789" not in (reader.pages[0].extract_text() or "")
    # Page 2 (unredacted) remains crisp selectable vector text!
    assert "Safe Page 2" in (reader.pages[1].extract_text() or "")

    # Verify rendered redacted area is solid black
    rendered = render_page_image(str(out), 0, dpi=100)
    w, h = rendered.size
    pixel = rendered.getpixel((int(w * 0.5), int(h * 0.18)))
    assert max(pixel) < 15, f"Expected burned black pixel, got {pixel}"


def test_sign_and_fill_flattens_signature_and_text(tmp_path: Path) -> None:
    src = tmp_path / "lease.pdf"
    out = tmp_path / "signed.pdf"
    _create_text_pdf(src, ["Sign below:"])

    sig_img = render_typed_signature("Jane Doe", color="#1d4ed8")
    apply_annotations(
        str(src),
        [
            PageAnnotation(page_number=1, kind="signature", x=0.2, y=0.6, width=0.4, height=0.12, image=sig_img),
            PageAnnotation(page_number=1, kind="text", x=0.2, y=0.75, width=0.3, height=0.05, text="2026-12-11"),
        ],
        str(out),
        dpi=150,
        strip_metadata=True,
    )
    assert len(PdfReader(str(out)).pages) == 1
    assert out.stat().st_size > 1000


def test_strip_metadata_and_compress(tmp_path: Path) -> None:
    src = tmp_path / "meta.pdf"
    clean = tmp_path / "clean.pdf"
    comp = tmp_path / "comp.pdf"
    _create_text_pdf(src, ["Metadata Test"], author="Hidden Name")

    before = read_metadata(str(src))
    assert before.author == "Hidden Name"

    strip_metadata_only(str(src), str(clean))
    after = read_metadata(str(clean))
    assert after.author == ""
    assert after.creator == ""

    old_sz, new_sz = compress_pdf(str(src), str(comp), dpi=108, jpeg_quality=65, strip_metadata=True)
    assert old_sz > 0 and new_sz > 0
    assert len(PdfReader(str(comp)).pages) == 1


def test_scan_photo_enhancement_and_pdf_build(tmp_path: Path) -> None:
    img_path = tmp_path / "receipt.jpg"
    out_pdf = tmp_path / "scan.pdf"

    # Simulate a slightly dim paper photo with dark ink
    img = Image.new("RGB", (600, 800), (195, 195, 190))
    draw = ImageDraw.Draw(img)
    draw.rectangle([100, 120, 500, 160], fill=(40, 40, 40))
    img.save(img_path, format="JPEG", quality=90)

    build_pdf_from_scans(
        [ScanPageSpec(path=str(img_path), filter_mode="document-bw", rotation=0, crop=CropMargins(0.05, 0.05, 0.05, 0.05))],
        str(out_pdf),
        page_mode="a4",
        strip_metadata=True,
    )
    reader = PdfReader(str(out_pdf))
    assert len(reader.pages) == 1
    assert read_metadata(str(out_pdf)).author == ""
