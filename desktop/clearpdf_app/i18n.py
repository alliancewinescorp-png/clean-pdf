"""
ClearPDF Desktop Internationalization (English / Español) — 100% Local.

Stores user language preference in %LOCALAPPDATA%/ClearPDF/settings.json
and provides instant translation lookup for all buttons, tabs, instructions,
and dialogs. ZERO network libraries are imported.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

SUPPORTED_LANGUAGES = ("en", "es")

_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        # Window & Header
        "app_title": "ClearPDF Desktop v{version} — 100% Local · Zero Browser · Zero Network",
        "header_brand": "ClearPDF Desktop",
        "header_tagline": "  ·  Native Win32 App  ·  Zero Browser  ·  Zero Network",
        "btn_zero_net": "● Zero-Network Proof",
        "lang_label": "Language:",
        "privacy_title": "Zero-Network & Browser-Free Proof",
        "privacy_body": (
            "ClearPDF Desktop Privacy Audit\n"
            "====================================\n"
            "• Rendering Engine: Native Win32 / Tk (NO browser, NO WebView)\n"
            "• Browser Cookies / Extensions Attached: NONE\n"
            "• Network Imports in ClearPDF Code: {app_net_count} (Zero)\n"
            "• Network Stdlib Modules Loaded in Process: {loaded_count} ({loaded_list})\n\n"
            "All PDF processing uses local pypdf, local PDFium (pypdfium2), Pillow, and local cryptography.\n"
            "You can block ClearPDF.exe completely in Windows Defender Firewall and\n"
            "every feature will continue working at 100%."
        ),
        "none_word": "None",

        # Startup Privacy Warning & Legal Notice Gate
        "notice_dlg_title": "Privacy Warning & Legal Notice",
        "notice_heading": "⚠️ PRIVACY WARNING & LEGAL NOTICE",
        "notice_privacy": (
            "1) PRIVACY WARNING: This site/utility/app DOES NOT maintain ANY records of IP's, "
            "documents signed, cookies, or any other tracking utility/cookies/pixels."
        ),
        "notice_legal": (
            "2) LEGAL NOTICE: The use of ClearPDF, and/or Warehouse_Master, and/or ClearBudget, "
            "and/or SERA Backup apps, and/or web-based noanchors.org utility is the user's "
            "responsibility, and used at user's own risk and responsibility. Once any-and-all "
            "noanchors.org utilities are used it is recommended that all materials utilized in "
            "using any-and-all noanchors.org apps/web-based free utilities be stored in your own "
            "device. Website noanchors.org and/or its owner do not save any user's data, track, "
            "or maintain any records of usage. Website noanchors.org, AND/OR its owner, AND/OR "
            "any of its apps/utilities refuse any and all fiscal, and/or judicial, and/or civil "
            "responsibility and/or liability that may arise from the use of any-and-all of "
            "noanchors.org free utilities and/or apps."
        ),
        "notice_accept": "I Understand & Accept — Enter ClearPDF →",
        "notice_exit": "Exit",

        # Tabs
        "tab_organize": "  Organize & Merge  ",
        "tab_redact": "  True Redact  ",
        "tab_sign": "  Sign & Legal Seal  ",
        "tab_compress": "  Compress & Clean  ",
        "tab_scan": "  Scan / Photos to PDF  ",
        "tab_verify": "  Verify & Security  ",

        # Common Dialogs / Buttons
        "btn_prev": "◀ Prev",
        "btn_next": "Next ▶",
        "btn_cancel": "Cancel",
        "btn_done": "Done",
        "btn_copy": "Copy",
        "btn_copied": "Copied ✓",
        "btn_open_pdf": "Open PDF",
        "no_pdf_loaded": "No PDF loaded",
        "page_of": "Page {cur} / {total}",
        "error_title": "Error",
        "no_pdf_title": "No PDF",
        "open_pdf_first": "Open a PDF first.",
        "filetype_pdf": "PDF Files",
        "filetype_img": "Image Files",
        "filetype_pdf_or_img": "PDF or Image Files",

        # Password Prompt Dialog
        "pw_dlg_title": "Password-Protected PDF",
        "pw_dlg_heading": "🔒 Password Required",
        "pw_dlg_desc": "'{name}' is encrypted.\nEnter the Document Password provided by the sender:",
        "pw_show": "Show password",
        "pw_enter_err": "Please enter the document password.",
        "pw_wrong_err": "Incorrect password. Please try again.",
        "pw_btn_unlock": "Unlock PDF",
        "err_read_pdf_title": "Error Reading PDF",
        "err_inspect_pdf": "Could not inspect {name}:\n{exc}",
        "err_open_pdf_named": "Could not open {name}:\n{exc}",

        # Legal Handoff Dialog
        "handoff_title": "Password-Secured Legal PDF Ready",
        "handoff_heading": "✓ Stage {stage} Legal PDF Sealed & Protected",
        "handoff_desc": (
            "Saved to: {name}\n"
            "Photo ID Verification Certificate appended on page(s): {pages}\n"
            "Send the PDF file to the counterparty, and convey the Password + Fingerprint via a separate channel\n"
            "(SMS, phone call, or in person). Nobody can open the PDF without the Document Open Password."
        ),
        "handoff_pw_lbl": "🔑 Document Open Password (give to recipient to open PDF):",
        "handoff_copy_pw": "Copy PW",
        "handoff_no_pw_note": "Note: Saved WITHOUT a password lock (cryptographic seal & Photo ID are still attached).",
        "handoff_fp_lbl": "🛡️ Your Signer Key Fingerprint (proves YOU signed it):",
        "handoff_copy_key": "Copy Key",
        "handoff_hash_lbl": "📄 Document SHA-256 Digest:",
        "handoff_copy_hash": "Copy Hash",

        # Tab 1: Organize & Merge
        "org_add_pdfs": "+ Add PDF File(s)",
        "org_move_up": "↑ Move Up",
        "org_move_down": "↓ Move Down",
        "org_rotate": "↻ Rotate 90°",
        "org_toggle_extract": "Toggle Extract",
        "org_delete": "Delete Page",
        "org_clear_all": "Clear All",
        "org_list_hint": "Pages (click to select · double-click to mark [EXTRACT])",
        "org_preview_heading": "Selected Page Preview",
        "org_preview_empty": "Add PDF files to begin",
        "org_strip_meta": "Strip hidden metadata on export",
        "org_export_all": "Export All Pages as PDF",
        "org_export_marked": "Extract Marked Pages Only",
        "org_select_title": "Select PDF Files",
        "org_loaded_status": "Loaded {count} page(s) locally.",
        "org_no_pages_title": "No Pages",
        "org_no_marked_msg": "Mark at least one page (double-click or Toggle Extract) first.",
        "org_no_added_msg": "Add at least one PDF first.",
        "org_save_title": "Save PDF",
        "org_saved_status": "Saved {count} page(s) to {name}",
        "org_export_failed": "Export Failed",
        "org_mark_tag": "[EXTRACT] ",

        # Tab 2: True Redact
        "red_hint": "Click and drag on page to burn black redaction boxes",
        "red_heading": "True Pixel-Burn Redaction",
        "red_desc": "Redacted pages are flattened at 200 DPI with solid black burned into the pixels—physically destroying underlying selectable text. Unredacted pages stay crisp vectors.",
        "red_counts": "Boxes on page: {on_page}   |   Total: {total}",
        "red_undo": "Undo Last Box",
        "red_clear_page": "Clear This Page",
        "red_strip_meta": "Strip hidden metadata",
        "red_export": "Export Redacted PDF",
        "red_open_title": "Open PDF to Redact",
        "red_opened": "Opened {name}",
        "red_fail_open": "Failed to open PDF:\n{exc}",
        "red_nothing_title": "Nothing to Redact",
        "red_nothing_msg": "Open a PDF and draw at least one redaction box first.",
        "red_save_title": "Save Redacted PDF",
        "red_saved": "Saved {name} with {total} permanent redaction(s).",
        "red_failed": "Redaction Failed",

        # Tab 1: Sign & Legal Seal
        "sign_hint": "Scroll PDF · Drag sig to move · Drag green corner to resize",
        "sign_draw_heading": "Draw Signature",
        "sign_ink": "Ink:",
        "ink_black": "Black",
        "ink_navy": "Navy",
        "ink_green": "Green",
        "sign_place_drawn": "Place Drawn Sig",
        "sign_clear_pad": "Clear Pad",
        "sign_or_type": "Or Type Signature",
        "sign_place_btn": "Place",
        "sign_add_text": "Add Text / Date",
        "sign_place_text": "Place Text",
        "sign_today": "Today's Date",
        "sign_item_size": "Selected Item Size",
        "sign_delete_item": "Delete Selected Item",
        "sign_legal_toggle": "🔒 Password-Secured Legal PDF (Optional)",
        "sign_legal_sub": "Adds Photo ID Certificate, ECDSA Cryptographic Seal & AES-256 Password Protection (Provider ↔ Recipient).",
        "sign_role_lbl": "Signing Role",
        "role_provider": "Provider / Issuer",
        "role_recipient": "Recipient / Tenant",
        "role_cosigner": "Co-Signer",
        "role_witness": "Witness",
        "sign_name_lbl": "Signer Full Legal Name *",
        "sign_id_lbl": "Government Photo ID (DL / Passport) *",
        "id_dl": "Driver's License",
        "id_passport": "Passport",
        "id_national": "National / State ID",
        "id_other": "Other Gov ID",
        "sign_id_ref_hint": "(Optional ref right: e.g. Last 4 digits)",
        "sign_attach_id": "Attach ID (PDF or Image)",
        "sign_no_id": "No ID attached yet",
        "sign_id_attached": "✓ Attached: {name}",
        "sign_watermark_id": "Watermark ID 'FOR VERIFICATION ONLY'",
        "sign_rec_pw_lbl": "Recipient / Open Password (Required to Open) *",
        "sign_issue_pw": "Issue PW",
        "sign_show_pw": "Show PW",
        "sign_allow_print": "Allow Print",
        "sign_owner_pw_lbl": "Provider / Lock Password (optional — auto-issued if blank)",
        "sign_strip_meta": "Strip hidden metadata on export",
        "sign_save_btn": "Save Signed PDF",
        "sign_save_legal_btn": "🔒 Seal, Protect & Save Legal PDF",
        "sign_copied_pw": "Copied Recipient Open Password to clipboard.",
        "sign_pick_id_title": "Select Photo ID (Scanned PDF or Image of DL / Passport)",
        "sign_open_title": "Open PDF to Sign",
        "sign_banner_valid": "✓ VERIFIED STAGE {stage}: {name} ({role})  ·  Key: {fp}  ·  Photo ID Attached — Ready to Counter-Sign (Stage {next_stage})",
        "sign_banner_tampered": "⚠ WARNING: Prior legal verification seal FAILED — document may have been altered!",
        "sign_opened_plain": "Opened {name}",
        "sign_opened_unlocked": "Opened {name} (unlocked with PW)",
        "sign_empty_pad_title": "Empty Pad",
        "sign_empty_pad_msg": "Draw your signature in the white pad first.",
        "sign_nothing_title": "Nothing to Save",
        "sign_nothing_msg": "Place at least one signature or text item first.",
        "sign_save_title": "Save Signed PDF",
        "sign_saved_plain": "Saved {name} ({count} flattened item(s)).",
        "sign_save_failed": "Save Failed",
        "sign_need_name_title": "Signer Name Required",
        "sign_need_name_msg": "Enter the Signer's Full Legal Name in the Legal Security panel.",
        "sign_need_id_title": "Photo ID Required",
        "sign_need_id_msg": "Attach a scanned PDF or photo of the signer's Driver's License or Passport.",
        "sign_issue_pw_title": "Issue Password?",
        "sign_issue_pw_msg": "No Recipient Open Password entered. Generate a secure random password automatically?",
        "sign_save_legal_title": "Save Password-Secured Legal PDF",
        "sign_saved_legal": "Sealed Stage {stage} & AES-256 protected -> {name}",
        "sign_legal_failed": "Legal Seal Failed",

        # Tab 4: Compress & Clean Metadata
        "clean_open_btn": "Open PDF to Inspect / Clean",
        "clean_none": "No PDF selected",
        "clean_audit_heading": "Hidden Metadata Audit",
        "clean_strip_btn": "Strip Metadata Only (Lossless — Keeps Crisp Vector Text)",
        "clean_comp_heading": "Compress PDF Size",
        "clean_preset_small": "Email Small (108 DPI · Q62)",
        "clean_preset_balanced": "Balanced (144 DPI · Q75)",
        "clean_preset_high": "High Quality (180 DPI · Q85)",
        "clean_also_strip": "Also strip hidden metadata",
        "clean_comp_btn": "Compress & Save PDF",
        "clean_file_info": "{name}  ({pages} page(s) · {size})",
        "clean_meta_title": "Title        ",
        "clean_meta_author": "Author       ",
        "clean_meta_creator": "Creator App  ",
        "clean_meta_producer": "PDF Producer ",
        "clean_meta_subject": "Subject      ",
        "clean_meta_keywords": "Keywords     ",
        "clean_meta_created": "Created      ",
        "clean_meta_modified": "Modified     ",
        "clean_empty": "(empty)",
        "clean_save_title": "Save Clean PDF",
        "clean_stripped_msg": "Metadata stripped losslessly! {old} → {new} ({name})",
        "clean_failed": "Failed",
        "clean_save_comp_title": "Save Compressed PDF",
        "clean_comp_saved": "Saved {name}: {old} → {new} ({pct})",
        "clean_comp_failed": "Compression Failed",

        # Tab 5: Scan / Photos to PDF
        "scan_add_btn": "+ Add Photos / Scans",
        "scan_no_images": "No images added",
        "scan_preview_empty": "Add JPG, PNG, BMP, or WebP document photos",
        "scan_filter_heading": "Document Filter",
        "scan_filter_bw": "Document B&W (Paper Whiten)",
        "scan_filter_boost": "Boost Contrast",
        "scan_filter_gray": "Grayscale",
        "scan_filter_orig": "Original Photo",
        "scan_rotate": "↻ Rotate 90°",
        "scan_delete": "Delete",
        "scan_trim_heading": "Edge Trim Margins (%)",
        "edge_top": "Top",
        "edge_bottom": "Bottom",
        "edge_left": "Left",
        "edge_right": "Right",
        "scan_page_size": "PDF Page Size",
        "scan_a4": "A4",
        "scan_letter": "US Letter",
        "scan_auto": "Auto Fit",
        "scan_export_btn": "Export Multi-Page PDF",
        "scan_select_title": "Select Photos / Scans",
        "scan_img_of": "Image {cur} / {total} ({name})",
        "scan_no_img_title": "No Images",
        "scan_no_img_msg": "Add at least one photo first.",
        "scan_save_title": "Save Scanned PDF",
        "scan_exported": "Exported {count}-page PDF to {name}",

        # Tab 6: Verify & Security
        "ver_heading": "Verify Signed Legal PDF",
        "ver_open_btn": "Open PDF to Verify",
        "ver_default_banner": "Open any ClearPDF-signed contract to verify cryptographic seals, Photo IDs & tamper status.",
        "ver_key_heading": "Your Local Signer Identity Key",
        "ver_key_desc": "Stored locally on this device (ECDSA P-256). Share your Key Fingerprint with recipients alongside the document password so they can verify YOU signed the document.",
        "ver_copy_fp": "Copy My Fingerprint",
        "ver_rotate_key": "Rotate Key",
        "ver_lock_heading": "Password-Protect Any PDF (Optional)",
        "ver_lock_desc": "Lock any existing PDF with AES-256 Recipient Open Password + Owner Permissions Lock.",
        "ver_choose_lock_btn": "Choose PDF to Lock",
        "ver_no_lock_pdf": "No PDF selected",
        "ver_selected_lock_pdf": "Selected: {name}",
        "ver_rec_pw_lbl": "Recipient / Open Password *",
        "ver_owner_pw_lbl": "Provider / Lock Password (optional)",
        "ver_allow_print": "Allow printing after unlock",
        "ver_encrypt_btn": "🔒 Encrypt & Save Protected PDF",
        "ver_copied_title": "Copied",
        "ver_copied_msg": "Copied your Signer Key Fingerprint:\n\n{fp}",
        "ver_rotate_title": "Generate New Signer Key?",
        "ver_rotate_msg": (
            "This replaces your local ECDSA signing keypair with a brand new key & fingerprint.\n"
            "Previously signed PDFs remain verifiable (their public key is embedded), but future PDFs will show the new fingerprint.\n\nContinue?"
        ),
        "ver_open_title": "Open PDF to Verify",
        "ver_err_title": "Verification Error",
        "ver_file_lbl": "File                  ",
        "ver_pages_lbl": "Total Pages           ",
        "ver_pw_lbl": "Password-Protected    ",
        "ver_pw_yes": "YES (Encrypted)",
        "ver_pw_no": "NO (Unencrypted)",
        "ver_perm_lbl": "Edit Permissions Lock ",
        "ver_perm_locked": "LOCKED (Read/Print Only)",
        "ver_perm_unlocked": "Unlocked",
        "ver_stages_lbl": "Execution Stages      ",
        "ver_stage_hdr": "================ STAGE {stage}: {role} [{badge}] ================",
        "ver_pass": "PASS ✓",
        "ver_fail": "FAILED ✗",
        "ver_missing": "(missing)",
        "ver_signer_lbl": "Signer Legal Name     ",
        "ver_id_lbl": "Photo ID Attached     ",
        "ver_id_pages": " -> Page(s) {pages}",
        "ver_time_lbl": "Signed At (UTC)       ",
        "ver_fp_lbl": "Key Fingerprint       ",
        "ver_ecdsa_lbl": "ECDSA Signature       ",
        "ver_valid": "VALID ✓",
        "ver_invalid": "INVALID ✗",
        "ver_id_intact_lbl": "Photo ID Page Intact  ",
        "ver_intact": "INTACT ✓",
        "ver_tampered": "TAMPERED ✗",
        "ver_contract_lbl": "Contract Integrity    ",
        "ver_chain_lbl": "Execution Chain Link  ",
        "ver_broken": "BROKEN ✗",
        "ver_tip_1": "Tip: To create a Password-Secured Legal PDF with Photo ID & Cryptographic Verification,",
        "ver_tip_2": "go to the 'Sign & Legal Seal' tab and check 'Password-Secured Legal PDF (Optional)'.",
        "ver_pick_lock_title": "Select PDF to Password-Protect",
        "ver_need_lock_pdf": "Choose a PDF to lock first.",
        "ver_need_lock_pw_title": "Password Required",
        "ver_need_lock_pw_msg": "Enter or Issue a Recipient Open Password.",
        "ver_save_lock_title": "Save Password-Protected PDF",
        "ver_saved_lock": "✓ Saved AES-256 protected {name} (PW copied to clipboard).",
        "ver_enc_failed": "Encryption Failed",
    },
    "es": {
        # Window & Header
        "app_title": "ClearPDF Escritorio v{version} — 100% Local · Sin Navegador · Sin Red",
        "header_brand": "ClearPDF Escritorio",
        "header_tagline": "  ·  App Nativa Win32  ·  Sin Navegador  ·  Sin Red",
        "btn_zero_net": "● Prueba Cero-Red",
        "lang_label": "Idioma:",
        "privacy_title": "Prueba Sin Red y Sin Navegador",
        "privacy_body": (
            "Auditoría de Privacidad de ClearPDF Escritorio\n"
            "====================================\n"
            "• Motor de Interfaz: Nativo Win32 / Tk (SIN navegador, SIN WebView)\n"
            "• Cookies o Extensiones Adjuntas: NINGUNA\n"
            "• Importaciones de Red en el Código: {app_net_count} (Cero)\n"
            "• Módulos de Red Cargados en Proceso: {loaded_count} ({loaded_list})\n\n"
            "Todo el procesamiento PDF usa pypdf local, PDFium local (pypdfium2), Pillow y criptografía local.\n"
            "Puedes bloquear ClearPDF.exe por completo en el Firewall de Windows Defender y\n"
            "todas las funciones seguirán funcionando al 100%."
        ),
        "none_word": "Ninguno",

        # Startup Privacy Warning & Legal Notice Gate
        "notice_dlg_title": "Aviso de Privacidad y Aviso Legal",
        "notice_heading": "⚠️ AVISO DE PRIVACIDAD Y AVISO LEGAL",
        "notice_privacy": (
            "1) AVISO DE PRIVACIDAD: Este sitio/utilidad/app NO mantiene NINGÚN registro de "
            "direcciones IP, documentos firmados, cookies ni ninguna otra utilidad de "
            "rastreo/cookies/píxeles."
        ),
        "notice_legal": (
            "2) AVISO LEGAL: El uso de las aplicaciones ClearPDF, y/o Warehouse_Master, y/o "
            "ClearBudget, y/o SERA Backup, y/o de cualquier utilidad web de noanchors.org es "
            "responsabilidad exclusiva del usuario, y se utiliza bajo el propio riesgo y "
            "responsabilidad del usuario. Una vez utilizadas todas y cada una de las utilidades "
            "de noanchors.org, se recomienda que todos los materiales empleados al usar cualquiera "
            "de las apps o utilidades web gratuitas de noanchors.org se guarden en su propio "
            "dispositivo. El sitio web noanchors.org y/o su propietario no guardan ningún dato "
            "del usuario, ni rastrean ni mantienen ningún registro de uso. El sitio web "
            "noanchors.org, Y/O su propietario, Y/O cualquiera de sus apps/utilidades rechazan "
            "toda responsabilidad y/o obligación fiscal, y/o judicial, y/o civil que pudiera "
            "derivarse del uso de cualquiera de las utilidades y/o apps gratuitas de noanchors.org."
        ),
        "notice_accept": "Entendido y Acepto — Entrar a ClearPDF →",
        "notice_exit": "Salir",

        # Tabs
        "tab_organize": "  Organizar y Unir  ",
        "tab_redact": "  Censura Real  ",
        "tab_sign": "  Firmar y Sello Legal  ",
        "tab_compress": "  Comprimir y Limpiar  ",
        "tab_scan": "  Escanear / Fotos a PDF  ",
        "tab_verify": "  Verificar y Seguridad  ",

        # Common Dialogs / Buttons
        "btn_prev": "◀ Anterior",
        "btn_next": "Siguiente ▶",
        "btn_cancel": "Cancelar",
        "btn_done": "Listo",
        "btn_copy": "Copiar",
        "btn_copied": "Copiado ✓",
        "btn_open_pdf": "Abrir PDF",
        "no_pdf_loaded": "Ningún PDF cargado",
        "page_of": "Página {cur} / {total}",
        "error_title": "Error",
        "no_pdf_title": "Sin PDF",
        "open_pdf_first": "Abre un PDF primero.",
        "filetype_pdf": "Archivos PDF",
        "filetype_img": "Archivos de Imagen",
        "filetype_pdf_or_img": "Archivos PDF o Imagen",

        # Password Prompt Dialog
        "pw_dlg_title": "PDF Protegido con Contraseña",
        "pw_dlg_heading": "🔒 Contraseña Requerida",
        "pw_dlg_desc": "'{name}' está cifrado.\nIngresa la Contraseña del Documento proporcionada por el remitente:",
        "pw_show": "Mostrar contraseña",
        "pw_enter_err": "Por favor ingresa la contraseña del documento.",
        "pw_wrong_err": "Contraseña incorrecta. Inténtalo de nuevo.",
        "pw_btn_unlock": "Desbloquear PDF",
        "err_read_pdf_title": "Error al Leer PDF",
        "err_inspect_pdf": "No se pudo inspeccionar {name}:\n{exc}",
        "err_open_pdf_named": "No se pudo abrir {name}:\n{exc}",

        # Legal Handoff Dialog
        "handoff_title": "PDF Legal Protegido Listo",
        "handoff_heading": "✓ Etapa {stage}: PDF Legal Sellado y Protegido",
        "handoff_desc": (
            "Guardado en: {name}\n"
            "Certificado de Verificación e Identificación adjunto en página(s): {pages}\n"
            "Envía el archivo PDF a la contraparte y comparte la Contraseña + Huella por un canal aparte\n"
            "(SMS, llamada o en persona). Nadie podrá abrir el PDF sin la Contraseña de Apertura."
        ),
        "handoff_pw_lbl": "🔑 Contraseña de Apertura (entrégalas al destinatario para abrir):",
        "handoff_copy_pw": "Copiar Clave",
        "handoff_no_pw_note": "Nota: Guardado SIN contraseña (el sello criptográfico y la identificación siguen adjuntos).",
        "handoff_fp_lbl": "🛡️ Tu Huella de Clave de Firmante (prueba que TÚ firmaste):",
        "handoff_copy_key": "Copiar Huella",
        "handoff_hash_lbl": "📄 Resumen SHA-256 del Documento:",
        "handoff_copy_hash": "Copiar Hash",

        # Tab 1: Organize & Merge
        "org_add_pdfs": "+ Agregar PDF(s)",
        "org_move_up": "↑ Subir",
        "org_move_down": "↓ Bajar",
        "org_rotate": "↻ Rotar 90°",
        "org_toggle_extract": "Marcar Extraer",
        "org_delete": "Eliminar Página",
        "org_clear_all": "Limpiar Todo",
        "org_list_hint": "Páginas (clic para seleccionar · doble clic para marcar [EXTRAER])",
        "org_preview_heading": "Vista Previa de Página",
        "org_preview_empty": "Agrega archivos PDF para comenzar",
        "org_strip_meta": "Eliminar metadatos ocultos al exportar",
        "org_export_all": "Exportar Todas las Páginas",
        "org_export_marked": "Extraer Solo Páginas Marcadas",
        "org_select_title": "Seleccionar Archivos PDF",
        "org_loaded_status": "Se cargaron {count} página(s) localmente.",
        "org_no_pages_title": "Sin Páginas",
        "org_no_marked_msg": "Marca al menos una página (doble clic o Marcar Extraer) primero.",
        "org_no_added_msg": "Agrega al menos un PDF primero.",
        "org_save_title": "Guardar PDF",
        "org_saved_status": "Se guardaron {count} página(s) en {name}",
        "org_export_failed": "Error al Exportar",
        "org_mark_tag": "[EXTRAER] ",

        # Tab 2: True Redact
        "red_hint": "Haz clic y arrastra sobre la página para quemar cajas negras de censura",
        "red_heading": "Censura Real por Píxeles",
        "red_desc": "Las páginas censuradas se rasterizan a 200 DPI con negro sólido quemado en los píxeles, destruyendo físicamente el texto oculto. Las demás páginas conservan texto vectorial nítido.",
        "red_counts": "Cajas en página: {on_page}   |   Total: {total}",
        "red_undo": "Deshacer Última Caja",
        "red_clear_page": "Limpiar Esta Página",
        "red_strip_meta": "Eliminar metadatos ocultos",
        "red_export": "Exportar PDF Censurado",
        "red_open_title": "Abrir PDF para Censurar",
        "red_opened": "Abierto: {name}",
        "red_fail_open": "No se pudo abrir el PDF:\n{exc}",
        "red_nothing_title": "Nada que Censurar",
        "red_nothing_msg": "Abre un PDF y dibuja al menos una caja de censura primero.",
        "red_save_title": "Guardar PDF Censurado",
        "red_saved": "Guardado {name} con {total} censura(s) permanente(s).",
        "red_failed": "Error al Censurar",

        # Tab 1: Sign & Legal Seal
        "sign_hint": "Desplaza PDF · Arrastra firma para mover · Esquina verde para tamaño",
        "sign_draw_heading": "Dibujar Firma",
        "sign_ink": "Tinta:",
        "ink_black": "Negra",
        "ink_navy": "Azul",
        "ink_green": "Verde",
        "sign_place_drawn": "Colocar Firma",
        "sign_clear_pad": "Borrar Panel",
        "sign_or_type": "O Escribir Firma",
        "sign_place_btn": "Colocar",
        "sign_add_text": "Agregar Texto / Fecha",
        "sign_place_text": "Colocar Texto",
        "sign_today": "Fecha de Hoy",
        "sign_item_size": "Tamaño del Elemento Seleccionado",
        "sign_delete_item": "Eliminar Elemento Seleccionado",
        "sign_legal_toggle": "🔒 PDF Legal con Contraseña (Opcional)",
        "sign_legal_sub": "Adjunta Certificado con Foto de ID, Sello Criptográfico ECDSA y Cifrado AES-256 (Proveedor ↔ Destinatario).",
        "sign_role_lbl": "Rol del Firmante",
        "role_provider": "Proveedor / Emisor",
        "role_recipient": "Destinatario / Inquilino",
        "role_cosigner": "Co-Firmante",
        "role_witness": "Testigo",
        "sign_name_lbl": "Nombre Legal Completo del Firmante *",
        "sign_id_lbl": "Identificación Oficial con Foto (Licencia / Pasaporte) *",
        "id_dl": "Licencia de Conducir",
        "id_passport": "Pasaporte",
        "id_national": "Cédula / ID Nacional",
        "id_other": "Otra ID Oficial",
        "sign_id_ref_hint": "(Ref. opcional derecha: ej. Últimos 4 dígitos)",
        "sign_attach_id": "Adjuntar ID (PDF o Imagen)",
        "sign_no_id": "Aún sin ID adjunta",
        "sign_id_attached": "✓ Adjunto: {name}",
        "sign_watermark_id": "Marca de agua en ID 'SOLO PARA VERIFICACIÓN'",
        "sign_rec_pw_lbl": "Contraseña de Apertura (para el Destinatario) *",
        "sign_issue_pw": "Generar Clave",
        "sign_show_pw": "Mostrar Clave",
        "sign_allow_print": "Permitir Imprimir",
        "sign_owner_pw_lbl": "Contraseña del Proveedor / Bloqueo (opcional — automática si queda vacía)",
        "sign_strip_meta": "Eliminar metadatos ocultos al exportar",
        "sign_save_btn": "Guardar PDF Firmado",
        "sign_save_legal_btn": "🔒 Sellar, Proteger y Guardar PDF Legal",
        "sign_copied_pw": "Contraseña de apertura copiada al portapapeles.",
        "sign_pick_id_title": "Seleccionar Identificación (PDF escaneado o Imagen de Licencia / Pasaporte)",
        "sign_open_title": "Abrir PDF para Firmar",
        "sign_banner_valid": "✓ ETAPA {stage} VERIFICADA: {name} ({role})  ·  Clave: {fp}  ·  ID Adjunta — Listo para Contrafirmar (Etapa {next_stage})",
        "sign_banner_tampered": "⚠ ADVERTENCIA: ¡El sello de verificación legal anterior FALLÓ — el documento pudo ser alterado!",
        "sign_opened_plain": "Abierto: {name}",
        "sign_opened_unlocked": "Abierto: {name} (desbloqueado con clave)",
        "sign_empty_pad_title": "Panel Vacío",
        "sign_empty_pad_msg": "Dibuja tu firma en el recuadro blanco primero.",
        "sign_nothing_title": "Nada que Guardar",
        "sign_nothing_msg": "Coloca al menos una firma o texto primero.",
        "sign_save_title": "Guardar PDF Firmado",
        "sign_saved_plain": "Guardado {name} ({count} elemento(s) incrustado(s)).",
        "sign_save_failed": "Error al Guardar",
        "sign_need_name_title": "Nombre del Firmante Requerido",
        "sign_need_name_msg": "Ingresa el Nombre Legal Completo del Firmante en el panel de Seguridad Legal.",
        "sign_need_id_title": "Identificación Requerida",
        "sign_need_id_msg": "Adjunta un PDF escaneado o foto de la Licencia de Conducir o Pasaporte del firmante.",
        "sign_issue_pw_title": "¿Generar Contraseña?",
        "sign_issue_pw_msg": "No ingresaste una Contraseña de Apertura. ¿Deseas generar una contraseña aleatoria segura automáticamente?",
        "sign_save_legal_title": "Guardar PDF Legal Protegido con Contraseña",
        "sign_saved_legal": "Etapa {stage} sellada y protegida con AES-256 -> {name}",
        "sign_legal_failed": "Error al Sellar PDF Legal",

        # Tab 4: Compress & Clean Metadata
        "clean_open_btn": "Abrir PDF para Inspeccionar / Limpiar",
        "clean_none": "Ningún PDF seleccionado",
        "clean_audit_heading": "Auditoría de Metadatos Ocultos",
        "clean_strip_btn": "Solo Eliminar Metadatos (Sin Pérdida — Mantiene Texto Vectorial)",
        "clean_comp_heading": "Comprimir Tamaño del PDF",
        "clean_preset_small": "Pequeño Email (108 DPI · Q62)",
        "clean_preset_balanced": "Equilibrado (144 DPI · Q75)",
        "clean_preset_high": "Alta Calidad (180 DPI · Q85)",
        "clean_also_strip": "También eliminar metadatos ocultos",
        "clean_comp_btn": "Comprimir y Guardar PDF",
        "clean_file_info": "{name}  ({pages} página(s) · {size})",
        "clean_meta_title": "Título       ",
        "clean_meta_author": "Autor        ",
        "clean_meta_creator": "App Creadora ",
        "clean_meta_producer": "Productor PDF",
        "clean_meta_subject": "Asunto       ",
        "clean_meta_keywords": "Palabras Clv ",
        "clean_meta_created": "Creado       ",
        "clean_meta_modified": "Modificado   ",
        "clean_empty": "(vacío)",
        "clean_save_title": "Guardar PDF Limpio",
        "clean_stripped_msg": "¡Metadatos eliminados sin pérdida! {old} → {new} ({name})",
        "clean_failed": "Error",
        "clean_save_comp_title": "Guardar PDF Comprimido",
        "clean_comp_saved": "Guardado {name}: {old} → {new} ({pct})",
        "clean_comp_failed": "Error al Comprimir",

        # Tab 5: Scan / Photos to PDF
        "scan_add_btn": "+ Agregar Fotos / Escaneos",
        "scan_no_images": "Sin imágenes agregadas",
        "scan_preview_empty": "Agrega fotos de documentos JPG, PNG, BMP o WebP",
        "scan_filter_heading": "Filtro de Documento",
        "scan_filter_bw": "Documento B/N (Blanquear Papel)",
        "scan_filter_boost": "Realzar Contraste",
        "scan_filter_gray": "Escala de Grises",
        "scan_filter_orig": "Foto Original",
        "scan_rotate": "↻ Rotar 90°",
        "scan_delete": "Eliminar",
        "scan_trim_heading": "Recortar Márgenes (%)",
        "edge_top": "Arriba",
        "edge_bottom": "Abajo",
        "edge_left": "Izq.",
        "edge_right": "Der.",
        "scan_page_size": "Tamaño de Página PDF",
        "scan_a4": "A4",
        "scan_letter": "Carta (US Letter)",
        "scan_auto": "Ajuste Automático",
        "scan_export_btn": "Exportar PDF Multipágina",
        "scan_select_title": "Seleccionar Fotos / Escaneos",
        "scan_img_of": "Imagen {cur} / {total} ({name})",
        "scan_no_img_title": "Sin Imágenes",
        "scan_no_img_msg": "Agrega al menos una foto primero.",
        "scan_save_title": "Guardar PDF Escaneado",
        "scan_exported": "Exportado PDF de {count} página(s) a {name}",

        # Tab 6: Verify & Security
        "ver_heading": "Verificar PDF Legal Firmado",
        "ver_open_btn": "Abrir PDF para Verificar",
        "ver_default_banner": "Abre cualquier contrato firmado con ClearPDF para verificar sellos criptográficos, Foto IDs e integridad.",
        "ver_key_heading": "Tu Clave Local de Identidad de Firmante",
        "ver_key_desc": "Guardada localmente en este equipo (ECDSA P-256). Comparte tu Huella de Clave junto con la contraseña para que verifiquen que TÚ firmaste el documento.",
        "ver_copy_fp": "Copiar Mi Huella",
        "ver_rotate_key": "Rotar Clave",
        "ver_lock_heading": "Proteger Cualquier PDF con Clave (Opcional)",
        "ver_lock_desc": "Cifra cualquier PDF existente con Contraseña de Apertura AES-256 + Bloqueo de Permisos.",
        "ver_choose_lock_btn": "Elegir PDF a Proteger",
        "ver_no_lock_pdf": "Ningún PDF seleccionado",
        "ver_selected_lock_pdf": "Seleccionado: {name}",
        "ver_rec_pw_lbl": "Contraseña de Apertura (Destinatario) *",
        "ver_owner_pw_lbl": "Contraseña de Bloqueo / Proveedor (opcional)",
        "ver_allow_print": "Permitir imprimir tras desbloquear",
        "ver_encrypt_btn": "🔒 Cifrar y Guardar PDF Protegido",
        "ver_copied_title": "Copiado",
        "ver_copied_msg": "Huella de Clave de Firmante copiada:\n\n{fp}",
        "ver_rotate_title": "¿Generar Nueva Clave de Firmante?",
        "ver_rotate_msg": (
            "Esto reemplaza tu par de claves local ECDSA por una clave y huella nuevas.\n"
            "Los PDF firmados anteriormente seguirán siendo verificables (llevan la clave pública incrustada), pero los futuros mostrarán la nueva huella.\n\n¿Continuar?"
        ),
        "ver_open_title": "Abrir PDF para Verificar",
        "ver_err_title": "Error de Verificación",
        "ver_file_lbl": "Archivo               ",
        "ver_pages_lbl": "Total de Páginas      ",
        "ver_pw_lbl": "Protegido con Clave   ",
        "ver_pw_yes": "SÍ (Cifrado)",
        "ver_pw_no": "NO (Sin cifrar)",
        "ver_perm_lbl": "Bloqueo de Edición    ",
        "ver_perm_locked": "BLOQUEADO (Solo Lectura/Impresión)",
        "ver_perm_unlocked": "Desbloqueado",
        "ver_stages_lbl": "Etapas de Firma       ",
        "ver_stage_hdr": "================ ETAPA {stage}: {role} [{badge}] ================",
        "ver_pass": "VÁLIDO ✓",
        "ver_fail": "FALLÓ ✗",
        "ver_missing": "(faltante)",
        "ver_signer_lbl": "Nombre Legal Firmante ",
        "ver_id_lbl": "Identificación Adjunta",
        "ver_id_pages": " -> Página(s) {pages}",
        "ver_time_lbl": "Fecha/Hora (UTC)      ",
        "ver_fp_lbl": "Huella de Clave       ",
        "ver_ecdsa_lbl": "Firma ECDSA           ",
        "ver_valid": "VÁLIDA ✓",
        "ver_invalid": "INVÁLIDA ✗",
        "ver_id_intact_lbl": "Página de ID Intacta  ",
        "ver_intact": "INTACTA ✓",
        "ver_tampered": "ALTERADA ✗",
        "ver_contract_lbl": "Integridad Contrato   ",
        "ver_chain_lbl": "Cadena de Firmas      ",
        "ver_broken": "ROTA ✗",
        "ver_tip_1": "Consejo: Para crear un PDF Legal Protegido con Foto ID y Verificación Criptográfica,",
        "ver_tip_2": "ve a la pestaña 'Firmar y Sello Legal' y marca 'PDF Legal con Contraseña (Opcional)'.",
        "ver_pick_lock_title": "Seleccionar PDF para Proteger con Contraseña",
        "ver_need_lock_pdf": "Elige primero un PDF para proteger.",
        "ver_need_lock_pw_title": "Contraseña Requerida",
        "ver_need_lock_pw_msg": "Ingresa o genera una Contraseña de Apertura.",
        "ver_save_lock_title": "Guardar PDF Protegido con Contraseña",
        "ver_saved_lock": "✓ Guardado {name} protegido con AES-256 (clave copiada al portapapeles).",
        "ver_enc_failed": "Error al Cifrar",
    },
}

_current_lang: str | None = None


def _settings_path(settings_path: Path | None = None) -> Path:
    if settings_path is not None:
        return settings_path
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "ClearPDF"
    base.mkdir(parents=True, exist_ok=True)
    return base / "settings.json"


def get_language(settings_path: Path | None = None) -> str:
    global _current_lang
    if settings_path is None and _current_lang in SUPPORTED_LANGUAGES:
        return _current_lang
    path = _settings_path(settings_path)
    lang = "en"
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("language") in SUPPORTED_LANGUAGES:
                lang = str(data["language"])
        except Exception:
            lang = "en"
    if settings_path is None:
        _current_lang = lang
    return lang


def set_language(lang: str, settings_path: Path | None = None) -> str:
    global _current_lang
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language: {lang}")
    path = _settings_path(settings_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, object] = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}
    data["language"] = lang
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    if settings_path is None:
        _current_lang = lang
    return lang


def tr(key: str, **kwargs: object) -> str:
    lang = get_language()
    table = _STRINGS.get(lang, _STRINGS["en"])
    template = table.get(key) or _STRINGS["en"].get(key, key)
    if kwargs:
        return template.format(**kwargs)
    return template


def all_translation_tables() -> dict[str, dict[str, str]]:
    """Exposed for automated tests to verify 100% key parity between EN and ES."""
    return _STRINGS
