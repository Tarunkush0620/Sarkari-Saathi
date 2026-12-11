"""Clean all stray multilingual token leaks from Track B hi-Deva-IN rows.

Reads `data/adapted_civic_schemes_localized_300.csv` and writes
`data/adapted_civic_schemes_localized_300_v2.csv`, verifying zero stray
multilingual token leaks across all 150 `hi-Deva-IN` rows.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

UNUSUAL_RE = re.compile(
    r"[^\u0900-\u097FA-Za-z0-9\s.,:;!?()\[\]{}\-–—'\"/₹%&+*#•।\n\r`~|<>=@_×]"
)

TRACK_B_FIXES: list[tuple[str, str]] = [
    ("تحت", "तहत"),
    ("。", "।"),
    ("\u200d", ""),
    ("−", "-"),
    ("बायो-ई³", "बायो-ई3"),
    ("³", "3"),
    ("профессиональक", "व्यावसायिक"),
    ("профессионаल", "व्यावसायिक"),
    ("ऑफ\u043b\u0430\u0439\u043d", "ऑफलाइन"),
    ("оффлайн", "ऑफलाइन"),
    ("офлайн", "ऑफलाइन"),
    ("оф़लाइन", "ऑफलाइन"),
    ("онлайн", "ऑनलाइन"),
    ("оффिस", "ऑफिस"),
    ("офिस", "ऑफिस"),
    ("офис", "ऑफिस"),
    ("офф", "ऑफ"),
    ("оф", "ऑफ"),
    ("принадлеत", "संबंधित"),
    ("продвиशन", "प्रगति"),
    ("продвиति", "प्रगति"),
    ("статус", "स्थिति"),
    ("однако", "हालांकि"),
    ("педагогिक", "शैक्षणिक"),
    ("педагог", "शैक्षणिक"),
    ("ओबీसी", "ओबीसी"),
    ("предпочित", "प्राथमिक"),
    ("лично", "स्वयं"),
    ("через", "माध्यम"),
    ("включая", "जिसमें शामिल हैं"),
    ("академिक", "शैक्षणिक"),
    ("इмиграशन", "इमिग्रेशन"),
    ("максимально", "अत्यधिक"),
    ("आशీर्वाद", "आशीर्वाद"),
    ("आशீर्वाद", "आशीर्वाद"),
    ("ओडिश सरकार", "ओडिशा सरकार"),
    ("आजীবिका", "आजीविका"),
    ("प्रೀमियम", "प्रीमियम"),
    ("प्रീ-मैट्रिक", "प्री-मैट्रिक"),
    ("आवাস", "आवास"),
    ("कोयर उद्यमী योजन", "कोयर उद्यमी योजना"),
    ("उद्यमী", "उद्यमी"),
    ("ई-युव योजनא", "ई-युवा योजना"),
    ("योजनא", "योजना"),
    ("मímica", "माइम"),
    ("público", "जनता"),
    ("此外,", "इसके अलावा,"),
    ("此外", "इसके अलावा"),
    ("任何其他", "कोई भी अन्य"),
    ("那些", "उन"),
    ("आवेदन提交 (submit)", "आवेदन जमा (submit)"),
    ("提交", "जमा"),
    ("महत्वपूर्ण步骤", "महत्वपूर्ण चरण"),
    ("步骤", "चरण"),
    ("否则", "अन्यथा"),
    ("बच्चा上述", "बच्चा ऊपर"),
    ("上述", "उपर्युक्त"),
    ("初步 स्क्रीनिंग", "प्रारंभिक स्क्रीनिंग"),
    ("初步", "प्रारंभिक"),
    ("बाद生成的", "बाद प्राप्त"),
    ("生成的", "प्राप्त"),
    ("माध्यम:**所选", "माध्यम:** चयनित"),
    ("मान्यता:**所选", "मान्यता:** चयनित"),
    ("所选", "चयनित"),
    ("निम्नलिखित三个", "निम्नलिखित तीन"),
    ("三个", "तीन"),
    ("संरचनात्मक支持", "संरचनात्मक सहयोग"),
    ("支持", "सहयोग"),
    ("स्वीकृति很大程度上", "स्वीकृति काफी हद तक"),
    ("很大程度上", "काफी हद तक"),
    ("दौरान提供任何", "दौरान कोई भी"),
    ("提供任何", "कोई भी"),
    ("परिचालन阶段", "परिचालन चरण"),
    ("阶段", "चरण"),
]


def clean_text(text: str) -> str:
    updated = text
    for bad, good in TRACK_B_FIXES:
        if bad in updated:
            updated = updated.replace(bad, good)
    return updated


def main() -> None:
    in_path = Path("data/adapted/adapted_civic_schemes_localized_300.csv")
    out_path = Path("data/adapted/adapted_civic_schemes_localized_300_v2.csv")

    with in_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    cleaned_count = 0
    for row in rows:
        if row.get("target_language_code") != "hi-Deva-IN":
            continue
        changed = False
        for col in ("prompt", "completion", "enhanced_prompt", "enhanced_completion"):
            orig = row.get(col, "")
            cleaned = clean_text(orig)
            if cleaned != orig:
                row[col] = cleaned
                changed = True
        if changed:
            cleaned_count += 1

    remaining_leaks = 0
    for idx, row in enumerate(rows):
        if row.get("target_language_code") != "hi-Deva-IN":
            continue
        for col in ("enhanced_prompt", "enhanced_completion"):
            found = UNUSUAL_RE.findall(row.get(col, ""))
            if found:
                remaining_leaks += len(found)
                print(f"Remaining leak row {idx} ({col}): {found}")

    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(
        f"Wrote {out_path} ({len(rows)} rows, {cleaned_count} hi-Deva-IN rows cleaned, "
        f"remaining_stray_leaks={remaining_leaks})"
    )


if __name__ == "__main__":
    main()
