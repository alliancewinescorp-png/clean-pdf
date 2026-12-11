package local.clearpdf.android

import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.OpenableColumns
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDownward
import androidx.compose.material.icons.filled.ArrowUpward
import androidx.compose.material.icons.filled.CameraAlt
import androidx.compose.material.icons.filled.Compress
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Draw
import androidx.compose.material.icons.filled.Layers
import androidx.compose.material.icons.filled.OpenInNew
import androidx.compose.material.icons.filled.RotateRight
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.Shield
import androidx.compose.material.icons.filled.VisibilityOff
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.UUID
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

private val SlateBg = Color(0xFF0B1120)
private val SlateSurface = Color(0xFF111827)
private val SlateSurface2 = Color(0xFF1E293B)
private val EmeraldAccent = Color(0xFF10B981)
private val EmeraldDark = Color(0xFF052E16)

private enum class ToolTab(val label: String) {
    ORGANIZE("Organize"),
    REDACT("Redact"),
    SIGN("Sign"),
    COMPRESS("Clean"),
    SCAN("Scan"),
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        PdfEngine.init(applicationContext)
        setContent {
            MaterialTheme(
                colorScheme = darkColorScheme(
                    primary = EmeraldAccent,
                    onPrimary = EmeraldDark,
                    background = SlateBg,
                    surface = SlateSurface,
                    surfaceVariant = SlateSurface2,
                )
            ) {
                ClearPdfAndroidApp()
            }
        }
    }
}

private fun queryDisplayName(context: Context, uri: Uri): String {
    context.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { c ->
        if (c.moveToFirst()) return c.getString(0) ?: "document.pdf"
    }
    return "document.pdf"
}

private fun openSavedPdf(context: Context, uri: Uri) {
    val intent = Intent(Intent.ACTION_VIEW).apply {
        setDataAndType(uri, "application/pdf")
        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }
    try {
        context.startActivity(Intent.createChooser(intent, "Open PDF"))
    } catch (_: Exception) {
    }
}

private fun shareSavedPdf(context: Context, uri: Uri) {
    val intent = Intent(Intent.ACTION_SEND).apply {
        type = "application/pdf"
        putExtra(Intent.EXTRA_STREAM, uri)
        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }
    try {
        context.startActivity(Intent.createChooser(intent, "Share PDF"))
    } catch (_: Exception) {
    }
}

@Composable
private fun SavedPdfBar(uri: Uri?) {
    if (uri == null) return
    val ctx = LocalContext.current
    Spacer(Modifier.height(8.dp))
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
        OutlinedButton(onClick = { openSavedPdf(ctx, uri) }, modifier = Modifier.weight(1f)) {
            Icon(Icons.Default.OpenInNew, contentDescription = null, modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
            Text("View PDF")
        }
        OutlinedButton(onClick = { shareSavedPdf(ctx, uri) }, modifier = Modifier.weight(1f)) {
            Icon(Icons.Default.Share, contentDescription = null, modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
            Text("Share")
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ClearPdfAndroidApp() {
    var activeTab by remember { mutableStateOf(ToolTab.ORGANIZE) }
    var showPrivacyDialog by remember { mutableStateOf(false) }

    Scaffold(
        containerColor = SlateBg,
        topBar = {
            TopAppBar(
                colors = TopAppBarDefaults.topAppBarColors(containerColor = SlateSurface),
                title = {
                    Column {
                        Text("ClearPDF", fontWeight = FontWeight.Bold, fontSize = 18.sp)
                        Text("Zero Browser · Zero Internet Permission", fontSize = 11.sp, color = Color(0xFF94A3B8))
                    }
                },
                actions = {
                    AssistChip(
                        onClick = { showPrivacyDialog = true },
                        label = { Text("Zero Net", color = EmeraldAccent, fontSize = 12.sp) },
                        leadingIcon = { Icon(Icons.Default.Shield, contentDescription = null, tint = EmeraldAccent, modifier = Modifier.size(16.dp)) },
                    )
                    Spacer(Modifier.width(8.dp))
                }
            )
        },
        bottomBar = {
            NavigationBar(containerColor = SlateSurface) {
                val icons = mapOf(
                    ToolTab.ORGANIZE to Icons.Default.Layers,
                    ToolTab.REDACT to Icons.Default.VisibilityOff,
                    ToolTab.SIGN to Icons.Default.Draw,
                    ToolTab.COMPRESS to Icons.Default.Compress,
                    ToolTab.SCAN to Icons.Default.CameraAlt,
                )
                ToolTab.entries.forEach { tab ->
                    NavigationBarItem(
                        selected = activeTab == tab,
                        onClick = { activeTab = tab },
                        icon = { Icon(icons[tab]!!, contentDescription = tab.label) },
                        label = { Text(tab.label, fontSize = 11.sp) },
                    )
                }
            }
        }
    ) { padding ->
        Box(modifier = Modifier.fillMaxSize().padding(padding).padding(12.dp)) {
            when (activeTab) {
                ToolTab.ORGANIZE -> OrganizeScreen()
                ToolTab.REDACT -> RedactScreen()
                ToolTab.SIGN -> SignScreen()
                ToolTab.COMPRESS -> CompressCleanScreen()
                ToolTab.SCAN -> ScanScreen()
            }
        }
    }

    if (showPrivacyDialog) {
        val ctx = LocalContext.current
        val requestedPerms = remember {
            val info = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                ctx.packageManager.getPackageInfo(ctx.packageName, PackageManager.PackageInfoFlags.of(PackageManager.GET_PERMISSIONS.toLong()))
            } else {
                @Suppress("DEPRECATION")
                ctx.packageManager.getPackageInfo(ctx.packageName, PackageManager.GET_PERMISSIONS)
            }
            info.requestedPermissions?.toList().orEmpty()
        }
        val hasInternet = requestedPerms.any { it.contains("INTERNET", ignoreCase = true) }

        AlertDialog(
            onDismissRequest = { showPrivacyDialog = false },
            title = { Text("OS-Enforced Zero-Network Proof") },
            text = {
                Text(
                    "• INTERNET permission requested: ${if (hasInternet) "YES" else "NO (Physically blocked by Android OS)"}\n" +
                        "• WebView / Browser engine used: NONE (Pure Jetpack Compose)\n" +
                        "• Cloud Backup enabled: NO (allowBackup=false)\n" +
                        "• File Access: Storage Access Framework only (only files you pick)\n\n" +
                        "Android's kernel itself prevents ClearPDF from sending any data over Wi-Fi or cellular."
                )
            },
            confirmButton = {
                TextButton(onClick = { showPrivacyDialog = false }) { Text("Close") }
            }
        )
    }
}

// ---------------------------------------------------------------------------
// 1. Organize & Merge
// ---------------------------------------------------------------------------
@Composable
private fun OrganizeScreen() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    val pages = remember { mutableStateListOf<OrganizedPageSpec>() }
    var stripMeta by remember { mutableStateOf(true) }
    var exportOnlySelected by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf<String?>(null) }
    var lastSavedUri by remember { mutableStateOf<Uri?>(null) }

    val pickPdfs = rememberLauncherForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { uris ->
        if (uris.isEmpty()) return@rememberLauncherForActivityResult
        scope.launch {
            var count = 0
            for (uri in uris) {
                val name = queryDisplayName(ctx, uri)
                val n = withContext(Dispatchers.IO) { PdfEngine.getPageCount(ctx, uri) }
                for (i in 0 until n) {
                    pages.add(OrganizedPageSpec(UUID.randomUUID().toString(), uri, name, i))
                    count++
                }
            }
            status = "Loaded $count page(s) locally."
        }
    }

    val savePdf = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { outUri ->
        if (outUri == null) return@rememberLauncherForActivityResult
        val target = if (exportOnlySelected) pages.filter { it.selected } else pages.toList()
        if (target.isEmpty()) return@rememberLauncherForActivityResult
        scope.launch {
            try {
                withContext(Dispatchers.IO) { PdfEngine.buildOrganizedPdf(ctx, target, outUri, stripMeta) }
                lastSavedUri = outUri
                status = "Exported ${target.size} page(s) locally."
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            }
        }
    }

    Column(Modifier.fillMaxSize()) {
        Text("Organize, Merge & Split", fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text("Merge PDFs, reorder, rotate, delete, or extract selected pages.", color = Color(0xFF94A3B8), fontSize = 13.sp)
        Spacer(Modifier.height(10.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { pickPdfs.launch(arrayOf("application/pdf")) }) { Text("+ Add PDFs") }
            if (pages.isNotEmpty()) {
                OutlinedButton(onClick = { pages.clear(); status = null; lastSavedUri = null }) { Text("Clear") }
            }
        }

        status?.let {
            Spacer(Modifier.height(6.dp))
            Text(it, color = EmeraldAccent, fontSize = 13.sp)
        }
        SavedPdfBar(lastSavedUri)

        if (pages.isNotEmpty()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Checkbox(checked = stripMeta, onCheckedChange = { stripMeta = it })
                Text("Strip hidden metadata", fontSize = 13.sp)
            }

            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = {
                    exportOnlySelected = false
                    savePdf.launch("clearpdf-organized.pdf")
                }) { Text("Export All (${pages.size})") }

                val selCount = pages.count { it.selected }
                if (selCount > 0) {
                    OutlinedButton(onClick = {
                        exportOnlySelected = true
                        savePdf.launch("clearpdf-extracted.pdf")
                    }) { Text("Extract ($selCount)") }
                }
            }

            Spacer(Modifier.height(8.dp))

            LazyColumn(verticalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.weight(1f)) {
                itemsIndexed(pages, key = { _, item -> item.id }) { idx, item ->
                    Card(colors = CardDefaults.cardColors(containerColor = SlateSurface2)) {
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Checkbox(
                                checked = item.selected,
                                onCheckedChange = { pages[idx] = item.copy(selected = it) }
                            )
                            Column(modifier = Modifier.weight(1f)) {
                                Text("#${idx + 1} · ${item.sourceName}", fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
                                Text("Page ${item.pageIndex + 1} · Rot ${item.rotation}°", color = Color(0xFF94A3B8), fontSize = 12.sp)
                            }
                            IconButton(enabled = idx > 0, onClick = {
                                val moved = pages.removeAt(idx)
                                pages.add(idx - 1, moved)
                            }) { Icon(Icons.Default.ArrowUpward, contentDescription = "Move up") }
                            IconButton(enabled = idx < pages.lastIndex, onClick = {
                                val moved = pages.removeAt(idx)
                                pages.add(idx + 1, moved)
                            }) { Icon(Icons.Default.ArrowDownward, contentDescription = "Move down") }
                            IconButton(onClick = {
                                pages[idx] = item.copy(rotation = (item.rotation + 90) % 360)
                            }) { Icon(Icons.Default.RotateRight, contentDescription = "Rotate") }
                            IconButton(onClick = { pages.removeAt(idx) }) {
                                Icon(Icons.Default.Delete, contentDescription = "Delete", tint = Color(0xFFEF4444))
                            }
                        }
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 2. True Redact
// ---------------------------------------------------------------------------
@Composable
private fun RedactScreen() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var pdfUri by remember { mutableStateOf<Uri?>(null) }
    var numPages by remember { mutableIntStateOf(0) }
    var pageIdx by remember { mutableIntStateOf(0) }
    var previewBmp by remember { mutableStateOf<Bitmap?>(null) }
    var boxesByPage by remember { mutableStateOf<Map<Int, List<RedactionBox>>>(emptyMap()) }
    var draftStart by remember { mutableStateOf<Offset?>(null) }
    var draftEnd by remember { mutableStateOf<Offset?>(null) }
    var canvasSize by remember { mutableStateOf(IntSize(1, 1)) }
    var status by remember { mutableStateOf<String?>(null) }
    var lastSavedUri by remember { mutableStateOf<Uri?>(null) }

    val openPdf = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            val n = withContext(Dispatchers.IO) { PdfEngine.getPageCount(ctx, uri) }
            pdfUri = uri
            numPages = n
            pageIdx = 0
            boxesByPage = emptyMap()
            lastSavedUri = null
            status = "Drag finger across sensitive text to draw black redaction boxes."
        }
    }

    LaunchedEffect(pdfUri, pageIdx) {
        val uri = pdfUri ?: return@LaunchedEffect
        previewBmp = withContext(Dispatchers.IO) { PdfEngine.renderPageBitmap(ctx, uri, pageIdx, 900) }
    }

    val saveRedacted = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { outUri ->
        val src = pdfUri ?: return@rememberLauncherForActivityResult
        if (outUri == null) return@rememberLauncherForActivityResult
        scope.launch {
            try {
                withContext(Dispatchers.IO) { PdfEngine.applyTrueRedactions(ctx, src, boxesByPage, outUri, true) }
                lastSavedUri = outUri
                status = "Saved redacted PDF (redacted pages permanently pixel-burned)."
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            }
        }
    }

    val totalBoxes = boxesByPage.values.sumOf { it.size }
    val curBoxes = boxesByPage[pageIdx].orEmpty()

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        Text("True Pixel-Burn Redact", fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text("Redacted pages are flattened with solid black pixels—destroying underlying text.", color = Color(0xFF94A3B8), fontSize = 13.sp)
        Spacer(Modifier.height(8.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { openPdf.launch(arrayOf("application/pdf")) }) { Text("Open PDF") }
            if (pdfUri != null) {
                OutlinedButton(enabled = curBoxes.isNotEmpty(), onClick = {
                    boxesByPage = boxesByPage + (pageIdx to curBoxes.dropLast(1))
                }) { Text("Undo") }
                Button(enabled = totalBoxes > 0, onClick = { saveRedacted.launch("clearpdf-redacted.pdf") }) {
                    Text("Export ($totalBoxes)")
                }
            }
        }

        status?.let {
            Spacer(Modifier.height(6.dp))
            Text(it, color = EmeraldAccent, fontSize = 13.sp)
        }
        SavedPdfBar(lastSavedUri)

        if (pdfUri != null && previewBmp != null) {
            Spacer(Modifier.height(8.dp))
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedButton(enabled = pageIdx > 0, onClick = { pageIdx-- }) { Text("Prev") }
                Text("Page ${pageIdx + 1} / $numPages", fontWeight = FontWeight.SemiBold)
                OutlinedButton(enabled = pageIdx < numPages - 1, onClick = { pageIdx++ }) { Text("Next") }
            }
            Spacer(Modifier.height(8.dp))

            val bmp = previewBmp!!
            val aspect = bmp.width.toFloat() / max(1, bmp.height)
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .aspectRatio(aspect)
                    .border(1.dp, Color(0xFF334155))
                    .onSizeChanged { canvasSize = it }
                    .pointerInput(pageIdx) {
                        detectDragGestures(
                            onDragStart = { off -> draftStart = off; draftEnd = off },
                            onDrag = { change, _ -> change.consume(); draftEnd = change.position },
                            onDragEnd = {
                                val s = draftStart
                                val e = draftEnd
                                if (s != null && e != null && canvasSize.width > 0 && canvasSize.height > 0) {
                                    val x = min(s.x, e.x).coerceIn(0f, canvasSize.width.toFloat()) / canvasSize.width
                                    val y = min(s.y, e.y).coerceIn(0f, canvasSize.height.toFloat()) / canvasSize.height
                                    val w = abs(e.x - s.x) / canvasSize.width
                                    val h = abs(e.y - s.y) / canvasSize.height
                                    if (w > 0.01f && h > 0.008f) {
                                        val list = boxesByPage[pageIdx].orEmpty() + RedactionBox(x, y, w, h)
                                        boxesByPage = boxesByPage + (pageIdx to list)
                                    }
                                }
                                draftStart = null
                                draftEnd = null
                            },
                            onDragCancel = { draftStart = null; draftEnd = null }
                        )
                    }
            ) {
                Image(
                    bitmap = bmp.asImageBitmap(),
                    contentDescription = "PDF page",
                    modifier = Modifier.fillMaxSize(),
                    contentScale = ContentScale.FillBounds
                )
                Canvas(modifier = Modifier.fillMaxSize()) {
                    for (b in curBoxes) {
                        drawRect(
                            color = Color.Black,
                            topLeft = Offset(b.x * size.width, b.y * size.height),
                            size = Size(b.width * size.width, b.height * size.height),
                        )
                    }
                    val s = draftStart
                    val e = draftEnd
                    if (s != null && e != null) {
                        drawRect(
                            color = Color(0x66EF4444),
                            topLeft = Offset(min(s.x, e.x), min(s.y, e.y)),
                            size = Size(abs(e.x - s.x), abs(e.y - s.y)),
                        )
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 3. Sign & Fill (with live PDF preview + tap-to-place)
// ---------------------------------------------------------------------------
@Composable
private fun SignScreen() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var pdfUri by remember { mutableStateOf<Uri?>(null) }
    var numPages by remember { mutableIntStateOf(0) }
    var pageIdx by remember { mutableIntStateOf(0) }
    var previewBmp by remember { mutableStateOf<Bitmap?>(null) }
    val strokes = remember { mutableStateListOf<List<Offset>>() }
    var currentStroke by remember { mutableStateOf<List<Offset>>(emptyList()) }
    var padSize by remember { mutableStateOf(IntSize(1, 1)) }
    var previewSize by remember { mutableStateOf(IntSize(1, 1)) }
    var posX by remember { mutableFloatStateOf(0.28f) }
    var posY by remember { mutableFloatStateOf(0.72f) }
    var sigWidth by remember { mutableFloatStateOf(0.35f) }
    var extraText by remember { mutableStateOf(SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date())) }
    var status by remember { mutableStateOf<String?>(null) }
    var lastSavedUri by remember { mutableStateOf<Uri?>(null) }

    val openPdf = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            numPages = withContext(Dispatchers.IO) { PdfEngine.getPageCount(ctx, uri) }
            pdfUri = uri
            pageIdx = 0
            lastSavedUri = null
            status = "Tap anywhere on the page preview below to move your signature."
        }
    }

    LaunchedEffect(pdfUri, pageIdx) {
        val uri = pdfUri ?: return@LaunchedEffect
        previewBmp = withContext(Dispatchers.IO) { PdfEngine.renderPageBitmap(ctx, uri, pageIdx, 900) }
    }

    fun renderSignatureBitmap(): Bitmap? {
        if (strokes.isEmpty() || padSize.width <= 1 || padSize.height <= 1) return null
        val bmp = Bitmap.createBitmap(640, 220, Bitmap.Config.ARGB_8888)
        val c = android.graphics.Canvas(bmp)
        val paint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
            color = android.graphics.Color.parseColor("#0F172A")
            strokeWidth = 8f
            style = android.graphics.Paint.Style.STROKE
            strokeCap = android.graphics.Paint.Cap.ROUND
            strokeJoin = android.graphics.Paint.Join.ROUND
        }
        val sx = 640f / padSize.width
        val sy = 220f / padSize.height
        for (stroke in strokes) {
            if (stroke.size < 2) continue
            val p = android.graphics.Path()
            p.moveTo(stroke.first().x * sx, stroke.first().y * sy)
            for (pt in stroke.drop(1)) p.lineTo(pt.x * sx, pt.y * sy)
            c.drawPath(p, paint)
        }
        return bmp
    }

    val saveSigned = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { outUri ->
        val src = pdfUri ?: return@rememberLauncherForActivityResult
        if (outUri == null) return@rememberLauncherForActivityResult
        val sigBmp = renderSignatureBitmap()
        scope.launch {
            try {
                withContext(Dispatchers.IO) {
                    PdfEngine.applySignatureToPage(ctx, src, pageIdx, sigBmp, posX, posY, sigWidth, extraText, outUri)
                }
                sigBmp?.recycle()
                lastSavedUri = outUri
                status = "Saved signed PDF locally!"
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            }
        }
    }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        Text("Sign & Fill", fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text("Open a PDF, draw your signature, and tap anywhere on the page to place it.", color = Color(0xFF94A3B8), fontSize = 13.sp)
        Spacer(Modifier.height(8.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { openPdf.launch(arrayOf("application/pdf")) }) { Text("Open PDF") }
            if (pdfUri != null) {
                OutlinedButton(enabled = pageIdx > 0, onClick = { pageIdx-- }) { Text("Prev") }
                Text("p.${pageIdx + 1}/$numPages", modifier = Modifier.align(Alignment.CenterVertically))
                OutlinedButton(enabled = pageIdx < numPages - 1, onClick = { pageIdx++ }) { Text("Next") }
            }
        }

        status?.let {
            Spacer(Modifier.height(6.dp))
            Text(it, color = EmeraldAccent, fontSize = 13.sp)
        }
        SavedPdfBar(lastSavedUri)

        // Live PDF preview with signature placement overlay
        if (pdfUri != null && previewBmp != null) {
            Spacer(Modifier.height(10.dp))
            val bmp = previewBmp!!
            val aspect = bmp.width.toFloat() / max(1, bmp.height)
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .aspectRatio(aspect)
                    .border(1.dp, EmeraldAccent, RoundedCornerShape(6.dp))
                    .clip(RoundedCornerShape(6.dp))
                    .onSizeChanged { previewSize = it }
                    .pointerInput(sigWidth) {
                        detectTapGestures { tap ->
                            if (previewSize.width > 0 && previewSize.height > 0) {
                                posX = ((tap.x / previewSize.width) - sigWidth / 2f).coerceIn(0.02f, max(0.02f, 0.98f - sigWidth))
                                posY = ((tap.y / previewSize.height) - 0.05f).coerceIn(0.02f, 0.86f)
                            }
                        }
                    }
            ) {
                Image(
                    bitmap = bmp.asImageBitmap(),
                    contentDescription = "PDF preview",
                    modifier = Modifier.fillMaxSize(),
                    contentScale = ContentScale.FillBounds
                )
                Canvas(Modifier.fillMaxSize()) {
                    val boxW = sigWidth * size.width
                    val boxH = boxW * (220f / 640f)
                    val boxX = (posX * size.width).coerceIn(0f, max(0f, size.width - boxW))
                    val boxY = (posY * size.height).coerceIn(0f, max(0f, size.height - boxH))

                    drawRect(
                        color = Color(0x2210B981),
                        topLeft = Offset(boxX, boxY),
                        size = Size(boxW, boxH),
                    )
                    drawRect(
                        color = EmeraldAccent,
                        topLeft = Offset(boxX, boxY),
                        size = Size(boxW, boxH),
                        style = Stroke(width = 3f)
                    )

                    if (padSize.width > 1 && padSize.height > 1) {
                        val sx = boxW / padSize.width
                        val sy = boxH / padSize.height
                        val all = strokes + listOf(currentStroke)
                        for (st in all) {
                            if (st.size < 2) continue
                            val path = Path().apply {
                                moveTo(boxX + st.first().x * sx, boxY + st.first().y * sy)
                                st.drop(1).forEach { lineTo(boxX + it.x * sx, boxY + it.y * sy) }
                            }
                            drawPath(path, color = Color(0xFF0F172A), style = Stroke(width = 4f, cap = StrokeCap.Round, join = StrokeJoin.Round))
                        }
                    }
                }
            }
        }

        Spacer(Modifier.height(10.dp))
        Text("Signature Pad (draw here):", fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
        Spacer(Modifier.height(4.dp))

        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(150.dp)
                .background(Color.White, RoundedCornerShape(10.dp))
                .border(1.dp, Color(0xFF334155), RoundedCornerShape(10.dp))
                .onSizeChanged { padSize = it }
                .pointerInput(Unit) {
                    detectDragGestures(
                        onDragStart = { pt -> currentStroke = listOf(pt) },
                        onDrag = { change, _ ->
                            change.consume()
                            currentStroke = currentStroke + change.position
                        },
                        onDragEnd = {
                            if (currentStroke.size > 1) strokes.add(currentStroke)
                            currentStroke = emptyList()
                        },
                        onDragCancel = { currentStroke = emptyList() }
                    )
                }
        ) {
            Canvas(Modifier.fillMaxSize()) {
                val all = strokes + listOf(currentStroke)
                for (st in all) {
                    if (st.size < 2) continue
                    val path = Path().apply {
                        moveTo(st.first().x, st.first().y)
                        st.drop(1).forEach { lineTo(it.x, it.y) }
                    }
                    drawPath(path, color = Color(0xFF0F172A), style = Stroke(width = 7f, cap = StrokeCap.Round, join = StrokeJoin.Round))
                }
            }
        }

        Spacer(Modifier.height(6.dp))
        OutlinedButton(onClick = { strokes.clear(); currentStroke = emptyList() }) { Text("Clear Pad") }

        Spacer(Modifier.height(8.dp))
        OutlinedTextField(
            value = extraText,
            onValueChange = { extraText = it },
            label = { Text("Date / Text Below Signature") },
            modifier = Modifier.fillMaxWidth(),
            singleLine = true,
        )

        Spacer(Modifier.height(8.dp))
        Text("Signature Width (${(sigWidth * 100).toInt()}%)", fontSize = 12.sp)
        Slider(value = sigWidth, onValueChange = { sigWidth = it }, valueRange = 0.15f..0.65f)
        Text("Fine-Tune X (${(posX * 100).toInt()}%) / Y (${(posY * 100).toInt()}%)", fontSize = 12.sp)
        Slider(value = posX, onValueChange = { posX = it }, valueRange = 0.02f..0.75f)
        Slider(value = posY, onValueChange = { posY = it }, valueRange = 0.02f..0.86f)

        val ready = pdfUri != null && (strokes.isNotEmpty() || extraText.isNotBlank())
        Button(
            enabled = ready,
            onClick = { saveSigned.launch("clearpdf-signed.pdf") },
            modifier = Modifier.fillMaxWidth(),
        ) {
            Text(if (pdfUri == null) "Open a PDF Above First" else "Flatten & Save Signed PDF")
        }
    }
}

// ---------------------------------------------------------------------------
// 4. Compress & Clean Metadata
// ---------------------------------------------------------------------------
@Composable
private fun CompressCleanScreen() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var pdfUri by remember { mutableStateOf<Uri?>(null) }
    var audit by remember { mutableStateOf<PdfMetadataAudit?>(null) }
    var actionMode by remember { mutableStateOf("strip") }
    var status by remember { mutableStateOf<String?>(null) }
    var lastSavedUri by remember { mutableStateOf<Uri?>(null) }

    val openPdf = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            try {
                pdfUri = uri
                lastSavedUri = null
                audit = withContext(Dispatchers.IO) { PdfEngine.readMetadata(ctx, uri) }
                status = null
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            }
        }
    }

    val saveOut = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { outUri ->
        val src = pdfUri ?: return@rememberLauncherForActivityResult
        if (outUri == null) return@rememberLauncherForActivityResult
        scope.launch {
            try {
                val (oldSz, newSz) = withContext(Dispatchers.IO) {
                    when (actionMode) {
                        "small" -> PdfEngine.compressPdf(ctx, src, outUri, 1.5f, 0.62f, true)
                        "balanced" -> PdfEngine.compressPdf(ctx, src, outUri, 2.0f, 0.75f, true)
                        else -> PdfEngine.stripMetadataOnly(ctx, src, outUri)
                    }
                }
                lastSavedUri = outUri
                status = "Saved! ${PdfEngine.formatBytes(oldSz)} → ${PdfEngine.formatBytes(newSz)}"
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            }
        }
    }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        Text("Compress & Clean Metadata", fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text("Inspect hidden metadata, scrub it losslessly, or shrink bulky scans.", color = Color(0xFF94A3B8), fontSize = 13.sp)
        Spacer(Modifier.height(10.dp))

        Button(onClick = { openPdf.launch(arrayOf("application/pdf")) }) { Text("Open PDF to Inspect") }

        audit?.let { m ->
            Spacer(Modifier.height(12.dp))
            Card(colors = CardDefaults.cardColors(containerColor = SlateSurface2), modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("${m.pageCount} page(s) · ${PdfEngine.formatBytes(m.fileSize)}", fontWeight = FontWeight.Bold)
                    Text("Title: ${m.title.ifBlank { "(empty)" }}", fontSize = 13.sp)
                    Text("Author: ${m.author.ifBlank { "(empty)" }}", fontSize = 13.sp)
                    Text("Creator: ${m.creator.ifBlank { "(empty)" }}", fontSize = 13.sp)
                    Text("Producer: ${m.producer.ifBlank { "(empty)" }}", fontSize = 13.sp)
                }
            }

            Spacer(Modifier.height(12.dp))
            Button(
                onClick = { actionMode = "strip"; saveOut.launch("clearpdf-clean.pdf") },
                modifier = Modifier.fillMaxWidth(),
            ) { Text("Strip Metadata Only (Lossless)") }

            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(
                    onClick = { actionMode = "small"; saveOut.launch("clearpdf-small.pdf") },
                    modifier = Modifier.weight(1f),
                ) { Text("Compress Small") }
                OutlinedButton(
                    onClick = { actionMode = "balanced"; saveOut.launch("clearpdf-balanced.pdf") },
                    modifier = Modifier.weight(1f),
                ) { Text("Compress Balanced") }
            }
        }

        status?.let {
            Spacer(Modifier.height(10.dp))
            Text(it, color = EmeraldAccent, fontWeight = FontWeight.SemiBold)
        }
        SavedPdfBar(lastSavedUri)
    }
}

// ---------------------------------------------------------------------------
// 5. Scan / Camera to PDF (with EXIF auto-upright + live scan thumbnail)
// ---------------------------------------------------------------------------
@Composable
private fun ScanScreen() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    val scans = remember { mutableStateListOf<ScanPageItem>() }
    var pendingCameraUri by remember { mutableStateOf<Uri?>(null) }
    var status by remember { mutableStateOf<String?>(null) }
    var lastSavedUri by remember { mutableStateOf<Uri?>(null) }

    val takePicture = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val uri = pendingCameraUri
        if (ok && uri != null) {
            scans.add(ScanPageItem(UUID.randomUUID().toString(), uri))
            status = "Captured scan #${scans.size} (auto-oriented upright)."
        }
    }

    val pickImages = rememberLauncherForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { uris ->
        uris.forEach { scans.add(ScanPageItem(UUID.randomUUID().toString(), it)) }
        if (uris.isNotEmpty()) status = "Added ${uris.size} photo(s)."
    }

    val saveScanPdf = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { outUri ->
        if (outUri == null || scans.isEmpty()) return@rememberLauncherForActivityResult
        scope.launch {
            try {
                withContext(Dispatchers.IO) { PdfEngine.buildPdfFromScans(ctx, scans.toList(), outUri) }
                lastSavedUri = outUri
                status = "Exported ${scans.size}-page upright PDF!"
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            }
        }
    }

    fun launchCamera() {
        val dir = File(ctx.cacheDir, "scans").apply { mkdirs() }
        val file = File(dir, "scan_${System.currentTimeMillis()}.jpg")
        val uri = FileProvider.getUriForFile(ctx, "${ctx.packageName}.fileprovider", file)
        pendingCameraUri = uri
        takePicture.launch(uri)
    }

    Column(Modifier.fillMaxSize()) {
        Text("Scan / Camera to PDF", fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text("Snap receipts or handouts offline—auto-oriented upright with Document B&W whitening.", color = Color(0xFF94A3B8), fontSize = 13.sp)
        Spacer(Modifier.height(10.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { launchCamera() }) { Text("Take Photo") }
            OutlinedButton(onClick = { pickImages.launch(arrayOf("image/*")) }) { Text("Gallery") }
            if (scans.isNotEmpty()) {
                Button(
                    colors = ButtonDefaults.buttonColors(containerColor = EmeraldAccent),
                    onClick = { saveScanPdf.launch("clearpdf-scan.pdf") }
                ) { Text("Save PDF (${scans.size})") }
            }
        }

        status?.let {
            Spacer(Modifier.height(6.dp))
            Text(it, color = EmeraldAccent, fontSize = 13.sp)
        }
        SavedPdfBar(lastSavedUri)

        Spacer(Modifier.height(8.dp))
        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.weight(1f)) {
            itemsIndexed(scans, key = { _, s -> s.id }) { idx, scan ->
                var thumb by remember(scan.id, scan.filter, scan.rotation) { mutableStateOf<Bitmap?>(null) }
                LaunchedEffect(scan.id, scan.filter, scan.rotation) {
                    thumb = withContext(Dispatchers.IO) {
                        PdfEngine.processScanBitmap(ctx, scan.uri, scan.filter, scan.rotation, 420)
                    }
                }

                Card(colors = CardDefaults.cardColors(containerColor = SlateSurface2)) {
                    Column(Modifier.padding(10.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            thumb?.let { t ->
                                Image(
                                    bitmap = t.asImageBitmap(),
                                    contentDescription = "Scan preview",
                                    modifier = Modifier
                                        .size(width = 56.dp, height = 74.dp)
                                        .clip(RoundedCornerShape(6.dp))
                                        .border(1.dp, Color(0xFF334155), RoundedCornerShape(6.dp)),
                                    contentScale = ContentScale.Crop
                                )
                                Spacer(Modifier.width(10.dp))
                            }
                            Text("Page #${idx + 1} · Rot ${scan.rotation}°", fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
                            IconButton(onClick = { scans[idx] = scan.copy(rotation = (scan.rotation + 90) % 360) }) {
                                Icon(Icons.Default.RotateRight, contentDescription = "Rotate")
                            }
                            IconButton(onClick = { scans.removeAt(idx) }) {
                                Icon(Icons.Default.Delete, contentDescription = "Delete", tint = Color(0xFFEF4444))
                            }
                        }
                        Spacer(Modifier.height(6.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            ScanFilter.entries.forEach { f ->
                                FilterChip(
                                    selected = scan.filter == f,
                                    onClick = { scans[idx] = scan.copy(filter = f) },
                                    label = { Text(f.label, fontSize = 11.sp) }
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
