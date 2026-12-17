# ClearPDF Web Signer — Self-Hostable Guest Counter-Signer (MIT)

Let any client, tenant, or counterparty unlock, verify, counter-sign (with Photo ID), and return an **AES-256 Password-Secured Legal PDF** straight from their browser — **with zero app install, zero server code, and 0 bytes uploaded**.

100% cryptographically interoperable with **ClearPDF Desktop (Windows)** and **ClearPDF Android**.

## Deploy to Any HTTPS Website in 2 Minutes ($0)

1. Copy every file in this folder (`index.html`, `config.js`, `app.bundle.js`, `pdf.worker.min.mjs`) to a subfolder on your web host — e.g., `https://yourdomain.com/sign/`.
   - Works on **Cloudflare Pages, GitHub Pages, Netlify, Vercel, WordPress (`public_html/sign/`), cPanel, AWS S3**, or an internal company HTTPS server.
2. *(Optional)* Edit `config.js` to set your firm name, default language (`"en"` or `"es"`), accent color, and back link:
   ```js
   window.CLEARPDF_SIGNER_CONFIG = {
     brandName: "Barragán Abogados — Firma Segura",
     defaultLanguage: "es",
     accentColor: "#10b981",
     backUrl: "",
   };
   ```
3. Share your link with clients alongside your password-protected PDF (e.g., `https://yourdomain.com/sign/?lang=es`).

## Security & Privacy Architecture

- **Zero backend / Zero uploads:** Ships with a strict Content Security Policy (`connect-src 'self' blob: data:`) and locally bundled libraries (no external CDNs).
- **Web Crypto ECDSA P-256 (`SHA256withECDSA` DER):** Generates a local browser signing keypair and signs per-page SHA-256 hashes identically to ClearPDF Desktop and Android.
- **AES-256 PDF Encryption:** Re-encrypts the counter-signed PDF with the recipient's newly issued Return Password + permissions lock before downloading locally.
- **HTTPS Required:** Modern browsers require `https://` (or `http://localhost`) for `window.crypto.subtle`.
