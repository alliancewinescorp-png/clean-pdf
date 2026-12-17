/**
 * ClearPDF Web Signer — White-Label Site Configuration
 *
 * Anyone hosting this folder on their own HTTPS website can customize
 * their branding, default language ("en" or "es"), and accent color below.
 * Zero backend, zero API keys, and zero server uploads required.
 */
window.CLEARPDF_SIGNER_CONFIG = {
  brandName: "ClearPDF Web Signer",
  subtitle: "", // Leave blank to use the default localized subtitle
  defaultLanguage: "en", // "en" or "es" (visitors can also use ?lang=es or click EN/ES)
  accentColor: "#10b981", // Any CSS hex color
  backUrl: "../clean-pdf.html", // Set to "" to hide the back link on standalone sites
  backLabel: "", // Leave blank for localized default
};
