package local.clearpdf.android

import android.content.Context
import androidx.compose.runtime.compositionLocalOf

enum class AppLanguage(val code: String, val shortLabel: String) {
    EN("en", "EN"),
    ES("es", "ES"),
}

data class AppStrings(
    val appSubtitle: String,
    val chipVerify: String,
    val chipZeroNet: String,
    val tabOrganize: String,
    val tabRedact: String,
    val tabSign: String,
    val tabClean: String,
    val tabScan: String,

    // Privacy dialog
    val privacyTitle: String,
    val privacyBody: (Boolean) -> String,
    val close: String,

    // Startup Privacy Warning & Legal Notice Gate
    val noticeTitle: String,
    val noticePrivacy: String,
    val noticeLegal: String,
    val noticeAccept: String,

    // Step-by-step Tab Guides (top-bottom phone panel)
    val guideShow: String,
    val guideHide: String,
    val guideTipLabel: String,
    val guideSignTitle: String,
    val guideSignSteps: List<String>,
    val guideSignTip: String,
    val guideOrgTitle: String,
    val guideOrgSteps: List<String>,
    val guideOrgTip: String,
    val guideRedTitle: String,
    val guideRedSteps: List<String>,
    val guideRedTip: String,
    val guideCleanTitle: String,
    val guideCleanSteps: List<String>,
    val guideCleanTip: String,
    val guideScanTitle: String,
    val guideScanSteps: List<String>,
    val guideScanTip: String,
    val guideVerifyTitle: String,
    val guideVerifySteps: List<String>,
    val guideVerifyTip: String,

    // Common
    val viewPdf: String,
    val share: String,
    val openPdf: String,
    val prev: String,
    val next: String,
    val cancel: String,
    val done: String,
    val clear: String,
    val undo: String,
    val unlock: String,
    val copyPw: String,
    val issueRandomPw: String,
    val issuePw: String,
    val copiedToast: (String) -> String,

    // Password prompt dialog
    val pwDialogTitle: String,
    val pwDialogDesc: (String) -> String,
    val pwFieldLabel: String,
    val pwShow: String,
    val pwWrong: String,

    // Legal Handoff dialog
    val handoffTitle: (Int) -> String,
    val handoffDesc: (String) -> String,
    val handoffOpenPwLbl: String,
    val handoffFpLbl: String,

    // Organize tab
    val orgTitle: String,
    val orgSubtitle: String,
    val orgAddPdfs: String,
    val orgStripMeta: String,
    val orgExportAll: (Int) -> String,
    val orgExtract: (Int) -> String,
    val orgLoaded: (Int) -> String,
    val orgExported: (Int) -> String,
    val orgPageRot: (Int, Int) -> String,

    // Redact tab
    val redTitle: String,
    val redSubtitle: String,
    val redExport: (Int) -> String,
    val redDragHint: String,
    val redSaved: String,
    val redPageOf: (Int, Int) -> String,

    // Sign & Legal Seal tab
    val signTitle: String,
    val signSubtitle: String,
    val signTapHint: String,
    val signPadHeading: String,
    val signClearPad: String,
    val signDateTextLabel: String,
    val signWidthLabel: (Int) -> String,
    val signFineTuneLabel: (Int, Int) -> String,
    val signLegalTitle: String,
    val signLegalSub: String,
    val signRoleHeading: String,
    val roleProvider: String,
    val roleRecipient: String,
    val roleCoSigner: String,
    val roleWitness: String,
    val signNameLabel: String,
    val signIdHeading: String,
    val idDl: String,
    val idPassport: String,
    val idNational: String,
    val idOther: String,
    val signIdRefLabel: String,
    val signCameraId: String,
    val signPickId: String,
    val signIdAttached: (String) -> String,
    val signNoIdYet: String,
    val signWatermarkId: String,
    val signRecPwLabel: String,
    val signOwnerPwLabel: String,
    val signAllowPrint: String,
    val signBtnNeedPdf: String,
    val signBtnLegal: String,
    val signBtnPlain: String,
    val signSavedPlain: String,
    val signSavedLegal: (Int) -> String,
    val signBannerValid: (Int, String, String, String) -> String,
    val signBannerTampered: String,

    // Compress & Clean tab
    val cleanTitle: String,
    val cleanSubtitle: String,
    val cleanOpenBtn: String,
    val cleanMetaPagesSize: (Int, String) -> String,
    val cleanLblTitle: String,
    val cleanLblAuthor: String,
    val cleanLblCreator: String,
    val cleanLblProducer: String,
    val cleanEmpty: String,
    val cleanStripBtn: String,
    val cleanSmallBtn: String,
    val cleanBalancedBtn: String,
    val cleanSavedResult: (String, String) -> String,

    // Scan tab
    val scanTitle: String,
    val scanSubtitle: String,
    val scanTakePhoto: String,
    val scanGallery: String,
    val scanSavePdf: (Int) -> String,
    val scanCaptured: (Int) -> String,
    val scanAddedPhotos: (Int) -> String,
    val scanExported: (Int) -> String,
    val scanPageRot: (Int, Int) -> String,
    val filterDocBw: String,
    val filterBoost: String,
    val filterGray: String,
    val filterOrig: String,

    // Verify & Security screen
    val verTitle: String,
    val verSubtitle: String,
    val verOpenBtn: String,
    val verBadgeValid: String,
    val verBadgeTampered: String,
    val verBadgeUnsigned: String,
    val verEncrypted: String,
    val verUnencrypted: String,
    val verEditsLocked: String,
    val verStageLine: (Int, String, Boolean) -> String,
    val verSignerLine: (String) -> String,
    val verIdLine: (String, String, String) -> String,
    val verUtcLine: (String) -> String,
    val verKeyLine: (String) -> String,
    val verChecksLine: (Boolean, Boolean, Boolean) -> String,
    val verKeyHeading: String,
    val verKeyDesc: String,
    val verCopyFp: String,
    val verRotateKey: String,
    val verLockHeading: String,
    val verLockDesc: String,
    val verChooseLock: String,
    val verSelectedLock: (String) -> String,
    val verUnlockedLock: (String) -> String,
    val verEncryptBtn: String,
    val verSavedLock: String,
)

val EnStrings = AppStrings(
    appSubtitle = "Zero Browser · Zero Internet Permission",
    chipVerify = "Verify",
    chipZeroNet = "0-Net",
    tabOrganize = "Organize",
    tabRedact = "Redact",
    tabSign = "Sign",
    tabClean = "Clean",
    tabScan = "Scan",

    privacyTitle = "OS-Enforced Zero-Network Proof",
    privacyBody = { hasInternet ->
        "• INTERNET permission requested: ${if (hasInternet) "YES" else "NO (Physically blocked by Android OS)"}\n" +
            "• WebView / Browser engine used: NONE (Pure Jetpack Compose)\n" +
            "• Cloud Backup enabled: NO (allowBackup=false)\n" +
            "• File Access: Storage Access Framework only (only files you pick)\n\n" +
            "Android's kernel itself prevents ClearPDF from sending any data over Wi-Fi or cellular."
    },
    close = "Close",

    noticeTitle = "⚠️ PRIVACY WARNING & LEGAL NOTICE",
    noticePrivacy = "1) PRIVACY WARNING: This site/utility/app DOES NOT maintain ANY records of IP's, documents signed, cookies, or any other tracking utility/cookies/pixels.",
    noticeLegal = "2) LEGAL NOTICE: The use of ClearPDF, and/or Warehouse_Master, and/or ClearBudget, and/or SERA Backup apps, and/or web-based noanchors.org utility is the user's responsibility, and used at user's own risk and responsibility. Once any-and-all noanchors.org utilities are used it is recommended that all materials utilized in using any-and-all noanchors.org apps/web-based free utilities be stored in your own device. Website noanchors.org and/or its owner do not save any user's data, track, or maintain any records of usage. Website noanchors.org, AND/OR its owner, AND/OR any of its apps/utilities refuse any and all fiscal, and/or judicial, and/or civil responsibility and/or liability that may arise from the use of any-and-all of noanchors.org free utilities and/or apps.",
    noticeAccept = "I Understand & Accept — Enter ClearPDF",

    guideShow = "Show Steps ▼",
    guideHide = "Hide ▲",
    guideTipLabel = "💡 Tip",
    guideSignTitle = "📖 Sign & Legal Seal — Steps",
    guideSignSteps = listOf(
        "Tap 'Open PDF' (enter password if encrypted).",
        "Draw your signature in the large white pad below.",
        "Tap the PDF preview where you want the signature and adjust size with the width slider.",
        "Optional: Turn on 'Password-Secured Legal PDF', enter your Full Legal Name, attach your Photo ID, and issue an AES-256 open password.",
        "Tap Save to export your signed PDF locally."
    ),
    guideSignTip = "Share the Document Password + Key Fingerprint over a separate channel (SMS, call, or in person).",
    guideOrgTitle = "📖 Organize & Merge — Steps",
    guideOrgSteps = listOf(
        "Tap '+ Add PDFs' to pick one or more PDF files.",
        "Reorder, rotate 90°, delete unwanted pages, or check pages to extract.",
        "Keep 'Strip hidden metadata' enabled for privacy.",
        "Tap 'Export All' or 'Extract' to save your new PDF."
    ),
    guideOrgTip = "Everything runs 100% locally on your phone with zero internet permission.",
    guideRedTitle = "📖 True Pixel-Burn Redact — Steps",
    guideRedSteps = listOf(
        "Tap 'Open PDF' to load the document.",
        "Drag your finger across any SSN, account number, or address to draw a black redaction box.",
        "Use 'Undo' or 'Clear' if needed, then tap 'Export' to burn solid black pixels at 200 DPI."
    ),
    guideRedTip = "Redacted text is physically destroyed in pixels so it can never be copy-pasted back out.",
    guideCleanTitle = "📖 Compress & Clean — Steps",
    guideCleanSteps = listOf(
        "Tap 'Open PDF' to inspect hidden metadata and file size.",
        "Choose 'Strip Metadata Only' (ZERO quality loss — best for typed legal contracts so fine print stays razor-sharp at any zoom).",
        "Or choose Light/Balanced compression only for heavy scanned PDFs (compression is one-way and cannot be restored to original sharpness when zoomed in).",
        "Tap Save with a new filename so you keep your original uncompressed PDF."
    ),
    guideCleanTip = "Keep your original PDF saved on your device. Use Lossless Strip for contracts; save compression for big scans.",
    guideScanTitle = "📖 Scan / Photos to PDF — Steps",
    guideScanSteps = listOf(
        "Capture document pages with your camera or pick photos from your gallery.",
        "Choose Document B&W (sharp whitened paper), Grayscale, or Original Color.",
        "Tap 'Build PDF' to save your multi-page PDF."
    ),
    guideScanTip = "You can open your new scan right away in the Sign tab to sign and password-lock it.",
    guideVerifyTitle = "📖 Verify & Security — Steps",
    guideVerifySteps = listOf(
        "Tap 'Open PDF to Verify' and enter its Document Password if locked.",
        "Confirm green 'VERIFIED & INTACT' plus each signer's Photo ID and Key Fingerprint.",
        "Scroll down to copy/rotate your local Signer Key or AES-256 password-lock any ordinary PDF."
    ),
    guideVerifyTip = "Your ECDSA P-256 Signer Key never leaves your phone.",

    viewPdf = "View PDF",
    share = "Share",
    openPdf = "Open PDF",
    prev = "Prev",
    next = "Next",
    cancel = "Cancel",
    done = "Done",
    clear = "Clear",
    undo = "Undo",
    unlock = "Unlock",
    copyPw = "Copy PW",
    issueRandomPw = "Issue Random PW",
    issuePw = "Issue PW",
    copiedToast = { "$it copied" },

    pwDialogTitle = "Password-Protected PDF",
    pwDialogDesc = { "'$it' is encrypted. Enter the Document Password provided by the sender:" },
    pwFieldLabel = "Document Password",
    pwShow = "Show password",
    pwWrong = "Incorrect password. Please try again.",

    handoffTitle = { "Stage $it Legal PDF Sealed" },
    handoffDesc = { pages ->
        "Photo ID Certificate appended on page(s): $pages.\n" +
            "Send the PDF file to the counterparty, and convey the Password + Fingerprint via a separate channel (SMS, call, or in person)."
    },
    handoffOpenPwLbl = "Document Open Password (for recipient):",
    handoffFpLbl = "Your Signer Key Fingerprint:",

    orgTitle = "Organize, Merge & Split",
    orgSubtitle = "Merge PDFs, reorder, rotate, delete, or extract selected pages.",
    orgAddPdfs = "+ Add PDFs",
    orgStripMeta = "Strip hidden metadata",
    orgExportAll = { "Export All ($it)" },
    orgExtract = { "Extract ($it)" },
    orgLoaded = { "Loaded $it page(s) locally." },
    orgExported = { "Exported $it page(s) locally." },
    orgPageRot = { p, r -> "Page $p · Rot $r°" },

    redTitle = "True Pixel-Burn Redact",
    redSubtitle = "Redacted pages are flattened with solid black pixels—destroying underlying text.",
    redExport = { "Export ($it)" },
    redDragHint = "Drag finger across sensitive text to draw black redaction boxes.",
    redSaved = "Saved redacted PDF (redacted pages permanently pixel-burned).",
    redPageOf = { cur, tot -> "Page $cur / $tot" },

    signTitle = "Sign & Legal Seal",
    signSubtitle = "Sign any PDF normally, or enable optional Password-Secured Legal PDF with Photo ID & Cryptographic Seal.",
    signTapHint = "Tap anywhere on the page preview below to place your signature.",
    signPadHeading = "Signature Pad (draw here):",
    signClearPad = "Clear Pad",
    signDateTextLabel = "Date / Text Below Signature",
    signWidthLabel = { "Signature Width ($it%)" },
    signFineTuneLabel = { x, y -> "Fine-Tune X ($x%) / Y ($y%)" },
    signLegalTitle = "Password-Secured Legal PDF",
    signLegalSub = "Optional: Photo ID + Cryptographic Seal + AES-256 PW",
    signRoleHeading = "Signing Role:",
    roleProvider = "Provider / Issuer",
    roleRecipient = "Recipient / Tenant",
    roleCoSigner = "Co-Signer",
    roleWitness = "Witness",
    signNameLabel = "Signer Full Legal Name *",
    signIdHeading = "Photo ID Type (DL / Passport):",
    idDl = "Driver's License",
    idPassport = "Passport",
    idNational = "National ID",
    idOther = "Other Gov ID",
    signIdRefLabel = "Optional ID Reference (e.g. Last 4)",
    signCameraId = "Camera ID",
    signPickId = "ID PDF / Photo",
    signIdAttached = { "✓ Photo ID Attached: $it" },
    signNoIdYet = "No Photo ID attached yet (Required for Legal Mode)",
    signWatermarkId = "Watermark ID 'FOR VERIFICATION ONLY'",
    signRecPwLabel = "Recipient / Open Password *",
    signOwnerPwLabel = "Provider / Lock Password (optional)",
    signAllowPrint = "Allow recipient to print after unlock",
    signBtnNeedPdf = "Open a PDF Above First",
    signBtnLegal = "🔒 Seal, Protect & Save Legal PDF",
    signBtnPlain = "Flatten & Save Signed PDF",
    signSavedPlain = "Saved signed PDF locally!",
    signSavedLegal = { "Stage $it Legal PDF sealed & AES-256 encrypted!" },
    signBannerValid = { st, name, role, fp ->
        "✓ VERIFIED STAGE $st: $name ($role) · Key: $fp · Photo ID Attached — Ready to Counter-Sign"
    },
    signBannerTampered = "⚠ WARNING: Prior legal verification seal FAILED — document may have been altered!",

    cleanTitle = "Compress & Clean Metadata",
    cleanSubtitle = "Inspect hidden metadata, scrub it losslessly, or shrink bulky scans.",
    cleanOpenBtn = "Open PDF to Inspect",
    cleanMetaPagesSize = { p, sz -> "$p page(s) · $sz" },
    cleanLblTitle = "Title",
    cleanLblAuthor = "Author",
    cleanLblCreator = "Creator",
    cleanLblProducer = "Producer",
    cleanEmpty = "(empty)",
    cleanStripBtn = "Strip Metadata Only (Lossless)",
    cleanSmallBtn = "Compress Small",
    cleanBalancedBtn = "Compress Balanced",
    cleanSavedResult = { o, n -> "Saved! $o → $n" },

    scanTitle = "Scan / Camera to PDF",
    scanSubtitle = "Snap receipts or handouts offline—auto-oriented upright with Document B&W whitening.",
    scanTakePhoto = "Take Photo",
    scanGallery = "Gallery",
    scanSavePdf = { "Save PDF ($it)" },
    scanCaptured = { "Captured scan #$it (auto-oriented upright)." },
    scanAddedPhotos = { "Added $it photo(s)." },
    scanExported = { "Exported $it-page upright PDF!" },
    scanPageRot = { p, r -> "Page #$p · Rot $r°" },
    filterDocBw = "Document B&W",
    filterBoost = "Boost",
    filterGray = "Grayscale",
    filterOrig = "Original",

    verTitle = "Verify & Legal Security",
    verSubtitle = "Verify cryptographic seals & attached Photo IDs, manage your Signer Key, or password-lock any PDF.",
    verOpenBtn = "Open PDF to Verify Legal Seal",
    verBadgeValid = "✓ VERIFIED & INTACT",
    verBadgeTampered = "✗ TAMPERED / VERIFICATION FAILED",
    verBadgeUnsigned = "ℹ NO CLEARPDF LEGAL SEAL",
    verEncrypted = "Encrypted",
    verUnencrypted = "Unencrypted",
    verEditsLocked = " · Edits Locked",
    verStageLine = { s, r, ok -> "Stage $s: $r — ${if (ok) "PASS ✓" else "FAILED ✗"}" },
    verSignerLine = { "Signer: $it" },
    verIdLine = { t, ref, pages -> "Photo ID: $t${if (ref.isNotBlank()) " ($ref)" else ""} · Page(s) $pages" },
    verUtcLine = { "UTC Time: $it" },
    verKeyLine = { "Key: $it" },
    verChecksLine = { sig, id, doc ->
        "ECDSA: ${if (sig) "OK" else "FAIL"} · ID Intact: ${if (id) "OK" else "FAIL"} · Contract: ${if (doc) "OK" else "FAIL"}"
    },
    verKeyHeading = "Your Local Signer Identity Key (ECDSA P-256)",
    verKeyDesc = "Share this Key Fingerprint with counterparties alongside your document password so they can verify YOU signed it.",
    verCopyFp = "Copy Fingerprint",
    verRotateKey = "Rotate Key",
    verLockHeading = "Password-Protect Any PDF (Optional)",
    verLockDesc = "Encrypt any ordinary PDF with AES-256 Recipient Open Password + Owner Lock.",
    verChooseLock = "Choose PDF to Lock",
    verSelectedLock = { "Selected: $it" },
    verUnlockedLock = { "Unlocked & selected: $it" },
    verEncryptBtn = "🔒 Encrypt & Save Protected PDF",
    verSavedLock = "✓ Saved AES-256 protected PDF (PW copied to clipboard)!",
)

val EsStrings = AppStrings(
    appSubtitle = "Sin Navegador · Sin Permiso de Internet",
    chipVerify = "Verificar",
    chipZeroNet = "0-Red",
    tabOrganize = "Organizar",
    tabRedact = "Censurar",
    tabSign = "Firmar",
    tabClean = "Limpiar",
    tabScan = "Escanear",

    privacyTitle = "Prueba Cero-Red Garantizada por Android",
    privacyBody = { hasInternet ->
        "• Permiso de INTERNET solicitado: ${if (hasInternet) "SÍ" else "NO (Bloqueado físicamente por Android)"}\n" +
            "• Motor WebView / Navegador usado: NINGUNO (Jetpack Compose nativo)\n" +
            "• Respaldo en la nube: NO (allowBackup=false)\n" +
            "• Acceso a archivos: Solo archivos que elijas\n\n" +
            "El kernel de Android impide físicamente que ClearPDF envíe datos por Wi-Fi o datos móviles."
    },
    close = "Cerrar",

    noticeTitle = "⚠️ AVISO DE PRIVACIDAD Y AVISO LEGAL",
    noticePrivacy = "1) AVISO DE PRIVACIDAD: Este sitio/utilidad/app NO mantiene NINGÚN registro de direcciones IP, documentos firmados, cookies ni ninguna otra utilidad de rastreo/cookies/píxeles.",
    noticeLegal = "2) AVISO LEGAL: El uso de las aplicaciones ClearPDF, y/o Warehouse_Master, y/o ClearBudget, y/o SERA Backup, y/o de cualquier utilidad web de noanchors.org es responsabilidad exclusiva del usuario, y se utiliza bajo el propio riesgo y responsabilidad del usuario. Una vez utilizadas todas y cada una de las utilidades de noanchors.org, se recomienda que todos los materiales empleados al usar cualquiera de las apps o utilidades web gratuitas de noanchors.org se guarden en su propio dispositivo. El sitio web noanchors.org y/o su propietario no guardan ningún dato del usuario, ni rastrean ni mantienen ningún registro de uso. El sitio web noanchors.org, Y/O su propietario, Y/O cualquiera de sus apps/utilidades rechazan toda responsabilidad y/o obligación fiscal, y/o judicial, y/o civil que pudiera derivarse del uso de cualquiera de las utilidades y/o apps gratuitas de noanchors.org.",
    noticeAccept = "Entendido y Acepto — Entrar a ClearPDF",

    guideShow = "Ver Pasos ▼",
    guideHide = "Ocultar ▲",
    guideTipLabel = "💡 Consejo",
    guideSignTitle = "📖 Firmar y Sello Legal — Pasos",
    guideSignSteps = listOf(
        "Pulsa 'Abrir PDF' (ingresa la contraseña si está cifrado).",
        "Dibuja tu firma en el recuadro blanco grande de abajo.",
        "Toca la vista previa del PDF donde quieres colocar la firma y ajusta el tamaño con el control de ancho.",
        "Opcional: Activa 'PDF Legal con Contraseña', escribe tu Nombre Legal Completo, adjunta tu Foto ID y genera una clave AES-256.",
        "Pulsa Guardar para exportar tu PDF firmado localmente."
    ),
    guideSignTip = "Comparte la Contraseña + Huella de Clave por otro canal (SMS, llamada o en persona).",
    guideOrgTitle = "📖 Organizar y Unir — Pasos",
    guideOrgSteps = listOf(
        "Pulsa '+ Agregar PDFs' para elegir uno o más archivos PDF.",
        "Reordena, rota 90°, borra páginas sobrantes o marca páginas para extraer.",
        "Mantén activado 'Eliminar metadatos ocultos' para mayor privacidad.",
        "Pulsa 'Exportar Todo' o 'Extraer' para guardar tu nuevo PDF."
    ),
    guideOrgTip = "Todo funciona 100% local en tu teléfono sin permiso de internet.",
    guideRedTitle = "📖 Censura Real — Pasos",
    guideRedSteps = listOf(
        "Pulsa 'Abrir PDF' para cargar el documento.",
        "Arrastra el dedo sobre DNI, cuentas bancarias o direcciones para dibujar un recuadro negro.",
        "Usa 'Deshacer' o 'Limpiar' si hace falta y pulsa 'Exportar' para quemar píxeles negros a 200 DPI."
    ),
    guideRedTip = "El texto censurado se destruye físicamente en píxeles para que nadie pueda copiarlo.",
    guideCleanTitle = "📖 Comprimir y Limpiar — Pasos",
    guideCleanSteps = listOf(
        "Pulsa 'Abrir PDF' para revisar metadatos ocultos y tamaño.",
        "Elige 'Solo Limpiar Metadatos' (CERO pérdida de calidad — ideal para contratos escritos para que la letra pequeña siga nítida al ampliar).",
        "O elige compresión Ligera/Equilibrada solo para escaneos pesados (la compresión es irreversible y no recupera la nitidez original al hacer zoom).",
        "Pulsa Guardar con un nombre nuevo para conservar siempre tu PDF original."
    ),
    guideCleanTip = "Guarda siempre tu PDF original en tu dispositivo. Usa Sin Pérdida para contratos; compresión solo para escaneos grandes.",
    guideScanTitle = "📖 Escanear / Fotos a PDF — Pasos",
    guideScanSteps = listOf(
        "Captura páginas con la cámara o elige fotos de tu galería.",
        "Elige Documento B/N (papel blanco y texto nítido), Escala de Grises o Color Original.",
        "Pulsa 'Crear PDF' para guardar tu PDF multipágina."
    ),
    guideScanTip = "Puedes abrir tu escaneo al instante en la pestaña Firmar para firmarlo y protegerlo.",
    guideVerifyTitle = "📖 Verificar y Seguridad — Pasos",
    guideVerifySteps = listOf(
        "Pulsa 'Abrir PDF para Verificar' e ingresa la Contraseña del Documento si está cifrado.",
        "Confirma 'VERIFICADO E INTACTO' en verde junto con la Foto ID y Huella de Clave de cada firmante.",
        "Baja para copiar/rotar tu Clave local o proteger con contraseña AES-256 cualquier PDF normal."
    ),
    guideVerifyTip = "Tu Clave ECDSA P-256 de Firmante nunca sale de tu teléfono.",

    viewPdf = "Ver PDF",
    share = "Compartir",
    openPdf = "Abrir PDF",
    prev = "Ant.",
    next = "Sig.",
    cancel = "Cancelar",
    done = "Listo",
    clear = "Limpiar",
    undo = "Deshacer",
    unlock = "Desbloquear",
    copyPw = "Copiar Clave",
    issueRandomPw = "Generar Clave",
    issuePw = "Generar",
    copiedToast = { "$it copiado" },

    pwDialogTitle = "PDF Protegido con Contraseña",
    pwDialogDesc = { "'$it' está cifrado. Ingresa la Contraseña del Documento enviada por el remitente:" },
    pwFieldLabel = "Contraseña del Documento",
    pwShow = "Mostrar contraseña",
    pwWrong = "Contraseña incorrecta. Inténtalo de nuevo.",

    handoffTitle = { "Etapa $it: PDF Legal Sellado" },
    handoffDesc = { pages ->
        "Certificado con Foto de ID adjunto en página(s): $pages.\n" +
            "Envía el archivo PDF a la contraparte y comparte la Contraseña + Huella por otro canal (SMS, llamada o en persona)."
    },
    handoffOpenPwLbl = "Contraseña de Apertura (para el destinatario):",
    handoffFpLbl = "Tu Huella de Clave de Firmante:",

    orgTitle = "Organizar, Unir y Dividir",
    orgSubtitle = "Combina PDFs, reordena, rota, elimina o extrae páginas seleccionadas.",
    orgAddPdfs = "+ Agregar PDFs",
    orgStripMeta = "Eliminar metadatos ocultos",
    orgExportAll = { "Exportar Todo ($it)" },
    orgExtract = { "Extraer ($it)" },
    orgLoaded = { "Se cargaron $it página(s) localmente." },
    orgExported = { "Se exportaron $it página(s) localmente." },
    orgPageRot = { p, r -> "Pág. $p · Rot $r°" },

    redTitle = "Censura Real por Píxeles",
    redSubtitle = "Las páginas censuradas se queman con píxeles negros sólidos, destruyendo el texto oculto.",
    redExport = { "Exportar ($it)" },
    redDragHint = "Arrastra el dedo sobre texto sensible para dibujar cajas negras de censura.",
    redSaved = "PDF censurado guardado (páginas censuradas quemadas permanentemente).",
    redPageOf = { cur, tot -> "Página $cur / $tot" },

    signTitle = "Firmar y Sello Legal",
    signSubtitle = "Firma cualquier PDF normalmente o activa el modo opcional PDF Legal con Contraseña, Foto ID y Sello.",
    signTapHint = "Toca en la vista previa de la página para colocar tu firma.",
    signPadHeading = "Panel de Firma (dibuja aquí):",
    signClearPad = "Borrar Panel",
    signDateTextLabel = "Fecha / Texto Debajo de la Firma",
    signWidthLabel = { "Ancho de Firma ($it%)" },
    signFineTuneLabel = { x, y -> "Ajuste Fino X ($x%) / Y ($y%)" },
    signLegalTitle = "PDF Legal con Contraseña",
    signLegalSub = "Opcional: Foto ID + Sello Criptográfico + Clave AES-256",
    signRoleHeading = "Rol del Firmante:",
    roleProvider = "Proveedor / Emisor",
    roleRecipient = "Destinatario / Inquilino",
    roleCoSigner = "Co-Firmante",
    roleWitness = "Testigo",
    signNameLabel = "Nombre Legal Completo *",
    signIdHeading = "Tipo de Foto ID (Licencia / Pasaporte):",
    idDl = "Licencia de Conducir",
    idPassport = "Pasaporte",
    idNational = "ID Nacional",
    idOther = "Otra ID Oficial",
    signIdRefLabel = "Referencia ID opcional (ej. Últimos 4)",
    signCameraId = "Cámara ID",
    signPickId = "ID PDF / Foto",
    signIdAttached = { "✓ Foto ID Adjunta: $it" },
    signNoIdYet = "Sin Foto ID adjunta (Requerida en Modo Legal)",
    signWatermarkId = "Marca de agua 'SOLO PARA VERIFICACIÓN'",
    signRecPwLabel = "Contraseña de Apertura (Destinatario) *",
    signOwnerPwLabel = "Contraseña de Bloqueo / Proveedor (opcional)",
    signAllowPrint = "Permitir imprimir tras desbloquear",
    signBtnNeedPdf = "Abre un PDF Arriba Primero",
    signBtnLegal = "🔒 Sellar, Proteger y Guardar PDF Legal",
    signBtnPlain = "Incrustar y Guardar PDF Firmado",
    signSavedPlain = "¡PDF firmado guardado localmente!",
    signSavedLegal = { "¡Etapa $it sellada y cifrada con AES-256!" },
    signBannerValid = { st, name, role, fp ->
        "✓ ETAPA $st VERIFICADA: $name ($role) · Clave: $fp · ID Adjunta — Listo para Contrafirmar"
    },
    signBannerTampered = "⚠ ADVERTENCIA: ¡El sello legal anterior FALLÓ — el documento pudo ser alterado!",

    cleanTitle = "Comprimir y Limpiar Metadatos",
    cleanSubtitle = "Inspecciona metadatos ocultos, elimínalos sin pérdida o comprime escaneos pesados.",
    cleanOpenBtn = "Abrir PDF para Inspeccionar",
    cleanMetaPagesSize = { p, sz -> "$p página(s) · $sz" },
    cleanLblTitle = "Título",
    cleanLblAuthor = "Autor",
    cleanLblCreator = "Creador",
    cleanLblProducer = "Productor",
    cleanEmpty = "(vacío)",
    cleanStripBtn = "Solo Eliminar Metadatos (Sin Pérdida)",
    cleanSmallBtn = "Comprimir Pequeño",
    cleanBalancedBtn = "Comprimir Equilibrado",
    cleanSavedResult = { o, n -> "¡Guardado! $o → $n" },

    scanTitle = "Escanear / Cámara a PDF",
    scanSubtitle = "Escanea recibos o documentos sin conexión, auto-orientados con blanqueo de papel B/N.",
    scanTakePhoto = "Tomar Foto",
    scanGallery = "Galería",
    scanSavePdf = { "Guardar PDF ($it)" },
    scanCaptured = { "Escaneo #$it capturado (auto-orientado)." },
    scanAddedPhotos = { "Se agregaron $it foto(s)." },
    scanExported = { "¡PDF de $it página(s) exportado!" },
    scanPageRot = { p, r -> "Pág. #$p · Rot $r°" },
    filterDocBw = "Documento B/N",
    filterBoost = "Realzar",
    filterGray = "Grises",
    filterOrig = "Original",

    verTitle = "Verificar y Seguridad Legal",
    verSubtitle = "Verifica sellos criptográficos y Foto IDs, gestiona tu Clave o protege cualquier PDF con contraseña.",
    verOpenBtn = "Abrir PDF para Verificar Sello Legal",
    verBadgeValid = "✓ VERIFICADO E INTACTO",
    verBadgeTampered = "✗ ALTERADO / VERIFICACIÓN FALLIDA",
    verBadgeUnsigned = "ℹ SIN SELLO LEGAL CLEARPDF",
    verEncrypted = "Cifrado",
    verUnencrypted = "Sin cifrar",
    verEditsLocked = " · Edición Bloqueada",
    verStageLine = { s, r, ok -> "Etapa $s: $r — ${if (ok) "VÁLIDO ✓" else "FALLÓ ✗"}" },
    verSignerLine = { "Firmante: $it" },
    verIdLine = { t, ref, pages -> "Foto ID: $t${if (ref.isNotBlank()) " ($ref)" else ""} · Pág. $pages" },
    verUtcLine = { "Fecha UTC: $it" },
    verKeyLine = { "Clave: $it" },
    verChecksLine = { sig, id, doc ->
        "ECDSA: ${if (sig) "OK" else "FALLÓ"} · ID Intacta: ${if (id) "OK" else "FALLÓ"} · Contrato: ${if (doc) "OK" else "FALLÓ"}"
    },
    verKeyHeading = "Tu Clave Local de Firmante (ECDSA P-256)",
    verKeyDesc = "Comparte esta Huella de Clave junto con la contraseña para que verifiquen que TÚ firmaste el documento.",
    verCopyFp = "Copiar Huella",
    verRotateKey = "Rotar Clave",
    verLockHeading = "Proteger Cualquier PDF con Clave (Opcional)",
    verLockDesc = "Cifra cualquier PDF normal con Contraseña de Apertura AES-256 + Bloqueo.",
    verChooseLock = "Elegir PDF a Proteger",
    verSelectedLock = { "Seleccionado: $it" },
    verUnlockedLock = { "Desbloqueado y seleccionado: $it" },
    verEncryptBtn = "🔒 Cifrar y Guardar PDF Protegido",
    verSavedLock = "✓ ¡PDF cifrado con AES-256 guardado (clave copiada)!",
)

object LanguagePrefs {
    private const val PREFS_NAME = "clearpdf_prefs"
    private const val KEY_LANG = "language"

    fun load(context: Context): AppLanguage {
        val code = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            .getString(KEY_LANG, AppLanguage.EN.code)
        return if (code == AppLanguage.ES.code) AppLanguage.ES else AppLanguage.EN
    }

    fun save(context: Context, lang: AppLanguage) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            .edit()
            .putString(KEY_LANG, lang.code)
            .apply()
    }

    fun stringsFor(lang: AppLanguage): AppStrings = when (lang) {
        AppLanguage.EN -> EnStrings
        AppLanguage.ES -> EsStrings
    }
}

val LocalStrings = compositionLocalOf { EnStrings }
