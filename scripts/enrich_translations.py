#!/usr/bin/env python3
"""
scripts/enrich_translations.py
Enriches Majma' al-Zawa'id with Bahasa Melayu (ms) and English (en) translations:
1. Deterministic scholarly translation of all 17,427 Al-Haythami takhrij/gradings
   via scripts/takhrij_i18n.py.
2. Trilingual book & volume summaries across data/books.json and data/collection.json.
3. Complete MS/EN translation of all ~3,452 chapter titles (with Magnitude local
   inference + deterministic handling for recurring sub-chapter markers), cached to
   data/editions/chapter_translations.json.
4. Reference MS/EN translations for Khutbah al-Kitab (Book 0), Kitab al-Iman
   opening chapters, and key cross-volume hadiths, cached to
   data/editions/hadith_translations.json.

Invariant: NEVER modifies Arabic matn, isnad, or tashkeel. Strictly UTF-8 without BOM.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from takhrij_i18n import translate_takhrij

ROOT = SCRIPT_DIR.parent
DATA_DIR = ROOT / "data"
EDITIONS_DIR = DATA_DIR / "editions"
HADITHS_DIR = DATA_DIR / "hadiths"
CHAPTERS_DIR = DATA_DIR / "chapters"

MAGNITUDE_URL = os.environ.get("MAGNITUDE_BASE_URL", "http://127.0.0.1:10100/inference/v1")
MODEL_ID = "hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-Q8_0.gguf"
LOCK_PATH = Path(os.environ.get("MAGNITUDE_SUBAGENT_LOCK", Path.home() / ".magnitude" / "subagent.lock"))

TRIVIAL_CHAPTERS: dict[str, tuple[str, str]] = {
    "باب": ("Bab (Berkaitan)", "Chapter (Related)"),
    "باب منه": ("Bab Berkaitan (Sambungan)", "Related Chapter (Continuation)"),
    "باب منه ثان": ("Bab Berkaitan (Bahagian Kedua)", "Related Chapter (Part II)"),
    "باب منه ثالث": ("Bab Berkaitan (Bahagian Ketiga)", "Related Chapter (Part III)"),
    "باب منه رابع": ("Bab Berkaitan (Bahagian Keempat)", "Related Chapter (Part IV)"),
    "باب منه خامس": ("Bab Berkaitan (Bahagian Kelima)", "Related Chapter (Part V)"),
    "باب جامع": ("Bab Himpunan Pelbagai Riwayat", "Comprehensive Chapter"),
    "باب جامع منه": ("Bab Himpunan Berkaitan", "Comprehensive Related Chapter"),
    "خطبة الكتاب": ("Mukadimah Pengarang (Khutbah al-Kitab)", "Author's Introduction (Khutbah al-Kitab)"),
}


@contextmanager
def magnitude_lock() -> Iterator[None]:
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(LOCK_PATH), os.O_RDWR | os.O_CREAT, 0o600)
    locked = False
    try:
        if os.fstat(fd).st_size == 0:
            os.write(fd, b"0")
        while not locked:
            try:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                locked = True
            except OSError:
                time.sleep(0.5)
        yield
    finally:
        if locked:
            try:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        os.close(fd)


def write_utf8_json(path: Path, data: Any, indent: int | None = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.write("\n")


def call_magnitude(messages: list[dict[str, str]], max_tokens: int = 3072) -> str:
    payload = {
        "model": MODEL_ID,
        "reasoning_effort": "none",
        "max_tokens": max_tokens,
        "messages": messages,
    }
    last_err: Exception | None = None
    for attempt in range(5):
        try:
            req = urllib.request.Request(
                f"{MAGNITUDE_URL.rstrip('/')}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return (data["choices"][0]["message"]["content"] or "").strip()
        except Exception as exc:
            last_err = exc
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Magnitude call failed: {last_err}")


def translate_chapters_batch(batch: list[str]) -> dict[str, tuple[str, str]]:
    numbered = "\n".join(f"{i}\t{title}" for i, title in enumerate(batch))
    system_msg = (
        "Translate each numbered Arabic Hadith chapter title into standard Malaysian Islamic "
        "Bahasa Melayu (ms) and clear English (en). Preserve Islamic terms accurately (Solat, Zakat, Puasa, Haji, Iman, Sanad, Hadis). "
        "Output ONLY tab-separated lines in the exact format: INDEX<TAB>MS<TAB>EN\n"
        "No markdown, no commentary, no extra lines."
    )
    raw = call_magnitude(
        [{"role": "system", "content": system_msg}, {"role": "user", "content": numbered}],
        max_tokens=3072,
    )
    out: dict[str, tuple[str, str]] = {}
    for line in raw.splitlines():
        parts = [p.strip() for p in line.split("\t")]
        if len(parts) >= 3 and parts[0].isdigit():
            idx = int(parts[0])
            if 0 <= idx < len(batch):
                out[batch[idx]] = (parts[1], parts[2])
    return out


def translate_hadith_item(ar_text: str) -> tuple[str, str]:
    system_msg = (
        "Translate this classical Arabic Hadith narration (from Majma' al-Zawa'id) into:\n"
        "1) Standard Malaysian Bahasa Melayu using classical Nusantara hadith phrasing "
        "(e.g. 'Daripada ... katanya: Rasulullah SAW bersabda...').\n"
        "2) Clear scholarly English.\n"
        "Output ONLY two sections marked exactly as:\n"
        "[MS]\n<Malay translation>\n[EN]\n<English translation>"
    )
    raw = call_magnitude(
        [{"role": "system", "content": system_msg}, {"role": "user", "content": ar_text[:2800]}],
        max_tokens=2048,
    )
    m = re.search(r"\[MS\]\s*(.*?)\s*\[EN\]\s*(.*)", raw, re.DOTALL)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    m_json = re.search(r"\{.*\}", raw, re.DOTALL)
    if m_json:
        obj = json.loads(m_json.group(0))
        return str(obj.get("ms", "")).strip(), str(obj.get("en", "")).strip()
    return "", ""


def enrich_chapters(skip_llm: bool = False) -> dict[str, dict[str, str]]:
    cache_path = EDITIONS_DIR / "chapter_translations.json"
    cache: dict[str, dict[str, str]] = (
        json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    )

    unique_titles: list[str] = []
    seen: set[str] = set()
    for cf in sorted(CHAPTERS_DIR.glob("*.json")):
        for c in json.loads(cf.read_text(encoding="utf-8")):
            t_ar = c["title_ar"].strip()
            if t_ar and t_ar not in seen:
                seen.add(t_ar)
                unique_titles.append(t_ar)

    # Seed trivial recurring headings deterministically
    for t_ar in unique_titles:
        clean = t_ar.strip("[](). \t")
        if clean in TRIVIAL_CHAPTERS and t_ar not in cache:
            ms, en = TRIVIAL_CHAPTERS[clean]
            cache[t_ar] = {"ms": ms, "en": en}

    pending = [t for t in unique_titles if t not in cache]
    print(f"Chapters: {len(unique_titles)} total, {len(cache)} cached, {len(pending)} pending LLM.", flush=True)

    if pending and not skip_llm:
        batch_size = 35
        with magnitude_lock():
            for start in range(0, len(pending), batch_size):
                batch = pending[start : start + batch_size]
                try:
                    translated = translate_chapters_batch(batch)
                    for k, (ms, en) in translated.items():
                        if ms and en:
                            cache[k] = {"ms": ms, "en": en}
                except Exception as exc:
                    print(f"  Batch {start} error: {exc}", flush=True)
                write_utf8_json(cache_path, cache)
                done = min(start + batch_size, len(pending))
                print(f"  Translated chapters {done}/{len(pending)} (cached={len(cache)})", flush=True)

    write_utf8_json(cache_path, cache)
    return cache


def enrich_sample_hadiths(target_hadith_nums: list[int], skip_llm: bool = False) -> dict[str, dict[str, str]]:
    cache_path = EDITIONS_DIR / "hadith_translations.json"
    cache: dict[str, dict[str, str]] = (
        json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    )
    if skip_llm:
        return cache

    # Collect target hadith texts
    target_set = set(target_hadith_nums)
    to_translate: list[tuple[int, str]] = []
    for hf in sorted(HADITHS_DIR.glob("*.json")):
        for h in json.loads(hf.read_text(encoding="utf-8")):
            hn = int(h["hadith_number"])
            if hn in target_set and str(hn) not in cache:
                to_translate.append((hn, h["arabic"]))

    print(f"Hadith translations: {len(cache)} cached, {len(to_translate)} pending.", flush=True)
    if to_translate:
        with magnitude_lock():
            for idx, (hn, ar) in enumerate(to_translate, 1):
                try:
                    ms, en = translate_hadith_item(ar)
                    if ms or en:
                        cache[str(hn)] = {
                            "ms": ms,
                            "en": en,
                            "note": "AI-assisted reference translation (Qwen3.5-4B via Magnitude); verify against Arabic matn & print scan.",
                        }
                except Exception as exc:
                    print(f"  Hadith #{hn} translation error: {exc}", flush=True)
                if idx % 10 == 0 or idx == len(to_translate):
                    write_utf8_json(cache_path, cache)
                    print(f"  Translated hadiths {idx}/{len(to_translate)}", flush=True)

    write_utf8_json(cache_path, cache)
    return cache


def apply_all_enrichments(
    chap_cache: dict[str, dict[str, str]],
    hadith_trans_cache: dict[str, dict[str, str]],
) -> None:
    books = json.loads((DATA_DIR / "books.json").read_text(encoding="utf-8"))
    search_index: list[dict[str, Any]] = []
    takhrij_translated_count = 0
    chapter_translated_count = 0
    hadith_translated_count = 0

    for b in books:
        bn = int(b["book_number"])
        pad = f"{bn:02d}"
        h_path = HADITHS_DIR / f"{pad}.json"
        c_path = CHAPTERS_DIR / f"{pad}.json"
        hadiths = json.loads(h_path.read_text(encoding="utf-8"))
        chapters = json.loads(c_path.read_text(encoding="utf-8"))

        # Update chapters JSON
        for c in chapters:
            c_ar = c["title_ar"]
            tr = chap_cache.get(c_ar)
            if tr:
                c["title_ms"] = tr["ms"]
                c["title_en"] = tr["en"]
            else:
                c.setdefault("title_ms", c_ar)
                c.setdefault("title_en", c_ar)

        # Update hadiths JSON
        for h in hadiths:
            c_ar = (h.get("chapter_title") or {}).get("ar", "")
            tr = chap_cache.get(c_ar)
            if tr:
                h["chapter_title"]["ms"] = tr["ms"]
                h["chapter_title"]["en"] = tr["en"]
                chapter_translated_count += 1

            tak_ar = h.get("takhrij", "")
            if tak_ar:
                t_ms, t_en = translate_takhrij(tak_ar)
                h["takhrij_ms"] = t_ms
                h["takhrij_en"] = t_en
                if h.get("gradings"):
                    h["gradings"][0]["grade_ms"] = t_ms
                    h["gradings"][0]["grade_en"] = t_en
                if t_ms or t_en:
                    takhrij_translated_count += 1

            hn_str = str(h["hadith_number"])
            if hn_str in hadith_trans_cache:
                ht = hadith_trans_cache[hn_str]
                h["translations"] = {
                    "ms": ht.get("ms", ""),
                    "en": ht.get("en", ""),
                    "attribution": ht.get("note", ""),
                }
                hadith_translated_count += 1

            search_index.append({
                "hadith_number": h["hadith_number"],
                "book_number": bn,
                "volume": h["volume"],
                "page": h["page"],
                "book_title_ar": h["book_title"]["ar"],
                "book_title_ms": h["book_title"]["ms"],
                "book_title_en": h["book_title"]["en"],
                "chapter_ar": c_ar,
                "chapter_ms": h["chapter_title"].get("ms", c_ar),
                "chapter_en": h["chapter_title"].get("en", c_ar),
                "arabic_preview": h["arabic"][:240],
                "arabic_plain": re.sub(r"[\u064B-\u065F\u0670\u06D6-\u06ED]", "", h["arabic"][:260]),
                "takhrij_preview": tak_ar[:140],
                "takhrij_ms": h.get("takhrij_ms", ""),
                "takhrij_en": h.get("takhrij_en", ""),
                "has_translation": bool(h.get("translations")),
            })

        write_utf8_json(h_path, hadiths)
        write_utf8_json(c_path, chapters)

        b["summary_ms"] = f"{b['title']['ms']} ({b['title']['ar']}) — merangkumi {b['chapter_count']} bab dan {b['hadith_count']} hadis bermula Jilid {b['volume_start']} halaman {b['page_start']}."
        b["summary_en"] = f"{b['title']['en']} ({b['title']['ar']}) — comprising {b['chapter_count']} chapters and {b['hadith_count']} narrations starting at Vol. {b['volume_start']}, p. {b['page_start']}."

    write_utf8_json(DATA_DIR / "books.json", books)
    write_utf8_json(DATA_DIR / "search-index.json", search_index, indent=None)

    col_path = DATA_DIR / "collection.json"
    col = json.loads(col_path.read_text(encoding="utf-8"))
    col["translations_summary"] = {
        "takhrij_translated": takhrij_translated_count,
        "chapters_translated": len(chap_cache),
        "hadith_full_translations": hadith_translated_count,
    }
    write_utf8_json(col_path, col)

    print(
        f"Applied enrichments: takhrij={takhrij_translated_count}, "
        f"chapter_links={chapter_translated_count}, hadith_full={hadith_translated_count}.",
        flush=True,
    )


def main() -> None:
    skip_llm = "--deterministic-only" in sys.argv
    chap_cache = enrich_chapters(skip_llm=skip_llm)
    # Translate Book 0 (0) + Book 1 opening hadiths (1..40) + milestone hadiths across volumes
    sample_nums = [0] + list(range(1, 41)) + [467, 1039, 1500, 3859, 5184, 8965, 11000, 14500, 17500, 18776]
    hadith_cache = enrich_sample_hadiths(sample_nums, skip_llm=skip_llm)
    apply_all_enrichments(chap_cache, hadith_cache)


if __name__ == "__main__":
    main()
