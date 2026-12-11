# ClearPDF Desktop (Windows — 100% Browser-Free & Zero-Network)

A standalone, native Windows PDF & document studio with **zero browser, zero WebView, zero cookies, zero extensions, and zero network calls**.

## Quick Start (Zero Setup Required)

1. Open `dist\` and double-click **`ClearPDF.exe`**.
2. You can copy or move **`ClearPDF.exe`** anywhere on Windows (into `Antigravity Apps`, Desktop, or even a USB stick)—it is completely self-contained and does **not** require Python, Node.js, or any browser.

## Privacy Guarantees (Verify Yourself)

- **Zero browser / zero WebView:** Built on native Win32/Tk GUI + local `pypdf`, local `PDFium` (`pypdfium2`), and `Pillow`.
- **Zero networking libraries imported:** Our automated test (`tests/test_engine.py`) verifies that `socket`, `http`, `urllib`, `requests`, `webbrowser`, `ftplib`, and `ssl` are never imported in `clearpdf_app/`.
- **In-app audit:** Click the green **`● Zero-Network Proof`** button in the top-right corner anytime.
- **Windows Firewall test:** Create an outbound block rule for `ClearPDF.exe` in Windows Defender Firewall—every single tool continues working at 100%.

## Tools Included

1. **Organize & Merge** — Combine PDFs, reorder, rotate 90°, delete, or mark pages to extract.
2. **True Redact** — Draw boxes over sensitive text; redacted pages are rasterized at 200 DPI with solid black burned directly into the pixels (physically destroying selectable text underneath).
3. **Sign & Fill** — Draw signatures on the built-in pad or type a signature, add dates/text, drag/resize on any page, and flatten into the PDF.
4. **Compress & Clean** — Inspect hidden metadata, strip it losslessly in 1 click, or compress scanned PDFs with before/after size reporting.
5. **Scan / Photos to PDF** — Import JPG/PNG/BMP/WebP photos, apply adaptive **Document B&W** paper-whitening, rotate, trim edges, and export A4/Letter/Auto PDFs.

## Rebuilding From Source (Optional)

If you modify code inside `clearpdf_app/`:
```powershell
.\.venv\Scripts\pytest.exe -v
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean ClearPDF.spec
```
The refreshed executable will be written to `dist\ClearPDF.exe`.
