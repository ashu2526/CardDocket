"""Stands in for the cryptography library, which has no Android build. pdfminer uses it only to unlock PDFs with AES,
so the few names it needs are here and Android's own AES does the work."""
