"""Shared dataset loader, hybrid TF-IDF retriever, and eligibility matcher."""

from __future__ import annotations

from collections import Counter
import csv
import json
import math
import re
from pathlib import Path

from rapidfuzz import fuzz

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"

HI_EN_SYNONYMS: dict[str, list[str]] = {
    "घर": ["house", "housing", "awas", "आवास", "मकान", "निवास"],
    "मकान": ["house", "housing", "awas", "आवास", "घर"],
    "पेंशन": ["pension", "बुजुर्ग", "वरिष्ठ", "वृद्धा", "atal pension", "eps"],
    "छात्रवृत्ति": ["scholarship", "पढ़ाई", "छात्र", "छात्रा", "स्कूल", "कॉलेज", "student"],
    "बेटी": ["girl", "women", "महिला", "छात्रा", "single girl"],
    "महिला": ["women", "mahila", "girl", "shg", "स्वयं सहायता", "बेटी"],
    "मजदूर": ["worker", "labour", "labor", "construction", "निर्माण", "श्रमिक", "कर्मकार"],
    "श्रमिक": ["worker", "labour", "construction", "निर्माण", "मजदूर"],
    "बीमा": ["insurance", "bima", "suraksha", "दुर्घटना", "मृत्यु"],
    "इलाज": ["medical", "health", "hospital", "अस्पताल", "चिकित्सा", "बीमारी", "आरोग्य"],
    "स्वास्थ्य": ["health", "medical", "hospital", "चिकित्सा", "आरोग्य"],
    "लोन": ["loan", "credit", "ऋण", "कर्ज", "व्यापार", "उद्यम", "रोजगार"],
    "ऋण": ["loan", "credit", "लोन", "व्यापार", "उद्यम"],
    "किसान": ["farmer", "agri", "agriculture", "कृषि", "डेयरी", "dairy"],
    "दिव्यांग": ["disabled", "disability", "pwds", "specially-abled", "विकलांग"],
    "कौशल": ["skill", "training", "प्रशिक्षण", "iti", "रोजगार"],
    "हरियाणा": ["haryana", "हरियाणा"],
    "दिल्ली": ["delhi", "dilli", "दिल्ली"],
    "झारखंड": ["jharkhand", "झारखंड"],
    "छत्तीसगढ़": ["chhattisgarh", "छत्तीसगढ़"],
    "राजस्थान": ["rajasthan", "राजस्थान"],
    "मध्य": ["madhya", "मध्य"],
    "उत्तराखंड": ["uttarakhand", "उत्तराखंड"],
    "बिहार": ["bihar", "बिहार"],
    "भूमिहीन": ["landless", "aabY", "ग्रामीण", "आम आदमी"],
    "लाख": ["lakh", "lac", "lacs", "लाख"],
    "प्रशिक्षण": ["training", "skill", "कौशल"],
    "बेरोजगार": ["unemployed", "skill", "कौशल", "रोजगार"],
    "मुफ्त": ["free", "निःशुल्क", "मुफ्त"],
}

PROFILE_KEYWORDS: dict[str, list[str]] = {
    "सभी (All Citizens)": [],
    "किसान / ग्रामीण (Farmer / Rural)": ["farmer", "agri", "rural", "dairy", "ग्रामीण", "किसान", "कृषि", "डेयरी"],
    "निर्माण / असंगठित मजदूर (Worker)": ["worker", "labour", "construction", "unorganized", "मजदूर", "श्रमिक", "असंगठित", "कर्मकार"],
    "छात्र / छात्रा (Student)": ["student", "scholarship", "education", "छात्र", "छात्रा", "छात्रवृत्ति", "डिप्लोमा", "डिग्री"],
    "महिला / स्वयं सहायता समूह (Women / SHG)": ["women", "girl", "shg", "महिला", "बेटी", "छात्रा", "स्वयं सहायता"],
    "वरिष्ठ नागरिक / पेंशन (Senior Citizen)": ["senior", "pension", "वरिष्ठ", "पेंशन", "60"],
    "दिव्यांगजन (Person with Disability)": ["disab", "pwd", "specially-abled", "दिव्यांग"],
    "छोटा व्यापार / उद्यमी (Entrepreneur / Vendor)": ["loan", "vendor", "entrepreneur", "business", "msme", "ऋण", "लोन", "व्यापार", "उद्यम"],
}


def load_records() -> tuple[list[dict], bool, dict | None]:
    """Load source metadata, bilingual seed, optional Adaption exports, and eval summary."""
    meta_path = DATA_DIR / "seed" / "source_schemes_metadata.json"
    bilingual_path = DATA_DIR / "seed" / "seed_civic_schemes_hi_bilingual.csv"
    v2_path = DATA_DIR / "adapted" / "adapted_civic_schemes_hi_v2.csv"
    adapted_path = v2_path if v2_path.exists() else (DATA_DIR / "adapted" / "adapted_civic_schemes_hi.csv")
    eval_path = REPORTS_DIR / "eval" / "evaluation_summary.json"

    metadata = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else []
    by_slug = {m["slug"]: m for m in metadata}

    bilingual_rows: list[dict] = []
    if bilingual_path.exists():
        with bilingual_path.open("r", encoding="utf-8-sig", newline="") as f:
            bilingual_rows = list(csv.DictReader(f))

    adapted_by_orig: dict[str, tuple[str, str]] = {}
    adapted_rows: list[tuple[str, str]] = []
    has_adapted = adapted_path.exists()
    if has_adapted:
        with adapted_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            fields = {c.strip(): c for c in (reader.fieldnames or [])}
            orig_p_col = fields.get("prompt")
            p_col = next(
                (fields[k] for k in ("enhanced_prompt", "prompt", "instruction") if k in fields),
                None,
            )
            c_col = next(
                (fields[k] for k in ("enhanced_completion", "completion", "response", "output") if k in fields),
                None,
            )
            if p_col and c_col:
                for row in reader:
                    pair = ((row.get(p_col) or "").strip(), (row.get(c_col) or "").strip())
                    adapted_rows.append(pair)
                    if orig_p_col and (row.get(orig_p_col) or "").strip():
                        adapted_by_orig[(row.get(orig_p_col) or "").strip()] = pair

    track_b_path = DATA_DIR / "adapted" / "track_b_hi_mapped.json"
    track_b_by_slug = (
        json.loads(track_b_path.read_text(encoding="utf-8"))
        if track_b_path.exists()
        else {}
    )

    records: list[dict] = []
    seen_slugs: set[str] = set()
    for idx, row in enumerate(bilingual_rows):
        slug = row["slug"]
        seen_slugs.add(slug)
        meta = by_slug.get(slug, {})
        ap, ac = adapted_by_orig.get(
            row["prompt"].strip(),
            adapted_rows[idx] if idx < len(adapted_rows) else ("", ""),
        )
        records.append(
            {
                "slug": slug,
                "scheme_name": row["scheme_name"],
                "state": row["state"],
                "category": row["category"],
                "hi_prompt_before": row["prompt"],
                "hi_completion_before": row["completion"],
                "hi_prompt_after": ap,
                "hi_completion_after": ac,
                "en_prompt": row["english_prompt"],
                "en_completion": row["english_completion"],
                "official_url": row["official_url"],
                "benefits": meta.get("benefits", ""),
                "eligibility_text": meta.get("eligibility_text", ""),
                "documents_required": meta.get("documents_required", ""),
                "application_process": meta.get("application_process", ""),
                "beneficiary_type": meta.get("beneficiary_type", ""),
                "eligibility_gender": meta.get("eligibility_gender"),
                "eligibility_bpl": meta.get("eligibility_bpl"),
                "eligibility_disability": meta.get("eligibility_disability"),
                "in_hindi_curated": True,
                "hindi_source": "Adaption Track A (v2)" if ac else "Hindi Seed",
            }
        )

    for meta in metadata:
        if meta["slug"] in seen_slugs:
            continue
        tb_item = track_b_by_slug.get(meta["slug"], {})
        tb_hp = tb_item.get("hi_prompt", "")
        tb_hc = tb_item.get("hi_completion", "")
        records.append(
            {
                "slug": meta["slug"],
                "scheme_name": meta["name"],
                "state": meta["state"],
                "category": meta["category"],
                "hi_prompt_before": tb_hp if not tb_hc else "",
                "hi_completion_before": "",
                "hi_prompt_after": tb_hp,
                "hi_completion_after": tb_hc,
                "en_prompt": f"What is {meta['name']} ({meta['state']})?",
                "en_completion": meta.get("description", ""),
                "official_url": meta.get("official_url") or meta.get("apply_url") or "",
                "benefits": meta.get("benefits", ""),
                "eligibility_text": meta.get("eligibility_text", ""),
                "documents_required": meta.get("documents_required", ""),
                "application_process": meta.get("application_process", ""),
                "beneficiary_type": meta.get("beneficiary_type", ""),
                "eligibility_gender": meta.get("eligibility_gender"),
                "eligibility_bpl": meta.get("eligibility_bpl"),
                "eligibility_disability": meta.get("eligibility_disability"),
                "in_hindi_curated": False,
                "hindi_source": "Adaption Track B (hi-Deva-IN)" if tb_hc else "English CC-BY-4.0 Metadata",
            }
        )

    eval_summary = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else None
    return records, has_adapted, eval_summary


def expand_query_terms(query: str) -> list[str]:
    tokens = [t.strip("?,।!.\"'()").lower() for t in query.split() if len(t.strip()) > 1]
    expanded = list(tokens)
    for tok in tokens:
        if tok in HI_EN_SYNONYMS:
            expanded.extend(HI_EN_SYNONYMS[tok])
    for num_str, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(लाख|lakh|lakhs)", query, flags=re.IGNORECASE):
        expanded.append(f"{num_str} {unit.lower()}")
        expanded.append(f"{num_str} लाख")
        expanded.append(f"{num_str} lakh")
        try:
            scaled = str(round(float(num_str) * 100_000))
            expanded.append(scaled)
        except ValueError:
            pass
    return list(dict.fromkeys(expanded))


def _record_core_text(rec: dict) -> str:
    return " ".join(
        [
            rec["scheme_name"],
            rec["state"],
            rec["category"],
            rec["hi_prompt_before"],
            rec["hi_completion_before"],
            rec["hi_prompt_after"] if not rec["in_hindi_curated"] else "",
            rec["en_prompt"],
            rec["en_completion"],
        ]
    ).lower()


def _char_wb_ngrams(text: str, min_n: int = 3, max_n: int = 5) -> Counter[str]:
    counts: Counter[str] = Counter()
    for word in text.lower().split():
        padded = f" {word} "
        length = len(padded)
        for n in range(min_n, max_n + 1):
            if length < n:
                continue
            for i in range(length - n + 1):
                counts[padded[i : i + n]] += 1
    return counts


def _tfidf_cosine_scores(query_text: str, docs: list[str]) -> list[float]:
    n_docs = len(docs)
    if n_docs == 0:
        return []
    doc_tfs = [_char_wb_ngrams(d) for d in docs]
    df: Counter[str] = Counter()
    for tf in doc_tfs:
        df.update(tf.keys())

    idf = {term: math.log((1.0 + n_docs) / (1.0 + freq)) + 1.0 for term, freq in df.items()}
    q_tf = _char_wb_ngrams(query_text)
    q_vec = {t: c * idf[t] for t, c in q_tf.items() if t in idf}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
    if q_norm == 0.0:
        return [0.0] * n_docs

    sims: list[float] = []
    for tf in doc_tfs:
        dot = 0.0
        d_sq = 0.0
        for t, c in tf.items():
            w = c * idf[t]
            d_sq += w * w
            if t in q_vec:
                dot += w * q_vec[t]
        d_norm = math.sqrt(d_sq)
        sims.append(dot / (q_norm * d_norm) if d_norm > 0.0 else 0.0)
    return sims


def rank_records(
    records: list[dict],
    query: str,
    state_filter: str,
    category_filter: str,
    top_k: int = 5,
) -> list[tuple[float, dict]]:
    terms = expand_query_terms(query)
    q_low = query.lower().strip()
    q_expanded = " ".join([q_low] + terms)

    filtered = [
        rec
        for rec in records
        if (state_filter == "All" or rec["state"] == state_filter)
        and (category_filter == "All" or category_filter.lower() in rec["category"].lower())
    ]
    if not filtered:
        return []

    core_docs = [_record_core_text(rec) for rec in filtered]
    tfidf_sims = _tfidf_cosine_scores(q_expanded, core_docs)

    scored: list[tuple[float, dict]] = []
    for rec, core, sim in zip(filtered, core_docs, tfidf_sims):
        core_hits = sum(1 for t in terms if t in core)
        body_text = (rec["hi_completion_after"] or "").lower()
        body_hits = sum(1 for t in terms if t in body_text)
        fuzzy_hi = fuzz.token_set_ratio(q_low, (rec["hi_prompt_before"] + " " + rec["hi_completion_before"]).lower())
        fuzzy_en = fuzz.token_set_ratio(q_low, (rec["scheme_name"] + " " + rec["en_completion"]).lower())

        score = (
            float(sim) * 85.0
            + core_hits * 16.0
            + body_hits * 3.0
            + 0.35 * max(fuzzy_hi, fuzzy_en)
        )
        if rec["in_hindi_curated"]:
            score += 10.0
        if score > 22.0:
            scored.append((score, rec))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_k]


def filter_eligible_schemes(
    records: list[dict],
    user_state: str,
    profile: str,
    bpl_only: bool,
    disability_only: bool,
    women_only: bool,
) -> list[dict]:
    """Match Central + selected-State schemes against structured citizen attributes."""
    kws = PROFILE_KEYWORDS.get(profile, [])
    matched: list[dict] = []
    for rec in records:
        if user_state != "All" and rec["state"] not in {"Central", user_state}:
            continue
        if bpl_only and not rec.get("eligibility_bpl"):
            continue
        if disability_only and not rec.get("eligibility_disability"):
            continue
        if women_only and str(rec.get("eligibility_gender") or "").lower() not in {"female", "women"}:
            continue

        haystack = " ".join(
            [
                rec["scheme_name"],
                rec["category"],
                rec.get("beneficiary_type", ""),
                rec["hi_prompt_before"],
                rec["en_completion"],
                rec["eligibility_text"],
            ]
        ).lower()
        if kws and not any(k in haystack for k in kws):
            continue
        matched.append(rec)

    matched.sort(key=lambda r: (not r["in_hindi_curated"], r["state"] == "Central", r["scheme_name"]))
    return matched
