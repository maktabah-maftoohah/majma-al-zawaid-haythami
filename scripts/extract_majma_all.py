#!/usr/bin/env python3
"""
scripts/extract_majma_all.py
Deterministic ETL pipeline for Majma' al-Zawa'id wa Manba' al-Fawa'id
(مجمع الزوائد ومنبع الفوائد للحافظ نور الدين الهيثمي).

Primary Source:
  OpenITI / Shamela Maktabat al-Qudsi edition (Cairo, 1414 AH / 1994 CE,
  ed. Husam ad-Din al-Qudsi), 10 volumes, 3,485 pages:
  - Full text: OpenITI/0825AH `0807NurDinHaythami.MajmacZawaid.Shamela0000061-ara1`
  - Structural/Volume index: Turath Book ID 61 (`turath_61_meta.json`)

Invariant:
  Zero text generation or fabrication. Preserves verbatim Arabic matn, isnad,
  and al-Haythami's takhrij/gradings; strips only OpenITI markup (`# `, `~~`,
  `msNNNN`, `PageVNNPNNN`, `### |`). Strictly UTF-8 without BOM.
"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
EDITIONS_DIR = DATA_DIR / "editions"
HADITHS_DIR = DATA_DIR / "hadiths"
CHAPTERS_DIR = DATA_DIR / "chapters"

OPENITI_RAW_URL = (
    "https://raw.githubusercontent.com/OpenITI/0825AH/master/data/"
    "0807NurDinHaythami/0807NurDinHaythami.MajmacZawaid/"
    "0807NurDinHaythami.MajmacZawaid.Shamela0000061-ara1"
)
TURATH_META_URL = "https://api.turath.io/book?id=61&ver=3&include=indexes"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

BOOK_TITLES_I18N: dict[int, tuple[str, str]] = {
    0: ("Mukadimah Pengarang (Khutbah al-Kitab)", "Author's Introduction (Khutbah al-Kitab)"),
    1: ("Kitab Iman", "Book of Faith"),
    2: ("Kitab Ilmu", "Book of Knowledge"),
    3: ("Kitab Taharah (Bersuci)", "Book of Purification"),
    4: ("Kitab Solat", "Book of Prayer"),
    5: ("Kitab Jenazah", "Book of Funerals"),
    6: ("Kitab Zakat", "Book of Zakat (Almsgiving)"),
    7: ("Kitab Puasa", "Book of Fasting"),
    8: ("Kitab الحج — Kitab Haji", "Book of Pilgrimage (Hajj)"),
    9: ("Kitab Korban", "Book of Sacrifices"),
    10: ("Kitab Buruan & Sembelihan", "Book of Hunting & Slaughtering"),
    11: ("Kitab Jual Beli (Muamalat)", "Book of Commercial Transactions"),
    12: ("Kitab Sumpah & Nazar", "Book of Oaths & Vows"),
    13: ("Kitab Kehakiman & Hukum", "Book of Judgments"),
    14: ("Kitab Wasiat", "Book of Wills & Bequests"),
    15: ("Kitab Faraid (Pusaka)", "Book of Inheritance"),
    16: ("Kitab Pembebasan Hamba", "Book of Manumission"),
    17: ("Kitab Nikah", "Book of Marriage"),
    18: ("Kitab Talak", "Book of Divorce"),
    19: ("Kitab Makanan", "Book of Foods"),
    20: ("Kitab Minuman", "Book of Drinks"),
    21: ("Kitab Perubatan", "Book of Medicine"),
    22: ("Kitab Pakaian & Perhiasan", "Book of Dress & Adornment"),
    23: ("Kitab Khilafah & Pemerintahan", "Book of Caliphate & Governance"),
    24: ("Kitab Jihad", "Book of Jihad"),
    25: ("Kitab Peperangan & Sirah Nabawiyyah", "Book of Expeditions & Sirah"),
    26: ("Kitab Memerangi Pemberontak", "Book of Fighting Rebels"),
    27: ("Kitab Hudud & Diyat", "Book of Prescribed Punishments & Blood-Money"),
    28: ("Kitab Diyat (Pampasan)", "Book of Blood-Money (Diyat)"),
    29: ("Kitab Tafsir Al-Quran", "Book of Quranic Exegesis (Tafsir)"),
    30: ("Kitab Ta'bir Mimpi", "Book of Dream Interpretation"),
    31: ("Kitab Qadar (Takdir)", "Book of Divine Decree (Qadar)"),
    32: ("Kitab Fitnah Akhir Zaman", "Book of Tribulations (Fitan)"),
    33: ("Kitab Adab & Akhlak", "Book of Manners & Etiquette"),
    34: ("Kitab Kebaikan & Silaturahim", "Book of Righteousness & Kinship"),
    35: ("Kitab Kisah Para Nabi", "Book of the Prophets"),
    36: ("Kitab Tanda-Tanda Kenabian", "Book of Signs of Prophethood"),
    37: ("Kitab Keutamaan & Manaqib Sahabat", "Book of Virtues (Manaqib)"),
    38: ("Kitab Zikir-Zikir", "Book of Remembrances (Adhkar)"),
    39: ("Kitab Doa-Doa", "Book of Supplications (Ad'iyah)"),
    40: ("Kitab Taubat", "Book of Repentance"),
    41: ("Kitab Zuhud & Kelembutan Hati", "Book of Asceticism (Zuhd)"),
    42: ("Kitab Hari Kebangkitan", "Book of Resurrection"),
    43: ("Kitab Sifat Neraka", "Book of Description of Hellfire"),
    44: ("Kitab Ahli Syurga", "Book of the People of Paradise"),
}
BOOK_TITLES_I18N[8] = ("Kitab Haji", "Book of Pilgrimage (Hajj)")

# Known printed-edition number typos in Maktabat al-Qudsi / Shamela #61
PRINTED_TYPO_MAP = {
    18844: 18244,
    18855: 18455,
    18847: 18747,
}

# Canonical 44 Kitab Arabic headings in exact order (book 1..44)
KITAB_AR_TITLES = [
    "كتاب الإيمان",
    "كتاب العلم",
    "كتاب الطهارة",
    "كتاب الصلاة",
    "كتاب الجنائز",
    "كتاب الزكاة",
    "كتاب الصيام",
    "كتاب الحج",
    "كتاب الأضاحي",
    "كتاب الصيد والذبائح",
    "كتاب البيوع",
    "كتاب الأيمان والنذور",
    "كتاب الأحكام",
    "كتاب الوصايا",
    "كتاب الفرائض",
    "كتاب العتق",
    "كتاب النكاح",
    "كتاب الطلاق",
    "كتاب الأطعمة",
    "كتاب الأشربة",
    "كتاب الطب",
    "كتاب اللباس",
    "كتاب الخلافة",
    "كتاب الجهاد",
    "كتاب المغازي والسير",
    "كتاب قتال أهل البغي",
    "كتاب الحدود والديات",
    "كتاب الديات",
    "كتاب التفسير",
    "كتاب التعبير",
    "كتاب القدر",
    "كتاب الفتن",
    "كتاب الأدب",
    "كتاب البر والصلة",
    "كتاب فيه ذكر الأنبياء",
    "كتاب علامات النبوة",
    "كتاب المناقب",
    "كتاب الأذكار",
    "كتاب الأدعية",
    "كتاب التوبة",
    "كتاب الزهد",
    "كتاب البعث",
    "كتاب صفة النار",
    "كتاب أهل الجنة",
]

TASHKEEL_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED]")
PAGE_TAG_RE = re.compile(r"PageV(\d+)P(\d+)")
MS_TAG_RE = re.compile(r"\bms\d{4}\b")
HADITH_TAG_RE = re.compile(r"^### \|\s*(\d+)\s*-\s*$")
HEADING_TAG_RE = re.compile(r"^### \|\s*(.+)$")


def strip_diacritics(s: str) -> str:
    return TASHKEEL_RE.sub("", s)


def write_utf8_json(path: Path, data: Any, indent: int | None = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.write("\n")


def ensure_sources() -> tuple[Path, dict[str, Any]]:
    EDITIONS_DIR.mkdir(parents=True, exist_ok=True)
    txt_path = EDITIONS_DIR / "Shamela0000061-ara1.txt"
    yml_path = EDITIONS_DIR / "Shamela0000061-ara1.yml"
    meta_path = EDITIONS_DIR / "turath_61_meta.json"

    if not txt_path.exists():
        print("Downloading OpenITI Shamela0000061-ara1...")
        urllib.request.urlretrieve(OPENITI_RAW_URL, txt_path)
    if not yml_path.exists():
        urllib.request.urlretrieve(OPENITI_RAW_URL + ".yml", yml_path)
    if not meta_path.exists():
        req = urllib.request.Request(TURATH_META_URL, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=30) as resp:
            meta = json.loads(resp.read().decode("utf-8"))
        write_utf8_json(meta_path, meta)
    else:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    return txt_path, meta


def build_turath_page_lookup(meta: dict[str, Any]) -> dict[int, tuple[int, int]]:
    """Invert Turath print_pg_to_pg into page_id -> (vol, printed_page)."""
    lookup: dict[int, tuple[int, int]] = {}
    p_map = meta.get("indexes", {}).get("print_pg_to_pg", {})
    for key, pg_id in p_map.items():
        parts = str(key).split(",")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            lookup[int(pg_id)] = (int(parts[0]), int(parts[1]))
    return lookup


def clean_openiti_line(line: str) -> str:
    txt = PAGE_TAG_RE.sub("", line)
    txt = MS_TAG_RE.sub("", txt)
    txt = re.sub(r"\s{2,}", " ", txt)
    return txt.strip()


def extract_takhrij(paragraphs: list[str]) -> str:
    parts: list[str] = []
    for p in paragraphs:
        s = p.strip()
        if s.startswith(("رواه", "رواها", "قلت:", "رَوَاهُ", "رَوَاهَا", "قُلْتُ:")):
            parts.append(s)
    return "\n".join(parts).strip()


def match_kitab_heading(heading_text: str, next_expected_book: int) -> int | None:
    if next_expected_book > 44:
        return None
    expected_title = KITAB_AR_TITLES[next_expected_book - 1]
    clean = heading_text.strip("[](). \t")
    if clean == expected_title or clean.startswith(expected_title):
        return next_expected_book
    return None


def parse_openiti_file(
    txt_path: Path,
    pg_lookup: dict[int, tuple[int, int]],
) -> tuple[list[dict[str, Any]], list[str]]:
    lines = txt_path.read_text(encoding="utf-8").splitlines()
    # Skip OpenITI header
    start_idx = 0
    for i, ln in enumerate(lines):
        if ln.strip() == "#META#Header#End#":
            start_idx = i + 1
            break

    hadiths: list[dict[str, Any]] = []
    intro_paragraphs: list[str] = []
    in_book_counter: dict[int, int] = {}

    current_book = 0
    next_expected_book = 1
    current_chapter = "خطبة الكتاب"
    last_num = 0
    seen_nums: set[int] = set()
    page_counter = 0
    current_vol = 1
    current_printed_pg = 7

    active: dict[str, Any] | None = None
    active_para: str = ""

    def flush_active_para() -> None:
        nonlocal active_para
        if active_para.strip():
            if active is not None:
                active["paragraphs"].append(active_para.strip())
            elif current_book == 0 and page_counter >= 2:
                intro_paragraphs.append(active_para.strip())
        active_para = ""

    def flush_active_hadith() -> None:
        nonlocal active
        flush_active_para()
        if active is None:
            return
        b_num = active["book_number"]
        in_book_counter[b_num] = in_book_counter.get(b_num, 0) + 1
        paras = active["paragraphs"]
        arabic = "\n".join(paras).strip()
        if not arabic:
            active = None
            return
        takhrij_ar = extract_takhrij(paras)
        ar_book = "خطبة الكتاب" if b_num == 0 else KITAB_AR_TITLES[b_num - 1]
        ms_book, en_book = BOOK_TITLES_I18N.get(b_num, (ar_book, ar_book))
        h_num = active["hadith_number"]

        rec: dict[str, Any] = {
            "collection_id": "majma-al-zawaid-haythami",
            "hadith_number": h_num,
            "in_book_number": in_book_counter[b_num],
            "book_number": b_num,
            "book_title": {"ar": ar_book, "ms": ms_book, "en": en_book},
            "chapter_title": {
                "ar": active["chapter_ar"],
                "ms": active["chapter_ar"],
                "en": active["chapter_ar"],
            },
            "arabic": arabic,
            "takhrij": takhrij_ar,
            "volume": active["volume"],
            "page": active["page"],
            "gradings": (
                [
                    {
                        "scholar": "Al-Hafiz Nur ad-Din al-Haythami",
                        "grade": takhrij_ar,
                        "grade_ar": takhrij_ar,
                    }
                ]
                if takhrij_ar
                else []
            ),
            "numbering": {"universal": h_num, "qudsi": h_num},
        }
        if active.get("printed_number") and active["printed_number"] != h_num:
            rec["numbering"]["printed_edition"] = active["printed_number"]
        hadiths.append(rec)
        active = None

    for raw in lines[start_idx:]:
        # Check for PageV tag anywhere on the line
        pm = PAGE_TAG_RE.search(raw)
        if pm:
            v_num, p_num = int(pm.group(1)), int(pm.group(2))
            if v_num > 0 and p_num > 0:
                current_vol, current_printed_pg = v_num, p_num
            elif page_counter in pg_lookup:
                current_vol, current_printed_pg = pg_lookup[page_counter]
            page_counter += 1
            if raw.strip().startswith("# PageV"):
                continue

        stripped = raw.strip()
        if not stripped:
            continue

        # Check for ### | <num> - (strip OpenITI msNNNN milestone markers first)
        stripped_no_ms = re.sub(r"\s{2,}", " ", MS_TAG_RE.sub("", stripped)).strip()
        hm = HADITH_TAG_RE.match(stripped_no_ms)
        if hm:
            raw_num = int(hm.group(1))
            norm_num = PRINTED_TYPO_MAP.get(raw_num, raw_num)
            is_near = (last_num == 0 and norm_num == 1) or (
                norm_num not in seen_nums and abs(norm_num - last_num) <= 50
            )
            if current_book >= 1 and is_near:
                flush_active_hadith()
                active = {
                    "hadith_number": norm_num,
                    "printed_number": raw_num,
                    "book_number": current_book,
                    "chapter_ar": current_chapter,
                    "volume": current_vol,
                    "page": current_printed_pg,
                    "paragraphs": [],
                }
                seen_nums.add(norm_num)
                if norm_num > last_num:
                    last_num = norm_num
            continue

        # Check for ### | <heading>
        head_m = HEADING_TAG_RE.match(stripped)
        if head_m:
            h_txt = clean_openiti_line(head_m.group(1)).strip("[] \t")
            if not h_txt or h_txt == "....." or h_txt.startswith("1 - 1 -"):
                continue
            if h_txt == "خاتمة الكتاب":
                flush_active_hadith()
                break
            matched_book = match_kitab_heading(h_txt, next_expected_book)
            if matched_book is not None:
                flush_active_hadith()
                current_book = matched_book
                next_expected_book = matched_book + 1
                current_chapter = KITAB_AR_TITLES[matched_book - 1]
            elif not re.match(r"^\d+\s*-\s*\d*\s*-?$", h_txt):
                current_chapter = h_txt
            continue

        # Normal paragraph / continuation lines
        if stripped.startswith("# "):
            flush_active_para()
            cleaned = clean_openiti_line(stripped[2:])
            # Skip standalone repeated Kitab title line right after ### | [كتاب ...]
            if cleaned.rstrip(".") == current_chapter and len(cleaned) < 60:
                continue
            active_para = cleaned
        elif stripped.startswith("~~"):
            cleaned = clean_openiti_line(stripped[2:])
            if cleaned:
                active_para = f"{active_para} {cleaned}".strip() if active_para else cleaned
        else:
            cleaned = clean_openiti_line(stripped)
            if cleaned:
                active_para = f"{active_para} {cleaned}".strip() if active_para else cleaned

    flush_active_hadith()
    return hadiths, intro_paragraphs


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    HADITHS_DIR.mkdir(parents=True, exist_ok=True)
    CHAPTERS_DIR.mkdir(parents=True, exist_ok=True)

    txt_path, meta = ensure_sources()
    pg_lookup = build_turath_page_lookup(meta)
    print(f"Loaded Turath page lookup ({len(pg_lookup)} pages). Parsing OpenITI text...")

    hadiths, intro_paragraphs = parse_openiti_file(txt_path, pg_lookup)
    print(f"Parsed {len(hadiths)} hadiths across 44 books (max={hadiths[-1]['hadith_number']}).")

    ms0, en0 = BOOK_TITLES_I18N[0]
    intro_record = {
        "collection_id": "majma-al-zawaid-haythami",
        "hadith_number": 0,
        "in_book_number": 1,
        "book_number": 0,
        "book_title": {"ar": "خطبة الكتاب", "ms": ms0, "en": en0},
        "chapter_title": {"ar": "خطبة الكتاب", "ms": ms0, "en": en0},
        "arabic": "\n".join(intro_paragraphs).strip(),
        "takhrij": "",
        "volume": 1,
        "page": 7,
        "gradings": [],
        "numbering": {"universal": 0, "qudsi": 0},
    }

    by_book: dict[int, list[dict[str, Any]]] = {idx: [] for idx in range(45)}
    by_book[0].append(intro_record)
    for h in hadiths:
        by_book[h["book_number"]].append(h)

    books_summary: list[dict[str, Any]] = []
    search_index: list[dict[str, Any]] = []
    qudsi_to_book: dict[str, int] = {}

    for b_num in range(45):
        items = by_book[b_num]
        ar_title = "خطبة الكتاب" if b_num == 0 else KITAB_AR_TITLES[b_num - 1]
        ms_title, en_title = BOOK_TITLES_I18N[b_num]

        chapters_map: dict[str, dict[str, Any]] = {}
        chapter_order: list[str] = []
        for item in items:
            c_ar = item["chapter_title"]["ar"]
            if c_ar not in chapters_map:
                chapter_order.append(c_ar)
                chapters_map[c_ar] = {
                    "chapter_number": len(chapter_order),
                    "title_ar": c_ar,
                    "hadith_count": 0,
                    "first_hadith": item["hadith_number"],
                    "last_hadith": item["hadith_number"],
                }
            chapters_map[c_ar]["hadith_count"] += 1
            chapters_map[c_ar]["last_hadith"] = item["hadith_number"]

            search_index.append({
                "hadith_number": item["hadith_number"],
                "book_number": b_num,
                "volume": item["volume"],
                "page": item["page"],
                "book_title_ar": ar_title,
                "chapter_ar": c_ar,
                "arabic_preview": item["arabic"][:240],
                "arabic_plain": strip_diacritics(item["arabic"][:260]),
                "takhrij_preview": item["takhrij"][:140],
            })
            qudsi_to_book[str(item["hadith_number"])] = b_num

        write_utf8_json(HADITHS_DIR / f"{b_num:02d}.json", items)
        write_utf8_json(CHAPTERS_DIR / f"{b_num:02d}.json", [chapters_map[k] for k in chapter_order])

        first_item = items[0] if items else {}
        books_summary.append({
            "book_number": b_num,
            "title": {"ar": ar_title, "ms": ms_title, "en": en_title},
            "volume_start": first_item.get("volume", 1),
            "page_start": first_item.get("page", 7),
            "chapter_count": len(chapter_order),
            "hadith_count": len(items),
        })

    write_utf8_json(DATA_DIR / "books.json", books_summary)
    write_utf8_json(DATA_DIR / "search-index.json", search_index, indent=None)
    write_utf8_json(
        DATA_DIR / "numbering_index.json",
        {"default_numbering": "qudsi", "qudsi_to_book": qudsi_to_book},
        indent=None,
    )

    total_items = sum(len(v) for v in by_book.values())
    collection = {
        "collection": "majma-al-zawaid-haythami",
        "title": "Maktabah Maftoohah — Majma' al-Zawa'id (Al-Haythami)",
        "title_ar": "مجمع الزوائد ومنبع الفوائد للحافظ الهيثمي",
        "author": "Al-Hafiz Nur ad-Din 'Ali ibn Abi Bakr al-Haythami (735–807 AH)",
        "edition": "Maktabat al-Qudsi, Cairo (1414 AH / 1994 CE), ed. Husam ad-Din al-Qudsi",
        "volumes": 10,
        "total_books": 45,
        "total_hadiths": total_items,
        "numbered_hadiths": len(hadiths),
        "source": "OpenITI Shamela0000061-ara1 & Turath Book ID 61",
    }
    write_utf8_json(DATA_DIR / "collection.json", collection)

    manifest = {
        "collection_id": "majma-al-zawaid-haythami",
        "edition": "Maktabat al-Qudsi, Cairo (1414 AH / 1994 CE)",
        "editor": "Husam ad-Din al-Qudsi",
        "source_openiti": OPENITI_RAW_URL,
        "source_turath": "https://turath.io/book/61",
        "volumes": 10,
        "pages": 3485,
        "total_books": 45,
        "numbered_hadiths": len(hadiths),
    }
    write_utf8_json(EDITIONS_DIR / "manifest.json", manifest)
    print(f"Complete! Wrote 45 books, {total_items} items ({len(hadiths)} numbered hadiths).")


if __name__ == "__main__":
    main()
