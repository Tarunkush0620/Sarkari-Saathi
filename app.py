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
from pathlib import Path

import streamlit as st
from rapidfuzz import fuzz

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
    "भूमिहीन": ["landless", "aabY", "ग्रामीण"],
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
    meta_path = DATA_DIR / "source_schemes_metadata.json"
    bilingual_path = DATA_DIR / "seed_civic_schemes_hi_bilingual.csv"
    v2_path = DATA_DIR / "adapted_civic_schemes_hi_v2.csv"
    adapted_path = v2_path if v2_path.exists() else (DATA_DIR / "adapted_civic_schemes_hi.csv")
    eval_path = REPORTS_DIR / "evaluation_summary.json"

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
                "in_hindi_curated": True,
            }
        )

    # Also include the remaining curated CC-BY-4.0 schemes for broad search coverage
    for meta in metadata:
        if meta["slug"] in seen_slugs:
            continue
        records.append(
            {
                "slug": meta["slug"],
                "scheme_name": meta["name"],
                "state": meta["state"],
                "category": meta["category"],
                "hi_prompt_before": "",
                "hi_completion_before": "",
                "hi_prompt_after": "",
                "hi_completion_after": "",
                "en_prompt": f"What is {meta['name']} ({meta['state']})?",
                "en_completion": meta.get("description", ""),
                "official_url": meta.get("official_url") or meta.get("apply_url") or "",
                "benefits": meta.get("benefits", ""),
                "eligibility_text": meta.get("eligibility_text", ""),
                "documents_required": meta.get("documents_required", ""),
                "application_process": meta.get("application_process", ""),
                "in_hindi_curated": False,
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
    return list(dict.fromkeys(expanded))


def rank_records(
    records: list[dict],
    query: str,
    state_filter: str,
    category_filter: str,
    top_k: int = 5,
) -> list[tuple[float, dict]]:
    terms = expand_query_terms(query)
    q_low = query.lower().strip()
    scored: list[tuple[float, dict]] = []

    for rec in records:
        if state_filter != "All" and rec["state"] != state_filter:
            continue
        if category_filter != "All" and category_filter.lower() not in rec["category"].lower():
            continue

        searchable = " ".join(
            [
                rec["scheme_name"],
                rec["state"],
                rec["category"],
                rec["hi_prompt_before"],
                rec["hi_completion_before"],
                rec["hi_completion_after"],
                rec["en_prompt"],
                rec["en_completion"],
            ]
        ).lower()

        kw_hits = sum(1 for t in terms if t in searchable)
        fuzzy_hi = fuzz.token_set_ratio(q_low, (rec["hi_prompt_before"] + " " + rec["hi_completion_before"]).lower())
        fuzzy_en = fuzz.token_set_ratio(q_low, (rec["scheme_name"] + " " + rec["en_completion"]).lower())

        score = kw_hits * 18.0 + 0.55 * max(fuzzy_hi, fuzzy_en)
        if rec["in_hindi_curated"]:
            score += 12.0  # Prefer curated Hindi Q&A matches when relevance is close
        if score > 20:
            scored.append((score, rec))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_k]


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
        label = "post-audit v2 (`data/adapted_civic_schemes_hi_v2.csv`)" if (DATA_DIR / "adapted_civic_schemes_hi_v2.csv").exists() else "`data/adapted_civic_schemes_hi.csv`"
        st.success(
            f"✅ Adaption-enhanced dataset loaded ({label}). "
            "Responses below use your Adaption Adaptive Data output."
        )
    else:
        st.info(
            "ℹ️ Showing curated baseline Hindi seed dataset (`data/seed_civic_schemes_hi.csv`, 50 Hindi Q&A + 150 CC-BY-4.0 schemes). "
            "Once you export your Adaption run to `data/adapted_civic_schemes_hi.csv`, this demo automatically upgrades to Adaption-enhanced answers."
        )

    tab_chat, tab_eval, tab_about = st.tabs(
        [
            "💬 योजना खोजें (Ask Assistant)",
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
                    badge = "Adaption Enhanced" if (has_adapted and rec["hi_completion_after"]) else (
                        "Hindi Baseline Seed" if rec["in_hindi_curated"] else "English CC-BY-4.0 Metadata"
                    )
                    with st.expander(
                        f"**{rec['scheme_name']}** · `{rec['state']}` · [{badge}]",
                        expanded=(score == matches[0][0]),
                    ):
                        if rec["hi_completion_after"]:
                            st.markdown("#### ✨ Adaption-Enhanced Hindi Answer")
                            st.write(rec["hi_completion_after"])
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

    with tab_eval:
        st.subheader("Independent Before vs. After Dataset Evaluation")
        if eval_summary:
            before = eval_summary.get("before", {})
            after = eval_summary.get("after")
            adaption_rep = eval_summary.get("adaption_platform_report")

            if adaption_rep:
                st.markdown("#### Adaption Platform Quality Score")
                ac1, ac2, ac3 = st.columns(3)
                ac1.metric("Score Before", adaption_rep.get("score_before", "N/A"))
                ac2.metric("Score After", adaption_rep.get("score_after", "N/A"))
                ac3.metric("Improvement", f"{adaption_rep.get('improvement_percent', 'N/A')}%")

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

            ds_path = REPORTS_DIR / "downstream_eval.json"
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
