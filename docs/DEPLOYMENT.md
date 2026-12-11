# DreamHost Shared Hosting Deployment Guide

## 1. Domain & WordPress Setup (DreamHost Panel)
1. Add your `.in` domain in DreamHost Panel → **Websites → Manage Websites**.
2. Enable **HTTPS (Let's Encrypt)** and force HTTPS redirects.
3. Set **PHP Version** to **PHP 8.2** or **PHP 8.3** (recommended by WordPress).
4. Install WordPress via DreamHost One-Click Installer (or manual upload).
5. Verify `wp-config.php` has `define( 'WP_DEBUG', false );` in production.

## 2. Install Custom Theme & Core Plugin
1. On your Windows PC, run `.\scripts\build-wp-zips.ps1`.
2. In WordPress Admin → **Appearance → Themes → Add New → Upload Theme**, upload `dist/fifth-view-theme.zip` and activate **The Fifth View**.
3. In WordPress Admin → **Plugins → Add New → Upload Plugin**, upload `dist/fifth-view-core.zip` and activate **The Fifth View Core**.

## 3. Permalinks & Categories
1. Go to **Settings → Permalinks** → select **Custom Structure** and set `/analysis/%postname%/`. Save twice.
2. Create initial editorial categories under **Posts → Categories**:
   - Politics and Governance
   - Economics
   - Law and Rights
   - Society
   - Foreign Affairs
   - Science and Development

## 4. Recommended Minimal Plugin Stack (All Free Tiers)
1. **Rank Math SEO (Free):**
   - Enable XML Sitemaps (include Posts & Categories; exclude empty archives, search pages, date archives).
   - Enable `Article` Schema and `BreadcrumbList`.
   - Disable unused modules (e.g., 404 Monitor if unnecessary) to keep editor INP < 200ms.
2. **WP Super Cache:**
   - Enable Simple Caching.
   - **CRITICAL:** Under **Advanced → Accepted Filenames & Rejected URIs**, add `/wp-json/` so REST API requests from the Studio are never cached.
3. **UpdraftPlus (Free):**
   - Schedule automated daily/weekly database + `wp-content` backups to off-host storage (Google Drive or S3).
4. **Login Security (Limit Login Attempts Reloaded or Wordfence Login Security):**
   - Enable 2FA for the Administrator account and disable XML-RPC.

## 5. Create Least-Privilege Studio Integration Account
1. In WordPress Admin → **Users → Add New**, create user `fv_importer` with role **Fifth View Studio Importer** (`fv_importer`). This role can create/edit drafts but **cannot publish**.
2. Edit `fv_importer` profile → **Application Passwords** → enter `Fifth View Studio` → click **Add New Application Password**.
3. Copy the password into your local `.env` (`WP_API_USER=fv_importer`, `WP_APP_PASSWORD=...`, `WP_SITE_URL=https://yourdomain.in`).

## 6. Create Required Public Trust Pages
Create standard WordPress Pages with these exact slugs (linked from the theme footer):
- `/about/`
- `/editorial-methodology/`
- `/ai-disclosure/`
- `/corrections-policy/`
- `/privacy-policy/`
- `/terms-of-use/`
- `/contact/`

## 7. Advertising Infrastructure (Post-Approval)
- Keep **Settings → Fifth View Ads → Global Enable** unchecked until your initial 20–40 articles are published and AdSense (or Media.net) approves your domain.
- Once approved, paste your `ads.txt` line and ad unit snippets into **Settings → Fifth View Ads** and check **Global Enable**.
