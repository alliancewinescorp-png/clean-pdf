# Clean PDF (ClearPDF)

**Zero data to nobody, period. Stop uploading private PDFs to browser tools.**

Free, 100% browser-free, zero-WebView, zero-network **Windows 10 / 11 (x64)** and **Android** PDF & document studio built by **No Anchors** — for organizing, true 200-DPI pixel-burn redaction, signing, metadata removal, compression, and scanning documents completely offline.

[![Watch Clean PDF Official Overview on YouTube](assets/clean-pdf-youtube-thumbnail.png)](https://youtu.be/iPDQSztuomw)

> ▶ **[Watch the Official Overview Video on YouTube](https://youtu.be/iPDQSztuomw)**

- **Website:** https://noanchors.org/clean-pdf.html
- **More Free No Anchors Apps:** https://noanchors.org/apps.html
- **Latest Downloads (Windows `.exe` + Android `.apk`):** [GitHub Releases](https://github.com/alliancewinescorp-png/clean-pdf/releases/latest)
- **Direct Cloudflare R2 Mirror:**
  - Portable Windows Executable: `https://pub-24c46d6c9db448eeb06ad797ed36818e.r2.dev/ClearPDF.exe`
- **Cost:** `$0` forever — no subscriptions, no accounts, no ads, no cookies, no browser extensions, no telemetry, zero network access.

---

## Install via Package Manager (Windows)

### Scoop (Live Now)
```powershell
scoop bucket add noanchors https://github.com/alliancewinescorp-png/scoop-noanchors
scoop install noanchors/clean-pdf
```

### Winget (Windows Package Manager)
```powershell
winget install NoAnchors.CleanPDF
```

---

## Why Clean PDF?

Almost every "free" PDF utility or mobile document scanner uploads private tax returns, IDs, leases, and receipts to remote servers, embeds watermarks, or forces accounts and subscriptions. Even browser-based tools remain exposed to third-party browser extensions and browser telemetry.

Clean PDF eliminates the browser and the internet completely:

| Platform | Engine & UI | Network Access | Browser / WebView |
| :--- | :--- | :--- | :--- |
| **Windows (`desktop/`)** | Native Win32/Tk + local `pypdf`, `PDFium`, `Pillow` | **Zero network imports** (verified by automated AST test) | **None** |
| **Android (`android/`)** | Pure Kotlin + Jetpack Compose + native `PdfRenderer` & `PDFBox` | **No `INTERNET` permission** in `AndroidManifest.xml` (blocked by Android OS kernel) | **None** |

---

## Key Features

1. **Organize, Merge & Split** — Combine multiple PDFs, reorder pages, rotate 90°, delete unwanted pages, or extract selected pages into a clean new PDF.
2. **True 200-DPI Pixel-Burn Redact** — Draw boxes over SSNs, account numbers, or addresses. Redacted pages are flattened at high DPI with solid black burned directly into the pixels — physically destroying the underlying selectable text layer while keeping unredacted pages as crisp vectors.
3. **Sign & Fill** — Draw signatures (mouse or finger) or generate typed signatures, tap directly on the live page preview to position, stamp dates/text, and flatten directly onto any PDF page.
4. **Compress & Clean Metadata** — Inspect hidden PDF metadata (`Title`, `Author`, `Creator`, `Producer`, timestamps), strip metadata losslessly in one click, or compress bulky scanned PDFs with before/after size reporting.
5. **Scan / Photos to PDF** — Capture documents with your Android camera (auto-oriented upright via EXIF) or desktop images, apply adaptive **Document B&W** paper-whitening (removes gray shadows and sharpens ink), boost contrast, rotate, trim margins, and export clean multi-page A4 / Letter / Auto PDFs.

---

## Direct Downloads (Always Latest Release)

| File | Platform | Download |
|---|---|---|
| `ClearPDF-Windows.exe` | Windows 10 / 11 (x64 portable) | [Download Latest Windows `.exe`](https://github.com/alliancewinescorp-png/clean-pdf/releases/latest/download/ClearPDF-Windows.exe) |
| `ClearPDF-Android.apk` | Android 8.0+ (API 26+, zero `INTERNET` permission) | [Download Latest Android `.apk`](https://github.com/alliancewinescorp-png/clean-pdf/releases/latest/download/ClearPDF-Android.apk) |

Verify any downloaded file's SHA-256 in PowerShell:

```powershell
Get-FileHash "$env:USERPROFILE\Downloads\ClearPDF-Windows.exe" -Algorithm SHA256
```

---

## Verify Privacy Yourself

You never have to take our word for it:

- **Windows:**
  - Click **`● Zero-Network Proof`** inside the app for a live runtime import check.
  - Block `ClearPDF-Windows.exe` completely in Windows Defender Firewall — every tool continues working at 100%.
  - Run `pytest` inside `desktop/` to execute `test_zero_network_imports_in_app_code` and `test_true_redaction_destroys_selectable_text_and_burns_black_pixels`.
- **Android:**
  - Inspect [`android/app/src/main/AndroidManifest.xml`](android/app/src/main/AndroidManifest.xml): `android.permission.INTERNET` is intentionally absent and `android:allowBackup="false"` disables Google Cloud Backup.
  - Tap **`Zero Net`** inside the app to inspect its live `PackageManager` permissions on your phone.
  - Verify in **Android Settings → Apps → ClearPDF → Permissions** that **zero network permissions** are requested.

---

## Building From Source

### Windows Desktop (`desktop/`)
```powershell
cd desktop
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\pytest -v
.\.venv\Scripts\pyinstaller --noconfirm --clean --onefile --windowed --name ClearPDF --icon icon.ico --collect-all pypdfium2_raw --collect-all pypdfium2 main.py
```

### Android (`android/`)
Open `android/` in Android Studio and select **Build → Build Bundle(s) / APK(s) → Build APK(s)**, or run:
```bash
cd android
gradle assembleDebug
```

---

## Support & License

- Released under the [MIT License](LICENSE) — free forever, open source, no strings attached.
- Enjoying Clean PDF? Optional coffee tips support more zero-tracking freeware at [No Anchors](https://noanchors.org/clean-pdf.html) ([Buy Me a Coffee](https://buy.stripe.com/3cI9AT0Pv8gs7Sv2ai8IU00)).
