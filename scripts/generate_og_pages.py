#!/usr/bin/env python3
"""
scripts/generate_og_pages.py
Generates static Open Graph / SEO redirect stubs for every hadith in
Majma' al-Zawa'id wa Manba' al-Fawa'id, plus sitemap.xml and robots.txt.
"""

from __future__ import annotations

import html
import json
import shutil
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
HADITHS_DIR = ROOT_DIR / "data" / "hadiths"
BASE_URL = "https://maktabah-maftoohah.github.io/majma-al-zawaid-haythami"


def clean_og_pages() -> None:
    cleaned = 0
    for entry in ROOT_DIR.iterdir():
        if entry.is_dir() and entry.name.isdigit():
            shutil.rmtree(entry)
            cleaned += 1
    print(f"Cleaned {cleaned} generated hadith directories.")


def main() -> None:
    if "--clean" in sys.argv:
        clean_og_pages()
        return

    book_files = sorted(HADITHS_DIR.glob("*.json"))
    today = time.strftime("%Y-%m-%d")
    urls = [f"{BASE_URL}/", f"{BASE_URL}/flipbook.html"]
    count = 0

    for bf in book_files:
        hadiths = json.loads(bf.read_text(encoding="utf-8"))
        for h in hadiths:
            h_num = h.get("hadith_number")
            if h_num is None:
                continue
            h_str = str(h_num).strip()
            if not h_str:
                continue

            target_dir = ROOT_DIR / h_str
            target_dir.mkdir(parents=True, exist_ok=True)

            book_title = (h.get("book_title") or {}).get("en") or f"Book {h.get('book_number')}"
            chap_ar = (h.get("chapter_title") or {}).get("ar") or ""
            ar_snippet = str(h.get("arabic", "")).strip()[:150]
            takhrij_snippet = str(h.get("takhrij", "")).strip()[:140]
            title = f"Majma' al-Zawa'id #{h_str} — Maktabah Maftoohah"
            desc = f"{ar_snippet} — {takhrij_snippet}".strip(" —") if takhrij_snippet else ar_snippet
            og_url = f"{BASE_URL}/{h_str}/"
            redirect = f"../?ref={h_str}"

            page = f"""<!DOCTYPE html>
<html lang="ms">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <link rel="canonical" href="{og_url}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="Maktabah Maftoohah — Majma' al-Zawa'id">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(desc)}">
  <meta property="og:url" content="{og_url}">
  <meta property="og:image" content="{BASE_URL}/assets/og-banner.jpg">
  <meta http-equiv="refresh" content="0; url={redirect}">
</head>
<body>
  <p>{html.escape(book_title)} — {html.escape(chap_ar)} (#{html.escape(h_str)}). <a href="{redirect}">Open in Reader</a></p>
  <script>window.location.replace({json.dumps(redirect)});</script>
</body>
</html>
"""
            (target_dir / "index.html").write_text(page, encoding="utf-8", newline="\n")
            urls.append(og_url)
            count += 1

    sitemap_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for u in urls:
        sitemap_lines.append(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>")
    sitemap_lines.append("</urlset>")
    (ROOT_DIR / "sitemap.xml").write_text("\n".join(sitemap_lines) + "\n", encoding="utf-8", newline="\n")

    robots_txt = f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n"
    (ROOT_DIR / "robots.txt").write_text(robots_txt, encoding="utf-8", newline="\n")
    print(f"Generated {count} static OG pages and updated sitemap.xml / robots.txt.")


if __name__ == "__main__":
    main()
