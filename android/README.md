# ClearPDF Android (Pure Native Kotlin — Zero WebView · Zero Internet Permission)

A **100% browser-free, zero-WebView, zero-network** native Android PDF & document utility written in Kotlin + Jetpack Compose.

## Privacy Architecture (OS-Enforced)

- **NO `android.permission.INTERNET`** — Intentionally omitted from `AndroidManifest.xml`. Android's Linux kernel physically blocks the app from sending or receiving any data over Wi-Fi or cellular.
- **NO WebView / NO Browser** — Pure Jetpack Compose UI + Android's built-in `PdfRenderer` + local open-source `pdfbox-android`. No cookies, no browser extensions, no telemetry SDKs, no Google Play Services.
- **NO Cloud Backup** — `android:allowBackup="false"` and `data_extraction_rules.xml` exclude all app files from Google Cloud Backup.
- **Minimal File Access** — Uses Android's Storage Access Framework (SAF), so the app can only read the exact PDFs or photos you explicitly select.
- **In-app audit:** Tap **`Zero Net`** in the top-right bar to inspect the app's live `PackageManager` permission list on your phone.

## Tools Included

1. **Organize** — Merge multiple PDFs, reorder, rotate 90°, delete, or extract selected pages + strip metadata.
2. **Redact** — Finger-drag redaction boxes; redacted pages are flattened via `PdfRenderer` with solid black pixels burned permanently over sensitive text.
3. **Sign** — Finger-draw signature pad + date/text placement flattened directly onto any page.
4. **Clean** — Inspect hidden PDF metadata, strip it losslessly, or compress large PDFs.
5. **Scan** — Capture directly with your Android camera (or gallery) + adaptive **Document B&W** whitening filter -> multi-page A4 PDF.

## How to Build the `.apk` (2 Free Ways)

### Option A: Automatic Free Build via GitHub Actions (No Android Studio Needed)
1. Push the `clearpdf-android` folder to a free GitHub repository (private or public).
2. Open the **Actions** tab -> click **Build ClearPDF Android APK** -> **Run workflow**.
3. The workflow automatically verifies that `AndroidManifest.xml` has zero `INTERNET` permission and outputs **`ClearPDF-Android-APK`** (`app-debug.apk`).
4. Download `app-debug.apk` to your Android phone and tap it to install.

### Option B: Local Build in Android Studio (Windows / Mac / Linux)
1. Install **Android Studio** (free) — your PC already has OpenJDK 21 installed.
2. Open the `clearpdf-android` folder in Android Studio and wait for Gradle sync.
3. Click **Build -> Build Bundle(s) / APK(s) -> Build APK(s)**.
4. Copy `app/build/outputs/apk/debug/app-debug.apk` to your Android phone (or connect via USB and click **Run**).

## Verifying on Your Android Phone After Installing
Go to **Android Settings -> Apps -> ClearPDF -> Permissions** (and **Mobile data & Wi-Fi**): you will see **zero network permissions requested**.
