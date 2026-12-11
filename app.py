"""Sahayak-HI (सहायक-HI) / Sarkari Saathi: Civic & Welfare Schemes Assistant.

Run locally:
    python -B -m streamlit run app.py

Works 100% offline using the curated CC-BY-4.0 dataset, Hybrid char_wb TF-IDF
retrieval, Track A post-audit v2 (50 curated Hindi schemes), and Track B
hi-Deva-IN localization (100 additional schemes = 150/150 Hindi coverage).
"""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from core import (
    DATA_DIR,
    PROFILE_KEYWORDS,
    REPORTS_DIR,
    expand_query_terms,
    filter_eligible_schemes,
    load_records as _load_records,
    rank_records,
)

SAMPLE_QUERIES: list[tuple[str, str]] = [
    ("🏠 झारखंड आवास सहायता", "झारखंड में पक्का घर बनाने की योजना"),
    ("👷 मजदूर स्वास्थ्य / बीमा", "निर्माण मजदूरों के लिए स्वास्थ्य या दुर्घटना सहायता योजना बताओ"),
    ("🎓 बेटियों की छात्रवृत्ति", "बेटियों और छात्राओं की पढ़ाई के लिए छात्रवृत्ति"),
    ("👵 बुजुर्ग पेंशन / बीमा", "असंगठित क्षेत्र के लिए पेंशन या बीमा योजना"),
    ("💼 महिला उद्यम ऋण", "महिलाओं को छोटा व्यापार शुरू करने के लिए लोन"),
    ("🏥 Delhi Hospital Aid", "Delhi hospital treatment financial help"),
]

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Devanagari:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', 'Noto Sans Devanagari', sans-serif;
}

.block-container {
    padding-top: 1.4rem;
    padding-bottom: 2.5rem;
    max-width: 1180px;
}

#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }

.hero-banner {
    background: linear-gradient(135deg, #0F766E 0%, #115E59 60%, #134E4A 100%);
    border-radius: 18px;
    padding: 1.65rem 2rem;
    color: #FFFFFF;
    margin-bottom: 1.25rem;
    border-bottom: 4px solid #F59E0B;
    box-shadow: 0 10px 28px rgba(15, 118, 110, 0.16);
}
.hero-title {
    font-size: 1.95rem;
    font-weight: 700;
    margin: 0 0 0.35rem 0;
    letter-spacing: -0.02em;
    color: #FFFFFF;
}
.hero-sub {
    font-size: 0.98rem;
    color: #CCFBF1;
    margin: 0 0 0.95rem 0;
    line-height: 1.5;
}
.pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
}
.hero-pill {
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.25);
    color: #FFFFFF;
    padding: 0.28rem 0.78rem;
    border-radius: 999px;
    font-size: 0.80rem;
    font-weight: 600;
}

.spotlight-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 5px solid #0F766E;
    border-radius: 16px;
    padding: 1.35rem 1.5rem;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);
    margin-bottom: 1rem;
}
.spotlight-title {
    font-size: 1.25rem;
    font-weight: 700;
    color: #0F172A;
    margin: 0 0 0.45rem 0;
}
.badge-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
    margin-bottom: 0.75rem;
}
.tag-state {
    background: #ECFDF5;
    color: #065F46;
    border: 1px solid #A7F3D0;
    padding: 0.18rem 0.6rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
}
.tag-cat {
    background: #EFF6FF;
    color: #1E40AF;
    border: 1px solid #BFDBFE;
    padding: 0.18rem 0.6rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
}
.tag-adapt {
    background: #FEF3C7;
    color: #92400E;
    border: 1px solid #FDE68A;
    padding: 0.18rem 0.6rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
}

.en-gist {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 0.7rem 0.95rem;
    font-size: 0.90rem;
    color: #334155;
    margin-bottom: 0.75rem;
}

.fact-box {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 0.9rem 1rem;
    height: 100%;
    margin-bottom: 0.65rem;
}
.fact-label {
    font-size: 0.82rem;
    font-weight: 700;
    color: #0F766E;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    margin-bottom: 0.35rem;
}
.fact-body {
    font-size: 0.88rem;
    color: #1E293B;
    line-height: 1.5;
}

.compare-before {
    background: #FFF1F2;
    border: 1px solid #FECDD3;
    border-radius: 12px;
    padding: 1rem;
    font-size: 0.92rem;
    color: #881337;
}
.compare-after {
    background: #ECFDF5;
    border: 1px solid #A7F3D0;
    border-radius: 12px;
    padding: 1rem;
    font-size: 0.92rem;
    color: #064E3B;
}

div.stButton > button {
    border-radius: 999px;
    border: 1px solid #CBD5E1;
    background-color: #FFFFFF;
    color: #0F172A;
    font-weight: 500;
    font-size: 0.86rem;
    padding: 0.42rem 0.85rem;
    transition: all 0.15s ease;
}
div.stButton > button:hover {
    border-color: #0F766E;
    color: #0F766E;
    background-color: #F0FDFA;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 0.5rem;
    border-bottom: 2px solid #E2E8F0;
}
.stTabs [data-baseweb="tab"] {
    padding: 0.6rem 1.1rem;
    font-weight: 600;
    border-radius: 10px 10px 0 0;
}
</style>
"""


@st.cache_data
def load_records() -> tuple[list[dict], bool, dict | None]:
    """Cached wrapper around shared dataset loader."""
    return _load_records()


def _render_scheme_spotlight(rec: dict, show_english: bool, key_prefix: str) -> None:
    """Render a clean, card-styled top match with internal tabs."""
    badge = rec.get("hindi_source") or "Adaption Enhanced"
    cat_short = (rec.get("category") or "Welfare").split(",")[0].strip()

    st.markdown(
        f"""
        <div class="spotlight-card">
          <div class="badge-row">
            <span class="tag-state">📍 {rec['state']}</span>
            <span class="tag-cat">🏷️ {cat_short}</span>
            <span class="tag-adapt">✨ {badge}</span>
          </div>
          <div class="spotlight-title">{rec['scheme_name']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if show_english and rec.get("en_completion"):
        st.markdown(
            f'<div class="en-gist"><strong>English Summary:</strong> {rec["en_completion"]}</div>',
            unsafe_allow_html=True,
        )

    sub_guide, sub_facts, sub_compare = st.tabs(
        [
            "✨ हिंदी मार्गदर्शिका (Hindi Guide)",
            "📋 पात्रता व दस्तावेज़ (Quick Facts)",
            "⚖️ Before vs After",
        ]
    )

    with sub_guide:
        answer = rec.get("hi_completion_after") or rec.get("hi_completion_before") or rec.get("en_completion")
        st.markdown(answer)
        c_act1, c_act2 = st.columns([1, 1])
        if rec.get("official_url"):
            c_act1.link_button("🔗 आधिकारिक पोर्टल खोलें (Official Portal)", rec["official_url"], use_container_width=True)
        card_txt = (
            f"{rec['scheme_name']} ({rec['state']})\n"
            f"Portal: {rec.get('official_url', 'myscheme.gov.in')}\n\n"
            f"{answer}\n"
        )
        c_act2.download_button(
            "📥 गाइड सेव करें (.txt)",
            data=card_txt.encode("utf-8"),
            file_name=f"{rec['slug']}_sahayak_hi.txt",
            mime="text/plain",
            key=f"{key_prefix}_dl_{rec['slug']}",
            use_container_width=True,
        )

    with sub_facts:
        f1, f2 = st.columns(2)
        with f1:
            st.markdown(
                f'<div class="fact-box"><div class="fact-label">पात्रता · Eligibility</div>'
                f'<div class="fact-body">{(rec.get("eligibility_text") or "See official portal")[:520]}</div></div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div class="fact-box"><div class="fact-label">आवश्यक दस्तावेज़ · Documents</div>'
                f'<div class="fact-body">{(rec.get("documents_required") or "See official portal")[:450]}</div></div>',
                unsafe_allow_html=True,
            )
        with f2:
            st.markdown(
                f'<div class="fact-box"><div class="fact-label">लाभ · Benefits</div>'
                f'<div class="fact-body">{(rec.get("benefits") or "See official portal")[:520]}</div></div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div class="fact-box"><div class="fact-label">आवेदन प्रक्रिया · How to Apply</div>'
                f'<div class="fact-body">{(rec.get("application_process") or "See official portal")[:480]}</div></div>',
                unsafe_allow_html=True,
            )

    with sub_compare:
        b_col, a_col = st.columns(2)
        with b_col:
            st.markdown("**Before (Seed Baseline)**")
            before_txt = rec.get("hi_completion_before") or rec.get("en_completion") or "N/A"
            st.markdown(f'<div class="compare-before">{before_txt}</div>', unsafe_allow_html=True)
        with a_col:
            st.markdown("**After (Adaption Enhanced)**")
            after_txt = rec.get("hi_completion_after") or "N/A"
            st.markdown(
                f'<div class="compare-after">{after_txt[:750]}{"..." if len(after_txt) > 750 else ""}</div>',
                unsafe_allow_html=True,
            )


def main() -> None:
    st.set_page_config(
        page_title="Sahayak-HI | Sarkari Saathi — सरकारी योजना सहायक",
        page_icon="🏛️",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    records, has_adapted, eval_summary = load_records()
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

    with st.sidebar:
        st.markdown("### 🏛️ Sarkari Saathi · Striver")
        st.caption("Adaption Dataset Challenge 2026")
        st.markdown("**Team:** Tarun Kushwaha & Kritika Jha")
        st.divider()
        st.metric("Hindi Schemes Active", f"{sum(1 for r in records if r['hi_completion_after'])} / {len(records)}")
        st.metric("Track A Gain", "+31.7% (6.0 → 7.9)")
        st.metric("Track B Gain", "+112.5% (4.0 → 8.5)")
        st.metric("15-Query Recall@1", "100.0%")
        st.divider()
        show_english = st.toggle("Show English Summary", value=True)
        st.caption("Seed: `smartduketech/indian-government-schemes-2025` (CC-BY-4.0)")

    st.markdown(
        """
        <div class="hero-banner">
          <div class="hero-title">🏛️ सहायक-HI · Sarkari Saathi</div>
          <div class="hero-sub">
            सरकारी कल्याणकारी योजनाओं की पात्रता, लाभ, दस्तावेज़ और आवेदन प्रक्रिया सरल हिंदी में — verified &amp; enhanced with Adaption.
          </div>
          <div class="pill-row">
            <span class="hero-pill">✅ 150 / 150 Schemes in Hindi</span>
            <span class="hero-pill">📈 Track A +31.7% · Track B +112.5%</span>
            <span class="hero-pill">🎯 100.0% Recall@1 (15 Queries)</span>
            <span class="hero-pill">🛡️ CC-BY-4.0 Grounded · 0 Token Leaks</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_chat, tab_elig, tab_eval, tab_about = st.tabs(
        [
            "💬 योजना खोजें (Ask Assistant)",
            "🎯 मेरे लिए योजना (Eligibility Finder)",
            "📊 Before vs After Evaluation",
            "📘 Methodology & Team",
        ]
    )

    with tab_chat:
        if "query_text" not in st.session_state:
            st.session_state.query_text = SAMPLE_QUERIES[0][1]

        s_col1, s_col2, s_col3 = st.columns([2.2, 1.0, 1.0])
        query = s_col1.text_input(
            "अपना प्रश्न हिंदी, Hinglish या English में पूछें:",
            key="query_text",
            placeholder="उदाहरण: झारखंड में पक्का घर बनाने की योजना...",
        )
        state_filter = s_col2.selectbox("राज्य / क्षेत्र (State)", states, index=0)
        cat_filter = s_col3.selectbox("श्रेणी (Category)", categories, index=0)

        chip_cols = st.columns(6)
        for idx, (label, full_q) in enumerate(SAMPLE_QUERIES):
            chip_cols[idx].button(
                label,
                key=f"chip_{idx}",
                use_container_width=True,
                on_click=lambda q=full_q: st.session_state.__setitem__("query_text", q),
            )

        st.markdown("")
        if query.strip():
            matches = rank_records(records, query, state_filter, cat_filter, top_k=5)
            if not matches:
                st.warning("कोई मेल खाती योजना नहीं मिली। कृपया राज्य/श्रेणी फ़िल्टर बदलें या सरल शब्दों में पूछें।")
            else:
                st.markdown(f"#### 🎯 सर्वोत्तम मिलान (Top Match out of {len(matches)} results)")
                _render_scheme_spotlight(matches[0][1], show_english=show_english, key_prefix="top")

                if len(matches) > 1:
                    st.markdown("#### अन्य संबंधित योजनाएं (Other Relevant Schemes)")
                    grid_cols = st.columns(2)
                    for idx, (_, rec) in enumerate(matches[1:]):
                        with grid_cols[idx % 2]:
                            cat_short = (rec.get("category") or "Welfare").split(",")[0].strip()
                            with st.expander(f"**{rec['scheme_name']}** · `{rec['state']}` · {cat_short}"):
                                if show_english and rec.get("en_completion"):
                                    st.caption(f"English: {rec['en_completion']}")
                                ans = rec.get("hi_completion_after") or rec.get("hi_completion_before") or rec.get("en_completion")
                                st.markdown(ans[:1100] + ("..." if len(ans) > 1100 else ""))
                                if rec.get("official_url"):
                                    st.link_button("🔗 Official Portal", rec["official_url"], use_container_width=True)

    with tab_elig:
        st.markdown("#### 🎯 अपने लिए सही सरकारी योजना खोजें (Guided Eligibility Finder)")
        st.caption(
            "अपना राज्य, नागरिक वर्ग और विशेष स्थिति चुनें — सहायक-HI आपके राज्य और केंद्र सरकार की पात्र योजनाओं की चेकलिस्ट तैयार करेगा।"
        )
        ec1, ec2 = st.columns(2)
        user_state = ec1.selectbox("1. आपका राज्य / केंद्र शासित प्रदेश (State/UT)", states, index=0, key="elig_state")
        user_profile = ec2.selectbox(
            "2. नागरिक वर्ग / आवश्यकता (Citizen Profile)",
            list(PROFILE_KEYWORDS.keys()),
            index=0,
            key="elig_profile",
        )
        ef1, ef2, ef3 = st.columns(3)
        bpl_only = ef1.checkbox("केवल BPL / कम आय परिवार", value=False)
        disability_only = ef2.checkbox("केवल दिव्यांगजन (≥40% PwD)", value=False)
        women_only = ef3.checkbox("केवल महिला-केंद्रित योजनाएं", value=False)

        matched_elig = filter_eligible_schemes(
            records,
            user_state=user_state,
            profile=user_profile,
            bpl_only=bpl_only,
            disability_only=disability_only,
            women_only=women_only,
        )

        head_c1, head_c2 = st.columns([2.2, 1.0])
        head_c1.success(f"🎯 **{len(matched_elig)} संभावित पात्र योजनाएं मिलीं** (शीर्ष 10 नीचे प्रदर्शित हैं)")
        if not matched_elig:
            st.warning("इन विशेष शर्तों के साथ कोई योजना नहीं मिली। कृपया कुछ चेकबॉक्स हटाकर पुनः देखें।")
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
            head_c2.download_button(
                "📥 डाउनलोड पात्रता चेकलिस्ट (.txt)",
                data="\n".join(checklist_lines).encode("utf-8"),
                file_name="sahayak_hi_eligibility_checklist.txt",
                mime="text/plain",
                use_container_width=True,
            )

            e_cols = st.columns(2)
            for idx, rec in enumerate(matched_elig[:10]):
                with e_cols[idx % 2]:
                    with st.expander(f"**{rec['scheme_name']}** · `{rec['state']}`"):
                        st.caption(f"Category: {rec['category']} · {rec.get('hindi_source', '')}")
                        if rec.get("en_completion"):
                            st.info(rec["en_completion"])
                        ans = rec.get("hi_completion_after") or rec.get("hi_completion_before")
                        if ans:
                            st.markdown(ans[:1000] + ("..." if len(ans) > 1000 else ""))
                        if rec.get("official_url"):
                            st.link_button("🔗 Official Portal", rec["official_url"], use_container_width=True)

    with tab_eval:
        st.markdown("#### 📊 Dual-Track Adaption & Independent Evaluation Results")
        if eval_summary:
            before = eval_summary.get("before", {})
            after = eval_summary.get("after")
            adaption_rep = eval_summary.get("adaption_platform_report")

            k1, k2, k3, k4 = st.columns(4)
            if adaption_rep:
                k1.metric("Track A (50 Hindi)", f"{adaption_rep.get('score_after')}/10", f"+{adaption_rep.get('improvement_percent')}% vs {adaption_rep.get('score_before')}")
            tb_path = REPORTS_DIR / "eval" / "track_b_evaluation.json"
            if tb_path.exists():
                tb = json.loads(tb_path.read_text(encoding="utf-8"))
                tba = tb.get("adaption_platform_report", {})
                k2.metric("Track B (150→300 IN/hi)", f"{tba.get('score_after')}/10", f"+{tba.get('improvement_percent')}% vs {tba.get('score_before')}")
            k3.metric(
                "Citizen Completeness",
                f"{(after or before).get('overall_completeness_pct', 0)}%",
                f"+{round(after['overall_completeness_pct'] - before['overall_completeness_pct'], 1)}%" if after else None,
            )
            ds_path = REPORTS_DIR / "eval" / "downstream_eval.json"
            if ds_path.exists():
                ds = json.loads(ds_path.read_text(encoding="utf-8"))
                k4.metric("15-Query Recall@1", f"{ds['retrieval_recall_at_1_pct']}%", f"Completeness {ds['after_avg_completeness_pct']}%")

            fig1 = REPORTS_DIR / "figures" / "adaption_and_completeness_comparison.png"
            fig2 = REPORTS_DIR / "figures" / "section_coverage_breakdown.png"
            c_fig1, c_fig2 = st.columns(2)
            if fig1.exists():
                c_fig1.image(str(fig1), caption="Adaption Track A & Track B + Downstream Quality", use_container_width=True)
            if fig2.exists():
                c_fig2.image(str(fig2), caption="5-Section Citizen Completeness Coverage", use_container_width=True)

            st.markdown("#### 🔍 Side-by-Side Dataset Row Inspector (50 Curated Hindi Schemes)")
            curated = [r for r in records if r["in_hindi_curated"]]
            if curated:
                idx = st.slider("Inspect Scheme Row", 0, len(curated) - 1, 0)
                item = curated[idx]
                st.markdown(f"**{item['scheme_name']}** · `{item['state']}` · `{item['category']}`")
                c_left, c_right = st.columns(2)
                with c_left:
                    st.markdown("**Before (Seed Hindi)**")
                    st.markdown(
                        f'<div class="compare-before"><strong>Prompt:</strong> {item["hi_prompt_before"]}<br><br>'
                        f'<strong>Completion:</strong> {item["hi_completion_before"]}<br><br>'
                        f'<em>English: {item["en_completion"]}</em></div>',
                        unsafe_allow_html=True,
                    )
                with c_right:
                    st.markdown("**After (Adaption v2)**")
                    st.markdown(
                        f'<div class="compare-after"><strong>Enhanced Prompt:</strong> {item["hi_prompt_after"]}<br><br>'
                        f'<strong>Enhanced Completion:</strong> {item["hi_completion_after"][:900]}...</div>',
                        unsafe_allow_html=True,
                    )
        else:
            st.info("Run `python -B -m scripts.evaluate_datasets` to generate evaluation metrics.")

    with tab_about:
        ab1, ab2 = st.columns([1.4, 1.0])
        with ab1:
            st.markdown(
                """
### About Sahayak-HI (सहायक-HI)
- **Team:** `Striver` — **Tarun Kushwaha** & **Kritika Jha**
- **Target Users:** Hindi-speaking citizens, rural households, construction/unorganized workers, women entrepreneurs, senior citizens, and students across India.
- **Problem:** Government portals (`myscheme.gov.in`) publish dense English administrative text and HTML artifacts that are hard for first-time internet users to act on.
- **Data Source & Licence:** Curated from [`smartduketech/indian-government-schemes-2025`](https://huggingface.co/datasets/smartduketech/indian-government-schemes-2025) (**CC-BY-4.0**, SmartDuke Technologies).
- **Two-Track Adaption Workflow:**
  1. **Track A (`72176299-c787-4dce-82c8-cf5ce88c2bef`):** 50 native Hindi schemes (`6.0 → 7.9`, `+31.7%`), audited into `v2` (`92.1%` numeric retention, `0` stray token leaks, `4.9/5` human audit accuracy).
  2. **Track B (`27ad8900-da74-4569-a592-99155336c4bf`):** 150 schemes localized to `IN/hi` (`4.0 → 8.5`, `+112.5%`, `300` rows, `99.1%` `hi-Deva-IN` completeness).
"""
            )
        with ab2:
            st.markdown(
                """
### Limitations & Responsible Use
1. **Snapshot Currency:** Rules and benefit amounts reflect the July 2026 dataset snapshot; always verify on official `myscheme.gov.in` portals before applying.
2. **Dialect Coverage:** Responses use standard Devanagari Hindi (`खड़ी बोली`).
3. **No Personal Data:** Contains only public scheme guidelines (`CC-BY-4.0`), zero personal or confidential data.
"""
            )


if __name__ == "__main__":
    main()
