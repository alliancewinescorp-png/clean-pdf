package local.clearpdf.android

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.OpenableColumns
import android.widget.Toast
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
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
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
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Draw
import androidx.compose.material.icons.filled.Layers
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.OpenInNew
import androidx.compose.material.icons.filled.RotateRight
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.Shield
import androidx.compose.material.icons.filled.VerifiedUser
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
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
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
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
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
    VERIFY("Verify"),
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

private fun copyToClipboard(context: Context, label: String, text: String, toastMessage: String? = null) {
    val cm = context.getSystemService(Context.CLIPBOARD_SERVICE) as? ClipboardManager ?: return
    cm.setPrimaryClip(ClipData.newPlainText(label, text))
    Toast.makeText(context, toastMessage ?: "$label copied", Toast.LENGTH_SHORT).show()
}

@Composable
private fun PdfPasswordPromptDialog(
    fileName: String,
    errorMessage: String?,
    onDismiss: () -> Unit,
    onSubmit: (String) -> Unit,
) {
    val s = LocalStrings.current
    var pw by remember { mutableStateOf("") }
    var showPw by remember { mutableStateOf(false) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(s.pwDialogTitle) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(s.pwDialogDesc(fileName), fontSize = 13.sp)
                OutlinedTextField(
                    value = pw,
                    onValueChange = { pw = it },
                    label = { Text(s.pwFieldLabel) },
                    singleLine = true,
                    visualTransformation = if (showPw) VisualTransformation.None else PasswordVisualTransformation(),
                    modifier = Modifier.fillMaxWidth(),
                )
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked = showPw, onCheckedChange = { showPw = it })
                    Text(s.pwShow, fontSize = 12.sp)
                }
                if (!errorMessage.isNullOrBlank()) {
                    Text(errorMessage, color = Color(0xFFFCA5A5), fontSize = 12.sp)
                }
            }
        },
        confirmButton = {
            Button(onClick = { onSubmit(pw) }) { Text(s.unlock) }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text(s.cancel) }
        }
    )
}

@Composable
private fun LegalHandoffDialog(
    result: LegalSignResult,
    onDismiss: () -> Unit,
) {
    val ctx = LocalContext.current
    val s = LocalStrings.current
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(s.handoffTitle(result.stageNumber)) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(
                    s.handoffDesc(result.certificatePageNumbers.joinToString(", ")),
                    fontSize = 12.sp,
                    color = Color(0xFFCBD5E1),
                )
                if (result.recipientPassword.isNotBlank()) {
                    Text(s.handoffOpenPwLbl, fontWeight = FontWeight.Bold, fontSize = 12.sp)
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(
                            result.recipientPassword,
                            fontFamily = FontFamily.Monospace,
                            fontWeight = FontWeight.Bold,
                            color = EmeraldAccent,
                            modifier = Modifier.weight(1f),
                        )
                        IconButton(onClick = { copyToClipboard(ctx, "Password", result.recipientPassword, s.copiedToast("PW")) }) {
                            Icon(Icons.Default.ContentCopy, contentDescription = s.copyPw)
                        }
                    }
                }
                Text(s.handoffFpLbl, fontWeight = FontWeight.Bold, fontSize = 12.sp)
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(
                        result.signerFingerprint,
                        fontFamily = FontFamily.Monospace,
                        fontSize = 12.sp,
                        color = Color(0xFFA7F3D0),
                        modifier = Modifier.weight(1f),
                    )
                    IconButton(onClick = { copyToClipboard(ctx, "Fingerprint", result.signerFingerprint, s.copiedToast("Key")) }) {
                        Icon(Icons.Default.ContentCopy, contentDescription = s.verCopyFp)
                    }
                }
            }
        },
        confirmButton = {
            Button(onClick = onDismiss) { Text(s.done) }
        }
    )
}

@Composable
private fun SavedPdfBar(uri: Uri?) {
    if (uri == null) return
    val ctx = LocalContext.current
    val s = LocalStrings.current
    Spacer(Modifier.height(8.dp))
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
        OutlinedButton(onClick = { openSavedPdf(ctx, uri) }, modifier = Modifier.weight(1f)) {
            Icon(Icons.Default.OpenInNew, contentDescription = null, modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
            Text(s.viewPdf)
        }
        OutlinedButton(onClick = { shareSavedPdf(ctx, uri) }, modifier = Modifier.weight(1f)) {
            Icon(Icons.Default.Share, contentDescription = null, modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
            Text(s.share)
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ClearPdfAndroidApp() {
    val ctx = LocalContext.current
    var activeTab by remember { mutableStateOf(ToolTab.SIGN) }
    var showPrivacyDialog by remember { mutableStateOf(false) }
    var acceptedNotice by remember { mutableStateOf(false) }
    var language by remember { mutableStateOf(LanguagePrefs.load(ctx)) }
    val strings = LanguagePrefs.stringsFor(language)

    CompositionLocalProvider(LocalStrings provides strings) {
        val s = LocalStrings.current
        Scaffold(
            containerColor = SlateBg,
            topBar = {
                TopAppBar(
                    colors = TopAppBarDefaults.topAppBarColors(containerColor = SlateSurface),
                    title = {
                        Column {
                            Text("ClearPDF", fontWeight = FontWeight.Bold, fontSize = 18.sp)
                            Text(s.appSubtitle, fontSize = 10.sp, color = Color(0xFF94A3B8), maxLines = 1)
                        }
                    },
                    actions = {
                        AssistChip(
                            onClick = {
                                val next = if (language == AppLanguage.EN) AppLanguage.ES else AppLanguage.EN
                                language = next
                                LanguagePrefs.save(ctx, next)
                            },
                            label = { Text(if (language == AppLanguage.EN) "EN/ES" else "ES/EN", color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.Bold) },
                        )
                        Spacer(Modifier.width(4.dp))
                        AssistChip(
                            onClick = { activeTab = ToolTab.VERIFY },
                            label = { Text(s.chipVerify, color = if (activeTab == ToolTab.VERIFY) Color.White else EmeraldAccent, fontSize = 11.sp) },
                            leadingIcon = { Icon(Icons.Default.VerifiedUser, contentDescription = null, tint = EmeraldAccent, modifier = Modifier.size(15.dp)) },
                        )
                        Spacer(Modifier.width(4.dp))
                        AssistChip(
                            onClick = { showPrivacyDialog = true },
                            label = { Text(s.chipZeroNet, color = EmeraldAccent, fontSize = 11.sp) },
                            leadingIcon = { Icon(Icons.Default.Shield, contentDescription = null, tint = EmeraldAccent, modifier = Modifier.size(15.dp)) },
                        )
                        Spacer(Modifier.width(4.dp))
                    }
                )
            },
            bottomBar = {
                NavigationBar(containerColor = SlateSurface) {
                    val navTabs = listOf(ToolTab.SIGN, ToolTab.ORGANIZE, ToolTab.REDACT, ToolTab.COMPRESS, ToolTab.SCAN)
                    val icons = mapOf(
                        ToolTab.ORGANIZE to Icons.Default.Layers,
                        ToolTab.REDACT to Icons.Default.VisibilityOff,
                        ToolTab.SIGN to Icons.Default.Draw,
                        ToolTab.COMPRESS to Icons.Default.Compress,
                        ToolTab.SCAN to Icons.Default.CameraAlt,
                    )
                    val labels = mapOf(
                        ToolTab.ORGANIZE to s.tabOrganize,
                        ToolTab.REDACT to s.tabRedact,
                        ToolTab.SIGN to s.tabSign,
                        ToolTab.COMPRESS to s.tabClean,
                        ToolTab.SCAN to s.tabScan,
                    )
                    navTabs.forEach { tab ->
                        val lbl = labels[tab] ?: tab.label
                        NavigationBarItem(
                            selected = activeTab == tab,
                            onClick = { activeTab = tab },
                            icon = { Icon(icons[tab]!!, contentDescription = lbl) },
                            label = { Text(lbl, fontSize = 11.sp) },
                        )
                    }
                }
            }
        ) { padding ->
            var guideExpanded by remember(activeTab) { mutableStateOf(true) }
            val (gTitle, gSteps, gTip) = when (activeTab) {
                ToolTab.SIGN -> Triple(s.guideSignTitle, s.guideSignSteps, s.guideSignTip)
                ToolTab.ORGANIZE -> Triple(s.guideOrgTitle, s.guideOrgSteps, s.guideOrgTip)
                ToolTab.REDACT -> Triple(s.guideRedTitle, s.guideRedSteps, s.guideRedTip)
                ToolTab.COMPRESS -> Triple(s.guideCleanTitle, s.guideCleanSteps, s.guideCleanTip)
                ToolTab.SCAN -> Triple(s.guideScanTitle, s.guideScanSteps, s.guideScanTip)
                ToolTab.VERIFY -> Triple(s.guideVerifyTitle, s.guideVerifySteps, s.guideVerifyTip)
            }
            Column(modifier = Modifier.fillMaxSize().padding(padding).padding(12.dp)) {
                // Top-Bottom Step-by-Step Guide Panel (auto-opens for every tab)
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(containerColor = SlateSurface),
                    shape = RoundedCornerShape(12.dp),
                ) {
                    Column(modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Text(gTitle, fontWeight = FontWeight.Bold, fontSize = 13.sp, color = EmeraldAccent)
                            TextButton(
                                onClick = { guideExpanded = !guideExpanded },
                                contentPadding = PaddingValues(horizontal = 8.dp, vertical = 0.dp),
                            ) {
                                Text(
                                    if (guideExpanded) s.guideHide else s.guideShow,
                                    fontSize = 11.sp,
                                    color = Color(0xFF94A3B8),
                                )
                            }
                        }
                        if (guideExpanded) {
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .heightIn(max = 185.dp)
                                    .verticalScroll(rememberScrollState()),
                                verticalArrangement = Arrangement.spacedBy(5.dp),
                            ) {
                                gSteps.forEachIndexed { i, step ->
                                    Text(
                                        "${i + 1}. $step",
                                        fontSize = 12.sp,
                                        color = Color(0xFFE2E8F0),
                                        lineHeight = 16.sp,
                                    )
                                }
                                Text(
                                    "${s.guideTipLabel}: $gTip",
                                    fontSize = 11.sp,
                                    color = Color(0xFFFDE68A),
                                    lineHeight = 15.sp,
                                )
                            }
                        }
                    }
                }
                Spacer(Modifier.height(8.dp))
                Box(modifier = Modifier.weight(1f).fillMaxWidth()) {
                    when (activeTab) {
                        ToolTab.ORGANIZE -> OrganizeScreen()
                        ToolTab.REDACT -> RedactScreen()
                        ToolTab.SIGN -> SignScreen()
                        ToolTab.COMPRESS -> CompressCleanScreen()
                        ToolTab.SCAN -> ScanScreen()
                        ToolTab.VERIFY -> VerifySecurityScreen()
                    }
                }
            }
        }

        if (showPrivacyDialog) {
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
                title = { Text(s.privacyTitle) },
                text = { Text(s.privacyBody(hasInternet)) },
                confirmButton = {
                    TextButton(onClick = { showPrivacyDialog = false }) { Text(s.close) }
                }
            )
        }

        if (!acceptedNotice) {
            AlertDialog(
                onDismissRequest = { },
                title = {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text(
                            s.noticeTitle,
                            fontSize = 15.sp,
                            fontWeight = FontWeight.Bold,
                            color = Color(0xFFFBBF24),
                            modifier = Modifier.weight(1f),
                        )
                        AssistChip(
                            onClick = {
                                val next = if (language == AppLanguage.EN) AppLanguage.ES else AppLanguage.EN
                                language = next
                                LanguagePrefs.save(ctx, next)
                            },
                            label = { Text(if (language == AppLanguage.EN) "EN/ES" else "ES/EN", fontSize = 11.sp, fontWeight = FontWeight.Bold) },
                        )
                    }
                },
                text = {
                    Column(
                        modifier = Modifier.verticalScroll(rememberScrollState()),
                        verticalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        Box(
                            modifier = Modifier
                                .fillMaxWidth()
                                .background(Color(0xFF2B2111), RoundedCornerShape(8.dp))
                                .border(1.dp, Color(0xFFF59E0B), RoundedCornerShape(8.dp))
                                .padding(10.dp)
                        ) {
                            Text(s.noticePrivacy, color = Color(0xFFFEF3C7), fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                        }
                        Box(
                            modifier = Modifier
                                .fillMaxWidth()
                                .background(Color(0xFF1F1419), RoundedCornerShape(8.dp))
                                .border(1.dp, Color(0xFFEF4444), RoundedCornerShape(8.dp))
                                .padding(10.dp)
                        ) {
                            Text(s.noticeLegal, color = Color(0xFFE2E8F0), fontSize = 12.sp)
                        }
                    }
                },
                confirmButton = {
                    Button(onClick = { acceptedNotice = true }) {
                        Text(s.noticeAccept, fontWeight = FontWeight.Bold)
                    }
                }
            )
        }
    }
}

// ---------------------------------------------------------------------------
// 1. Organize & Merge
// ---------------------------------------------------------------------------
@Composable
private fun OrganizeScreen() {
    val ctx = LocalContext.current
    val s = LocalStrings.current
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
            status = s.orgLoaded(count)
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
                status = s.orgExported(target.size)
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            }
        }
    }

    Column(Modifier.fillMaxSize()) {
        Text(s.orgTitle, fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text(s.orgSubtitle, color = Color(0xFF94A3B8), fontSize = 13.sp)
        Spacer(Modifier.height(10.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { pickPdfs.launch(arrayOf("application/pdf")) }) { Text(s.orgAddPdfs) }
            if (pages.isNotEmpty()) {
                OutlinedButton(onClick = { pages.clear(); status = null; lastSavedUri = null }) { Text(s.clear) }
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
                Text(s.orgStripMeta, fontSize = 13.sp)
            }

            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = {
                    exportOnlySelected = false
                    savePdf.launch("clearpdf-organized.pdf")
                }) { Text(s.orgExportAll(pages.size)) }

                val selCount = pages.count { it.selected }
                if (selCount > 0) {
                    OutlinedButton(onClick = {
                        exportOnlySelected = true
                        savePdf.launch("clearpdf-extracted.pdf")
                    }) { Text(s.orgExtract(selCount)) }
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
                                Text(s.orgPageRot(item.pageIndex + 1, item.rotation), color = Color(0xFF94A3B8), fontSize = 12.sp)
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
    val s = LocalStrings.current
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
            status = s.redDragHint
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
                status = s.redSaved
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            }
        }
    }

    val totalBoxes = boxesByPage.values.sumOf { it.size }
    val curBoxes = boxesByPage[pageIdx].orEmpty()

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        Text(s.redTitle, fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text(s.redSubtitle, color = Color(0xFF94A3B8), fontSize = 13.sp)
        Spacer(Modifier.height(8.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { openPdf.launch(arrayOf("application/pdf")) }) { Text(s.openPdf) }
            if (pdfUri != null) {
                OutlinedButton(enabled = curBoxes.isNotEmpty(), onClick = {
                    boxesByPage = boxesByPage + (pageIdx to curBoxes.dropLast(1))
                }) { Text(s.undo) }
                Button(enabled = totalBoxes > 0, onClick = { saveRedacted.launch("clearpdf-redacted.pdf") }) {
                    Text(s.redExport(totalBoxes))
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
                OutlinedButton(enabled = pageIdx > 0, onClick = { pageIdx-- }) { Text(s.prev) }
                Text(s.redPageOf(pageIdx + 1, numPages), fontWeight = FontWeight.SemiBold)
                OutlinedButton(enabled = pageIdx < numPages - 1, onClick = { pageIdx++ }) { Text(s.next) }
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
// 3. Sign & Legal Seal (with optional Password Protection + Photo ID + Seal)
// ---------------------------------------------------------------------------
@Composable
private fun SignScreen() {
    val ctx = LocalContext.current
    val s = LocalStrings.current
    val scope = rememberCoroutineScope()
    var pdfUri by remember { mutableStateOf<Uri?>(null) }
    var pdfPassword by remember { mutableStateOf<String?>(null) }
    var pendingLockedUri by remember { mutableStateOf<Uri?>(null) }
    var pwPromptError by remember { mutableStateOf<String?>(null) }
    var incomingReport by remember { mutableStateOf<VerificationReport?>(null) }

    var numPages by remember { mutableIntStateOf(0) }
    var pageIdx by remember { mutableIntStateOf(0) }
    var previewBmp by remember { mutableStateOf<Bitmap?>(null) }
    val strokes = remember { mutableStateListOf<List<Offset>>() }
    var currentStroke by remember { mutableStateOf<List<Offset>>(emptyList()) }
    var padSize by remember { mutableStateOf(IntSize(1, 1)) }
    var previewSize by remember { mutableStateOf(IntSize(1, 1)) }
    var posX by remember { mutableFloatStateOf(0.28f) }
    var posY by remember { mutableFloatStateOf(0.72f) }
    var sigWidth by remember { mutableFloatStateOf(0.24f) }
    var extraText by remember { mutableStateOf(SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date())) }
    var status by remember { mutableStateOf<String?>(null) }
    var lastSavedUri by remember { mutableStateOf<Uri?>(null) }

    // Optional Password-Secured Legal PDF controls (index-based so language switching keeps selection!)
    var legalMode by remember { mutableStateOf(false) }
    var signerRoleIdx by remember { mutableIntStateOf(0) }
    var signerName by remember { mutableStateOf("") }
    var idTypeIdx by remember { mutableIntStateOf(0) }
    var idRef by remember { mutableStateOf("") }
    var idDocUri by remember { mutableStateOf<Uri?>(null) }
    var idDocName by remember { mutableStateOf<String?>(null) }
    var pendingIdCameraUri by remember { mutableStateOf<Uri?>(null) }
    var watermarkId by remember { mutableStateOf(true) }
    var recipientPw by remember { mutableStateOf("") }
    var ownerPw by remember { mutableStateOf("") }
    var allowPrint by remember { mutableStateOf(true) }
    var handoffResult by remember { mutableStateOf<LegalSignResult?>(null) }

    val roleOptions = listOf(s.roleProvider, s.roleRecipient, s.roleCoSigner, s.roleWitness)
    val idOptions = listOf(s.idDl, s.idPassport, s.idNational, s.idOther)
    val signerRole = roleOptions[signerRoleIdx.coerceIn(0, roleOptions.lastIndex)]
    val idType = idOptions[idTypeIdx.coerceIn(0, idOptions.lastIndex)]

    fun loadOpenedPdf(uri: Uri, password: String?) {
        scope.launch {
            try {
                val n = withContext(Dispatchers.IO) { PdfEngine.getPageCount(ctx, uri, password) }
                val rep = withContext(Dispatchers.IO) {
                    try {
                        PdfEngine.verifyLegalPdf(ctx, uri, password)
                    } catch (_: Exception) {
                        null
                    }
                }
                pdfUri = uri
                pdfPassword = password
                numPages = n
                pageIdx = 0
                lastSavedUri = null
                incomingReport = rep
                if (rep != null && rep.status == "VALID" && rep.stages.isNotEmpty()) {
                    signerRoleIdx = 1
                    legalMode = true
                    if (recipientPw.isBlank()) recipientPw = LegalSecurity.generateDocumentPassword()
                }
                status = s.signTapHint
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            }
        }
    }

    val openPdf = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            val encrypted = withContext(Dispatchers.IO) { PdfEngine.isPdfEncrypted(ctx, uri) }
            if (encrypted) {
                pendingLockedUri = uri
                pwPromptError = null
            } else {
                loadOpenedPdf(uri, null)
            }
        }
    }

    val takeIdPhoto = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val uri = pendingIdCameraUri
        if (ok && uri != null) {
            idDocUri = uri
            idDocName = "Camera Photo ID"
        }
    }

    val pickIdDoc = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            idDocUri = uri
            idDocName = queryDisplayName(ctx, uri)
        }
    }

    LaunchedEffect(pdfUri, pdfPassword, pageIdx) {
        val uri = pdfUri ?: return@LaunchedEffect
        previewBmp = withContext(Dispatchers.IO) { PdfEngine.renderPageBitmap(ctx, uri, pageIdx, 900, pdfPassword) }
    }

    fun renderSignatureBitmap(): Bitmap? {
        if (strokes.isEmpty() || padSize.width <= 1 || padSize.height <= 1) return null
        val bmpW = 1280
        val bmpH = 440
        val bmp = Bitmap.createBitmap(bmpW, bmpH, Bitmap.Config.ARGB_8888)
        val c = android.graphics.Canvas(bmp)
        val paint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
            color = android.graphics.Color.parseColor("#0F172A")
            strokeWidth = 10f
            style = android.graphics.Paint.Style.STROKE
            strokeCap = android.graphics.Paint.Cap.ROUND
            strokeJoin = android.graphics.Paint.Join.ROUND
        }
        val sx = bmpW.toFloat() / padSize.width
        val sy = bmpH.toFloat() / padSize.height
        var minX = bmpW.toFloat()
        var minY = bmpH.toFloat()
        var maxX = 0f
        var maxY = 0f
        for (stroke in strokes) {
            if (stroke.size < 2) continue
            val p = android.graphics.Path()
            val x0 = stroke.first().x * sx
            val y0 = stroke.first().y * sy
            p.moveTo(x0, y0)
            if (x0 < minX) minX = x0
            if (x0 > maxX) maxX = x0
            if (y0 < minY) minY = y0
            if (y0 > maxY) maxY = y0
            for (pt in stroke.drop(1)) {
                val px = pt.x * sx
                val py = pt.y * sy
                p.lineTo(px, py)
                if (px < minX) minX = px
                if (px > maxX) maxX = px
                if (py < minY) minY = py
                if (py > maxY) maxY = py
            }
            c.drawPath(p, paint)
        }
        val pad = 20
        val cx = (minX.toInt() - pad).coerceIn(0, bmpW - 1)
        val cy = (minY.toInt() - pad).coerceIn(0, bmpH - 1)
        val cw = ((maxX.toInt() + pad).coerceIn(cx + 1, bmpW) - cx).coerceAtLeast(1)
        val ch = ((maxY.toInt() + pad).coerceIn(cy + 1, bmpH) - cy).coerceAtLeast(1)
        return Bitmap.createBitmap(bmp, cx, cy, cw, ch)
    }

    val saveSigned = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { outUri ->
        val src = pdfUri ?: return@rememberLauncherForActivityResult
        if (outUri == null) return@rememberLauncherForActivityResult
        val sigBmp = renderSignatureBitmap()
        scope.launch {
            try {
                if (!legalMode) {
                    withContext(Dispatchers.IO) {
                        PdfEngine.applySignatureToPage(ctx, src, pageIdx, sigBmp, posX, posY, sigWidth, extraText, outUri, false, pdfPassword)
                    }
                    lastSavedUri = outUri
                    status = s.signSavedPlain
                } else {
                    val attachedId = idDocUri ?: error(s.signNoIdYet)
                    val pwToUse = recipientPw.trim().ifBlank { LegalSecurity.generateDocumentPassword().also { recipientPw = it } }
                    val cfg = LegalSignConfig(
                        signerName = signerName.trim(),
                        signerRole = signerRole,
                        idType = idType,
                        idDocumentUri = attachedId,
                        idReference = idRef.trim(),
                        watermarkId = watermarkId,
                        recipientPassword = pwToUse,
                        ownerPassword = ownerPw.trim(),
                        allowPrinting = allowPrint,
                    )
                    val res = withContext(Dispatchers.IO) {
                        PdfEngine.applyLegalSignatureToPage(
                            ctx, src, pageIdx, sigBmp, posX, posY, sigWidth, extraText, outUri, cfg, pdfPassword, true
                        )
                    }
                    lastSavedUri = outUri
                    handoffResult = res
                    status = s.signSavedLegal(res.stageNumber)
                }
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            } finally {
                sigBmp?.recycle()
            }
        }
    }

    pendingLockedUri?.let { lockedUri ->
        PdfPasswordPromptDialog(
            fileName = queryDisplayName(ctx, lockedUri),
            errorMessage = pwPromptError,
            onDismiss = { pendingLockedUri = null; pwPromptError = null },
            onSubmit = { enteredPw ->
                scope.launch {
                    val ok = withContext(Dispatchers.IO) { PdfEngine.verifyPdfPassword(ctx, lockedUri, enteredPw) }
                    if (ok) {
                        pendingLockedUri = null
                        pwPromptError = null
                        loadOpenedPdf(lockedUri, enteredPw)
                    } else {
                        pwPromptError = s.pwWrong
                    }
                }
            }
        )
    }

    handoffResult?.let { res ->
        LegalHandoffDialog(result = res, onDismiss = { handoffResult = null })
    }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        Text(s.signTitle, fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text(s.signSubtitle, color = Color(0xFF94A3B8), fontSize = 13.sp)
        Spacer(Modifier.height(8.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { openPdf.launch(arrayOf("application/pdf")) }) { Text(s.openPdf) }
            if (pdfUri != null) {
                OutlinedButton(enabled = pageIdx > 0, onClick = { pageIdx-- }) { Text(s.prev) }
                Text("p.${pageIdx + 1}/$numPages", modifier = Modifier.align(Alignment.CenterVertically))
                OutlinedButton(enabled = pageIdx < numPages - 1, onClick = { pageIdx++ }) { Text(s.next) }
            }
        }

        incomingReport?.let { rep ->
            if (rep.status == "VALID" && rep.stages.isNotEmpty()) {
                val last = rep.stages.last()
                Spacer(Modifier.height(8.dp))
                Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF064E3B)), modifier = Modifier.fillMaxWidth()) {
                    Text(
                        s.signBannerValid(last.stageNumber, last.signerName, last.signerRole, last.keyFingerprint),
                        color = Color(0xFFA7F3D0),
                        fontSize = 12.sp,
                        fontWeight = FontWeight.SemiBold,
                        modifier = Modifier.padding(10.dp),
                    )
                }
            } else if (rep.status == "TAMPERED") {
                Spacer(Modifier.height(8.dp))
                Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF7F1D1D)), modifier = Modifier.fillMaxWidth()) {
                    Text(
                        s.signBannerTampered,
                        color = Color(0xFFFECACA),
                        fontSize = 12.sp,
                        fontWeight = FontWeight.Bold,
                        modifier = Modifier.padding(10.dp),
                    )
                }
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
        Text(s.signPadHeading, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
        Spacer(Modifier.height(4.dp))

        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(280.dp)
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
        OutlinedButton(onClick = { strokes.clear(); currentStroke = emptyList() }) { Text(s.signClearPad) }

        Spacer(Modifier.height(8.dp))
        OutlinedTextField(
            value = extraText,
            onValueChange = { extraText = it },
            label = { Text(s.signDateTextLabel) },
            modifier = Modifier.fillMaxWidth(),
            singleLine = true,
        )

        Spacer(Modifier.height(8.dp))
        Text(s.signWidthLabel((sigWidth * 100).toInt()), fontSize = 12.sp)
        Slider(value = sigWidth, onValueChange = { sigWidth = it }, valueRange = 0.06f..0.65f)
        Text(s.signFineTuneLabel((posX * 100).toInt(), (posY * 100).toInt()), fontSize = 12.sp)
        Slider(value = posX, onValueChange = { posX = it }, valueRange = 0.02f..0.75f)
        Slider(value = posY, onValueChange = { posY = it }, valueRange = 0.02f..0.86f)

        Spacer(Modifier.height(10.dp))
        Card(colors = CardDefaults.cardColors(containerColor = SlateSurface2), modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                    Icon(Icons.Default.Lock, contentDescription = null, tint = EmeraldAccent, modifier = Modifier.size(18.dp))
                    Spacer(Modifier.width(8.dp))
                    Column(Modifier.weight(1f)) {
                        Text(s.signLegalTitle, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                        Text(s.signLegalSub, fontSize = 11.sp, color = Color(0xFF94A3B8))
                    }
                    Switch(
                        checked = legalMode,
                        onCheckedChange = { enabled ->
                            legalMode = enabled
                            if (enabled && recipientPw.isBlank()) {
                                recipientPw = LegalSecurity.generateDocumentPassword()
                            }
                        }
                    )
                }

                if (legalMode) {
                    Text(s.signRoleHeading, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                        modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                    ) {
                        roleOptions.forEachIndexed { idx, r ->
                            FilterChip(selected = signerRoleIdx == idx, onClick = { signerRoleIdx = idx }, label = { Text(r, fontSize = 11.sp) })
                        }
                    }

                    OutlinedTextField(
                        value = signerName,
                        onValueChange = { signerName = it },
                        label = { Text(s.signNameLabel) },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                    )

                    Text(s.signIdHeading, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                        modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                    ) {
                        idOptions.forEachIndexed { idx, t ->
                            FilterChip(selected = idTypeIdx == idx, onClick = { idTypeIdx = idx }, label = { Text(t, fontSize = 11.sp) })
                        }
                    }
                    OutlinedTextField(
                        value = idRef,
                        onValueChange = { idRef = it },
                        label = { Text(s.signIdRefLabel) },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                    )

                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                        OutlinedButton(
                            onClick = {
                                val dir = File(ctx.cacheDir, "id_scans").apply { mkdirs() }
                                val f = File(dir, "id_${System.currentTimeMillis()}.jpg")
                                val u = FileProvider.getUriForFile(ctx, "${ctx.packageName}.fileprovider", f)
                                pendingIdCameraUri = u
                                takeIdPhoto.launch(u)
                            },
                            modifier = Modifier.weight(1f),
                        ) { Text(s.signCameraId, fontSize = 11.sp) }
                        OutlinedButton(
                            onClick = { pickIdDoc.launch(arrayOf("image/*", "application/pdf")) },
                            modifier = Modifier.weight(1f),
                        ) { Text(s.signPickId, fontSize = 11.sp) }
                    }
                    Text(
                        idDocName?.let { s.signIdAttached(it) } ?: s.signNoIdYet,
                        color = if (idDocUri != null) EmeraldAccent else Color(0xFFFDE68A),
                        fontSize = 12.sp,
                    )

                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = watermarkId, onCheckedChange = { watermarkId = it })
                        Text(s.signWatermarkId, fontSize = 12.sp)
                    }

                    OutlinedTextField(
                        value = recipientPw,
                        onValueChange = { recipientPw = it },
                        label = { Text(s.signRecPwLabel) },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(onClick = { recipientPw = LegalSecurity.generateDocumentPassword() }) {
                            Text(s.issueRandomPw, fontSize = 12.sp)
                        }
                        OutlinedButton(
                            enabled = recipientPw.isNotBlank(),
                            onClick = { copyToClipboard(ctx, "Password", recipientPw, s.copiedToast("PW")) }
                        ) { Text(s.copyPw, fontSize = 12.sp) }
                    }

                    OutlinedTextField(
                        value = ownerPw,
                        onValueChange = { ownerPw = it },
                        label = { Text(s.signOwnerPwLabel) },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                    )
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = allowPrint, onCheckedChange = { allowPrint = it })
                        Text(s.signAllowPrint, fontSize = 12.sp)
                    }
                }
            }
        }

        Spacer(Modifier.height(10.dp))
        val ready = pdfUri != null &&
            (strokes.isNotEmpty() || extraText.isNotBlank()) &&
            (!legalMode || (signerName.isNotBlank() && idDocUri != null && recipientPw.isNotBlank()))
        Button(
            enabled = ready,
            onClick = {
                val fname = if (legalMode) "clearpdf-legal-protected.pdf" else "clearpdf-signed.pdf"
                saveSigned.launch(fname)
            },
            modifier = Modifier.fillMaxWidth(),
        ) {
            Text(
                when {
                    pdfUri == null -> s.signBtnNeedPdf
                    legalMode -> s.signBtnLegal
                    else -> s.signBtnPlain
                }
            )
        }
    }
}

// ---------------------------------------------------------------------------
// 4. Compress & Clean Metadata
// ---------------------------------------------------------------------------
@Composable
private fun CompressCleanScreen() {
    val ctx = LocalContext.current
    val s = LocalStrings.current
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
                status = s.cleanSavedResult(PdfEngine.formatBytes(oldSz), PdfEngine.formatBytes(newSz))
            } catch (e: Exception) {
                status = "Error: ${e.message}"
            }
        }
    }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        Text(s.cleanTitle, fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text(s.cleanSubtitle, color = Color(0xFF94A3B8), fontSize = 13.sp)
        Spacer(Modifier.height(10.dp))

        Button(onClick = { openPdf.launch(arrayOf("application/pdf")) }) { Text(s.cleanOpenBtn) }

        audit?.let { m ->
            Spacer(Modifier.height(12.dp))
            Card(colors = CardDefaults.cardColors(containerColor = SlateSurface2), modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(s.cleanMetaPagesSize(m.pageCount, PdfEngine.formatBytes(m.fileSize)), fontWeight = FontWeight.Bold)
                    Text("${s.cleanLblTitle}: ${m.title.ifBlank { s.cleanEmpty }}", fontSize = 13.sp)
                    Text("${s.cleanLblAuthor}: ${m.author.ifBlank { s.cleanEmpty }}", fontSize = 13.sp)
                    Text("${s.cleanLblCreator}: ${m.creator.ifBlank { s.cleanEmpty }}", fontSize = 13.sp)
                    Text("${s.cleanLblProducer}: ${m.producer.ifBlank { s.cleanEmpty }}", fontSize = 13.sp)
                }
            }

            Spacer(Modifier.height(12.dp))
            Button(
                onClick = { actionMode = "strip"; saveOut.launch("clearpdf-clean.pdf") },
                modifier = Modifier.fillMaxWidth(),
            ) { Text(s.cleanStripBtn) }

            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(
                    onClick = { actionMode = "small"; saveOut.launch("clearpdf-small.pdf") },
                    modifier = Modifier.weight(1f),
                ) { Text(s.cleanSmallBtn) }
                OutlinedButton(
                    onClick = { actionMode = "balanced"; saveOut.launch("clearpdf-balanced.pdf") },
                    modifier = Modifier.weight(1f),
                ) { Text(s.cleanBalancedBtn) }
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
// 6. Verify & Legal Security (Verify Sealed PDF + Signer Key + Optional Lock)
// ---------------------------------------------------------------------------
@Composable
private fun VerifySecurityScreen() {
    val ctx = LocalContext.current
    val s = LocalStrings.current
    val scope = rememberCoroutineScope()
    var identity by remember { mutableStateOf(LegalSecurity.loadOrCreateSignerIdentity(ctx)) }
    var report by remember { mutableStateOf<VerificationReport?>(null) }
    var verifiedFileName by remember { mutableStateOf<String?>(null) }
    var verifyError by remember { mutableStateOf<String?>(null) }
    var pendingVerifyUri by remember { mutableStateOf<Uri?>(null) }
    var verifyPwError by remember { mutableStateOf<String?>(null) }

    var lockUri by remember { mutableStateOf<Uri?>(null) }
    var lockInputPw by remember { mutableStateOf<String?>(null) }
    var pendingLockUri by remember { mutableStateOf<Uri?>(null) }
    var lockPwError by remember { mutableStateOf<String?>(null) }
    var lockRecPw by remember { mutableStateOf(LegalSecurity.generateDocumentPassword()) }
    var lockOwnerPw by remember { mutableStateOf("") }
    var lockStatus by remember { mutableStateOf<String?>(null) }
    var lastLockedUri by remember { mutableStateOf<Uri?>(null) }

    fun runVerify(uri: Uri, password: String?) {
        scope.launch {
            try {
                val rep = withContext(Dispatchers.IO) { PdfEngine.verifyLegalPdf(ctx, uri, password) }
                report = rep
                verifiedFileName = queryDisplayName(ctx, uri)
                verifyError = null
            } catch (e: Exception) {
                verifyError = "Error: ${e.message}"
            }
        }
    }

    val pickVerifyPdf = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            val enc = withContext(Dispatchers.IO) { PdfEngine.isPdfEncrypted(ctx, uri) }
            if (enc) {
                pendingVerifyUri = uri
                verifyPwError = null
            } else {
                runVerify(uri, null)
            }
        }
    }

    val pickLockPdf = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            val enc = withContext(Dispatchers.IO) { PdfEngine.isPdfEncrypted(ctx, uri) }
            if (enc) {
                pendingLockUri = uri
                lockPwError = null
            } else {
                lockUri = uri
                lockInputPw = null
                lockStatus = s.verSelectedLock(queryDisplayName(ctx, uri))
            }
        }
    }

    val saveLocked = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { outUri ->
        val src = lockUri ?: return@rememberLauncherForActivityResult
        if (outUri == null) return@rememberLauncherForActivityResult
        scope.launch {
            try {
                val (uPw, _) = withContext(Dispatchers.IO) {
                    PdfEngine.protectPdfWithPassword(ctx, src, outUri, lockRecPw.trim(), lockOwnerPw.trim().ifBlank { null }, lockInputPw, true)
                }
                copyToClipboard(ctx, "Password", uPw, s.copiedToast("PW"))
                lastLockedUri = outUri
                lockStatus = s.verSavedLock
            } catch (e: Exception) {
                lockStatus = "Error: ${e.message}"
            }
        }
    }

    pendingVerifyUri?.let { u ->
        PdfPasswordPromptDialog(
            fileName = queryDisplayName(ctx, u),
            errorMessage = verifyPwError,
            onDismiss = { pendingVerifyUri = null; verifyPwError = null },
            onSubmit = { pw ->
                scope.launch {
                    val ok = withContext(Dispatchers.IO) { PdfEngine.verifyPdfPassword(ctx, u, pw) }
                    if (ok) {
                        pendingVerifyUri = null
                        verifyPwError = null
                        runVerify(u, pw)
                    } else {
                        verifyPwError = s.pwWrong
                    }
                }
            }
        )
    }

    pendingLockUri?.let { u ->
        PdfPasswordPromptDialog(
            fileName = queryDisplayName(ctx, u),
            errorMessage = lockPwError,
            onDismiss = { pendingLockUri = null; lockPwError = null },
            onSubmit = { pw ->
                scope.launch {
                    val ok = withContext(Dispatchers.IO) { PdfEngine.verifyPdfPassword(ctx, u, pw) }
                    if (ok) {
                        pendingLockUri = null
                        lockPwError = null
                        lockUri = u
                        lockInputPw = pw
                        lockStatus = s.verUnlockedLock(queryDisplayName(ctx, u))
                    } else {
                        lockPwError = s.pwWrong
                    }
                }
            }
        )
    }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(s.verTitle, fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text(s.verSubtitle, color = Color(0xFF94A3B8), fontSize = 13.sp)

        Button(onClick = { pickVerifyPdf.launch(arrayOf("application/pdf")) }, modifier = Modifier.fillMaxWidth()) {
            Icon(Icons.Default.VerifiedUser, contentDescription = null, modifier = Modifier.size(18.dp))
            Spacer(Modifier.width(8.dp))
            Text(s.verOpenBtn)
        }

        verifyError?.let { Text(it, color = Color(0xFFFCA5A5), fontSize = 13.sp) }

        report?.let { rep ->
            val bg = when (rep.status) {
                "VALID" -> Color(0xFF064E3B)
                "TAMPERED" -> Color(0xFF7F1D1D)
                else -> SlateSurface2
            }
            val fg = when (rep.status) {
                "VALID" -> Color(0xFFA7F3D0)
                "TAMPERED" -> Color(0xFFFECACA)
                else -> Color(0xFFFDE68A)
            }
            Card(colors = CardDefaults.cardColors(containerColor = bg), modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(
                        when (rep.status) {
                            "VALID" -> s.verBadgeValid
                            "TAMPERED" -> s.verBadgeTampered
                            else -> s.verBadgeUnsigned
                        },
                        color = fg,
                        fontWeight = FontWeight.Bold,
                        fontSize = 15.sp,
                    )
                    Text(rep.summary, color = fg, fontSize = 12.sp)
                    Text(
                        "${verifiedFileName.orEmpty()} · ${rep.totalPages} · " +
                            (if (rep.encrypted) s.verEncrypted else s.verUnencrypted) +
                            if (rep.permissionsRestricted) s.verEditsLocked else "",
                        color = Color(0xFFE2E8F0),
                        fontSize = 11.sp,
                    )
                }
            }

            rep.stages.forEach { st ->
                Card(colors = CardDefaults.cardColors(containerColor = SlateSurface2), modifier = Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                        Text(
                            s.verStageLine(st.stageNumber, st.signerRole, st.passed),
                            fontWeight = FontWeight.Bold,
                            color = if (st.passed) EmeraldAccent else Color(0xFFFCA5A5),
                            fontSize = 14.sp,
                        )
                        Text(s.verSignerLine(st.signerName), fontSize = 13.sp)
                        Text(
                            s.verIdLine(st.idType, st.idReference, st.idPageIndices.joinToString(", ") { (it + 1).toString() }),
                            fontSize = 12.sp,
                        )
                        Text(s.verUtcLine(st.signedAtUtc), fontSize = 12.sp, color = Color(0xFF94A3B8))
                        Text(s.verKeyLine(st.keyFingerprint), fontFamily = FontFamily.Monospace, fontSize = 11.sp, color = Color(0xFFA7F3D0))
                        Text(
                            s.verChecksLine(st.signatureValid, st.idPageIntact, st.contractPagesIntact),
                            fontSize = 11.sp,
                            color = Color(0xFFCBD5E1),
                        )
                        st.notes.forEach { n -> Text("• $n", fontSize = 11.sp, color = Color(0xFFFDE68A)) }
                    }
                }
            }
        }

        Card(colors = CardDefaults.cardColors(containerColor = SlateSurface2), modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(s.verKeyHeading, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                Text(s.verKeyDesc, fontSize = 12.sp, color = Color(0xFF94A3B8))
                Text(identity.fingerprint, fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Bold, color = Color(0xFFA7F3D0), fontSize = 13.sp)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { copyToClipboard(ctx, "Key Fingerprint", identity.fingerprint, s.copiedToast("Key")) }) {
                        Text(s.verCopyFp, fontSize = 12.sp)
                    }
                    OutlinedButton(onClick = { identity = LegalSecurity.loadOrCreateSignerIdentity(ctx, forceRegenerate = true) }) {
                        Text(s.verRotateKey, fontSize = 12.sp)
                    }
                }
            }
        }

        Card(colors = CardDefaults.cardColors(containerColor = SlateSurface2), modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(s.verLockHeading, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                Text(s.verLockDesc, fontSize = 12.sp, color = Color(0xFF94A3B8))
                OutlinedButton(onClick = { pickLockPdf.launch(arrayOf("application/pdf")) }) { Text(s.verChooseLock) }
                lockStatus?.let { Text(it, color = EmeraldAccent, fontSize = 12.sp) }
                OutlinedTextField(
                    value = lockRecPw,
                    onValueChange = { lockRecPw = it },
                    label = { Text(s.signRecPwLabel) },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { lockRecPw = LegalSecurity.generateDocumentPassword() }) { Text(s.issuePw, fontSize = 12.sp) }
                    OutlinedButton(onClick = { copyToClipboard(ctx, "Password", lockRecPw, s.copiedToast("PW")) }) { Text(s.copyPw, fontSize = 12.sp) }
                }
                OutlinedTextField(
                    value = lockOwnerPw,
                    onValueChange = { lockOwnerPw = it },
                    label = { Text(s.signOwnerPwLabel) },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                Button(
                    enabled = lockUri != null && lockRecPw.isNotBlank(),
                    onClick = { saveLocked.launch("clearpdf-protected.pdf") },
                    modifier = Modifier.fillMaxWidth(),
                ) { Text(s.verEncryptBtn) }
                SavedPdfBar(lastLockedUri)
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 5. Scan / Camera to PDF (with EXIF auto-upright + live scan thumbnail)
// ---------------------------------------------------------------------------
@Composable
private fun ScanScreen() {
    val ctx = LocalContext.current
    val s = LocalStrings.current
    val scope = rememberCoroutineScope()
    val scans = remember { mutableStateListOf<ScanPageItem>() }
    var pendingCameraUri by remember { mutableStateOf<Uri?>(null) }
    var status by remember { mutableStateOf<String?>(null) }
    var lastSavedUri by remember { mutableStateOf<Uri?>(null) }

    val takePicture = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val uri = pendingCameraUri
        if (ok && uri != null) {
            scans.add(ScanPageItem(UUID.randomUUID().toString(), uri))
            status = s.scanCaptured(scans.size)
        }
    }

    val pickImages = rememberLauncherForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { uris ->
        uris.forEach { scans.add(ScanPageItem(UUID.randomUUID().toString(), it)) }
        if (uris.isNotEmpty()) status = s.scanAddedPhotos(uris.size)
    }

    val saveScanPdf = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { outUri ->
        if (outUri == null || scans.isEmpty()) return@rememberLauncherForActivityResult
        scope.launch {
            try {
                withContext(Dispatchers.IO) { PdfEngine.buildPdfFromScans(ctx, scans.toList(), outUri) }
                lastSavedUri = outUri
                status = s.scanExported(scans.size)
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
        Text(s.scanTitle, fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text(s.scanSubtitle, color = Color(0xFF94A3B8), fontSize = 13.sp)
        Spacer(Modifier.height(10.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { launchCamera() }) { Text(s.scanTakePhoto) }
            OutlinedButton(onClick = { pickImages.launch(arrayOf("image/*")) }) { Text(s.scanGallery) }
            if (scans.isNotEmpty()) {
                Button(
                    colors = ButtonDefaults.buttonColors(containerColor = EmeraldAccent),
                    onClick = { saveScanPdf.launch("clearpdf-scan.pdf") }
                ) { Text(s.scanSavePdf(scans.size)) }
            }
        }

        status?.let {
            Spacer(Modifier.height(6.dp))
            Text(it, color = EmeraldAccent, fontSize = 13.sp)
        }
        SavedPdfBar(lastSavedUri)

        Spacer(Modifier.height(8.dp))
        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.weight(1f)) {
            itemsIndexed(scans, key = { _, item -> item.id }) { idx, scan ->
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
                            Text(s.scanPageRot(idx + 1, scan.rotation), fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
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
                                val fLabel = when (f) {
                                    ScanFilter.DOCUMENT_BW -> s.filterDocBw
                                    ScanFilter.BOOST -> s.filterBoost
                                    ScanFilter.GRAYSCALE -> s.filterGray
                                    ScanFilter.ORIGINAL -> s.filterOrig
                                }
                                FilterChip(
                                    selected = scan.filter == f,
                                    onClick = { scans[idx] = scan.copy(filter = f) },
                                    label = { Text(fLabel, fontSize = 11.sp) }
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
