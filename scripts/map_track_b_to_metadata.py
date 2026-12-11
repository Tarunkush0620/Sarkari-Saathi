"""Map all 150 Track B hi-Deva-IN localized rows to exact source scheme slugs.

Uses Unidecode transliteration, domain glosses, TF-IDF char_wb similarity,
state/number matching, and Hungarian bipartite assignment (`linear_sum_assignment`).
Outputs `data/track_b_hi_mapped.json` keyed by `slug`.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import numpy as np
from rapidfuzz import fuzz
from scipy.optimize import linear_sum_assignment
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from unidecode import unidecode

GLOSS: dict[str, str] = {
    "हथकरघा": "handloom",
    "कताई": "spinning",
    "बुनाई": "weaving",
    "जंगली": "wild",
    "हाथी": "elephant",
    "जानवरों": "animals",
    "क्षतिग्रस्त": "damaged",
    "नष्ट": "destroyed",
    "मकान": "houses",
    "दुकान": "shops",
    "गोदाम": "godown",
    "व्यावसायिक": "commercial",
    "कॉफी": "coffee",
    "पौधारोपण": "replantation",
    "सुखाने": "drying",
    "बेबी पल्पर": "baby pulpers",
    "जल संवर्धन": "water augmentation",
    "प्रशिक्षण": "training",
    "एडवांस्ड": "advanced",
    "वोकेशनल": "vocational",
    "शिल्पकार": "craftsmen",
    "कौशल": "skill",
    "छात्रवृत्ति": "scholarship",
    "दिव्यांग": "disabled",
    "वरिष्ठ": "senior",
    "पेंशन": "pension",
    "बीमा": "insurance",
    "सिलाई": "sewing",
    "मशीन": "machine",
    "किराया": "rent",
    "बिजली": "electricity",
    "कैंसर": "cancer",
    "एम्बुलेंस": "ambulance",
    "आलू": "aaloo",
    "गोधन": "godhan",
    "चिकित्सा": "chikitsa",
    "आवास": "awas",
    "शहरी": "urban",
    "ग्रामीण": "rural",
    "फसल": "crop",
    "कुपोषण": "malnutrition",
    "केंद्र": "centre",
}

STATE_HI: dict[str, list[str]] = {
    "central": ["केंद्रीय", "केंद्र", "सेंट्रल", "central"],
    "uttarakhand": ["उत्तराखंड", "uttarakhand"],
    "madhya pradesh": ["मध्य प्रदेश", "madhya pradesh"],
    "jharkhand": ["झारखंड", "jharkhand"],
    "rajasthan": ["राजस्थान", "rajasthan"],
    "chhattisgarh": ["छत्तीसगढ़", "chhattisgarh"],
    "haryana": ["हरियाणा", "haryana"],
    "delhi": ["दिल्ली", "delhi"],
    "bihar": ["बिहार", "bihar"],
    "uttar pradesh": ["उत्तर प्रदेश", "uttar pradesh"],
    "tamil nadu": ["तमिलनाडु", "tamil nadu"],
    "odisha": ["ओडिशा", "odisha"],
    "karnataka": ["कर्नाटक", "karnataka"],
    "himachal pradesh": ["हिमाचल प्रदेश", "himachal pradesh"],
}


def expand_hi_to_en(txt: str) -> str:
    extra = [en for hi, en in GLOSS.items() if hi in txt]
    return unidecode(txt).lower() + " " + " ".join(extra)


def main() -> None:
    meta = json.loads(Path("data/seed/source_schemes_metadata.json").read_text(encoding="utf-8"))
    v2_path = Path("data/adapted/adapted_civic_schemes_localized_300_v2.csv")
    src_path = v2_path if v2_path.exists() else Path("data/adapted/adapted_civic_schemes_localized_300.csv")
    with src_path.open("r", encoding="utf-8-sig", newline="") as f:
        hi_rows = [r for r in csv.DictReader(f) if r.get("target_language_code") == "hi-Deva-IN"]

    hi_texts = [expand_hi_to_en(r["prompt"] + " " + r["completion"]) for r in hi_rows]
    en_texts = [(m["name"] + " " + m["state"] + " " + m["description"] + " " + m["benefits"][:200]).lower() for m in meta]

    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    mat_en = vec.fit_transform(en_texts)
    mat_hi = vec.transform(hi_texts)
    sim_mat = cosine_similarity(mat_hi, mat_en)

    score_mat = np.zeros((len(hi_rows), len(meta)), dtype=float)
    for i, r in enumerate(hi_rows):
        hp = r["prompt"]
        hc = r["enhanced_completion"]
        hp_exp = expand_hi_to_en(hp)
        hp_nums = set(re.findall(r"\d[\d,]*", hp + " " + r["completion"]))
        hp_acro = set(re.findall(r"[A-Za-z0-9]{2,}", hp + " " + hc[:400]))
        for j, m in enumerate(meta):
            s = fuzz.token_set_ratio(hp_exp, m["name"].lower()) + 120.0 * float(sim_mat[i, j])
            if m["name"].lower() in hc.lower():
                s += 80.0
            st_l = m["state"].lower()
            if any(k in hp.lower() for k in STATE_HI.get(st_l, [st_l])):
                s += 35.0
            else:
                s -= 35.0
            m_acro = set(re.findall(r"[A-Za-z0-9]{2,}", m["name"] + " " + m["slug"]))
            m_nums = set(re.findall(r"\d[\d,]*", m["description"] + " " + m["benefits"][:250]))
            s += 15.0 * len(hp_acro & m_acro) + 12.0 * len(hp_nums & m_nums)
            score_mat[i, j] = s

    row_ind, col_ind = linear_sum_assignment(-score_mat)
    mapped: dict[str, dict] = {}
    for i, j in zip(row_ind, col_ind):
        m = meta[int(j)]
        r = hi_rows[int(i)]
        mapped[m["slug"]] = {
            "slug": m["slug"],
            "scheme_name": m["name"],
            "state": m["state"],
            "match_score": round(float(score_mat[int(i), int(j)]), 2),
            "hi_prompt": r["enhanced_prompt"].strip(),
            "hi_completion": r["enhanced_completion"].strip(),
        }

    out_path = Path("data/adapted/track_b_hi_mapped.json")
    out_path.write_text(json.dumps(mapped, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Mapped {len(mapped)} / {len(meta)} Track B hi-Deva-IN rows to {out_path}")


if __name__ == "__main__":
    main()
