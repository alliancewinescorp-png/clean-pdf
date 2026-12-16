package local.clearpdf.android

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Typeface
import android.graphics.pdf.PdfRenderer
import android.net.Uri
import android.os.ParcelFileDescriptor
import android.util.Base64
import androidx.exifinterface.media.ExifInterface
import com.tom_roush.pdfbox.cos.COSArray
import com.tom_roush.pdfbox.cos.COSName
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.pdmodel.encryption.AccessPermission
import com.tom_roush.pdfbox.pdmodel.encryption.StandardProtectionPolicy
import com.tom_roush.pdfbox.pdmodel.graphics.image.PDImageXObject
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.security.KeyFactory
import java.security.KeyPairGenerator
import java.security.MessageDigest
import java.security.PrivateKey
import java.security.PublicKey
import java.security.SecureRandom
import java.security.Signature
import java.security.spec.ECGenParameterSpec
import java.security.spec.PKCS8EncodedKeySpec
import java.security.spec.X509EncodedKeySpec
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

const val VERIFICATION_META_KEY = "ClearPDF_Verification"

data class LocalSignerIdentity(
    val privateKey: PrivateKey,
    val publicKeySpkiB64: String,
    val fingerprint: String,
)

data class LegalSignConfig(
    val signerName: String,
    val signerRole: String = "Provider / Issuer",
    val idType: String = "Driver's License",
    val idDocumentUri: Uri,
    val idReference: String = "",
    val watermarkId: Boolean = true,
    val recipientPassword: String = "",
    val ownerPassword: String = "",
    val allowPrinting: Boolean = true,
)

data class LegalSignResult(
    val stageNumber: Int,
    val recipientPassword: String,
    val ownerPassword: String,
    val signerFingerprint: String,
    val documentSha256: String,
    val signedAtUtc: String,
    val certificatePageNumbers: List<Int>,
)

data class StageVerificationResult(
    val stageNumber: Int,
    val signerName: String,
    val signerRole: String,
    val idType: String,
    val idReference: String,
    val signedAtUtc: String,
    val keyFingerprint: String,
    val signatureValid: Boolean,
    val idPageIntact: Boolean,
    val contractPagesIntact: Boolean,
    val chainLinkValid: Boolean,
    val idPageIndices: List<Int>,
    val notes: List<String>,
) {
    val passed: Boolean
        get() = signatureValid && idPageIntact && contractPagesIntact && chainLinkValid
}

data class VerificationReport(
    val status: String, // "VALID" | "TAMPERED" | "UNSIGNED"
    val encrypted: Boolean,
    val permissionsRestricted: Boolean,
    val totalPages: Int,
    val stages: List<StageVerificationResult>,
    val summary: String,
)

object LegalSecurity {
    private const val PW_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    private const val KEY_FILE_PRIV = "clearpdf_signer_ec256_priv.der"
    private const val KEY_FILE_PUB = "clearpdf_signer_ec256_pub.der"
    private val secureRandom = SecureRandom()

    fun generateDocumentPassword(groups: Int = 4, groupLen: Int = 4): String {
        return (0 until groups).joinToString("-") {
            buildString(groupLen) {
                repeat(groupLen) {
                    append(PW_ALPHABET[secureRandom.nextInt(PW_ALPHABET.length)])
                }
            }
        }
    }

    fun utcNowIso(): String {
        val fmt = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US)
        fmt.timeZone = TimeZone.getTimeZone("UTC")
        return fmt.format(Date())
    }

    fun sha256Hex(data: ByteArray): String {
        val md = MessageDigest.getInstance("SHA-256")
        return md.digest(data).joinToString("") { "%02x".format(it) }
    }

    fun formatFingerprint(spkiDer: ByteArray): String {
        val hex = sha256Hex(spkiDer).uppercase(Locale.US).take(24)
        return hex.chunked(4).joinToString("-")
    }

    fun loadOrCreateSignerIdentity(context: Context, forceRegenerate: Boolean = false): LocalSignerIdentity {
        val privFile = File(context.filesDir, KEY_FILE_PRIV)
        val pubFile = File(context.filesDir, KEY_FILE_PUB)

        val privKey: PrivateKey
        val pubDer: ByteArray
        if (!forceRegenerate && privFile.exists() && pubFile.exists()) {
            val kf = KeyFactory.getInstance("EC")
            privKey = kf.generatePrivate(PKCS8EncodedKeySpec(privFile.readBytes()))
            pubDer = pubFile.readBytes()
        } else {
            val kpg = KeyPairGenerator.getInstance("EC")
            kpg.initialize(ECGenParameterSpec("secp256r1"), secureRandom)
            val pair = kpg.generateKeyPair()
            privKey = pair.private
            pubDer = pair.public.encoded
            privFile.writeBytes(privKey.encoded)
            pubFile.writeBytes(pubDer)
        }

        val pubB64 = Base64.encodeToString(pubDer, Base64.NO_WRAP)
        return LocalSignerIdentity(
            privateKey = privKey,
            publicKeySpkiB64 = pubB64,
            fingerprint = formatFingerprint(pubDer),
        )
    }

    /**
     * Deterministic canonical JSON matching Python's json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=True).
     */
    fun canonicalJson(value: Any?): String {
        val sb = StringBuilder()
        writeCanonical(value, sb)
        return sb.toString()
    }

    private fun writeCanonical(value: Any?, sb: StringBuilder) {
        when (value) {
            null, JSONObject.NULL -> sb.append("null")
            is Boolean -> sb.append(if (value) "true" else "false")
            is Number -> sb.append(value.toString())
            is String -> writeAsciiJsonString(value, sb)
            is JSONObject -> {
                val keys = value.keys().asSequence().toList().sorted()
                sb.append('{')
                keys.forEachIndexed { idx, k ->
                    if (idx > 0) sb.append(',')
                    writeAsciiJsonString(k, sb)
                    sb.append(':')
                    writeCanonical(value.get(k), sb)
                }
                sb.append('}')
            }
            is JSONArray -> {
                sb.append('[')
                for (i in 0 until value.length()) {
                    if (i > 0) sb.append(',')
                    writeCanonical(value.get(i), sb)
                }
                sb.append(']')
            }
            else -> writeAsciiJsonString(value.toString(), sb)
        }
    }

    private fun writeAsciiJsonString(s: String, sb: StringBuilder) {
        sb.append('"')
        for (ch in s) {
            when (ch) {
                '"' -> sb.append("\\\"")
                '\\' -> sb.append("\\\\")
                '\b' -> sb.append("\\b")
                '\u000C' -> sb.append("\\f")
                '\n' -> sb.append("\\n")
                '\r' -> sb.append("\\r")
                '\t' -> sb.append("\\t")
                else -> {
                    val code = ch.code
                    if (code < 0x20 || code > 0x7E) {
                        sb.append("\\u%04x".format(code))
                    } else {
                        sb.append(ch)
                    }
                }
            }
        }
        sb.append('"')
    }

    fun signPayload(identity: LocalSignerIdentity, payload: JSONObject): String {
        val raw = canonicalJson(payload).toByteArray(Charsets.UTF_8)
        val sig = Signature.getInstance("SHA256withECDSA")
        sig.initSign(identity.privateKey, secureRandom)
        sig.update(raw)
        return Base64.encodeToString(sig.sign(), Base64.NO_WRAP)
    }

    fun verifyPayloadSignature(publicKeySpkiB64: String, payload: JSONObject, signatureB64: String): Pair<Boolean, String> {
        return try {
            val spkiDer = Base64.decode(publicKeySpkiB64, Base64.DEFAULT)
            val pubKey: PublicKey = KeyFactory.getInstance("EC").generatePublic(X509EncodedKeySpec(spkiDer))
            val fp = formatFingerprint(spkiDer)
            val sigDer = Base64.decode(signatureB64, Base64.DEFAULT)
            val verifier = Signature.getInstance("SHA256withECDSA")
            verifier.initVerify(pubKey)
            verifier.update(canonicalJson(payload).toByteArray(Charsets.UTF_8))
            Pair(verifier.verify(sigDer), fp)
        } catch (_: Exception) {
            Pair(false, "")
        }
    }

    fun computePageHashes(doc: PDDocument): List<String> {
        val digests = mutableListOf<String>()
        for (i in 0 until doc.numberOfPages) {
            val page = doc.getPage(i)
            val md = MessageDigest.getInstance("SHA-256")
            val wPt = page.mediaBox.width.roundToInt()
            val hPt = page.mediaBox.height.roundToInt()
            val rot = ((page.rotation % 360) + 360) % 360
            md.update("PAGE|${wPt}x${hPt}|R${rot}|".toByteArray(Charsets.US_ASCII))

            val contentBytes = page.contents?.use { it.readBytes() } ?: ByteArray(0)
            md.update(sha256Hex(contentBytes).toByteArray(Charsets.US_ASCII))

            val xHashes = mutableListOf<String>()
            val resources = page.resources
            if (resources != null) {
                val names = resources.xObjectNames?.toList().orEmpty().sortedBy { it.name }
                for (name in names) {
                    val xobj = try {
                        resources.getXObject(name)
                    } catch (_: Exception) {
                        null
                    } ?: continue
                    val cosStream = xobj.cosObject
                    val filterItem = cosStream.getDictionaryObject(COSName.FILTER)
                    val isJpegOrJpx = when (filterItem) {
                        is COSName -> filterItem == COSName.DCT_DECODE || filterItem == COSName.JPX_DECODE
                        is COSArray -> (0 until filterItem.size()).any { idx ->
                            val f = filterItem.getObject(idx)
                            f == COSName.DCT_DECODE || f == COSName.JPX_DECODE
                        }
                        else -> false
                    }
                    val streamBytes = try {
                        if (isJpegOrJpx) {
                            cosStream.createRawInputStream().use { it.readBytes() }
                        } else {
                            cosStream.createInputStream().use { it.readBytes() }
                        }
                    } catch (_: Exception) {
                        ByteArray(0)
                    }
                    val subtype = cosStream.getNameAsString(COSName.SUBTYPE)?.let { "/$it" } ?: ""
                    val w = if (xobj is PDImageXObject) xobj.width else cosStream.getInt(COSName.WIDTH, 0)
                    val h = if (xobj is PDImageXObject) xobj.height else cosStream.getInt(COSName.HEIGHT, 0)
                    val xmd = MessageDigest.getInstance("SHA-256")
                    xmd.update("$subtype|${w}x${h}|".toByteArray(Charsets.US_ASCII))
                    xmd.update(streamBytes)
                    xHashes.add(xmd.digest().joinToString("") { "%02x".format(it) })
                }
            }
            xHashes.sort()
            for (xh in xHashes) {
                md.update("|".toByteArray(Charsets.US_ASCII))
                md.update(xh.toByteArray(Charsets.US_ASCII))
            }
            digests.add(md.digest().joinToString("") { "%02x".format(it) })
        }
        return digests
    }

    fun computeOverallDocDigest(pageHashes: List<String>): String {
        return sha256Hex(pageHashes.joinToString("|").toByteArray(Charsets.US_ASCII)).uppercase(Locale.US)
    }

    fun readVerificationManifest(doc: PDDocument): JSONObject? {
        val raw = doc.documentInformation?.getCustomMetadataValue(VERIFICATION_META_KEY) ?: return null
        return try {
            val obj = JSONObject(raw)
            if (obj.has("stages")) obj else null
        } catch (_: Exception) {
            null
        }
    }

    fun applyEncryption(
        doc: PDDocument,
        recipientPassword: String,
        ownerPassword: String?,
        allowPrinting: Boolean = true,
    ): Pair<String, String> {
        val userPw = recipientPassword
        var ownPw = ownerPassword?.trim().orEmpty().ifBlank { generateDocumentPassword() }
        if (ownPw == userPw) ownPw = generateDocumentPassword()

        val ap = AccessPermission().apply {
            setCanModify(false)
            setCanModifyAnnotations(false)
            setCanAssembleDocument(false)
            setCanExtractContent(false)
            setCanFillInForm(false)
            setCanPrint(allowPrinting)
            setCanPrintDegraded(allowPrinting)
            setReadOnly()
        }

        val policy = StandardProtectionPolicy(ownPw, userPw, ap).apply {
            encryptionKeyLength = 256
            isPreferAES = true
        }
        try {
            doc.protect(policy)
        } catch (_: Exception) {
            // Safe fallback if JCE policy limits AES-256 on older Android builds
            val fallback = StandardProtectionPolicy(ownPw, userPw, ap).apply {
                encryptionKeyLength = 128
                isPreferAES = true
            }
            doc.protect(fallback)
        }
        return Pair(userPw, ownPw)
    }

    private fun applyIdWatermark(src: Bitmap, label: String): Bitmap {
        val out = src.copy(Bitmap.Config.ARGB_8888, true)
        val canvas = Canvas(out)
        val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.argb(72, 220, 38, 38)
            textSize = max(18f, min(40f, out.width * 0.036f))
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        }
        canvas.save()
        canvas.rotate(-26f, out.width / 2f, out.height / 2f)
        val stepY = max(90f, paint.textSize * 4.2f)
        val stepX = max(280f, paint.measureText(label) + 90f)
        var y = -out.height.toFloat()
        var rowIdx = 0
        while (y < out.height * 2f) {
            var x = -out.width.toFloat() + (if (rowIdx % 2 == 1) stepX / 2f else 0f)
            while (x < out.width * 2f) {
                canvas.drawText(label, x, y, paint)
                x += stepX
            }
            y += stepY
            rowIdx++
        }
        canvas.restore()
        return out
    }

    fun loadIdDocumentBitmaps(
        context: Context,
        idUri: Uri,
        watermark: Boolean,
        watermarkText: String,
        maxPages: Int = 4,
    ): Pair<List<Bitmap>, String> {
        val mime = context.contentResolver.getType(idUri).orEmpty().lowercase(Locale.US)
        val isPdf = mime.contains("pdf") || idUri.toString().lowercase(Locale.US).endsWith(".pdf")

        val rawImages = mutableListOf<Bitmap>()
        if (isPdf) {
            val tmp = File(context.cacheDir, "id_doc_src_${System.currentTimeMillis()}.pdf")
            try {
                context.contentResolver.openInputStream(idUri)?.use { inp ->
                    FileOutputStream(tmp).use { out -> inp.copyTo(out) }
                } ?: error("Unable to read selected ID PDF.")
                ParcelFileDescriptor.open(tmp, ParcelFileDescriptor.MODE_READ_ONLY).use { pfd ->
                    PdfRenderer(pfd).use { renderer ->
                        val count = min(renderer.pageCount, maxPages)
                        require(count > 0) { "Selected ID PDF has 0 pages." }
                        for (i in 0 until count) {
                            renderer.openPage(i).use { page ->
                                val scale = 2.2f
                                val w = max(1, (page.width * scale).roundToInt())
                                val h = max(1, (page.height * scale).roundToInt())
                                val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
                                val c = Canvas(bmp)
                                c.drawColor(Color.WHITE)
                                page.render(bmp, null, null, PdfRenderer.Page.RENDER_MODE_FOR_PRINT)
                                rawImages.add(bmp)
                            }
                        }
                    }
                }
            } finally {
                tmp.delete()
            }
        } else {
            val exifRot = try {
                context.contentResolver.openInputStream(idUri)?.use { stream ->
                    when (ExifInterface(stream).getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL)) {
                        ExifInterface.ORIENTATION_ROTATE_90 -> 90
                        ExifInterface.ORIENTATION_ROTATE_180 -> 180
                        ExifInterface.ORIENTATION_ROTATE_270 -> 270
                        else -> 0
                    }
                } ?: 0
            } catch (_: Exception) {
                0
            }
            val raw = context.contentResolver.openInputStream(idUri)?.use { BitmapFactory.decodeStream(it) }
                ?: error("Unable to decode selected Photo ID image.")
            val maxSide = max(raw.width, raw.height)
            val scale = if (maxSide > 1500) 1500f / maxSide else 1f
            val mat = Matrix().apply {
                if (scale < 1f) postScale(scale, scale)
                if (exifRot != 0) postRotate(exifRot.toFloat())
            }
            val oriented = Bitmap.createBitmap(raw, 0, 0, raw.width, raw.height, mat, true)
            if (oriented !== raw) raw.recycle()
            rawImages.add(oriented)
        }

        val processed = mutableListOf<Bitmap>()
        val md = MessageDigest.getInstance("SHA-256")
        for (img in rawImages) {
            val finalImg = if (watermark) {
                val wImg = applyIdWatermark(img, watermarkText)
                img.recycle()
                wImg
            } else {
                img
            }
            val baos = ByteArrayOutputStream()
            finalImg.compress(Bitmap.CompressFormat.PNG, 100, baos)
            md.update(baos.toByteArray())
            processed.add(finalImg)
        }
        val sha = md.digest().joinToString("") { "%02X".format(it) }
        return Pair(processed, sha)
    }

    fun renderVerificationCertificateBitmaps(
        stageNumber: Int,
        signerName: String,
        signerRole: String,
        idType: String,
        idReference: String,
        signedAtUtc: String,
        signerFingerprint: String,
        contractDigest: String,
        previousStageHash: String?,
        idImages: List<Bitmap>,
        signaturePreview: Bitmap?,
    ): List<Bitmap> {
        val w = 1530
        val h = 1980
        val chunks = mutableListOf<List<Bitmap>>()
        if (idImages.isEmpty()) {
            chunks.add(emptyList())
        } else {
            chunks.add(idImages.take(2))
            var idx = 2
            while (idx < idImages.size) {
                chunks.add(idImages.subList(idx, min(idx + 2, idImages.size)))
                idx += 2
            }
        }

        val pages = mutableListOf<Bitmap>()
        chunks.forEachIndexed { chunkIdx, chunk ->
            val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
            val canvas = Canvas(bmp)
            canvas.drawColor(Color.WHITE)

            val fillPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.FILL }
            val strokePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.STROKE; strokeWidth = 2.5f }

            // Header banner
            fillPaint.color = Color.rgb(11, 17, 32)
            canvas.drawRect(0f, 0f, w.toFloat(), 165f, fillPaint)
            fillPaint.color = Color.rgb(16, 185, 129)
            canvas.drawRect(0f, 165f, w.toFloat(), 175f, fillPaint)

            val titlePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.rgb(241, 245, 249)
                textSize = 38f
                typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            }
            val subPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.rgb(110, 231, 183)
                textSize = 24f
                typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            }
            val labelPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.rgb(71, 85, 105)
                textSize = 22f
                typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            }
            val bodyPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.rgb(15, 23, 42)
                textSize = 22f
                typeface = Typeface.SANS_SERIF
            }
            val monoPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.rgb(15, 23, 42)
                textSize = 20f
                typeface = Typeface.MONOSPACE
            }
            val smallPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.rgb(71, 85, 105)
                textSize = 18f
                typeface = Typeface.SANS_SERIF
            }

            val headerTitle = if (chunkIdx == 0) {
                "LEGAL EXECUTION & IDENTITY VERIFICATION CERTIFICATE"
            } else {
                "IDENTITY VERIFICATION APPENDIX (CONT. — STAGE $stageNumber)"
            }
            canvas.drawText(headerTitle, 70f, 78f, titlePaint)
            canvas.drawText("ClearPDF Local Cryptographic Seal  ·  Stage $stageNumber: $signerRole", 70f, 128f, subPaint)

            var y = 210f
            if (chunkIdx == 0) {
                val cardH = 435f
                fillPaint.color = Color.rgb(248, 250, 252)
                strokePaint.color = Color.rgb(203, 213, 225)
                val cardRect = RectF(70f, y, w - 70f, y + cardH)
                canvas.drawRoundRect(cardRect, 16f, 16f, fillPaint)
                canvas.drawRoundRect(cardRect, 16f, 16f, strokePaint)

                val idLine = if (idReference.isNotBlank()) "$idType  (Ref: $idReference)" else idType
                val priorLine = if (!previousStageHash.isNullOrBlank()) {
                    "Linked to Stage ${stageNumber - 1} (${previousStageHash.take(24)}...)"
                } else {
                    "Initial Execution (Stage 1 — Document Origin)"
                }
                val rows = listOf(
                    "Execution Stage:" to "Stage $stageNumber — $signerRole",
                    "Signer Legal Name:" to signerName,
                    "Photo ID Type:" to idLine,
                    "Timestamp (UTC):" to signedAtUtc,
                    "Signer Key Fingerprint:" to "ECDSA-P256  $signerFingerprint",
                    "Contract Content SHA-256:" to "${contractDigest.take(32)}...${contractDigest.takeLast(12)}",
                    "Prior Chain Link:" to priorLine,
                )
                var ry = y + 54f
                for ((lbl, valTxt) in rows) {
                    canvas.drawText(lbl, 100f, ry, labelPaint)
                    val p = if (lbl.contains("SHA") || lbl.contains("Fingerprint")) monoPaint else bodyPaint
                    canvas.drawText(valTxt, 440f, ry, p)
                    ry += 54f
                }
                y += cardH + 28f

                if (signaturePreview != null) {
                    val sigBoxH = 175f
                    fillPaint.color = Color.WHITE
                    val sigRect = RectF(70f, y, w - 70f, y + sigBoxH)
                    canvas.drawRoundRect(sigRect, 14f, 14f, fillPaint)
                    canvas.drawRoundRect(sigRect, 14f, 14f, strokePaint)
                    canvas.drawText("Signature Recorded on Document:", 100f, y + 36f, labelPaint)

                    val fitScale = min(520f / max(1, signaturePreview.width), 110f / max(1, signaturePreview.height))
                    val sw = signaturePreview.width * fitScale
                    val sh = signaturePreview.height * fitScale
                    val dst = RectF(120f, y + 52f, 120f + sw, y + 52f + sh)
                    canvas.drawBitmap(signaturePreview, null, dst, null)

                    canvas.drawText("Signed by: $signerName", 700f, y + 78f, smallPaint)
                    canvas.drawText("Role: $signerRole", 700f, y + 106f, smallPaint)
                    canvas.drawText("Key: $signerFingerprint", 700f, y + 134f, smallPaint)
                    y += sigBoxH + 28f
                }
            }

            val sectionPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.rgb(15, 23, 42)
                textSize = 24f
                typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            }
            canvas.drawText("Attached Government Photo ID ($idType):", 70f, y + 24f, sectionPaint)
            y += 44f

            val availH = h - y - 130f
            fillPaint.color = Color.rgb(248, 250, 252)
            strokePaint.color = Color.rgb(148, 163, 184)

            if (chunk.size == 1) {
                val boxRect = RectF(70f, y, w - 70f, y + availH)
                canvas.drawRoundRect(boxRect, 14f, 14f, fillPaint)
                canvas.drawRoundRect(boxRect, 14f, 14f, strokePaint)
                drawCenteredBitmap(canvas, chunk[0], boxRect, 18f)
            } else if (chunk.size >= 2) {
                val slotH = (availH - 24f) / 2f
                for (slotIdx in 0 until 2) {
                    val sy = y + slotIdx * (slotH + 24f)
                    val slotRect = RectF(70f, sy, w - 70f, sy + slotH)
                    canvas.drawRoundRect(slotRect, 12f, 12f, fillPaint)
                    canvas.drawRoundRect(slotRect, 12f, 12f, strokePaint)
                    drawCenteredBitmap(canvas, chunk[slotIdx], slotRect, 14f)
                }
            }

            // Footer
            strokePaint.color = Color.rgb(203, 213, 225)
            canvas.drawLine(70f, h - 102f, w - 70f, h - 102f, strokePaint)
            canvas.drawText(
                "TAMPER-EVIDENT SEAL: Open this PDF in ClearPDF (Desktop or Android) -> 'Verify' to cryptographically verify",
                70f,
                h - 70f,
                smallPaint
            )
            canvas.drawText(
                "that every contract page and attached Photo ID is unmodified and matches the signer's out-of-band Key Fingerprint.",
                70f,
                h - 42f,
                smallPaint
            )

            pages.add(bmp)
        }
        return pages
    }

    private fun drawCenteredBitmap(canvas: Canvas, bmp: Bitmap, box: RectF, pad: Float) {
        val maxW = max(1f, box.width() - pad * 2)
        val maxH = max(1f, box.height() - pad * 2)
        val scale = min(maxW / max(1, bmp.width), maxH / max(1, bmp.height))
        val dw = bmp.width * scale
        val dh = bmp.height * scale
        val left = box.left + (box.width() - dw) / 2f
        val top = box.top + (box.height() - dh) / 2f
        canvas.drawBitmap(bmp, null, RectF(left, top, left + dw, top + dh), null)
    }

    fun buildSignedManifestEntry(
        identity: LocalSignerIdentity,
        stageNumber: Int,
        config: LegalSignConfig,
        signedAtUtc: String,
        allPageHashes: List<String>,
        annotatedPageIndices: List<Int>,
        certificatePageIndices: List<Int>,
        baseContractPageCount: Int,
        idImagesSha256: String,
        previousStageDigest: String?,
    ): JSONObject {
        val payload = JSONObject().apply {
            put("schema_version", 1)
            put("stage_number", stageNumber)
            put("signer_name", config.signerName.trim())
            put("signer_role", config.signerRole.trim())
            put("id_type", config.idType.trim())
            put("id_reference", config.idReference.trim())
            put("signed_at_utc", signedAtUtc)
            put("key_algorithm", "ECDSA-P256-SHA256")
            put("key_fingerprint", identity.fingerprint)
            put("base_contract_page_count", baseContractPageCount)
            put("annotated_page_indices", JSONArray(annotatedPageIndices.distinct().sorted()))
            put("certificate_page_indices", JSONArray(certificatePageIndices))
            put("id_images_sha256", idImagesSha256)
            put("page_hashes", JSONArray(allPageHashes))
            put("document_sha256", computeOverallDocDigest(allPageHashes))
            put("previous_stage_digest", previousStageDigest.orEmpty())
        }
        val sigB64 = signPayload(identity, payload)
        val stageDigest = sha256Hex(canonicalJson(payload).toByteArray(Charsets.UTF_8)).uppercase(Locale.US)
        return JSONObject().apply {
            put("payload", payload)
            put("public_key_spki_b64", identity.publicKeySpkiB64)
            put("signature_b64", sigB64)
            put("stage_digest", stageDigest)
        }
    }

    fun verifyLoadedDocument(doc: PDDocument, wasEncrypted: Boolean): VerificationReport {
        val permsRestricted = if (wasEncrypted) {
            try {
                val ap = doc.currentAccessPermission
                ap != null && !ap.canModify()
            } catch (_: Exception) {
                true
            }
        } else {
            false
        }

        val totalPages = doc.numberOfPages
        val manifest = readVerificationManifest(doc)
        val stagesArr = manifest?.optJSONArray("stages")
        if (stagesArr == null || stagesArr.length() == 0) {
            return VerificationReport(
                status = "UNSIGNED",
                encrypted = wasEncrypted,
                permissionsRestricted = permsRestricted,
                totalPages = totalPages,
                stages = emptyList(),
                summary = "No ClearPDF cryptographic legal verification seal found in this document." +
                    if (wasEncrypted) " (Document IS password-protected.)" else "",
            )
        }

        val actualHashes = computePageHashes(doc)
        val stagesRaw = (0 until stagesArr.length()).map { stagesArr.getJSONObject(it) }
        val results = mutableListOf<StageVerificationResult>()
        var prevExpectedDigest: String? = null
        var allPassed = true

        for (idx in stagesRaw.indices) {
            val entry = stagesRaw[idx]
            val payload = entry.optJSONObject("payload")
            val pubB64 = entry.optString("public_key_spki_b64", "")
            val sigB64 = entry.optString("signature_b64", "")
            val notes = mutableListOf<String>()

            if (payload == null) {
                allPassed = false
                results.add(
                    StageVerificationResult(
                        idx + 1, "(corrupted)", "", "", "", "", "",
                        signatureValid = false, idPageIntact = false, contractPagesIntact = false, chainLinkValid = false,
                        idPageIndices = emptyList(), notes = listOf("Corrupted stage manifest payload."),
                    )
                )
                continue
            }

            val (sigCheck, computedFp) = verifyPayloadSignature(pubB64, payload, sigB64)
            val claimedFp = payload.optString("key_fingerprint", "")
            val sigOk = sigCheck && computedFp == claimedFp
            if (!sigOk) notes.add("Cryptographic ECDSA signature verification FAILED.")

            val claimedPrev = payload.optString("previous_stage_digest", "")
            val chainOk = if (idx == 0) claimedPrev.isEmpty() else claimedPrev == (prevExpectedDigest ?: "")
            if (!chainOk) notes.add("Stage chain link mismatch (prior execution record altered or removed).")

            val recHashesArr = payload.optJSONArray("page_hashes") ?: JSONArray()
            val recordedHashes = (0 until recHashesArr.length()).map { recHashesArr.getString(it) }
            val certArr = payload.optJSONArray("certificate_page_indices") ?: JSONArray()
            val certIndices = (0 until certArr.length()).map { certArr.getInt(it) }

            val isLatest = idx == stagesRaw.lastIndex
            var idOk = certIndices.isNotEmpty()
            for (ci in certIndices) {
                if (ci >= actualHashes.size || ci >= recordedHashes.size || actualHashes[ci] != recordedHashes[ci]) {
                    idOk = false
                    notes.add("Photo ID / Verification Certificate page ${ci + 1} was modified or missing!")
                }
            }

            val laterAnnotated = mutableSetOf<Int>()
            for (nextIdx in (idx + 1) until stagesRaw.size) {
                val np = stagesRaw[nextIdx].optJSONObject("payload")
                val arr = np?.optJSONArray("annotated_page_indices")
                if (arr != null) {
                    for (k in 0 until arr.length()) laterAnnotated.add(arr.getInt(k))
                }
            }

            var contractOk = true
            if (isLatest) {
                if (actualHashes.size != recordedHashes.size) {
                    contractOk = false
                    notes.add("Page count changed after signing (expected ${recordedHashes.size}, found ${actualHashes.size}).")
                } else {
                    for (pi in recordedHashes.indices) {
                        if (recordedHashes[pi] != actualHashes[pi]) {
                            contractOk = false
                            notes.add("Page ${pi + 1} was modified after final signature!")
                        }
                    }
                }
            } else {
                if (actualHashes.size < recordedHashes.size) {
                    contractOk = false
                    notes.add("Pages were removed after this stage was signed.")
                } else {
                    for (pi in recordedHashes.indices) {
                        if (pi in certIndices) continue
                        if (actualHashes[pi] != recordedHashes[pi]) {
                            if (pi in laterAnnotated) {
                                notes.add("Page ${pi + 1} received counter-signature in a subsequent stage.")
                            } else {
                                contractOk = false
                                notes.add("Page ${pi + 1} was modified outside a verified counter-signature!")
                            }
                        }
                    }
                }
            }

            val stRes = StageVerificationResult(
                stageNumber = payload.optInt("stage_number", idx + 1),
                signerName = payload.optString("signer_name", ""),
                signerRole = payload.optString("signer_role", ""),
                idType = payload.optString("id_type", ""),
                idReference = payload.optString("id_reference", ""),
                signedAtUtc = payload.optString("signed_at_utc", ""),
                keyFingerprint = claimedFp,
                signatureValid = sigOk,
                idPageIntact = idOk,
                contractPagesIntact = contractOk,
                chainLinkValid = chainOk,
                idPageIndices = certIndices,
                notes = notes,
            )
            if (!stRes.passed) allPassed = false
            results.add(stRes)
            prevExpectedDigest = sha256Hex(canonicalJson(payload).toByteArray(Charsets.UTF_8)).uppercase(Locale.US)
        }

        val status = if (allPassed) "VALID" else "TAMPERED"
        val summary = if (status == "VALID") {
            val names = results.joinToString(" → ") { "${it.signerName} (${it.signerRole})" }
            "VERIFIED & INTACT (${results.size} stage(s): $names). All cryptographic seals & attached Photo IDs passed."
        } else {
            "VERIFICATION FAILED — One or more pages, signatures, or Photo ID certificates were tampered with!"
        }
        return VerificationReport(status, wasEncrypted, permsRestricted, totalPages, results, summary)
    }
}
