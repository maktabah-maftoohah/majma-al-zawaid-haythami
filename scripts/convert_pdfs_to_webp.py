#!/usr/bin/env python3
"""
scripts/convert_pdfs_to_webp.py
Sequentially download the 10-volume Maktabat al-Qudsi PDFs (1414 AH / 1994 CE) of
Majma' al-Zawa'id from Internet Archive into gitignored pdf/ and immediately
render compressed WebP page scans under pages/v1/ .. pages/v10/.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "pdf"
PAGES_DIR = ROOT / "pages"
DATA_DIR = ROOT / "data"

BASE_URLS = [
    "https://ia600803.us.archive.org/8/items/waq16024",
    "https://ia800803.us.archive.org/8/items/waq16024",
    "https://archive.org/download/waq16024",
]
VOL_FILES = {
    1: "01_16024_1.pdf",
    2: "02_16024_2.pdf",
    3: "03_16025_1.pdf",
    4: "04_16025_2.pdf",
    5: "05_16026_1.pdf",
    6: "06_16026_2.pdf",
    7: "07_16027_1.pdf",
    8: "08_16027_2.pdf",
    9: "09_16028_1.pdf",
    10: "10_16028_2.pdf",
}


def download_file(filename: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 100_000:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".pdf.part")
    for base in BASE_URLS:
        url = f"{base}/{filename}"
        print(f"Downloading {filename} from {base}...", flush=True)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=45) as resp, open(tmp, "wb") as out:
                downloaded = 0
                next_log = 2 * 1024 * 1024
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out.write(chunk)
                    downloaded += len(chunk)
                    if downloaded >= next_log:
                        print(f"  {filename}: {downloaded / 1048576:.1f} MB...", flush=True)
                        next_log += 2 * 1024 * 1024
            if tmp.stat().st_size > 100_000:
                tmp.replace(dest)
                print(f"  Saved {filename} ({dest.stat().st_size / 1048576:.1f} MB)", flush=True)
                return
        except Exception as exc:
            print(f"  Retry mirror for {filename} ({exc})", flush=True)
            if tmp.exists():
                tmp.unlink()
    raise RuntimeError(f"Failed to download {filename}")


def load_volume_bounds() -> dict[str, list[int]]:
    meta_path = DATA_DIR / "editions" / "turath_61_meta.json"
    if not meta_path.exists():
        return {}
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    return meta.get("indexes", {}).get("volume_bounds", {})


def render_volume(
    vol: int,
    width: int,
    quality: int,
    force: bool,
    bounds: dict[str, list[int]],
) -> dict:
    pdf_path = PDF_DIR / VOL_FILES[vol]
    out_dir = PAGES_DIR / f"v{vol}"
    out_dir.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(pdf_path)
    total_leaves = len(doc)
    t0 = time.time()
    bytes_total = 0
    converted = 0

    for leaf in range(total_leaves):
        out_path = out_dir / f"{leaf:04d}.webp"
        if out_path.exists() and not force:
            bytes_total += out_path.stat().st_size
            continue

        page = doc[leaf]
        scale = width / page.rect.width
        use_color = leaf < 4 or leaf >= total_leaves - 2
        cs = pymupdf.csRGB if use_color else pymupdf.csGRAY
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=cs, alpha=False)
        mode = "RGB" if pix.n == 3 else "L"
        img = Image.frombytes(mode, [pix.width, pix.height], pix.samples)
        img.save(out_path, format="WEBP", quality=quality, method=4)
        bytes_total += out_path.stat().st_size
        converted += 1

    doc.close()
    mb = bytes_total / (1024 * 1024)
    min_p, max_p = bounds.get(str(vol), [1, total_leaves])
    # Verified directly against rendered WebP scans (e.g. leaf 0013 == printed page 14):
    # printed_page = leaf + 1 across Maktabat al-Qudsi volumes, so page_offset = 0.
    page_offset = 0
    print(
        f"[OK] Vol. {vol:02d}: {total_leaves} leaves ({converted} rendered), "
        f"{mb:.2f} MB in {time.time() - t0:.1f}s (bounds={min_p}..{max_p}, offset={page_offset})",
        flush=True,
    )
    return {
        "volume": vol,
        "total_leaves": total_leaves,
        "min_printed_page": min_p,
        "max_printed_page": max_p,
        "page_offset": page_offset,
        "dir": f"./pages/v{vol}",
        "total_mb": round(mb, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Download and convert Majma' al-Zawa'id PDFs to WebP.")
    parser.add_argument("--width", type=int, default=780)
    parser.add_argument("--quality", type=int, default=65)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    download_file("00_16024.pdf", PDF_DIR / "00_16024.pdf")
    bounds = load_volume_bounds()
    ordered_vols: dict[str, dict] = {}

    for v in range(1, 11):
        fn = VOL_FILES[v]
        download_file(fn, PDF_DIR / fn)
        ordered_vols[str(v)] = render_volume(v, args.width, args.quality, args.force, bounds)

    total_mb = sum(v["total_mb"] for v in ordered_vols.values())
    total_leaves = sum(v["total_leaves"] for v in ordered_vols.values())
    manifest = {
        "collection": "majma-al-zawaid-haythami",
        "format": "webp",
        "width": args.width,
        "quality": args.quality,
        "default_edition": "qudsi-1994",
        "editions": [
            {
                "id": "qudsi-1994",
                "label_ms": "Edisi Cetak (Maktabat al-Qudsi 1414H / 1994M)",
                "label_en": "Print Edition (Maktabat al-Qudsi 1414 AH / 1994 CE)",
                "label_ar": "الطبعة المطبوعة (مكتبة القدسي ١٤١٤ هـ)",
                "volumes": ordered_vols,
            }
        ],
        "volumes": ordered_vols,
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "flipbook-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"[DONE] Wrote data/flipbook-manifest.json ({total_leaves} leaves, {total_mb:.2f} MB total)", flush=True)


if __name__ == "__main__":
    main()
