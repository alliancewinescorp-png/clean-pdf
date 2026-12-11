# ClearPDF Privacy Policy & Zero-Data Guarantee

**Short version:** ClearPDF collects, transmits, stores, sells, or shares **zero data**. Not analytics, not crash logs, not filenames, not document contents, not IP addresses—nothing.

## Technical Enforcement

1. **No Backend Servers:** ClearPDF has no servers, databases, API endpoints, or user accounts.
2. **No Browser / No WebView:** Neither the Windows desktop app nor the Android app uses Chrome, Edge, Safari, or WebView—eliminating exposure to browser cookies, browsing history, and third-party browser extensions.
3. **Windows Desktop (`desktop/`):**
   - Imports zero networking libraries (`socket`, `http`, `urllib`, `requests`, `webbrowser`, `ftplib`, `ssl`).
   - Enforced on every build via automated AST unit tests in `desktop/tests/test_engine.py`.
4. **Android (`android/`):**
   - `android.permission.INTERNET` and `android.permission.ACCESS_NETWORK_STATE` are intentionally omitted from `AndroidManifest.xml`, so the Android OS kernel physically forbids network sockets.
   - `android:allowBackup="false"` and `data_extraction_rules.xml` prevent Android from uploading temporary files to Google Cloud Backup.
   - Uses Android's Storage Access Framework (SAF), granting access only to the specific files the user explicitly selects.
   - Temporary cache files used during rendering or camera capture are deleted immediately after processing.
5. **Reproducible Builds:** Official release binaries are compiled directly from this public source code via GitHub Actions so anyone can verify the code matches the executable.
