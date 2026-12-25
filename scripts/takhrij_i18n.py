#!/usr/bin/env python3
"""Deterministic translator for Al-Haythami's Arabic takhrij & grading phrases."""

from __future__ import annotations

import re

TASHKEEL_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED]")


def normalize_ar(text: str) -> str:
    norm = TASHKEEL_RE.sub("", text or "")
    norm = norm.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا")
    return norm


def translate_takhrij(ar_text: str) -> tuple[str, str]:
    """Translate Al-Haythami's Arabic takhrij/grading into (takhrij_ms, takhrij_en)."""
    if not ar_text or not ar_text.strip():
        return "", ""

    norm = normalize_ar(ar_text)
    sources_ms: list[str] = []
    sources_en: list[str] = []
    grades_ms: list[str] = []
    grades_en: list[str] = []

    if "احمد" in norm:
        sources_ms.append("Musnad Ahmad")
        sources_en.append("Musnad Ahmad")
    if "ابو يعلى" in norm or "ابي يعلى" in norm:
        sources_ms.append("Musnad Abu Ya'la")
        sources_en.append("Musnad Abu Ya'la")
    if "البزار" in norm:
        sources_ms.append("Musnad al-Bazzar")
        sources_en.append("Musnad al-Bazzar")
    if "الطبراني" in norm:
        matched_tab = False
        if "الكبير" in norm:
            sources_ms.append("Al-Mu'jam al-Kabir (at-Tabarani)")
            sources_en.append("Al-Mu'jam al-Kabir (al-Tabarani)")
            matched_tab = True
        if "الاوسط" in norm:
            sources_ms.append("Al-Mu'jam al-Awsat (at-Tabarani)")
            sources_en.append("Al-Mu'jam al-Awsat (al-Tabarani)")
            matched_tab = True
        if "الصغير" in norm:
            sources_ms.append("Al-Mu'jam al-Saghir (at-Tabarani)")
            sources_en.append("Al-Mu'jam al-Saghir (al-Tabarani)")
            matched_tab = True
        if "الثلاث" in norm:
            sources_ms.append("Tiga Mu'jam at-Tabarani")
            sources_en.append("Al-Tabarani's Three Mu'jams")
            matched_tab = True
        if not matched_tab:
            sources_ms.append("At-Tabarani")
            sources_en.append("Al-Tabarani")

    if "رجاله رجال الصحيح" in norm:
        grades_ms.append("Para perawinya adalah perawi Sahih (al-Bukhari/Muslim)")
        grades_en.append("Its narrators are those of the Sahih")
    if "اسناده صحيح" in norm:
        grades_ms.append("Sanadnya sahih")
        grades_en.append("Its chain is sahih (authentic)")
    if "رجاله ثقات" in norm:
        grades_ms.append("Para perawinya adalah thiqah (dipercayai)")
        grades_en.append("Its narrators are trustworthy (thiqah)")
    elif "ثقات" in norm or "ثقة" in norm:
        grades_ms.append("Mengandungi perawi thiqah")
        grades_en.append("Includes trustworthy (thiqah) narrators")
    if "اسناده حسن" in norm:
        grades_ms.append("Sanadnya hasan")
        grades_en.append("Its chain is hasan (good)")
    if "اسناده جيد" in norm:
        grades_ms.append("Sanadnya jayyid (baik)")
        grades_en.append("Its chain is jayyid (good)")
    if "فيه ضعف" in norm or "ضعيف" in norm:
        grades_ms.append("Mengandungi perawi yang dhaif")
        grades_en.append("Contains a weak (da'if) narrator")
    if "متروك" in norm:
        grades_ms.append("Mengandungi perawi matruk (ditinggalkan)")
        grades_en.append("Contains a discarded (matruk) narrator")
    if "كذاب" in norm or "يضع الحديث" in norm or "موضوع" in norm:
        grades_ms.append("Mengandungi perawi yang dituduh berdusta")
        grades_en.append("Contains a narrator accused of fabrication")
    if "لم اعرفه" in norm or "لم اعرفهم" in norm:
        grades_ms.append("Mengandungi perawi yang tidak dikenali oleh Al-Haythami")
        grades_en.append("Contains narrator(s) unknown to al-Haythami")
    if any(k in norm for k in ("منقطع", "مرسل", "لم يسمع", "لم يدرك")):
        grades_ms.append("Terdapat keterputusan pada sanad (munqati'/mursal)")
        grades_en.append("Chain contains a disconnection (inqita'/irsal)")

    ms_parts: list[str] = []
    en_parts: list[str] = []
    if sources_ms:
        ms_parts.append("Diriwayatkan oleh " + ", ".join(sources_ms) + ".")
        en_parts.append("Narrated by " + ", ".join(sources_en) + ".")
    if grades_ms:
        ms_parts.append(" ".join(g + "." for g in grades_ms))
        en_parts.append(" ".join(g + "." for g in grades_en))

    return " ".join(ms_parts).strip(), " ".join(en_parts).strip()
