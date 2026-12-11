# Architectural Decisions

1. **Native WordPress `post` + `revisions_enabled` Meta + `post_content` Fallback:** Preserves Rank Math SEO, native revisions, WordPress search, and zero plugin lock-in. URLs use `/analysis/%postname%/`.
2. **Custom Classic/Hybrid Theme (`fifth-view`):** Clean PHP templates + `theme.json` + minimal vanilla JS for instant perspective switching and Core Web Vitals on DreamHost shared hosting.
3. **Hybrid Research Provider:** `openrouter:web_search` for discovery paired with an SSRF-hardened local Python fetcher (`httpx` + `trafilatura` + `pymupdf`/`pdfplumber`) so raw text and PDF page numbers are stored in SQLite for deterministic quotation and math checks.
4. **Ad Infrastructure Without Active Network Connection:** `class-ads-manager.php` implements global kill-switch (off by default), per-article `fv_ads_disabled`, responsive containers with reserved heights, and `ads.txt` support—ready for AdSense without triggering IVT on perspective switches.
