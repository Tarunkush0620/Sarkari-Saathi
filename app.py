"""Sahayak-HI (सहायक-HI): Interactive Hindi Civic & Welfare Schemes Assistant.

Run locally:
    streamlit run app.py

Works 100% offline using the curated CC-BY-4.0 dataset and RapidFuzz bilingual
retrieval (supports Devanagari Hindi, Hinglish, and English queries). Automatically
loads `data/adapted_civic_schemes_hi.csv` when present, falling back to
`data/seed_civic_schemes_hi.csv` with a clear status indicator.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import streamlit as st
from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_DIR = Path("data")
REPORTS_DIR = Path("reports")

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

SAMPLE_QUERIES = [
    "झारखंड में पक्का घर बनाने के लिए कौन सी योजना है?",
    "निर्माण मजदूरों के लिए स्वास्थ्य या दुर्घटना सहायता योजना बताओ",
    "बेटियों और छात्राओं की पढ़ाई के लिए छात्रवृत्ति",
    "असंगठित क्षेत्र के लिए पेंशन या बीमा योजना",
    "महिलाओं को छोटा व्यापार शुरू करने के लिए लोन",
    "Delhi hospital treatment financial help",
]


@st.cache_data
def load_records() -> tuple[list[dict], bool, dict | None]:
    """Load source metadata, bilingual seed, optional Adaption export, and eval summary."""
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

    # Include the remaining 100 CC-BY-4.0 schemes, enriched with Track B hi-Deva-IN localization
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
    # Normalize "5 लाख" -> "5 लाख" / "5 lakh" / "500000"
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
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1)
    doc_mat = vec.fit_transform(core_docs)
    q_vec = vec.transform([q_expanded])
    tfidf_sims = cosine_similarity(q_vec, doc_mat).flatten()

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


def main() -> None:
    st.set_page_config(
        page_title="Sahayak-HI | सहायक-HI — Civic Schemes Assistant",
        page_icon="🏛️",
        layout="wide",
    )

    records, has_adapted, eval_summary = load_records()

    st.title("🏛️ Sahayak-HI (सहायक-HI) — सरकारी योजना सहायक")
    st.caption(
        "Hindi & Plain-Language Civic Welfare Assistant · Seed source: "
        "`smartduketech/indian-government-schemes-2025` (CC-BY-4.0) · Improved with Adaption"
    )

    if has_adapted:
        label = "post-audit v2 + Track B `hi-Deva-IN` (150/150 Hindi coverage)" if (DATA_DIR / "adapted" / "track_b_hi_mapped.json").exists() else "`data/adapted/adapted_civic_schemes_hi.csv`"
        st.success(
            f"✅ Adaption-enhanced dataset loaded ({label}). "
            "Responses below use your Adaption Adaptive Data output."
        )
    else:
        st.info(
            "ℹ️ Showing curated baseline Hindi seed dataset (`data/seed_civic_schemes_hi.csv`, 50 Hindi Q&A + 150 CC-BY-4.0 schemes). "
            "Once you export your Adaption run to `data/adapted_civic_schemes_hi.csv`, this demo automatically upgrades to Adaption-enhanced answers."
        )

    tab_chat, tab_elig, tab_eval, tab_about = st.tabs(
        [
            "💬 योजना खोजें (Ask Assistant)",
            "🎯 मेरे लिए योजना (Eligibility Finder)",
            "📊 Before vs After Evaluation",
            "📘 Methodology & License",
        ]
    )

    with tab_chat:
        col_f1, col_f2 = st.columns(2)
        states = ["All"] + sorted({r["state"] for r in records if r["state"]})
        categories = [
            "All",
            "Social welfare",
            "Education",
            "Health",
            "Housing",
            "Women",
            "Business",
            "Skills",
            "Agriculture",
        ]
        state_filter = col_f1.selectbox("राज्य / क्षेत्र (State/UT)", states, index=0)
        cat_filter = col_f2.selectbox("श्रेणी (Category)", categories, index=0)

        st.markdown("**उदाहरण प्रश्न चुनें (Quick Sample Queries):**")
        chip_cols = st.columns(3)
        if "query_text" not in st.session_state:
            st.session_state.query_text = SAMPLE_QUERIES[0]
        for idx, sample in enumerate(SAMPLE_QUERIES):
            if chip_cols[idx % 3].button(sample, key=f"sample_{idx}", use_container_width=True):
                st.session_state.query_text = sample

        query = st.text_input(
            "अपना प्रश्न हिंदी या अंग्रेज़ी में लिखें (Ask in Hindi, Hinglish, or English):",
            key="query_text",
        )
        show_english = st.checkbox("अंग्रेज़ी सारांश भी दिखाएं (Show English reference)", value=True)

        if query.strip():
            matches = rank_records(records, query, state_filter, cat_filter, top_k=5)
            if not matches:
                st.warning("कोई मेल खाती योजना नहीं मिली। कृपया फ़िल्टर बदलें या सरल शब्दों में पूछें।")
            else:
                st.subheader(f"शीर्ष {len(matches)} संबंधित योजनाएं:")
                for score, rec in matches:
                    badge = rec.get("hindi_source") or (
                        "Adaption Enhanced" if (has_adapted and rec["hi_completion_after"]) else "English CC-BY-4.0 Metadata"
                    )
                    with st.expander(
                        f"**{rec['scheme_name']}** · `{rec['state']}` · [{badge}]",
                        expanded=(score == matches[0][0]),
                    ):
                        if rec["hi_completion_after"]:
                            st.markdown("#### ✨ Adaption-Enhanced Hindi Answer")
                            st.write(rec["hi_completion_after"])
                            if rec["hi_completion_before"]:
                                with st.expander("Compare with Baseline (Before Adaption)"):
                                    st.write(rec["hi_completion_before"])
                        elif rec["hi_completion_before"]:
                            st.markdown("#### 📝 नागरिक उत्तर (Hindi Answer)")
                            st.write(rec["hi_completion_before"])

                        if show_english and rec["en_completion"]:
                            st.markdown(f"**English Summary:** {rec['en_completion']}")

                        c1, c2 = st.columns(2)
                        with c1:
                            st.markdown("**पात्रता (Eligibility):**")
                            st.caption(rec["eligibility_text"][:500] or "See official portal")
                            st.markdown("**आवश्यक दस्तावेज़ (Documents):**")
                            st.caption(rec["documents_required"][:400] or "See official portal")
                        with c2:
                            st.markdown("**लाभ (Benefits):**")
                            st.caption(rec["benefits"][:500] or "See official portal")
                            st.markdown("**आवेदन प्रक्रिया (How to Apply):**")
                            st.caption(rec["application_process"][:450] or "See official portal")

                        if rec["official_url"]:
                            st.markdown(f"🔗 **Official Portal:** [{rec['official_url']}]({rec['official_url']})")

    with tab_elig:
        st.subheader("🎯 मेरे लिए सही सरकारी योजना खोजें (Guided Eligibility Finder)")
        st.caption(
            "अपना राज्य, श्रेणी और स्थिति चुनें — सहायक-HI आपके राज्य की तथा केंद्रीय (Central) पात्र योजनाओं की सूची तैयार करेगा।"
        )
        ec1, ec2 = st.columns(2)
        user_state = ec1.selectbox("आपका राज्य / केंद्र शासित प्रदेश (Your State/UT)", states, index=0, key="elig_state")
        user_profile = ec2.selectbox(
            "नागरिक समूह / आवश्यकता (Citizen Profile)",
            list(PROFILE_KEYWORDS.keys()),
            index=0,
            key="elig_profile",
        )
        ef1, ef2, ef3 = st.columns(3)
        bpl_only = ef1.checkbox("केवल BPL / कम आय योजनाएं", value=False)
        disability_only = ef2.checkbox("केवल दिव्यांगजन (PwD) योजनाएं", value=False)
        women_only = ef3.checkbox("केवल महिला-केंद्रित योजनाएं", value=False)

        matched_elig = filter_eligible_schemes(
            records,
            user_state=user_state,
            profile=user_profile,
            bpl_only=bpl_only,
            disability_only=disability_only,
            women_only=women_only,
        )
        st.markdown(f"**मिले हुए संभावित विकल्प: {len(matched_elig)} योजनाएं** (शीर्ष 10 नीचे दिखाए गए हैं)")
        if not matched_elig:
            st.warning("इन विशेष फ़िल्टर से कोई योजना नहीं मिली। कृपया कुछ चेकबॉक्स हटाकर पुनः खोजें।")
        else:
            checklist_lines = [
                f"Sahayak-HI Eligibility Checklist | State: {user_state} | Profile: {user_profile}",
                "=" * 65,
                "",
            ]
            for rec in matched_elig[:10]:
                checklist_lines.append(f"- {rec['scheme_name']} ({rec['state']})")
                if rec["official_url"]:
                    checklist_lines.append(f"  Portal: {rec['official_url']}")
                with st.expander(f"**{rec['scheme_name']}** · `{rec['state']}` · `{rec['category']}`"):
                    if rec["hi_completion_after"]:
                        st.write(rec["hi_completion_after"])
                    elif rec["hi_completion_before"]:
                        st.write(rec["hi_completion_before"])
                    else:
                        st.write(rec["en_completion"])
                        st.caption(f"Eligibility: {rec['eligibility_text'][:400]}")
                    if rec["official_url"]:
                        st.markdown(f"🔗 **Official Portal:** [{rec['official_url']}]({rec['official_url']})")

            st.download_button(
                "📥 डाउनलोड पात्रता चेकलिस्ट (.txt)",
                data="\n".join(checklist_lines).encode("utf-8"),
                file_name="sahayak_hi_eligibility_checklist.txt",
                mime="text/plain",
            )

    with tab_eval:
        st.subheader("Independent Before vs. After Dataset Evaluation")
        if eval_summary:
            before = eval_summary.get("before", {})
            after = eval_summary.get("after")
            adaption_rep = eval_summary.get("adaption_platform_report")

            if adaption_rep:
                st.markdown("#### Adaption Platform Quality Score (Track A: 50 Curated Hindi)")
                ac1, ac2, ac3 = st.columns(3)
                ac1.metric("Score Before", adaption_rep.get("score_before", "N/A"))
                ac2.metric("Score After", adaption_rep.get("score_after", "N/A"))
                ac3.metric("Improvement", f"+{adaption_rep.get('improvement_percent', 'N/A')}%")

            tb_path = REPORTS_DIR / "eval" / "track_b_evaluation.json"
            if tb_path.exists():
                tb = json.loads(tb_path.read_text(encoding="utf-8"))
                tba = tb.get("adaption_platform_report", {})
                st.markdown("#### Adaption Platform Score (Track B: 150 → 300 Bilingual `IN/hi`)")
                tc1, tc2, tc3, tc4 = st.columns(4)
                tc1.metric("Score Before", tba.get("score_before", "N/A"))
                tc2.metric("Score After", tba.get("score_after", "N/A"))
                tc3.metric("Improvement", f"+{tba.get('improvement_percent', 'N/A')}%")
                tc4.metric("hi-Deva-IN Completeness", f"{tb['after_hi_150']['overall_completeness_pct']}%")

            st.markdown("#### Independent Rubric Metrics")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric(
                "Rows",
                after["row_count"] if after else before.get("row_count", 0),
            )
            m2.metric(
                "Avg Completion Words",
                after["avg_completion_words"] if after else before.get("avg_completion_words", 0),
                delta=(
                    round(after["avg_completion_words"] - before["avg_completion_words"], 1)
                    if after
                    else None
                ),
            )
            m3.metric(
                "Citizen Completeness",
                f"{(after or before).get('overall_completeness_pct', 0)}%",
                delta=(
                    f"{round(after['overall_completeness_pct'] - before['overall_completeness_pct'], 1)}%"
                    if after
                    else None
                ),
            )
            m4.metric(
                "Structured Formatting",
                f"{(after or before).get('structured_format_rate', 0)}%",
                delta=(
                    f"{round(after['structured_format_rate'] - before['structured_format_rate'], 1)}%"
                    if after
                    else None
                ),
            )

            st.markdown("**Citizen-Actionable Section Coverage:**")
            sec_rows = []
            b_sec = before.get("section_coverage_pct", {})
            a_sec = after.get("section_coverage_pct", {}) if after else {}
            for k, v in b_sec.items():
                row_d = {"Section": k.replace("_", " ").title(), "Before (%)": v}
                if after:
                    row_d["After (%)"] = a_sec.get(k, 0)
                sec_rows.append(row_d)
            st.table(sec_rows)

            fig1 = REPORTS_DIR / "figures" / "adaption_and_completeness_comparison.png"
            fig2 = REPORTS_DIR / "figures" / "section_coverage_breakdown.png"
            if fig1.exists():
                st.image(str(fig1), use_container_width=True)
            if fig2.exists():
                st.image(str(fig2), use_container_width=True)

            ds_path = REPORTS_DIR / "eval" / "downstream_eval.json"
            if ds_path.exists():
                ds = json.loads(ds_path.read_text(encoding="utf-8"))
                st.markdown("#### Downstream Assistant Benchmark (15 Held-Out Citizen Queries)")
                dc1, dc2, dc3, dc4 = st.columns(4)
                dc1.metric("Retrieval Recall@1", f"{ds['retrieval_recall_at_1_pct']}%")
                dc2.metric("Retrieval Recall@3", f"{ds['retrieval_recall_at_3_pct']}%")
                dc3.metric("MRR@5", f"{ds['retrieval_mrr_at_5']}")
                dc4.metric(
                    "Answer Completeness",
                    f"{ds['after_avg_completeness_pct']}%",
                    delta=f"+{round(ds['after_avg_completeness_pct'] - ds['before_avg_completeness_pct'], 1)}%",
                )
        else:
            st.info("Run `python scripts/evaluate_datasets.py` to generate evaluation metrics.")

        st.markdown("#### Curated Dataset Side-by-Side Sample Viewer")
        curated = [r for r in records if r["in_hindi_curated"]]
        if curated:
            idx = st.slider("Inspect Scheme Row", 0, len(curated) - 1, 0)
            item = curated[idx]
            st.markdown(f"**{item['scheme_name']}** (`{item['state']}` · `{item['category']}`)")
            c_left, c_right = st.columns(2)
            with c_left:
                st.markdown("**Before (Seed Hindi)**")
                st.write(f"**Prompt:** {item['hi_prompt_before']}")
                st.write(f"**Completion:** {item['hi_completion_before']}")
                st.caption(f"English ref: {item['en_completion']}")
            with c_right:
                st.markdown("**After (Adaption Enhanced)**")
                if item["hi_completion_after"]:
                    st.write(f"**Prompt:** {item['hi_prompt_after']}")
                    st.write(f"**Completion:** {item['hi_completion_after']}")
                else:
                    st.info("Upload `data/seed_civic_schemes_hi.csv` on Adaption and save export to `data/adapted_civic_schemes_hi.csv` to view enhanced output here.")

    with tab_about:
        st.markdown(
            """
### About Sahayak-HI (सहायक-HI)
- **Target Users:** Hindi-speaking citizens, rural households, construction/unorganized workers, women entrepreneurs, senior citizens, and students across India.
- **Problem:** Government scheme portals (`myscheme.gov.in`) contain dense English administrative text and fragmented eligibility criteria that are inaccessible to first-time internet users.
- **Data Source & Licence:** Curated from [`smartduketech/indian-government-schemes-2025`](https://huggingface.co/datasets/smartduketech/indian-government-schemes-2025) (**CC-BY-4.0**, SmartDuke Technologies).
- **Adaption Pipeline:** Seed UTF-8 CSV (`prompt`, `completion`) -> Adaption `Improve Data Quality` + `Adaptive Data` (`Prompt Deduplication`, `House Special`, `Prompt Rephrase`) -> Independent rubric & factual-grounding evaluation -> Interactive Assistant Demo.
- **Limitations:** Scheme rules, income ceilings, and benefit amounts reflect the July 2026 CC-BY-4.0 snapshot and may change over time; citizens should verify final eligibility on official `myscheme.gov.in` or state portals before applying.
"""
        )


if __name__ == "__main__":
    main()
