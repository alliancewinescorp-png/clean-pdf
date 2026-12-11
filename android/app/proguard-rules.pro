# Keep PDFBox font/resource mappings intact during release shrinking
-keep class com.tom_roush.pdfbox.** { *; }
-dontwarn com.tom_roush.pdfbox.**
