"""
ClearPDF Legal Security & Verification Module — 100% Local, Zero-Network.

Provides:
- Persistent local ECDSA P-256 (SECP256R1) signer identity keypair & fingerprint
- Cryptographically secure random password generation (for Recipient/Provider PWs)
- Cross-platform deterministic PDF page content hashing (compatible with ClearPDF Android)
- Photo ID attachment loader (supports scanned PDFs of DL/Passport AND image files)
- Optional anti-reuse diagonal verification watermark on embedded ID copies
- Official Execution & Identity Verification Certificate page generator
- Multi-stage tamper-evident manifest signing & verification (Provider -> Recipient chain)

ZERO network libraries are imported anywhere in this module.
"""

from __future__ import annotations

import base64
import datetime
import hashlib
import io
import json
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from PIL import Image, ImageDraw, ImageFont, ImageOps
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, IndirectObject, NameObject

VERIFICATION_META_KEY = "/ClearPDF_Verification"
SCHEMA_VERSION = 1

# Exclude visually ambiguous characters (0, O, 1, I, l) for easy voice/SMS handoff
_PW_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"


@dataclass
class SignerIdentity:
    """Local ECDSA P-256 signing keypair."""

    private_key: ec.EllipticCurvePrivateKey
    public_key_spki_b64: str
    fingerprint: str  # Human-readable SHA-256 fingerprint (XXXX-XXXX-XXXX-XXXX-XXXX-XXXX)
    key_path: Path


@dataclass
class LegalSignConfig:
    """Parameters for legally binding execution with photo ID & password protection."""

    signer_name: str
    signer_role: str = "Provider / Issuer"  # Provider / Issuer | Recipient / Tenant | Co-Signer | Witness
    id_type: str = "Driver's License"  # Driver's License | Passport | National / State ID | Other
    id_document_path: str = ""  # Path to scanned PDF or image of Photo ID
    id_reference: str = ""  # Optional last-4 or reference label
    watermark_id: bool = True
    recipient_password: str = ""  # Required to open the PDF
    owner_password: str = ""  # Permissions/lock password (auto-generated if blank)
    allow_printing: bool = True
    key_path: Path | None = None  # Optional override (used in tests)


@dataclass
class StageVerificationResult:
    stage_number: int
    signer_name: str
    signer_role: str
    id_type: str
    id_reference: str
    signed_at_utc: str
    key_fingerprint: str
    signature_valid: bool
    id_page_intact: bool
    contract_pages_intact: bool
    chain_link_valid: bool
    id_page_indices: list[int] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.signature_valid and self.id_page_intact and self.contract_pages_intact and self.chain_link_valid


@dataclass
class VerificationReport:
    status: str  # "VALID" | "TAMPERED" | "UNSIGNED"
    encrypted: bool
    permissions_restricted: bool
    total_pages: int
    stages: list[StageVerificationResult] = field(default_factory=list)
    summary: str = ""


@dataclass
class LegalSignResult:
    output_path: str
    stage_number: int
    recipient_password: str
    owner_password: str
    signer_fingerprint: str
    document_sha256: str
    signed_at_utc: str
    certificate_page_numbers: list[int]


def generate_document_password(groups: int = 4, group_len: int = 4) -> str:
    """Generate a high-entropy, human-readable password (e.g. K7M9-P4X2-R8T5-W3Q6)."""
    parts = ["".join(secrets.choice(_PW_ALPHABET) for _ in range(group_len)) for _ in range(groups)]
    return "-".join(parts)


def format_fingerprint(spki_der: bytes) -> str:
    """Format SHA-256 of SubjectPublicKeyInfo DER into a 24-hex-char grouped fingerprint."""
    digest = hashlib.sha256(spki_der).hexdigest().upper()[:24]
    return "-".join(digest[i : i + 4] for i in range(0, 24, 4))


def default_key_path() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "ClearPDF"
    base.mkdir(parents=True, exist_ok=True)
    return base / "signer_identity_ec256.pem"


def load_or_create_signer_identity(key_path: Path | None = None, force_regenerate: bool = False) -> SignerIdentity:
    """Load the persistent local ECDSA P-256 signer keypair, or create one if missing."""
    path = key_path or default_key_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    private_key: ec.EllipticCurvePrivateKey
    if path.exists() and not force_regenerate:
        pem = path.read_bytes()
        loaded = serialization.load_pem_private_key(pem, password=None)
        if not isinstance(loaded, ec.EllipticCurvePrivateKey):
            raise ValueError("Existing signer key file is not an ECDSA key.")
        private_key = loaded
    else:
        private_key = ec.generate_private_key(ec.SECP256R1())
        pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        path.write_bytes(pem)

    spki_der = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return SignerIdentity(
        private_key=private_key,
        public_key_spki_b64=base64.b64encode(spki_der).decode("ascii"),
        fingerprint=format_fingerprint(spki_der),
        key_path=path,
    )


def _canonical_json(obj: Any) -> bytes:
    """Deterministic UTF-8 JSON encoding shared between Desktop and Android."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def _sign_payload(identity: SignerIdentity, payload: dict[str, Any]) -> str:
    raw = _canonical_json(payload)
    sig_der = identity.private_key.sign(raw, ec.ECDSA(hashes.SHA256()))
    return base64.b64encode(sig_der).decode("ascii")


def _verify_payload_signature(public_key_spki_b64: str, payload: dict[str, Any], signature_b64: str) -> tuple[bool, str]:
    try:
        spki_der = base64.b64decode(public_key_spki_b64)
        pub = serialization.load_der_public_key(spki_der)
        if not isinstance(pub, ec.EllipticCurvePublicKey):
            return False, ""
        fp = format_fingerprint(spki_der)
        sig_der = base64.b64decode(signature_b64)
        pub.verify(sig_der, _canonical_json(payload), ec.ECDSA(hashes.SHA256()))
        return True, fp
    except (InvalidSignature, ValueError, TypeError):
        return False, ""


def _resolve_obj(obj: Any) -> Any:
    while isinstance(obj, IndirectObject):
        obj = obj.get_object()
    return obj


def _extract_page_content_bytes(page: Any) -> bytes:
    """Extract raw decompressed page content stream bytes in order."""
    contents = page.get("/Contents")
    if contents is None:
        return b""
    contents = _resolve_obj(contents)
    chunks: list[bytes] = []
    if isinstance(contents, ArrayObject):
        for item in contents:
            stream_obj = _resolve_obj(item)
            if hasattr(stream_obj, "get_data"):
                chunks.append(stream_obj.get_data())
    elif hasattr(contents, "get_data"):
        chunks.append(contents.get_data())
    return b"".join(chunks)


def _extract_page_xobject_hashes(page: Any) -> list[str]:
    """Extract sorted SHA-256 digests of all direct XObject streams on a page."""
    resources = _resolve_obj(page.get("/Resources"))
    if not resources or "/XObject" not in resources:
        return []
    xobjs = _resolve_obj(resources.get("/XObject"))
    if not xobjs:
        return []
    hashes_list: list[str] = []
    for name in sorted(str(k) for k in xobjs.keys()):
        obj = _resolve_obj(xobjs.get(NameObject(name)))
        if obj is not None and hasattr(obj, "get_data"):
            try:
                data = obj.get_data()
            except Exception:
                data = getattr(obj, "_data", b"") or b""
            subtype = str(obj.get("/Subtype", ""))
            w = int(obj.get("/Width", 0) or 0)
            h = int(obj.get("/Height", 0) or 0)
            h_obj = hashlib.sha256()
            h_obj.update(f"{subtype}|{w}x{h}|".encode("ascii"))
            h_obj.update(data)
            hashes_list.append(h_obj.hexdigest())
    hashes_list.sort()
    return hashes_list


def compute_page_hashes_from_reader(reader: PdfReader) -> list[str]:
    """
    Compute deterministic per-page SHA-256 hashes from a PdfReader.
    Hashes MediaBox integer dimensions + decompressed content streams + sorted XObject digests.
    Identical algorithm is implemented in ClearPDF-Android (LegalSecurity.kt).
    """
    digests: list[str] = []
    for page in reader.pages:
        h = hashlib.sha256()
        w_pt = int(round(float(page.mediabox.width)))
        h_pt = int(round(float(page.mediabox.height)))
        rot = int(page.get("/Rotate", 0) or 0) % 360
        h.update(f"PAGE|{w_pt}x{h_pt}|R{rot}|".encode("ascii"))
        content_bytes = _extract_page_content_bytes(page)
        h.update(hashlib.sha256(content_bytes).hexdigest().encode("ascii"))
        x_hashes = _extract_page_xobject_hashes(page)
        for xh in x_hashes:
            h.update(b"|")
            h.update(xh.encode("ascii"))
        digests.append(h.hexdigest())
    return digests


def compute_page_hashes_from_writer(writer: PdfWriter) -> list[str]:
    """Compute per-page SHA-256 hashes by serializing the writer cleanly to memory."""
    buf = io.BytesIO()
    writer.write(buf)
    buf.seek(0)
    return compute_page_hashes_from_reader(PdfReader(buf))


def compute_overall_doc_digest(page_hashes: list[str]) -> str:
    h = hashlib.sha256()
    h.update("|".join(page_hashes).encode("ascii"))
    return h.hexdigest().upper()


def read_verification_manifest(reader: PdfReader) -> dict[str, Any] | None:
    """Read embedded ClearPDF legal verification JSON from PDF metadata, if present."""
    meta = reader.metadata
    if not meta:
        return None
    raw = meta.get(VERIFICATION_META_KEY)
    if not raw:
        return None
    try:
        parsed = json.loads(str(raw))
        if isinstance(parsed, dict) and isinstance(parsed.get("stages"), list):
            return parsed
    except json.JSONDecodeError:
        return None
    return None


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    win_fonts = Path(os.environ.get("WINDIR", "C:\\Windows")) / "Fonts"
    candidates = (
        ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"]
        if bold
        else ["segoeui.ttf", "arial.ttf", "calibri.ttf"]
    )
    for name in candidates:
        p = win_fonts / name
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def _apply_id_watermark(img: Image.Image, label: str) -> Image.Image:
    """Burn a subtle, legible anti-reuse diagonal watermark across a copy of a photo ID."""
    base = img.convert("RGBA")
    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font_size = max(18, min(42, int(w * 0.036)))
    font = _load_font(font_size, bold=True)

    # Create tiled diagonal watermark sheet
    diag = int((w * w + h * h) ** 0.5)
    tile = Image.new("RGBA", (diag, diag), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(tile)
    step_y = max(90, int(font_size * 4.2))
    step_x = max(280, int(len(label) * font_size * 0.65))
    for y in range(0, diag, step_y):
        offset = (y // step_y % 2) * (step_x // 2)
        for x in range(-step_x, diag + step_x, step_x):
            tdraw.text((x + offset, y), label, fill=(220, 38, 38, 72), font=font)

    rotated = tile.rotate(28, resample=Image.Resampling.BICUBIC)
    cx = (rotated.width - w) // 2
    cy = (rotated.height - h) // 2
    cropped = rotated.crop((cx, cy, cx + w, cy + h))
    overlay = Image.alpha_composite(overlay, cropped)
    return Image.alpha_composite(base, overlay).convert("RGB")


def load_id_document_images(
    id_path: str,
    watermark: bool = True,
    watermark_text: str = "FOR VERIFICATION OF THIS DOCUMENT ONLY",
    max_pages: int = 4,
) -> tuple[list[Image.Image], str]:
    """
    Load a signer's Photo ID from either:
    - a scanned PDF (e.g. front & back of Driver's License or Passport), OR
    - an image file (JPG, PNG, BMP, WebP, TIFF).

    Returns (list_of_rgb_images, combined_sha256_hex).
    """
    path = Path(id_path)
    if not path.exists():
        raise FileNotFoundError(f"Photo ID file not found: {id_path}")

    images: list[Image.Image] = []
    if path.suffix.lower() == ".pdf":
        doc = pdfium.PdfDocument(str(path))
        try:
            count = min(len(doc), max_pages)
            if count == 0:
                raise ValueError("Selected ID PDF has 0 pages.")
            for i in range(count):
                page = doc[i]
                pil_img = page.render(scale=200 / 72.0).to_pil().convert("RGB")
                images.append(pil_img)
        finally:
            doc.close()
    else:
        img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        images.append(img)

    processed: list[Image.Image] = []
    hasher = hashlib.sha256()
    for img in images:
        work = img.copy()
        work.thumbnail((1500, 1100), Image.Resampling.LANCZOS)
        if watermark:
            work = _apply_id_watermark(work, watermark_text)
        buf = io.BytesIO()
        work.save(buf, format="PNG")
        hasher.update(buf.getvalue())
        processed.append(work)

    return processed, hasher.hexdigest().upper()


def render_verification_certificate_pages(
    stage_number: int,
    signer_name: str,
    signer_role: str,
    id_type: str,
    id_reference: str,
    signed_at_utc: str,
    signer_fingerprint: str,
    contract_digest: str,
    previous_stage_hash: str | None,
    id_images: list[Image.Image],
    signature_preview: Image.Image | None,
) -> list[Image.Image]:
    """
    Render 1 (or more, if multi-page ID PDF) crisp 180-DPI Letter/A4-proportioned
    Execution & Identity Verification Certificate pages to append to the signed PDF.
    """
    # Standard 8.5 x 11 in at 180 DPI -> 1530 x 1980 px
    W, H = 1530, 1980
    pages: list[Image.Image] = []

    title_font = _load_font(40, bold=True)
    sub_font = _load_font(24, bold=True)
    label_font = _load_font(22, bold=True)
    body_font = _load_font(22, bold=False)
    mono_font = _load_font(20, bold=False)
    small_font = _load_font(18, bold=False)

    # First certificate page holds metadata + signature preview + up to 2 ID images
    # Extra ID pages (e.g. pages 3-4 of a PDF) spill onto continuation pages cleanly
    chunks: list[list[Image.Image]] = []
    if not id_images:
        chunks.append([])
    else:
        chunks.append(id_images[:2])
        for i in range(2, len(id_images), 2):
            chunks.append(id_images[i : i + 2])

    for chunk_idx, chunk in enumerate(chunks):
        canvas = Image.new("RGB", (W, H), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)

        # Header banner
        draw.rectangle([0, 0, W, 165], fill=(11, 17, 32))
        draw.rectangle([0, 165, W, 175], fill=(16, 185, 129))
        header_title = (
            "LEGAL EXECUTION & IDENTITY VERIFICATION CERTIFICATE"
            if chunk_idx == 0
            else f"IDENTITY VERIFICATION APPENDIX (CONT. — STAGE {stage_number})"
        )
        draw.text((70, 42), header_title, fill=(241, 245, 249), font=title_font)
        draw.text(
            (70, 104),
            f"ClearPDF Local Cryptographic Seal  ·  Stage {stage_number}: {signer_role}",
            fill=(110, 231, 183),
            font=sub_font,
        )

        y = 210
        if chunk_idx == 0:
            # Signer & Verification Metadata Card
            card_h = 435
            draw.rounded_rectangle([70, y, W - 70, y + card_h], radius=16, fill=(248, 250, 252), outline=(203, 213, 225), width=2)

            rows = [
                ("Execution Stage:", f"Stage {stage_number} — {signer_role}"),
                ("Signer Legal Name:", signer_name),
                ("Photo ID Type:", f"{id_type}" + (f"  (Ref: {id_reference})" if id_reference.strip() else "")),
                ("Timestamp (UTC):", signed_at_utc),
                ("Signer Key Fingerprint:", f"ECDSA-P256  {signer_fingerprint}"),
                ("Contract Content SHA-256:", f"{contract_digest[:32]}...{contract_digest[-12:]}"),
                (
                    "Prior Chain Link:",
                    f"Linked to Stage {stage_number - 1} ({previous_stage_hash[:24]}...)"
                    if previous_stage_hash
                    else "Initial Execution (Stage 1 — Document Origin)",
                ),
            ]
            ry = y + 26
            for lbl, val in rows:
                draw.text((100, ry), lbl, fill=(71, 85, 105), font=label_font)
                draw.text((440, ry), val, fill=(15, 23, 42), font=mono_font if "SHA" in lbl or "Fingerprint" in lbl else body_font)
                ry += 54

            y += card_h + 28

            # Signature on Record Box
            if signature_preview is not None:
                sig_box_h = 175
                draw.rounded_rectangle([70, y, W - 70, y + sig_box_h], radius=14, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
                draw.text((100, y + 14), "Signature Recorded on Document:", fill=(71, 85, 105), font=label_font)
                sig_fit = signature_preview.convert("RGBA")
                sig_fit.thumbnail((520, 115), Image.Resampling.LANCZOS)
                bg_sig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                sx = 120
                sy = y + 50
                bg_sig.paste(sig_fit, (sx, sy), sig_fit)
                canvas = Image.alpha_composite(canvas.convert("RGBA"), bg_sig).convert("RGB")
                draw = ImageDraw.Draw(canvas)
                draw.text(
                    (700, y + 58),
                    f"Signed by: {signer_name}\nRole: {signer_role}\nKey: {signer_fingerprint}",
                    fill=(30, 41, 59),
                    font=small_font,
                )
                y += sig_box_h + 28

        # Attached Photo ID Section
        draw.text((70, y), f"Attached Government Photo ID ({id_type}):", fill=(15, 23, 42), font=sub_font)
        y += 42

        avail_h = H - y - 130
        if len(chunk) == 1:
            box_h = avail_h
            img = chunk[0].copy()
            img.thumbnail((W - 180, box_h - 30), Image.Resampling.LANCZOS)
            draw.rounded_rectangle([70, y, W - 70, y + box_h], radius=14, fill=(248, 250, 252), outline=(148, 163, 184), width=2)
            px = 70 + ((W - 140) - img.width) // 2
            py = y + (box_h - img.height) // 2
            canvas.paste(img, (px, py))
        elif len(chunk) >= 2:
            slot_h = (avail_h - 24) // 2
            for slot_i, raw_img in enumerate(chunk[:2]):
                sy = y + slot_i * (slot_h + 24)
                img = raw_img.copy()
                img.thumbnail((W - 180, slot_h - 24), Image.Resampling.LANCZOS)
                draw.rounded_rectangle([70, sy, W - 70, sy + slot_h], radius=12, fill=(248, 250, 252), outline=(148, 163, 184), width=2)
                px = 70 + ((W - 140) - img.width) // 2
                py = sy + (slot_h - img.height) // 2
                canvas.paste(img, (px, py))

        # Footer verification instructions
        draw.line([(70, H - 102), (W - 70, H - 102)], fill=(203, 213, 225), width=2)
        draw.text(
            (70, H - 84),
            "TAMPER-EVIDENT SEAL: Open this PDF in ClearPDF (Desktop or Android) -> 'Verify & Security' to cryptographically verify",
            fill=(71, 85, 105),
            font=small_font,
        )
        draw.text(
            (70, H - 56),
            "that every contract page and attached Photo ID is unmodified and matches the signer's out-of-band Key Fingerprint.",
            fill=(71, 85, 105),
            font=small_font,
        )
        pages.append(canvas)

    return pages


def build_signed_manifest_entry(
    identity: SignerIdentity,
    stage_number: int,
    config: LegalSignConfig,
    signed_at_utc: str,
    all_page_hashes: list[str],
    annotated_page_indices: list[int],
    certificate_page_indices: list[int],
    base_contract_page_count: int,
    id_images_sha256: str,
    previous_stage_digest: str | None,
) -> dict[str, Any]:
    """Create a cryptographically signed stage record to embed into the PDF manifest."""
    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "stage_number": stage_number,
        "signer_name": config.signer_name.strip(),
        "signer_role": config.signer_role.strip(),
        "id_type": config.id_type.strip(),
        "id_reference": config.id_reference.strip(),
        "signed_at_utc": signed_at_utc,
        "key_algorithm": "ECDSA-P256-SHA256",
        "key_fingerprint": identity.fingerprint,
        "base_contract_page_count": base_contract_page_count,
        "annotated_page_indices": sorted(set(annotated_page_indices)),
        "certificate_page_indices": list(certificate_page_indices),
        "id_images_sha256": id_images_sha256,
        "page_hashes": list(all_page_hashes),
        "document_sha256": compute_overall_doc_digest(all_page_hashes),
        "previous_stage_digest": previous_stage_digest or "",
    }
    signature_b64 = _sign_payload(identity, payload)
    stage_digest = hashlib.sha256(_canonical_json(payload)).hexdigest().upper()
    return {
        "payload": payload,
        "public_key_spki_b64": identity.public_key_spki_b64,
        "signature_b64": signature_b64,
        "stage_digest": stage_digest,
    }


def verify_legal_pdf(pdf_path: str, password: str | None = None) -> VerificationReport:
    """
    Cryptographically verify a ClearPDF legal document (1-party or multi-party).

    Checks:
    1. Encryption & permission restrictions
    2. Presence of embedded ClearPDF Legal Verification manifest
    3. ECDSA P-256 signature validity & public key fingerprint consistency for every stage
    4. Multi-stage chain integrity (each stage links to previous stage's digest)
    5. Per-page tamper detection:
       - Every stage's own Certificate + Photo ID pages must be 100% unmodified
       - For the latest stage, EVERY page in the PDF must match 100%
       - For earlier stages, every page NOT legitimately counter-signed in a later verified
         stage must match 100%
    """
    reader = PdfReader(pdf_path)
    encrypted = bool(reader.is_encrypted)
    if encrypted:
        if not password:
            raise ValueError("This PDF is password-protected. Enter the Document Password to open and verify it.")
        res = reader.decrypt(password)
        if res == 0:
            raise ValueError("Incorrect password. Unable to decrypt this PDF.")

    perms_restricted = False
    if encrypted:
        # Check if modification bit is cleared in PDF encryption permissions
        try:
            enc_dict = reader.trailer.get("/Encrypt")
            if enc_dict is not None:
                enc_obj = _resolve_obj(enc_dict)
                p_val = int(enc_obj.get("/P", -1))
                # PDF spec bit 4 (mask 8): Modify contents
                perms_restricted = (p_val & 8) == 0
        except Exception:
            perms_restricted = True

    total_pages = len(reader.pages)
    manifest = read_verification_manifest(reader)
    if not manifest or not manifest.get("stages"):
        return VerificationReport(
            status="UNSIGNED",
            encrypted=encrypted,
            permissions_restricted=perms_restricted,
            total_pages=total_pages,
            stages=[],
            summary=(
                "No ClearPDF cryptographic legal verification seal found in this document."
                + (" (Document IS password-protected.)" if encrypted else "")
            ),
        )

    actual_hashes = compute_page_hashes_from_reader(reader)
    stages_raw: list[dict[str, Any]] = manifest["stages"]
    results: list[StageVerificationResult] = []

    # Collect which contract pages were explicitly annotated by later stages
    later_annotated_by_stage: dict[int, set[int]] = {}
    for idx, entry in enumerate(stages_raw):
        p = entry.get("payload", {})
        ann_later: set[int] = set()
        for nxt in stages_raw[idx + 1 :]:
            np = nxt.get("payload", {})
            for pi in np.get("annotated_page_indices", []):
                ann_later.add(int(pi))
        later_annotated_by_stage[idx] = ann_later

    prev_expected_digest: str | None = None
    all_passed = True

    for idx, entry in enumerate(stages_raw):
        payload = entry.get("payload")
        pub_b64 = entry.get("public_key_spki_b64", "")
        sig_b64 = entry.get("signature_b64", "")
        notes: list[str] = []

        if not isinstance(payload, dict):
            all_passed = False
            results.append(
                StageVerificationResult(
                    stage_number=idx + 1,
                    signer_name="(corrupted)",
                    signer_role="",
                    id_type="",
                    id_reference="",
                    signed_at_utc="",
                    key_fingerprint="",
                    signature_valid=False,
                    id_page_intact=False,
                    contract_pages_intact=False,
                    chain_link_valid=False,
                    notes=["Corrupted stage manifest payload."],
                )
            )
            continue

        sig_ok, computed_fp = _verify_payload_signature(pub_b64, payload, sig_b64)
        claimed_fp = str(payload.get("key_fingerprint", ""))
        if sig_ok and computed_fp != claimed_fp:
            sig_ok = False
            notes.append("Signer key fingerprint mismatch.")
        elif not sig_ok:
            notes.append("Cryptographic ECDSA signature verification FAILED.")

        # Chain link check
        claimed_prev = str(payload.get("previous_stage_digest", ""))
        if idx == 0:
            chain_ok = claimed_prev == ""
        else:
            chain_ok = claimed_prev == (prev_expected_digest or "")
        if not chain_ok:
            notes.append("Stage chain link mismatch (prior execution record altered or removed).")

        recorded_hashes: list[str] = list(payload.get("page_hashes", []))
        cert_indices: list[int] = [int(i) for i in payload.get("certificate_page_indices", [])]
        is_latest = idx == len(stages_raw) - 1

        # Verify this stage's own Certificate & Photo ID page(s) are 100% untouched
        id_ok = len(cert_indices) > 0
        for ci in cert_indices:
            if ci >= len(actual_hashes) or ci >= len(recorded_hashes) or actual_hashes[ci] != recorded_hashes[ci]:
                id_ok = False
                notes.append(f"Photo ID / Verification Certificate page {ci + 1} was modified or missing!")

        # Verify contract & prior pages
        contract_ok = True
        if is_latest:
            if len(actual_hashes) != len(recorded_hashes):
                contract_ok = False
                notes.append(f"Page count changed after signing (expected {len(recorded_hashes)}, found {len(actual_hashes)}).")
            else:
                for pi, (exp_h, act_h) in enumerate(zip(recorded_hashes, actual_hashes)):
                    if exp_h != act_h:
                        contract_ok = False
                        notes.append(f"Page {pi + 1} was modified after final signature!")
        else:
            allowed_changed = later_annotated_by_stage.get(idx, set())
            if len(actual_hashes) < len(recorded_hashes):
                contract_ok = False
                notes.append("Pages were removed after this stage was signed.")
            else:
                for pi, exp_h in enumerate(recorded_hashes):
                    if pi in cert_indices:
                        continue
                    if actual_hashes[pi] != exp_h:
                        if pi in allowed_changed:
                            notes.append(f"Page {pi + 1} received counter-signature in a subsequent stage.")
                        else:
                            contract_ok = False
                            notes.append(f"Page {pi + 1} was modified outside a verified counter-signature!")

        stage_res = StageVerificationResult(
            stage_number=int(payload.get("stage_number", idx + 1)),
            signer_name=str(payload.get("signer_name", "")),
            signer_role=str(payload.get("signer_role", "")),
            id_type=str(payload.get("id_type", "")),
            id_reference=str(payload.get("id_reference", "")),
            signed_at_utc=str(payload.get("signed_at_utc", "")),
            key_fingerprint=claimed_fp,
            signature_valid=sig_ok,
            id_page_intact=id_ok,
            contract_pages_intact=contract_ok,
            chain_link_valid=chain_ok,
            id_page_indices=cert_indices,
            notes=notes,
        )
        if not stage_res.passed:
            all_passed = False
        results.append(stage_res)
        prev_expected_digest = hashlib.sha256(_canonical_json(payload)).hexdigest().upper()

    status = "VALID" if all_passed else "TAMPERED"
    if status == "VALID":
        names = " → ".join(f"{r.signer_name} ({r.signer_role})" for r in results)
        summary = f"VERIFIED & INTACT ({len(results)} stage(s): {names}). All cryptographic seals & attached Photo IDs passed."
    else:
        summary = "VERIFICATION FAILED — One or more pages, signatures, or Photo ID certificates were tampered with!"

    return VerificationReport(
        status=status,
        encrypted=encrypted,
        permissions_restricted=perms_restricted,
        total_pages=total_pages,
        stages=results,
        summary=summary,
    )


def utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
