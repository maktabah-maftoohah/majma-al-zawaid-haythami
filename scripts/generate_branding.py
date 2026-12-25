#!/usr/bin/env python3
"""
scripts/generate_branding.py
Generates valid Maktabah Maftoohah visual identity assets for
Majma' al-Zawa'id wa Manba' al-Fawa'id.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

EMERALD = (6, 78, 59)
GOLD = (217, 119, 6)
CREAM = (254, 243, 199)
MINT = (167, 243, 208)


def write_utf8(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_svg(w: int, h: int, label: str, ar: str) -> str:
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n'
        f'  <rect width="{w}" height="{h}" fill="#064e3b"/>\n'
        f'  <rect x="12" y="12" width="{w - 24}" height="{h - 24}" fill="none" stroke="#d97706" stroke-width="3" rx="16"/>\n'
        f'  <text x="50%" y="44%" dominant-baseline="middle" text-anchor="middle" '
        f'fill="#fef3c7" font-family="sans-serif" font-weight="700" font-size="{max(20, h // 9)}">{label}</text>\n'
        f'  <text x="50%" y="66%" dominant-baseline="middle" text-anchor="middle" '
        f'fill="#a7f3d0" font-family="serif" font-size="{max(22, h // 8)}" dir="rtl">{ar}</text>\n'
        f'</svg>\n'
    )


def render_raster(w: int, h: int, title: str, subtitle: str, out_path: Path, fmt: str = "PNG") -> None:
    img = Image.new("RGB", (w, h), EMERALD)
    draw = ImageDraw.Draw(img)
    pad = max(8, min(w, h) // 24)
    draw.rectangle([pad, pad, w - pad, h - pad], outline=GOLD, width=max(2, pad // 4))
    font_lg = ImageFont.load_default(size=max(18, h // 9))
    font_sm = ImageFont.load_default(size=max(14, h // 14))
    draw.text((w // 2, int(h * 0.43)), title, fill=CREAM, font=font_lg, anchor="mm")
    draw.text((w // 2, int(h * 0.62)), subtitle, fill=MINT, font=font_sm, anchor="mm")
    img.save(out_path, format=fmt, quality=90)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    logo_mark_svg = build_svg(512, 512, "MM", "مجمع الزوائد")
    logo_svg = build_svg(800, 200, "Maktabah Maftoohah", "مجمع الزوائد ومنبع الفوائد")
    banner_svg = build_svg(1200, 630, "Majma' al-Zawa'id", "مجمع الزوائد ومنبع الفوائد للحافظ الهيثمي")

    write_utf8(ASSETS / "logo-mark.svg", logo_mark_svg)
    write_utf8(ASSETS / "logo.svg", logo_svg)
    write_utf8(ASSETS / "site-banner.svg", banner_svg)
    write_utf8(ASSETS / "og-banner.svg", banner_svg)
    write_utf8(ROOT / "icon.svg", logo_mark_svg)

    render_raster(512, 512, "MM", "Majma' al-Zawa'id", ASSETS / "logo-mark.png", "PNG")
    render_raster(512, 512, "MM", "Majma' al-Zawa'id", ASSETS / "github-avatar.png", "PNG")
    render_raster(512, 512, "MM", "Majma' al-Zawa'id", ASSETS / "avatar.png", "PNG")
    render_raster(192, 192, "MM", "Majma' al-Zawa'id", ASSETS / "icon-192.png", "PNG")
    render_raster(512, 512, "MM", "Majma' al-Zawa'id", ASSETS / "icon-512.png", "PNG")
    render_raster(800, 200, "Maktabah Maftoohah", "Majma' al-Zawa'id (Al-Haythami)", ASSETS / "logo.png", "PNG")
    render_raster(1280, 640, "Majma' al-Zawa'id", "Maktabah Maftoohah Digital Library", ASSETS / "site-banner.png", "PNG")
    render_raster(1200, 630, "Majma' al-Zawa'id", "Al-Hafiz Nur ad-Din al-Haythami (18,689+ Hadiths)", ASSETS / "og-banner.jpg", "JPEG")

    print("Branding assets generated successfully.")


if __name__ == "__main__":
    main()
