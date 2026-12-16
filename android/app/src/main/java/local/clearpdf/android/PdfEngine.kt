package local.clearpdf.android

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.pdf.PdfRenderer
import android.net.Uri
import android.os.ParcelFileDescriptor
import androidx.exifinterface.media.ExifInterface
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.pdmodel.PDDocumentInformation
import com.tom_roush.pdfbox.pdmodel.PDPage
import com.tom_roush.pdfbox.pdmodel.PDPageContentStream
import com.tom_roush.pdfbox.pdmodel.common.PDRectangle
import com.tom_roush.pdfbox.pdmodel.encryption.InvalidPasswordException
import com.tom_roush.pdfbox.pdmodel.graphics.image.JPEGFactory
import com.tom_roush.pdfbox.pdmodel.graphics.image.LosslessFactory
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.util.Calendar
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

data class OrganizedPageSpec(
    val id: String,
    val sourceUri: Uri,
    val sourceName: String,
    val pageIndex: Int,
    val rotation: Int = 0,
    val selected: Boolean = false,
    val password: String? = null,
)

data class RedactionBox(
    val x: Float,
    val y: Float,
    val width: Float,
    val height: Float,
)

data class PdfMetadataAudit(
    val title: String,
    val author: String,
    val subject: String,
    val keywords: String,
    val creator: String,
    val producer: String,
    val pageCount: Int,
    val fileSize: Long,
)

enum class ScanFilter(val label: String) {
    DOCUMENT_BW("Document B&W"),
    BOOST("Boost"),
    GRAYSCALE("Grayscale"),
    ORIGINAL("Original"),
}

data class ScanPageItem(
    val id: String,
    val uri: Uri,
    val filter: ScanFilter = ScanFilter.DOCUMENT_BW,
    val rotation: Int = 0,
)

object PdfEngine {
    @Volatile
    private var initialized = false

    fun init(context: Context) {
        if (!initialized) {
            PDFBoxResourceLoader.init(context.applicationContext)
            initialized = true
        }
    }

    fun formatBytes(bytes: Long): String = when {
        bytes < 1024L -> "$bytes B"
        bytes < 1024L * 1024L -> "%.1f KB".format(bytes / 1024.0)
        else -> "%.2f MB".format(bytes / (1024.0 * 1024.0))
    }

    fun isPdfEncrypted(context: Context, uri: Uri): Boolean {
        init(context)
        return try {
            context.contentResolver.openInputStream(uri)?.use { stream ->
                PDDocument.load(stream).use { false }
            } ?: false
        } catch (_: InvalidPasswordException) {
            true
        } catch (_: Exception) {
            false
        }
    }

    fun verifyPdfPassword(context: Context, uri: Uri, password: String): Boolean {
        init(context)
        return try {
            context.contentResolver.openInputStream(uri)?.use { stream ->
                PDDocument.load(stream, password).use { true }
            } ?: false
        } catch (_: Exception) {
            false
        }
    }

    private fun loadPdDocument(file: File, password: String?): PDDocument {
        return if (password != null) PDDocument.load(file, password) else PDDocument.load(file)
    }

    /**
     * Prepare a temporary PDF file readable by Android's native PdfRenderer (which cannot render encrypted PDFs).
     * Caller MUST delete the returned file in a finally block.
     */
    private fun prepareRenderableTempPdf(context: Context, uri: Uri, password: String?, prefix: String): File? {
        val rawTmp = copyUriToTempFile(context, uri, "${prefix}_raw_${System.currentTimeMillis()}.pdf") ?: return null
        if (password == null) return rawTmp
        val decTmp = File(context.cacheDir, "${prefix}_dec_${System.currentTimeMillis()}.pdf")
        return try {
            PDDocument.load(rawTmp, password).use { doc ->
                doc.isAllSecurityToBeRemoved = true
                doc.save(decTmp)
            }
            decTmp
        } catch (e: Exception) {
            decTmp.delete()
            throw e
        } finally {
            rawTmp.delete()
        }
    }

    fun getPageCount(context: Context, uri: Uri, password: String? = null): Int {
        init(context)
        context.contentResolver.openInputStream(uri)?.use { stream ->
            val doc = if (password != null) PDDocument.load(stream, password) else PDDocument.load(stream)
            doc.use { return it.numberOfPages }
        }
        return 0
    }

    fun renderPageBitmap(
        context: Context,
        uri: Uri,
        pageIndex: Int,
        targetWidth: Int = 900,
        password: String? = null,
    ): Bitmap? {
        init(context)
        val temp = prepareRenderableTempPdf(context, uri, password, "render_preview") ?: return null
        return try {
            ParcelFileDescriptor.open(temp, ParcelFileDescriptor.MODE_READ_ONLY).use { pfd ->
                PdfRenderer(pfd).use { renderer ->
                    if (pageIndex !in 0 until renderer.pageCount) return null
                    renderer.openPage(pageIndex).use { page ->
                        val scale = targetWidth.toFloat() / max(1, page.width)
                        val w = max(1, (page.width * scale).roundToInt())
                        val h = max(1, (page.height * scale).roundToInt())
                        val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
                        val canvas = Canvas(bmp)
                        canvas.drawColor(Color.WHITE)
                        page.render(bmp, null, null, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY)
                        bmp
                    }
                }
            }
        } finally {
            temp.delete()
        }
    }

    fun buildOrganizedPdf(
        context: Context,
        pages: List<OrganizedPageSpec>,
        outputUri: Uri,
        stripMetadata: Boolean = true,
    ) {
        init(context)
        require(pages.isNotEmpty()) { "Select at least one page." }

        val opened = mutableMapOf<Uri, PDDocument>()
        val outDoc = PDDocument()
        try {
            for (spec in pages) {
                val src = opened.getOrPut(spec.sourceUri) {
                    context.contentResolver.openInputStream(spec.sourceUri)?.use { stream ->
                        if (spec.password != null) PDDocument.load(stream, spec.password) else PDDocument.load(stream)
                    } ?: error("Unable to open ${spec.sourceName}")
                }
                val imported = outDoc.importPage(src.getPage(spec.pageIndex))
                if (spec.rotation % 360 != 0) {
                    imported.rotation = (imported.rotation + spec.rotation) % 360
                }
            }
            if (stripMetadata) clearMetadata(outDoc)
            context.contentResolver.openOutputStream(outputUri)?.use { out ->
                outDoc.save(out)
            } ?: error("Cannot open output file.")
        } finally {
            outDoc.close()
            opened.values.forEach { it.close() }
        }
    }

    /**
     * True Pixel-Burn Redaction:
     * Redacted pages are rasterized via Android's native PdfRenderer at high DPI,
     * solid black rectangles are drawn directly onto the pixel buffer, and the
     * flattened page replaces the original page—permanently destroying hidden text.
     */
    fun applyTrueRedactions(
        context: Context,
        sourceUri: Uri,
        redactionsByPage: Map<Int, List<RedactionBox>>,
        outputUri: Uri,
        stripMetadata: Boolean = true,
        password: String? = null,
    ) {
        init(context)
        val tempFile = prepareRenderableTempPdf(context, sourceUri, password, "redact_src")
            ?: error("Could not read source PDF")

        try {
            PDDocument.load(tempFile).use { srcDoc ->
                PDDocument().use { outDoc ->
                    ParcelFileDescriptor.open(tempFile, ParcelFileDescriptor.MODE_READ_ONLY).use { pfd ->
                        PdfRenderer(pfd).use { renderer ->
                            val paint = Paint().apply {
                                color = Color.BLACK
                                style = Paint.Style.FILL
                            }

                            for (pageIndex in 0 until srcDoc.numberOfPages) {
                                val boxes = redactionsByPage[pageIndex].orEmpty()
                                if (boxes.isEmpty()) {
                                    outDoc.importPage(srcDoc.getPage(pageIndex))
                                    continue
                                }

                                renderer.openPage(pageIndex).use { rPage ->
                                    val pageW = rPage.width.toFloat()
                                    val pageH = rPage.height.toFloat()
                                    val scale = 2.4f
                                    val w = max(1, (pageW * scale).roundToInt())
                                    val h = max(1, (pageH * scale).roundToInt())
                                    val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
                                    val canvas = Canvas(bmp)
                                    canvas.drawColor(Color.WHITE)
                                    rPage.render(bmp, null, null, PdfRenderer.Page.RENDER_MODE_FOR_PRINT)

                                    for (box in boxes) {
                                        canvas.drawRect(
                                            box.x * w,
                                            box.y * h,
                                            (box.x + box.width) * w,
                                            (box.y + box.height) * h,
                                            paint
                                        )
                                    }

                                    val pdPage = PDPage(PDRectangle(pageW, pageH))
                                    outDoc.addPage(pdPage)
                                    val pdImage = LosslessFactory.createFromImage(outDoc, bmp)
                                    PDPageContentStream(outDoc, pdPage).use { cs ->
                                        cs.drawImage(pdImage, 0f, 0f, pageW, pageH)
                                    }
                                    bmp.recycle()
                                }
                            }
                        }
                    }

                    if (stripMetadata) clearMetadata(outDoc)
                    context.contentResolver.openOutputStream(outputUri)?.use { outDoc.save(it) }
                        ?: error("Cannot write output PDF")
                }
            }
        } finally {
            tempFile.delete()
        }
    }

    /**
     * Flatten a finger-drawn signature bitmap and optional date/note text onto a specific page.
     * Uses PdfRenderer's visual page dimensions so rotated pages always stay upright.
     */
    fun applySignatureToPage(
        context: Context,
        sourceUri: Uri,
        pageIndex: Int,
        signatureBitmap: Bitmap?,
        normX: Float,
        normY: Float,
        normWidth: Float,
        extraText: String,
        outputUri: Uri,
        stripMetadata: Boolean = false,
        password: String? = null,
    ) {
        init(context)
        val tempFile = prepareRenderableTempPdf(context, sourceUri, password, "sign_src")
            ?: error("Could not read source PDF")

        try {
            PDDocument.load(tempFile).use { srcDoc ->
                PDDocument().use { outDoc ->
                    ParcelFileDescriptor.open(tempFile, ParcelFileDescriptor.MODE_READ_ONLY).use { pfd ->
                        PdfRenderer(pfd).use { renderer ->
                            for (i in 0 until srcDoc.numberOfPages) {
                                if (i != pageIndex) {
                                    outDoc.importPage(srcDoc.getPage(i))
                                    continue
                                }

                                renderer.openPage(i).use { rPage ->
                                    val pageW = rPage.width.toFloat()
                                    val pageH = rPage.height.toFloat()
                                    val scale = 2.4f
                                    val w = max(1, (pageW * scale).roundToInt())
                                    val h = max(1, (pageH * scale).roundToInt())
                                    val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
                                    val canvas = Canvas(bmp)
                                    canvas.drawColor(Color.WHITE)
                                    rPage.render(bmp, null, null, PdfRenderer.Page.RENDER_MODE_FOR_PRINT)

                                    var sigBottomPx = normY * h
                                    if (signatureBitmap != null) {
                                        val drawW = max(24, (normWidth * w).roundToInt())
                                        val aspect = signatureBitmap.height.toFloat() / max(1, signatureBitmap.width)
                                        val drawH = max(16, (drawW * aspect).roundToInt())
                                        val drawX = (normX * w).coerceIn(0f, max(0f, (w - drawW).toFloat()))
                                        val drawY = (normY * h).coerceIn(0f, max(0f, (h - drawH).toFloat()))
                                        val scaled = Bitmap.createScaledBitmap(signatureBitmap, drawW, drawH, true)
                                        canvas.drawBitmap(scaled, drawX, drawY, null)
                                        scaled.recycle()
                                        sigBottomPx = drawY + drawH
                                    }

                                    if (extraText.isNotBlank()) {
                                        val textPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                                            color = Color.parseColor("#0F172A")
                                            textSize = w * 0.026f
                                        }
                                        val textX = (normX * w).coerceIn(12f, max(12f, w - 40f))
                                        val textY = min(h - 20f, sigBottomPx + textPaint.textSize * 1.15f)
                                        canvas.drawText(extraText.trim(), textX, textY, textPaint)
                                    }

                                    val pdPage = PDPage(PDRectangle(pageW, pageH))
                                    outDoc.addPage(pdPage)
                                    val pdImage = JPEGFactory.createFromImage(outDoc, bmp, 0.92f)
                                    PDPageContentStream(outDoc, pdPage).use { cs ->
                                        cs.drawImage(pdImage, 0f, 0f, pageW, pageH)
                                    }
                                    bmp.recycle()
                                }
                            }
                        }
                    }

                    if (stripMetadata) clearMetadata(outDoc)
                    context.contentResolver.openOutputStream(outputUri)?.use { outDoc.save(it) }
                        ?: error("Cannot write signed PDF")
                }
            }
        } finally {
            tempFile.delete()
        }
    }

    /**
     * Optional Password-Secured Legal PDF export:
     * - Unlocks incoming encrypted PDF (for Tenant counter-signing Stage 2+)
     * - Preserves prior stages & prior Photo ID verification certificates
     * - Flattens signature & text on target contract page
     * - Attaches signer's Photo ID (Camera / Gallery / Scanned PDF) onto Verification Certificate page(s)
     * - Cryptographically signs the full chain with local ECDSA P-256 key (cross-platform with ClearPDF Desktop)
     * - Encrypts with AES-256 Recipient Open Password + Owner Permissions Lock Password
     */
    fun applyLegalSignatureToPage(
        context: Context,
        sourceUri: Uri,
        pageIndex: Int,
        signatureBitmap: Bitmap?,
        normX: Float,
        normY: Float,
        normWidth: Float,
        extraText: String,
        outputUri: Uri,
        config: LegalSignConfig,
        inputPassword: String? = null,
        stripMetadata: Boolean = true,
    ): LegalSignResult {
        init(context)
        require(config.signerName.isNotBlank()) { "Enter Signer's Full Legal Name." }

        val renderFile = prepareRenderableTempPdf(context, sourceUri, inputPassword, "legal_sign")
            ?: error("Could not read source PDF")
        val rawSrcFile = copyUriToTempFile(context, sourceUri, "legal_meta_${System.currentTimeMillis()}.pdf")
            ?: error("Could not read source PDF")
        val preCertTmp = File(context.cacheDir, "legal_precert_${System.currentTimeMillis()}.pdf")
        val finalTmp = File(context.cacheDir, "legal_final_${System.currentTimeMillis()}.pdf")

        var idBitmaps: List<Bitmap> = emptyList()
        var certBitmaps: List<Bitmap> = emptyList()
        try {
            // Read prior verification manifest from original document
            var priorStages = mutableListOf<JSONObject>()
            var previousStageDigest: String? = null
            var baseContractPageCount = 0
            val protectedCertIndices = mutableSetOf<Int>()

            loadPdDocument(rawSrcFile, inputPassword).use { origDoc ->
                baseContractPageCount = origDoc.numberOfPages
                val priorManifest = LegalSecurity.readVerificationManifest(origDoc)
                val arr = priorManifest?.optJSONArray("stages")
                if (arr != null && arr.length() > 0) {
                    for (i in 0 until arr.length()) {
                        val st = arr.getJSONObject(i)
                        priorStages.add(st)
                        val certArr = st.optJSONObject("payload")?.optJSONArray("certificate_page_indices")
                        if (certArr != null) {
                            for (k in 0 until certArr.length()) protectedCertIndices.add(certArr.getInt(k))
                        }
                    }
                    val last = priorStages.last()
                    previousStageDigest = last.optString("stage_digest", "").ifBlank { null }
                    baseContractPageCount = last.optJSONObject("payload")
                        ?.optInt("base_contract_page_count", origDoc.numberOfPages)
                        ?: origDoc.numberOfPages
                }
            }

            require(pageIndex !in protectedCertIndices) {
                "Page ${pageIndex + 1} is a prior signer's Identity Verification Certificate and cannot be altered."
            }

            val stageNumber = priorStages.size + 1
            val signedAtUtc = LegalSecurity.utcNowIso()
            val identity = LegalSecurity.loadOrCreateSignerIdentity(context)

            PDDocument.load(renderFile).use { srcDoc ->
                PDDocument().use { outDoc ->
                    ParcelFileDescriptor.open(renderFile, ParcelFileDescriptor.MODE_READ_ONLY).use { pfd ->
                        PdfRenderer(pfd).use { renderer ->
                            for (i in 0 until srcDoc.numberOfPages) {
                                if (i != pageIndex) {
                                    outDoc.importPage(srcDoc.getPage(i))
                                    continue
                                }

                                renderer.openPage(i).use { rPage ->
                                    val pageW = rPage.width.toFloat()
                                    val pageH = rPage.height.toFloat()
                                    val scale = 2.4f
                                    val w = max(1, (pageW * scale).roundToInt())
                                    val h = max(1, (pageH * scale).roundToInt())
                                    val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
                                    val canvas = Canvas(bmp)
                                    canvas.drawColor(Color.WHITE)
                                    rPage.render(bmp, null, null, PdfRenderer.Page.RENDER_MODE_FOR_PRINT)

                                    var sigBottomPx = normY * h
                                    if (signatureBitmap != null) {
                                        val drawW = max(24, (normWidth * w).roundToInt())
                                        val aspect = signatureBitmap.height.toFloat() / max(1, signatureBitmap.width)
                                        val drawH = max(16, (drawW * aspect).roundToInt())
                                        val drawX = (normX * w).coerceIn(0f, max(0f, (w - drawW).toFloat()))
                                        val drawY = (normY * h).coerceIn(0f, max(0f, (h - drawH).toFloat()))
                                        val scaled = Bitmap.createScaledBitmap(signatureBitmap, drawW, drawH, true)
                                        canvas.drawBitmap(scaled, drawX, drawY, null)
                                        scaled.recycle()
                                        sigBottomPx = drawY + drawH
                                    }

                                    if (extraText.isNotBlank()) {
                                        val textPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                                            color = Color.parseColor("#0F172A")
                                            textSize = w * 0.026f
                                        }
                                        val textX = (normX * w).coerceIn(12f, max(12f, w - 40f))
                                        val textY = min(h - 20f, sigBottomPx + textPaint.textSize * 1.15f)
                                        canvas.drawText(extraText.trim(), textX, textY, textPaint)
                                    }

                                    val pdPage = PDPage(PDRectangle(pageW, pageH))
                                    outDoc.addPage(pdPage)
                                    val pdImage = JPEGFactory.createFromImage(outDoc, bmp, 0.92f)
                                    PDPageContentStream(outDoc, pdPage).use { cs ->
                                        cs.drawImage(pdImage, 0f, 0f, pageW, pageH)
                                    }
                                    bmp.recycle()
                                }
                            }
                        }
                    }

                    // Compute contract digest before appending this stage's ID Certificate
                    outDoc.save(preCertTmp)
                    val preCertHashes = PDDocument.load(preCertTmp).use { LegalSecurity.computePageHashes(it) }
                    val contractDigest = LegalSecurity.computeOverallDocDigest(preCertHashes)

                    val wmLabel = "FOR VERIFICATION ONLY · ${signedAtUtc.take(10)} · DOC ${contractDigest.take(8)}"
                    val (loadedIdBmps, idSha256) = LegalSecurity.loadIdDocumentBitmaps(
                        context = context,
                        idUri = config.idDocumentUri,
                        watermark = config.watermarkId,
                        watermarkText = wmLabel,
                    )
                    idBitmaps = loadedIdBmps

                    certBitmaps = LegalSecurity.renderVerificationCertificateBitmaps(
                        stageNumber = stageNumber,
                        signerName = config.signerName.trim(),
                        signerRole = config.signerRole.trim(),
                        idType = config.idType.trim(),
                        idReference = config.idReference.trim(),
                        signedAtUtc = signedAtUtc,
                        signerFingerprint = identity.fingerprint,
                        contractDigest = contractDigest,
                        previousStageHash = previousStageDigest,
                        idImages = idBitmaps,
                        signaturePreview = signatureBitmap,
                    )

                    val certPageIndices = mutableListOf<Int>()
                    for (certBmp in certBitmaps) {
                        val certIdx = outDoc.numberOfPages
                        val pdPage = PDPage(PDRectangle.LETTER)
                        outDoc.addPage(pdPage)
                        val pdImage = JPEGFactory.createFromImage(outDoc, certBmp, 0.90f)
                        PDPageContentStream(outDoc, pdPage).use { cs ->
                            cs.drawImage(pdImage, 0f, 0f, PDRectangle.LETTER.width, PDRectangle.LETTER.height)
                        }
                        certPageIndices.add(certIdx)
                    }

                    // Save unencrypted once to compute exact deterministic post-save page hashes
                    outDoc.save(finalTmp)
                    val allPageHashes = PDDocument.load(finalTmp).use { LegalSecurity.computePageHashes(it) }
                    val finalDocSha = LegalSecurity.computeOverallDocDigest(allPageHashes)

                    val newEntry = LegalSecurity.buildSignedManifestEntry(
                        identity = identity,
                        stageNumber = stageNumber,
                        config = config,
                        signedAtUtc = signedAtUtc,
                        allPageHashes = allPageHashes,
                        annotatedPageIndices = listOf(pageIndex),
                        certificatePageIndices = certPageIndices,
                        baseContractPageCount = baseContractPageCount,
                        idImagesSha256 = idSha256,
                        previousStageDigest = previousStageDigest,
                    )

                    val stagesArr = JSONArray()
                    priorStages.forEach { stagesArr.put(it) }
                    stagesArr.put(newEntry)
                    val manifest = JSONObject().apply {
                        put("schema_version", 1)
                        put("app", "ClearPDF")
                        put("stages", stagesArr)
                    }

                    if (stripMetadata) clearMetadata(outDoc)
                    outDoc.documentInformation.setCustomMetadataValue(VERIFICATION_META_KEY, manifest.toString())

                    var recPw = config.recipientPassword.trim()
                    var ownPw = config.ownerPassword.trim()
                    if (recPw.isNotEmpty()) {
                        val (uPw, oPw) = LegalSecurity.applyEncryption(
                            outDoc,
                            recipientPassword = recPw,
                            ownerPassword = ownPw.ifBlank { null },
                            allowPrinting = config.allowPrinting,
                        )
                        recPw = uPw
                        ownPw = oPw
                    }

                    context.contentResolver.openOutputStream(outputUri)?.use { outDoc.save(it) }
                        ?: error("Cannot write protected legal PDF")

                    return LegalSignResult(
                        stageNumber = stageNumber,
                        recipientPassword = recPw,
                        ownerPassword = ownPw,
                        signerFingerprint = identity.fingerprint,
                        documentSha256 = finalDocSha,
                        signedAtUtc = signedAtUtc,
                        certificatePageNumbers = certPageIndices.map { it + 1 },
                    )
                }
            }
        } finally {
            idBitmaps.forEach { it.recycle() }
            certBitmaps.forEach { it.recycle() }
            renderFile.delete()
            rawSrcFile.delete()
            preCertTmp.delete()
            finalTmp.delete()
        }
    }

    fun verifyLegalPdf(context: Context, uri: Uri, password: String? = null): VerificationReport {
        init(context)
        val tmp = copyUriToTempFile(context, uri, "verify_src_${System.currentTimeMillis()}.pdf")
            ?: error("Could not read PDF")
        return try {
            val wasEncrypted = try {
                PDDocument.load(tmp).use { false }
            } catch (_: InvalidPasswordException) {
                true
            }
            loadPdDocument(tmp, password).use { doc ->
                LegalSecurity.verifyLoadedDocument(doc, wasEncrypted || doc.isEncrypted)
            }
        } finally {
            tmp.delete()
        }
    }

    fun protectPdfWithPassword(
        context: Context,
        sourceUri: Uri,
        outputUri: Uri,
        recipientPassword: String,
        ownerPassword: String? = null,
        inputPassword: String? = null,
        allowPrinting: Boolean = true,
    ): Pair<String, String> {
        init(context)
        require(recipientPassword.isNotBlank()) { "Recipient Open Password cannot be empty." }
        val tmp = copyUriToTempFile(context, sourceUri, "lock_src_${System.currentTimeMillis()}.pdf")
            ?: error("Could not read PDF")
        return try {
            loadPdDocument(tmp, inputPassword).use { doc ->
                doc.isAllSecurityToBeRemoved = true
                val pair = LegalSecurity.applyEncryption(doc, recipientPassword, ownerPassword, allowPrinting)
                context.contentResolver.openOutputStream(outputUri)?.use { doc.save(it) }
                    ?: error("Cannot write protected PDF")
                pair
            }
        } finally {
            tmp.delete()
        }
    }

    fun readMetadata(context: Context, uri: Uri, password: String? = null): PdfMetadataAudit {
        init(context)
        val temp = copyUriToTempFile(context, uri, "meta_probe.pdf")
            ?: error("Could not read PDF")
        val size = temp.length()
        return try {
            loadPdDocument(temp, password).use { doc ->
                val info = doc.documentInformation
                PdfMetadataAudit(
                    title = info.title.orEmpty(),
                    author = info.author.orEmpty(),
                    subject = info.subject.orEmpty(),
                    keywords = info.keywords.orEmpty(),
                    creator = info.creator.orEmpty(),
                    producer = info.producer.orEmpty(),
                    pageCount = doc.numberOfPages,
                    fileSize = size,
                )
            }
        } finally {
            temp.delete()
        }
    }

    fun stripMetadataOnly(context: Context, sourceUri: Uri, outputUri: Uri, password: String? = null): Pair<Long, Long> {
        init(context)
        val temp = copyUriToTempFile(context, sourceUri, "strip_src.pdf")
            ?: error("Could not read PDF")
        val origSize = temp.length()
        val outTmp = File(context.cacheDir, "strip_out.pdf")
        return try {
            loadPdDocument(temp, password).use { src ->
                PDDocument().use { dst ->
                    for (i in 0 until src.numberOfPages) {
                        dst.importPage(src.getPage(i))
                    }
                    clearMetadata(dst)
                    dst.save(outTmp)
                }
            }
            val newSize = outTmp.length()
            context.contentResolver.openOutputStream(outputUri)?.use { out ->
                outTmp.inputStream().use { it.copyTo(out) }
            } ?: error("Cannot write cleaned PDF")
            origSize to newSize
        } finally {
            temp.delete()
            outTmp.delete()
        }
    }

    fun compressPdf(
        context: Context,
        sourceUri: Uri,
        outputUri: Uri,
        scale: Float,
        jpegQuality: Float,
        stripMetadata: Boolean = true,
        password: String? = null,
    ): Pair<Long, Long> {
        init(context)
        val temp = prepareRenderableTempPdf(context, sourceUri, password, "comp_src")
            ?: error("Could not read PDF")
        val origSize = temp.length()
        val outTmp = File(context.cacheDir, "comp_out.pdf")
        return try {
            PDDocument.load(temp).use { src ->
                PDDocument().use { dst ->
                    ParcelFileDescriptor.open(temp, ParcelFileDescriptor.MODE_READ_ONLY).use { pfd ->
                        PdfRenderer(pfd).use { renderer ->
                            for (i in 0 until src.numberOfPages) {
                                renderer.openPage(i).use { rPage ->
                                    val pageW = rPage.width.toFloat()
                                    val pageH = rPage.height.toFloat()
                                    val w = max(1, (pageW * scale).roundToInt())
                                    val h = max(1, (pageH * scale).roundToInt())
                                    val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
                                    val canvas = Canvas(bmp)
                                    canvas.drawColor(Color.WHITE)
                                    rPage.render(bmp, null, null, PdfRenderer.Page.RENDER_MODE_FOR_PRINT)

                                    val pdPage = PDPage(PDRectangle(pageW, pageH))
                                    dst.addPage(pdPage)
                                    val pdImg = JPEGFactory.createFromImage(dst, bmp, jpegQuality)
                                    PDPageContentStream(dst, pdPage).use { cs ->
                                        cs.drawImage(pdImg, 0f, 0f, pageW, pageH)
                                    }
                                    bmp.recycle()
                                }
                            }
                        }
                    }
                    if (stripMetadata) clearMetadata(dst)
                    dst.save(outTmp)
                }
            }
            val newSize = outTmp.length()
            context.contentResolver.openOutputStream(outputUri)?.use { out ->
                outTmp.inputStream().use { it.copyTo(out) }
            } ?: error("Cannot write compressed PDF")
            origSize to newSize
        } finally {
            temp.delete()
            outTmp.delete()
        }
    }

    private fun readExifRotationDegrees(context: Context, uri: Uri): Int {
        return try {
            context.contentResolver.openInputStream(uri)?.use { stream ->
                val exif = ExifInterface(stream)
                when (exif.getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL)) {
                    ExifInterface.ORIENTATION_ROTATE_90 -> 90
                    ExifInterface.ORIENTATION_ROTATE_180 -> 180
                    ExifInterface.ORIENTATION_ROTATE_270 -> 270
                    else -> 0
                }
            } ?: 0
        } catch (_: Exception) {
            0
        }
    }

    fun processScanBitmap(
        context: Context,
        uri: Uri,
        filter: ScanFilter,
        rotation: Int,
        maxDimension: Int = 1800,
    ): Bitmap? {
        val exifRot = readExifRotationDegrees(context, uri)
        val raw = context.contentResolver.openInputStream(uri)?.use {
            BitmapFactory.decodeStream(it)
        } ?: return null

        val maxSide = max(raw.width, raw.height)
        val downScale = if (maxSide > maxDimension) maxDimension.toFloat() / maxSide else 1f
        val totalRotation = (exifRot + rotation) % 360
        val matrix = Matrix().apply {
            if (downScale < 1f) postScale(downScale, downScale)
            if (totalRotation != 0) postRotate(totalRotation.toFloat())
        }
        val transformed = Bitmap.createBitmap(raw, 0, 0, raw.width, raw.height, matrix, true)
        if (transformed !== raw) raw.recycle()

        if (filter == ScanFilter.ORIGINAL) return transformed

        val w = transformed.width
        val h = transformed.height
        val pixels = IntArray(w * h)
        transformed.getPixels(pixels, 0, w, 0, 0, w, h)

        when (filter) {
            ScanFilter.GRAYSCALE -> {
                for (i in pixels.indices) {
                    val c = pixels[i]
                    val lum = (0.299f * Color.red(c) + 0.587f * Color.green(c) + 0.114f * Color.blue(c)).roundToInt().coerceIn(0, 255)
                    pixels[i] = Color.rgb(lum, lum, lum)
                }
            }
            ScanFilter.BOOST -> {
                for (i in pixels.indices) {
                    val c = pixels[i]
                    val r = ((Color.red(c) - 128) * 1.32f + 140f).roundToInt().coerceIn(0, 255)
                    val g = ((Color.green(c) - 128) * 1.32f + 140f).roundToInt().coerceIn(0, 255)
                    val b = ((Color.blue(c) - 128) * 1.32f + 140f).roundToInt().coerceIn(0, 255)
                    pixels[i] = Color.rgb(r, g, b)
                }
            }
            ScanFilter.DOCUMENT_BW -> {
                val hist = IntArray(256)
                for (c in pixels) {
                    val lum = (0.299f * Color.red(c) + 0.587f * Color.green(c) + 0.114f * Color.blue(c)).roundToInt().coerceIn(0, 255)
                    hist[lum]++
                }
                var acc = 0
                var whitePoint = 220
                val threshold = (pixels.size * 0.78f).roundToInt()
                for (v in 0..255) {
                    acc += hist[v]
                    if (acc >= threshold) {
                        whitePoint = max(120, v)
                        break
                    }
                }
                val blackPoint = (whitePoint * 0.42f).roundToInt()
                val span = max(1, whitePoint - blackPoint).toFloat()

                for (i in pixels.indices) {
                    val c = pixels[i]
                    val lum = 0.299f * Color.red(c) + 0.587f * Color.green(c) + 0.114f * Color.blue(c)
                    val norm = ((lum - blackPoint) / span).coerceIn(0f, 1f)
                    val curved = if (norm < 0.5f) 2f * norm * norm else 1f - ((-2f * norm + 2f) * (-2f * norm + 2f)) / 2f
                    val out = (curved * 255f).roundToInt().coerceIn(0, 255)
                    pixels[i] = Color.rgb(out, out, out)
                }
            }
            ScanFilter.ORIGINAL -> Unit
        }

        val result = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
        result.setPixels(pixels, 0, w, 0, 0, w, h)
        transformed.recycle()
        return result
    }

    fun buildPdfFromScans(
        context: Context,
        scans: List<ScanPageItem>,
        outputUri: Uri,
    ) {
        init(context)
        require(scans.isNotEmpty()) { "Capture or add at least one photo first." }

        PDDocument().use { doc ->
            for (item in scans) {
                val bmp = processScanBitmap(context, item.uri, item.filter, item.rotation, 1900) ?: continue
                val isLandscape = bmp.width > bmp.height
                val pageW = if (isLandscape) PDRectangle.A4.height else PDRectangle.A4.width
                val pageH = if (isLandscape) PDRectangle.A4.width else PDRectangle.A4.height
                val page = PDPage(PDRectangle(pageW, pageH))
                doc.addPage(page)

                val margin = 24f
                val maxW = pageW - margin * 2
                val maxH = pageH - margin * 2
                val fitScale = min(maxW / bmp.width, maxH / bmp.height)
                val drawW = bmp.width * fitScale
                val drawH = bmp.height * fitScale

                val pdImage = JPEGFactory.createFromImage(doc, bmp, 0.88f)
                PDPageContentStream(doc, page).use { cs ->
                    cs.drawImage(pdImage, (pageW - drawW) / 2f, (pageH - drawH) / 2f, drawW, drawH)
                }
                bmp.recycle()
            }

            clearMetadata(doc)
            context.contentResolver.openOutputStream(outputUri)?.use { doc.save(it) }
                ?: error("Cannot write scanned PDF")
        }
    }

    private fun clearMetadata(doc: PDDocument) {
        val empty = PDDocumentInformation().apply {
            title = ""
            author = ""
            subject = ""
            keywords = ""
            creator = ""
            producer = ""
            val epoch = Calendar.getInstance().apply { timeInMillis = 0L }
            creationDate = epoch
            modificationDate = epoch
        }
        doc.documentInformation = empty
        doc.documentCatalog.metadata = null
    }

    private fun copyUriToTempFile(context: Context, uri: Uri, name: String): File? {
        val target = File(context.cacheDir, name)
        return try {
            context.contentResolver.openInputStream(uri)?.use { input ->
                FileOutputStream(target).use { output -> input.copyTo(output) }
            } ?: return null
            target
        } catch (_: Exception) {
            target.delete()
            null
        }
    }
}
