"""Automated tests for ClearPDF Desktop engine & zero-network guarantee."""

from __future__ import annotations

import ast
from pathlib import Path

import json

import pytest
from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter

from clearpdf_app.engine import (
    CropMargins,
    OrganizedPage,
    PageAnnotation,
    RedactionRect,
    ScanPageSpec,
    apply_annotations,
    apply_legal_signature,
    apply_true_redactions,
    build_organized_pdf,
    build_pdf_from_scans,
    compress_pdf,
    get_page_count,
    is_pdf_encrypted,
    protect_pdf_with_password,
    read_metadata,
    render_page_image,
    render_typed_signature,
    strip_metadata_only,
)
from clearpdf_app.i18n import all_translation_tables, get_language, set_language, tr
from clearpdf_app.security import (
    VERIFICATION_META_KEY,
    LegalSignConfig,
    generate_document_password,
    verify_legal_pdf,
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


def _create_fake_id_image(path: Path, label: str) -> None:
    img = Image.new("RGB", (640, 400), (235, 242, 250))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 620, 380], outline=(30, 58, 138), width=4)
    draw.text((40, 60), label, fill=(15, 23, 42))
    img.save(path, format="JPEG", quality=92)


def test_legal_rent_to_own_two_party_workflow_and_tamper_detection(tmp_path: Path) -> None:
    contract = tmp_path / "rent_to_own.pdf"
    provider_id_pdf = tmp_path / "provider_dl.pdf"
    tenant_id_jpg = tmp_path / "tenant_passport.jpg"
    stage1_out = tmp_path / "contract_stage1_provider.pdf"
    stage2_out = tmp_path / "contract_stage2_executed.pdf"
    provider_key = tmp_path / "provider_key.pem"
    tenant_key = tmp_path / "tenant_key.pem"

    _create_text_pdf(contract, ["Rent-to-Own Terms Page 1", "Execution Signatures Page 2"], author="Landlord")
    # Provider attaches a 2-page scanned PDF of their Driver's License (front & back)
    _create_text_pdf(provider_id_pdf, ["DRIVER LICENSE FRONT - JOHN PROVIDER", "DRIVER LICENSE BACK - BARCODE"])
    # Tenant attaches a photo/image of their Passport
    _create_fake_id_image(tenant_id_jpg, "PASSPORT - JANE TENANT")

    # --- STAGE 1: Provider / Issuer signs, attaches DL PDF, and issues Recipient Open PW ---
    provider_pw = generate_document_password()
    assert len(provider_pw.split("-")) == 4

    prov_sig = render_typed_signature("John Provider", color="#0f172a")
    res1 = apply_legal_signature(
        str(contract),
        [
            PageAnnotation(page_number=2, kind="signature", x=0.1, y=0.65, width=0.35, height=0.10, image=prov_sig),
            PageAnnotation(page_number=2, kind="text", x=0.1, y=0.78, width=0.30, height=0.05, text="2026-12-15"),
        ],
        str(stage1_out),
        config=LegalSignConfig(
            signer_name="John Provider",
            signer_role="Provider / Issuer",
            id_type="Driver's License",
            id_document_path=str(provider_id_pdf),
            id_reference="DL-4821",
            watermark_id=True,
            recipient_password=provider_pw,
            key_path=provider_key,
        ),
        dpi=140,
    )

    assert res1.stage_number == 1
    assert res1.recipient_password == provider_pw
    assert is_pdf_encrypted(str(stage1_out)) is True

    # Nobody can open without the password or with a wrong password
    with pytest.raises(ValueError):
        verify_legal_pdf(str(stage1_out), password=None)
    with pytest.raises(ValueError):
        verify_legal_pdf(str(stage1_out), password="WRONG-PASSWORD")

    # Opening with Provider's issued PW verifies Stage 1 completely
    rep1 = verify_legal_pdf(str(stage1_out), password=provider_pw)
    assert rep1.status == "VALID"
    assert rep1.encrypted is True
    assert rep1.permissions_restricted is True
    assert len(rep1.stages) == 1
    assert rep1.stages[0].passed is True
    assert rep1.stages[0].signer_name == "John Provider"
    assert rep1.stages[0].key_fingerprint == res1.signer_fingerprint
    assert rep1.total_pages == 3  # 2 contract pages + 1 Provider ID Certificate page (fits front & back!)

    # --- STAGE 2: Tenant unlocks with Provider PW, counter-signs, attaches Passport photo & issues return PW ---
    tenant_pw = generate_document_password()
    assert tenant_pw != provider_pw

    tenant_sig = render_typed_signature("Jane Tenant", color="#1d4ed8")
    res2 = apply_legal_signature(
        str(stage1_out),
        [
            PageAnnotation(page_number=2, kind="signature", x=0.55, y=0.65, width=0.35, height=0.10, image=tenant_sig),
            PageAnnotation(page_number=2, kind="text", x=0.55, y=0.78, width=0.30, height=0.05, text="2026-12-15"),
        ],
        str(stage2_out),
        config=LegalSignConfig(
            signer_name="Jane Tenant",
            signer_role="Recipient / Tenant",
            id_type="Passport",
            id_document_path=str(tenant_id_jpg),
            id_reference="P-9930",
            watermark_id=True,
            recipient_password=tenant_pw,
            key_path=tenant_key,
        ),
        input_password=provider_pw,
        dpi=140,
    )

    assert res2.stage_number == 2
    assert res2.signer_fingerprint != res1.signer_fingerprint

    # Old password must NOT open the counter-signed return document
    with pytest.raises(ValueError):
        verify_legal_pdf(str(stage2_out), password=provider_pw)

    # New Tenant PW unlocks and cryptographically verifies BOTH stages & BOTH Photo IDs
    rep2 = verify_legal_pdf(str(stage2_out), password=tenant_pw)
    assert rep2.status == "VALID"
    assert rep2.encrypted is True
    assert rep2.total_pages == 4  # 2 contract + Provider ID cert + Tenant ID cert
    assert len(rep2.stages) == 2
    assert rep2.stages[0].passed is True
    assert rep2.stages[1].passed is True
    assert rep2.stages[0].signer_name == "John Provider"
    assert rep2.stages[1].signer_name == "Jane Tenant"

    # Attempting to overwrite a prior party's ID Certificate page must be rejected
    with pytest.raises(ValueError, match="Identity Verification Certificate"):
        apply_legal_signature(
            str(stage1_out),
            [PageAnnotation(page_number=3, kind="text", x=0.1, y=0.1, width=0.2, height=0.05, text="hack")],
            str(tmp_path / "blocked.pdf"),
            config=LegalSignConfig(
                signer_name="Bad Actor",
                id_document_path=str(tenant_id_jpg),
                recipient_password="TEST",
                key_path=tenant_key,
            ),
            input_password=provider_pw,
        )

    # --- TAMPER TEST 1: Altering a signer name in the manifest must FAIL verification ---
    tampered_meta = tmp_path / "tampered_meta.pdf"
    reader = PdfReader(str(stage2_out))
    reader.decrypt(tenant_pw)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    manifest = json.loads(str(reader.metadata[VERIFICATION_META_KEY]))
    manifest["stages"][0]["payload"]["signer_name"] = "Impostor Name"
    writer.add_metadata({VERIFICATION_META_KEY: json.dumps(manifest)})
    with open(tampered_meta, "wb") as fh:
        writer.write(fh)

    rep_bad_meta = verify_legal_pdf(str(tampered_meta))
    assert rep_bad_meta.status == "TAMPERED"
    assert rep_bad_meta.stages[0].signature_valid is False

    # --- TAMPER TEST 2: Modifying Page 1 content after signing must FAIL verification ---
    tampered_page = tmp_path / "tampered_page.pdf"
    writer2 = PdfWriter()
    writer2.add_blank_page(width=400, height=600)  # Replaced page 1!
    for page in reader.pages[1:]:
        writer2.add_page(page)
    writer2.add_metadata({VERIFICATION_META_KEY: str(reader.metadata[VERIFICATION_META_KEY])})
    with open(tampered_page, "wb") as fh:
        writer2.write(fh)

    rep_bad_page = verify_legal_pdf(str(tampered_page))
    assert rep_bad_page.status == "TAMPERED"
    assert rep_bad_page.stages[0].contract_pages_intact is False
    assert rep_bad_page.stages[1].contract_pages_intact is False


def test_optional_standalone_password_protection(tmp_path: Path) -> None:
    src = tmp_path / "plain.pdf"
    locked = tmp_path / "locked.pdf"
    _create_text_pdf(src, ["Plain Document"])
    assert is_pdf_encrypted(str(src)) is False

    user_pw, owner_pw = protect_pdf_with_password(str(src), str(locked), recipient_password="OPEN-1234")
    assert user_pw == "OPEN-1234"
    assert owner_pw and owner_pw != user_pw
    assert is_pdf_encrypted(str(locked)) is True
    assert get_page_count(str(locked), password="OPEN-1234") == 1


def test_i18n_en_es_key_parity_and_persistence(tmp_path: Path) -> None:
    import string

    tables = all_translation_tables()
    en = tables["en"]
    es = tables["es"]
    assert set(en.keys()) == set(es.keys()), "English and Spanish translation keys must match 100%"

    fmt = string.Formatter()
    for key, en_val in en.items():
        es_val = es[key]
        assert en_val.strip() != "", f"Empty EN value for {key}"
        assert es_val.strip() != "", f"Empty ES value for {key}"
        en_fields = {fname for _, fname, _, _ in fmt.parse(en_val) if fname is not None}
        es_fields = {fname for _, fname, _, _ in fmt.parse(es_val) if fname is not None}
        assert en_fields == es_fields, f"Placeholder mismatch for {key}: {en_fields} vs {es_fields}"

    cfg = tmp_path / "settings.json"
    assert get_language(cfg) == "en"
    set_language("es", cfg)
    assert get_language(cfg) == "es"
    set_language("en", cfg)
    assert get_language(cfg) == "en"
    assert tr("tab_sign").strip() != ""
