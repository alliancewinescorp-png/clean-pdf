"""
ClearPDF Desktop Engine — 100% local, zero-network PDF & image processing.

ZERO network libraries are imported anywhere in this application.
All PDF reading/writing uses local pypdf, pypdfium2 (PDFium), and Pillow.
"""

from __future__ import annotations

import io
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps
from pypdf import PdfReader, PdfWriter
from pypdf.constants import UserAccessPermissions

from .security import (
    VERIFICATION_META_KEY,
    LegalSignConfig,
    LegalSignResult,
    build_signed_manifest_entry,
    compute_overall_doc_digest,
    compute_page_hashes_from_writer,
    generate_document_password,
    load_id_document_images,
    load_or_create_signer_identity,
    read_verification_manifest,
    render_verification_certificate_pages,
    utc_now_iso,
)


@dataclass
class OrganizedPage:
    source_path: str
    page_index: int  # 0-based
    rotation: int = 0  # 0 | 90 | 180 | 270
    selected: bool = False
    password: str | None = None


@dataclass
class RedactionRect:
    """Normalized 0..1 coordinates relative to page width and height."""

    x: float
    y: float
    width: float
    height: float


@dataclass
class PageAnnotation:
    """Signature image or text annotation placed on a 1-based page number."""

    page_number: int
    kind: str  # "signature" | "text"
    x: float  # normalized 0..1
    y: float  # normalized 0..1
    width: float  # normalized 0..1
    height: float  # normalized 0..1
    image: Image.Image | None = None
    text: str = ""
    font_size: int = 16
    color: str = "#0f172a"


@dataclass
class PdfMetadataInfo:
    title: str
    author: str
    subject: str
    keywords: str
    creator: str
    producer: str
    creation_date: str
    modification_date: str
    page_count: int
    file_size: int


@dataclass
class CropMargins:
    top: float = 0.0
    bottom: float = 0.0
    left: float = 0.0
    right: float = 0.0


@dataclass
class ScanPageSpec:
    path: str
    filter_mode: str = "document-bw"  # original | document-bw | grayscale | boost
    rotation: int = 0  # 0 | 90 | 180 | 270
    crop: CropMargins = field(default_factory=CropMargins)


def format_bytes(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def is_pdf_encrypted(pdf_path: str) -> bool:
    """Return True if the PDF requires a password to open."""
    reader = PdfReader(pdf_path)
    if not reader.is_encrypted:
        return False
    # Some PDFs have an empty user password (permissions-only lock)
    try:
        return reader.decrypt("") == 0
    except Exception:
        return True


def open_pdf_reader(pdf_path: str, password: str | None = None) -> PdfReader:
    """Open a PDF with PdfReader, decrypting with password if encrypted."""
    reader = PdfReader(pdf_path)
    if reader.is_encrypted:
        pw = password if password is not None else ""
        res = reader.decrypt(pw)
        if res == 0:
            raise ValueError("Password required or incorrect password for this PDF.")
    return reader


def get_page_count(pdf_path: str, password: str | None = None) -> int:
    reader = open_pdf_reader(pdf_path, password=password)
    return len(reader.pages)


def render_page_image(pdf_path: str, page_index: int, dpi: int = 150, password: str | None = None) -> Image.Image:
    """Render a 0-based PDF page to an RGB Pillow Image via local PDFium."""
    doc = pdfium.PdfDocument(pdf_path, password=password)
    try:
        page = doc[page_index]
        scale = dpi / 72.0
        bitmap = page.render(scale=scale)
        pil_img = bitmap.to_pil()
        if pil_img.mode != "RGB":
            bg = Image.new("RGB", pil_img.size, (255, 255, 255))
            if pil_img.mode == "RGBA":
                bg.paste(pil_img, mask=pil_img.split()[3])
            else:
                bg.paste(pil_img)
            pil_img = bg
        return pil_img.copy()
    finally:
        doc.close()


def render_thumbnails(pdf_path: str, max_width: int = 160, password: str | None = None) -> list[Image.Image]:
    doc = pdfium.PdfDocument(pdf_path, password=password)
    thumbs: list[Image.Image] = []
    try:
        for i in range(len(doc)):
            page = doc[i]
            w_pt, _ = page.get_size()
            scale = min(1.5, max(0.15, max_width / max(w_pt, 1.0)))
            pil_img = page.render(scale=scale).to_pil().convert("RGB")
            thumbs.append(pil_img.copy())
        return thumbs
    finally:
        doc.close()


def _encrypt_writer(
    writer: PdfWriter,
    recipient_password: str,
    owner_password: str | None = None,
    allow_printing: bool = True,
) -> tuple[str, str]:
    """Apply AES-256 encryption with Recipient (open) PW and Provider/Owner lock PW."""
    user_pw = recipient_password
    owner_pw = owner_password.strip() if owner_password and owner_password.strip() else generate_document_password()
    if owner_pw == user_pw:
        owner_pw = generate_document_password()
    perms = (
        UserAccessPermissions.PRINT | UserAccessPermissions.PRINT_TO_REPRESENTATION
        if allow_printing
        else UserAccessPermissions(0)
    )
    writer.encrypt(
        user_password=user_pw,
        owner_password=owner_pw,
        algorithm="AES-256",
        permissions_flag=perms,
    )
    return user_pw, owner_pw


def protect_pdf_with_password(
    pdf_path: str,
    output_path: str,
    recipient_password: str,
    owner_password: str | None = None,
    input_password: str | None = None,
    allow_printing: bool = True,
) -> tuple[str, str]:
    """Encrypt any existing PDF with AES-256 password protection while preserving verification metadata."""
    if not recipient_password:
        raise ValueError("Recipient Open Password cannot be empty.")
    reader = open_pdf_reader(pdf_path, password=input_password)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    # Preserve existing metadata (including any ClearPDF verification manifest)
    if reader.metadata:
        meta_copy = {str(k): str(v) for k, v in reader.metadata.items() if v is not None}
        if meta_copy:
            writer.add_metadata(meta_copy)
    user_pw, owner_pw = _encrypt_writer(writer, recipient_password, owner_password, allow_printing=allow_printing)
    with open(output_path, "wb") as fh:
        writer.write(fh)
    return user_pw, owner_pw


def _strip_writer_metadata(writer: PdfWriter) -> None:
    writer.add_metadata(
        {
            "/Title": "",
            "/Author": "",
            "/Subject": "",
            "/Keywords": "",
            "/Creator": "",
            "/Producer": "",
        }
    )
    if "/Metadata" in writer.root_object:
        del writer.root_object["/Metadata"]


def _image_to_single_pdf_page(img: Image.Image, target_w_pt: float, target_h_pt: float, jpeg_quality: int | None = None):
    """Convert an RGB PIL Image into a single pypdf PageObject sized to exact points."""
    buf = io.BytesIO()
    rgb = img.convert("RGB")
    # Resolution chosen so width_px / resolution * 72 == target_w_pt
    res_x = max(36.0, rgb.width * 72.0 / max(target_w_pt, 1.0))
    save_kwargs: dict[str, object] = {"format": "PDF", "resolution": res_x}
    if jpeg_quality is not None:
        save_kwargs["quality"] = jpeg_quality
    rgb.save(buf, **save_kwargs)
    buf.seek(0)
    page = PdfReader(buf).pages[0]
    # Scale gently if aspect rounding differed by a fraction of a point
    cur_w = float(page.mediabox.width)
    cur_h = float(page.mediabox.height)
    if cur_w > 0 and cur_h > 0 and (abs(cur_w - target_w_pt) > 1.0 or abs(cur_h - target_h_pt) > 1.0):
        page.scale_to(target_w_pt, target_h_pt)
    return page


def build_organized_pdf(
    pages: list[OrganizedPage],
    output_path: str,
    strip_metadata: bool = True,
) -> None:
    if not pages:
        raise ValueError("Select at least one page to export.")

    readers: dict[str, PdfReader] = {}
    writer = PdfWriter()

    for spec in pages:
        reader = readers.get(spec.source_path)
        if reader is None:
            reader = open_pdf_reader(spec.source_path, password=spec.password)
            readers[spec.source_path] = reader
        page = reader.pages[spec.page_index]
        added = writer.add_page(page)
        if spec.rotation % 360 != 0:
            added.rotate(spec.rotation % 360)

    if strip_metadata:
        _strip_writer_metadata(writer)

    with open(output_path, "wb") as fh:
        writer.write(fh)


def apply_true_redactions(
    pdf_path: str,
    redactions_by_page: dict[int, list[RedactionRect]],
    output_path: str,
    dpi: int = 200,
    strip_metadata: bool = True,
    password: str | None = None,
) -> None:
    """
    True Pixel-Burn Redaction:
    Pages with redaction boxes are rasterized via PDFium at high DPI and solid
    black pixels are burned directly over the sensitive region, physically
    destroying the underlying text/vector layer. Unredacted pages remain crisp vectors.
    """
    reader = open_pdf_reader(pdf_path, password=password)
    writer = PdfWriter()

    for idx, src_page in enumerate(reader.pages):
        page_num = idx + 1
        rects = redactions_by_page.get(page_num, [])
        if not rects:
            writer.add_page(src_page)
            continue

        img = render_page_image(pdf_path, idx, dpi=dpi, password=password)
        draw = ImageDraw.Draw(img)
        w, h = img.size
        for r in rects:
            x0 = max(0, int(r.x * w))
            y0 = max(0, int(r.y * h))
            x1 = min(w, int((r.x + r.width) * w))
            y1 = min(h, int((r.y + r.height) * h))
            draw.rectangle([x0, y0, x1, y1], fill=(0, 0, 0))

        target_w = float(src_page.mediabox.width)
        target_h = float(src_page.mediabox.height)
        flat_page = _image_to_single_pdf_page(img, target_w, target_h)
        writer.add_page(flat_page)

    if strip_metadata:
        _strip_writer_metadata(writer)

    with open(output_path, "wb") as fh:
        writer.write(fh)


def _load_system_font(size: int, italic: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    win_fonts = Path(os.environ.get("WINDIR", "C:\\Windows")) / "Fonts"
    candidates = (
        ["georgiai.ttf", "timesi.ttf", "ariali.ttf"]
        if italic
        else ["segoeui.ttf", "arial.ttf", "calibri.ttf"]
    )
    for name in candidates:
        path = win_fonts / name
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def render_typed_signature(text: str, color: str = "#0f172a") -> Image.Image:
    """Render a clean italic signature onto a transparent RGBA image."""
    img = Image.new("RGBA", (640, 180), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = _load_system_font(66, italic=True)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = max(10, (640 - tw) // 2)
    y = max(10, (180 - th) // 2 - bbox[1])
    draw.text((x, y), text, fill=color, font=font)
    return img


def apply_annotations(
    pdf_path: str,
    annotations: list[PageAnnotation],
    output_path: str,
    dpi: int = 210,
    strip_metadata: bool = False,
    password: str | None = None,
) -> None:
    """Flatten signatures and text annotations onto their target PDF pages."""
    reader = open_pdf_reader(pdf_path, password=password)
    writer = PdfWriter()

    by_page: dict[int, list[PageAnnotation]] = {}
    for ann in annotations:
        by_page.setdefault(ann.page_number, []).append(ann)

    for idx, src_page in enumerate(reader.pages):
        page_num = idx + 1
        items = by_page.get(page_num, [])
        if not items:
            writer.add_page(src_page)
            continue

        base = render_page_image(pdf_path, idx, dpi=dpi, password=password).convert("RGBA")
        w, h = base.size
        draw = ImageDraw.Draw(base)

        for ann in items:
            if ann.kind == "signature" and ann.image is not None:
                sig_w = max(16, int(ann.width * w))
                sig_h = max(12, int(ann.height * h))
                resized = ann.image.convert("RGBA").resize((sig_w, sig_h), Image.Resampling.LANCZOS)
                px = max(0, min(w - sig_w, int(ann.x * w)))
                py = max(0, min(h - sig_h, int(ann.y * h)))
                base.alpha_composite(resized, dest=(px, py))
            elif ann.kind == "text" and ann.text.strip():
                px = max(0, int(ann.x * w))
                py = max(0, int(ann.y * h))
                scaled_px = max(12, int(ann.font_size * (dpi / 72.0)))
                font = _load_system_font(scaled_px, italic=False)
                draw.multiline_text((px, py), ann.text, fill=ann.color, font=font)

        target_w = float(src_page.mediabox.width)
        target_h = float(src_page.mediabox.height)
        flat_page = _image_to_single_pdf_page(base.convert("RGB"), target_w, target_h)
        writer.add_page(flat_page)

    if strip_metadata:
        _strip_writer_metadata(writer)

    with open(output_path, "wb") as fh:
        writer.write(fh)


def apply_legal_signature(
    pdf_path: str,
    annotations: list[PageAnnotation],
    output_path: str,
    config: LegalSignConfig,
    input_password: str | None = None,
    dpi: int = 210,
    strip_metadata: bool = True,
) -> LegalSignResult:
    """
    Create a Password-Secured Legal PDF with:
    1. Flattened signatures & text annotations (preserving unannotated pages & any prior signer's ID certificate)
    2. Attached Photo ID (scanned PDF of Driver's License/Passport OR image) bound onto an official
       Execution & Identity Verification Certificate appendix page
    3. Cryptographic ECDSA P-256 signer seal chained to any prior signer stages (Provider -> Recipient)
    4. AES-256 Password Protection (Recipient/Open Password + Owner/Permissions Lock Password)
    """
    if not config.signer_name.strip():
        raise ValueError("Enter the Signer's Full Legal Name for legal verification.")
    if not config.id_document_path.strip():
        raise ValueError("Attach a scanned PDF or photo of the signer's Government Photo ID (DL or Passport).")

    reader = open_pdf_reader(pdf_path, password=input_password)
    prior_manifest = read_verification_manifest(reader)
    prior_stages: list[dict] = list(prior_manifest["stages"]) if prior_manifest else []
    stage_number = len(prior_stages) + 1
    previous_stage_digest: str | None = None
    protected_cert_indices: set[int] = set()
    base_contract_page_count = len(reader.pages)

    if prior_stages:
        last_stage = prior_stages[-1]
        previous_stage_digest = str(last_stage.get("stage_digest", "")) or None
        base_contract_page_count = int(
            last_stage.get("payload", {}).get("base_contract_page_count", len(reader.pages))
        )
        for st in prior_stages:
            for ci in st.get("payload", {}).get("certificate_page_indices", []):
                protected_cert_indices.add(int(ci))

    # Prevent accidentally annotating over a prior party's immutable ID verification certificate
    for ann in annotations:
        if (ann.page_number - 1) in protected_cert_indices:
            raise ValueError(
                f"Page {ann.page_number} is a prior signer's Identity Verification Certificate and cannot be altered."
            )

    writer = PdfWriter()
    by_page: dict[int, list[PageAnnotation]] = {}
    for ann in annotations:
        by_page.setdefault(ann.page_number, []).append(ann)

    annotated_page_indices: list[int] = []
    signature_preview: Image.Image | None = None
    for ann in annotations:
        if ann.kind == "signature" and ann.image is not None:
            signature_preview = ann.image.copy()
            break

    for idx, src_page in enumerate(reader.pages):
        page_num = idx + 1
        items = by_page.get(page_num, [])
        if not items:
            writer.add_page(src_page)
            continue

        annotated_page_indices.append(idx)
        base = render_page_image(pdf_path, idx, dpi=dpi, password=input_password).convert("RGBA")
        w, h = base.size
        draw = ImageDraw.Draw(base)

        for ann in items:
            if ann.kind == "signature" and ann.image is not None:
                sig_w = max(16, int(ann.width * w))
                sig_h = max(12, int(ann.height * h))
                resized = ann.image.convert("RGBA").resize((sig_w, sig_h), Image.Resampling.LANCZOS)
                px = max(0, min(w - sig_w, int(ann.x * w)))
                py = max(0, min(h - sig_h, int(ann.y * h)))
                base.alpha_composite(resized, dest=(px, py))
            elif ann.kind == "text" and ann.text.strip():
                px = max(0, int(ann.x * w))
                py = max(0, int(ann.y * h))
                scaled_px = max(12, int(ann.font_size * (dpi / 72.0)))
                font = _load_system_font(scaled_px, italic=False)
                draw.multiline_text((px, py), ann.text, fill=ann.color, font=font)

        target_w = float(src_page.mediabox.width)
        target_h = float(src_page.mediabox.height)
        flat_page = _image_to_single_pdf_page(base.convert("RGB"), target_w, target_h)
        writer.add_page(flat_page)

    # Hash contract pages before appending this stage's certificate so the certificate prints the contract digest
    pre_cert_hashes = compute_page_hashes_from_writer(writer)
    contract_digest = compute_overall_doc_digest(pre_cert_hashes)

    signed_at_utc = utc_now_iso()
    identity = load_or_create_signer_identity(key_path=config.key_path)

    wm_label = f"FOR VERIFICATION ONLY · {signed_at_utc[:10]} · DOC {contract_digest[:8]}"
    id_images, id_images_sha256 = load_id_document_images(
        config.id_document_path,
        watermark=config.watermark_id,
        watermark_text=wm_label,
    )

    cert_imgs = render_verification_certificate_pages(
        stage_number=stage_number,
        signer_name=config.signer_name.strip(),
        signer_role=config.signer_role.strip(),
        id_type=config.id_type.strip(),
        id_reference=config.id_reference.strip(),
        signed_at_utc=signed_at_utc,
        signer_fingerprint=identity.fingerprint,
        contract_digest=contract_digest,
        previous_stage_hash=previous_stage_digest,
        id_images=id_images,
        signature_preview=signature_preview,
    )

    cert_page_indices: list[int] = []
    for cert_img in cert_imgs:
        cert_idx = len(writer.pages)
        cert_page = _image_to_single_pdf_page(cert_img, 612.0, 792.0, jpeg_quality=90)
        writer.add_page(cert_page)
        cert_page_indices.append(cert_idx)

    # Recompute final per-page hashes across ALL pages (contract + prior certs + new cert)
    all_page_hashes = compute_page_hashes_from_writer(writer)
    final_doc_sha256 = compute_overall_doc_digest(all_page_hashes)

    new_stage_entry = build_signed_manifest_entry(
        identity=identity,
        stage_number=stage_number,
        config=config,
        signed_at_utc=signed_at_utc,
        all_page_hashes=all_page_hashes,
        annotated_page_indices=annotated_page_indices,
        certificate_page_indices=cert_page_indices,
        base_contract_page_count=base_contract_page_count,
        id_images_sha256=id_images_sha256,
        previous_stage_digest=previous_stage_digest,
    )

    full_manifest = {
        "schema_version": 1,
        "app": "ClearPDF",
        "stages": prior_stages + [new_stage_entry],
    }

    if strip_metadata:
        _strip_writer_metadata(writer)
    writer.add_metadata({VERIFICATION_META_KEY: json.dumps(full_manifest, separators=(",", ":"), ensure_ascii=True)})

    # Apply AES-256 Password Protection (optional if recipient_password was left empty, or auto-issued)
    recipient_pw = config.recipient_password.strip()
    owner_pw = config.owner_password.strip()
    if recipient_pw:
        recipient_pw, owner_pw = _encrypt_writer(
            writer,
            recipient_password=recipient_pw,
            owner_password=owner_pw or None,
            allow_printing=config.allow_printing,
        )

    with open(output_path, "wb") as fh:
        writer.write(fh)

    return LegalSignResult(
        output_path=output_path,
        stage_number=stage_number,
        recipient_password=recipient_pw,
        owner_password=owner_pw,
        signer_fingerprint=identity.fingerprint,
        document_sha256=final_doc_sha256,
        signed_at_utc=signed_at_utc,
        certificate_page_numbers=[i + 1 for i in cert_page_indices],
    )


def read_metadata(pdf_path: str, password: str | None = None) -> PdfMetadataInfo:
    reader = open_pdf_reader(pdf_path, password=password)
    meta = reader.metadata or {}

    def _get(key: str) -> str:
        val = meta.get(key)
        return str(val) if val is not None else ""

    return PdfMetadataInfo(
        title=_get("/Title"),
        author=_get("/Author"),
        subject=_get("/Subject"),
        keywords=_get("/Keywords"),
        creator=_get("/Creator"),
        producer=_get("/Producer"),
        creation_date=_get("/CreationDate"),
        modification_date=_get("/ModDate"),
        page_count=len(reader.pages),
        file_size=os.path.getsize(pdf_path),
    )


def strip_metadata_only(pdf_path: str, output_path: str, password: str | None = None) -> tuple[int, int]:
    """Lossless copy of all pages with metadata and XMP completely removed."""
    original_size = os.path.getsize(pdf_path)
    reader = open_pdf_reader(pdf_path, password=password)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    _strip_writer_metadata(writer)
    with open(output_path, "wb") as fh:
        writer.write(fh)
    return original_size, os.path.getsize(output_path)


def compress_pdf(
    pdf_path: str,
    output_path: str,
    dpi: int = 144,
    jpeg_quality: int = 75,
    strip_metadata: bool = True,
    progress_cb: Callable[[int, int], None] | None = None,
    password: str | None = None,
) -> tuple[int, int]:
    """Re-encode pages as optimized JPEG pages inside a fresh PDF."""
    original_size = os.path.getsize(pdf_path)
    reader = open_pdf_reader(pdf_path, password=password)
    writer = PdfWriter()
    total = len(reader.pages)

    for idx, src_page in enumerate(reader.pages):
        if progress_cb is not None:
            progress_cb(idx + 1, total)
        img = render_page_image(pdf_path, idx, dpi=dpi, password=password)
        # Re-compress through JPEG buffer so PDF embeds compact DCT stream
        jpg_buf = io.BytesIO()
        img.save(jpg_buf, format="JPEG", quality=jpeg_quality, optimize=True)
        jpg_buf.seek(0)
        recompressed = Image.open(jpg_buf).convert("RGB")
        target_w = float(src_page.mediabox.width)
        target_h = float(src_page.mediabox.height)
        page = _image_to_single_pdf_page(recompressed, target_w, target_h, jpeg_quality=jpeg_quality)
        writer.add_page(page)

    if strip_metadata:
        _strip_writer_metadata(writer)

    with open(output_path, "wb") as fh:
        writer.write(fh)

    return original_size, os.path.getsize(output_path)


def process_scan_image(
    image_path: str,
    filter_mode: str = "document-bw",
    rotation: int = 0,
    crop: CropMargins | None = None,
    max_dim: int = 2000,
) -> Image.Image:
    """Apply EXIF orientation, crop, rotation, and adaptive document enhancement."""
    img = ImageOps.exif_transpose(Image.open(image_path)).convert("RGB")

    if crop is not None:
        w, h = img.size
        left = int(w * max(0.0, min(0.4, crop.left)))
        right = int(w * (1.0 - max(0.0, min(0.4, crop.right))))
        top = int(h * max(0.0, min(0.4, crop.top)))
        bottom = int(h * (1.0 - max(0.0, min(0.4, crop.bottom))))
        if right - left >= 20 and bottom - top >= 20:
            img = img.crop((left, top, right, bottom))

    norm_rot = rotation % 360
    if norm_rot != 0:
        img = img.rotate(-norm_rot, expand=True)

    if max(img.size) > max_dim:
        img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

    if filter_mode == "grayscale":
        return ImageOps.grayscale(img).convert("RGB")

    if filter_mode == "boost":
        img = ImageEnhance.Contrast(img).enhance(1.35)
        img = ImageEnhance.Brightness(img).enhance(1.08)
        return img

    if filter_mode == "document-bw":
        gray = ImageOps.grayscale(img)
        hist = gray.histogram()
        total = max(1, sum(hist))
        acc = 0
        white_point = 220
        for val, count in enumerate(hist):
            acc += count
            if acc >= total * 0.78:
                white_point = max(120, val)
                break
        black_point = max(0, int(white_point * 0.42))
        span = max(1, white_point - black_point)

        lut: list[int] = []
        for v in range(256):
            norm = max(0.0, min(1.0, (v - black_point) / span))
            curved = 2 * norm * norm if norm < 0.5 else 1 - ((-2 * norm + 2) ** 2) / 2
            lut.append(max(0, min(255, int(round(curved * 255)))))

        cleaned = gray.point(lut)
        return cleaned.convert("RGB")

    return img


def build_pdf_from_scans(
    scans: list[ScanPageSpec],
    output_path: str,
    page_mode: str = "a4",  # a4 | letter | auto
    strip_metadata: bool = True,
) -> None:
    if not scans:
        raise ValueError("Add at least one image or scan first.")

    writer = PdfWriter()
    for spec in scans:
        processed = process_scan_image(
            spec.path,
            filter_mode=spec.filter_mode,
            rotation=spec.rotation,
            crop=spec.crop,
            max_dim=2200,
        )
        if page_mode == "auto":
            target_w = 595.28
            target_h = target_w * (processed.height / max(1, processed.width))
            canvas = processed
        else:
            portrait = (595.28, 841.89) if page_mode == "a4" else (612.0, 792.0)
            is_landscape = processed.width > processed.height
            target_w, target_h = (portrait[1], portrait[0]) if is_landscape else portrait

            # Render onto a clean white page at 180 DPI with margins
            dpi = 180
            pw = int(round(target_w * dpi / 72.0))
            ph = int(round(target_h * dpi / 72.0))
            margin = int(round(24 * dpi / 72.0))
            canvas = Image.new("RGB", (pw, ph), (255, 255, 255))
            fit = processed.copy()
            fit.thumbnail((pw - 2 * margin, ph - 2 * margin), Image.Resampling.LANCZOS)
            canvas.paste(fit, ((pw - fit.width) // 2, (ph - fit.height) // 2))

        page = _image_to_single_pdf_page(canvas, target_w, target_h, jpeg_quality=88)
        writer.add_page(page)

    if strip_metadata:
        _strip_writer_metadata(writer)

    with open(output_path, "wb") as fh:
        writer.write(fh)
