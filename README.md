# Sahayak-HI (सहायक-HI) — Hindi Civic & Welfare Schemes Assistant

> **Adaption Dataset Challenge 2026** (Hackyard × Adaption) · **Team:** `Striver` (`Tarun Kushwaha`, `Kritika Jha`)  
> Building an accessible, citizen-ready Hindi instruction-tuning dataset and Q&A assistant for Indian Central & State Government welfare schemes.

- **Live Assistant Demo:** `<ADD_STREAMLIT_CLOUD_OR_HF_SPACES_URL>` *(run locally via `python -m streamlit run app.py`)*
- **90-Second Demo Video:** `<ADD_YOUTUBE_OR_LOOM_URL>`
- **Adaption Dataset IDs:** Track A `72176299-c787-4dce-82c8-cf5ce88c2bef` (`+31.7%`) · Track B `27ad8900-da74-4569-a592-99155336c4bf` (`+112.5%`, `150 → 300` bilingual `IN/hi`)

---

## 1. Use Case & Intended Users

**One-sentence summary:** **Sahayak-HI (सहायक-HI)** helps Hindi-speaking citizens, rural households, construction and unorganized workers, farmers, women entrepreneurs, senior citizens, and students understand Indian government welfare schemes—eligibility, benefits, required documents, and application steps—in plain, actionable Hindi.

### Why this matters
Official welfare portals such as `myscheme.gov.in` and open government datasets are predominantly written in dense bureaucratic English with fragmented eligibility clauses and HTML/formatting artifacts. First-time internet users and non-English speakers often miss life-changing benefits (housing grants, accident/life insurance, scholarships, medical aid, and livelihood loans) because information is not available in clear, structured Hindi.

### Assistant Behaviour
- Answers queries in **Devanagari Hindi** (while also supporting **Hinglish/English** search in the demo).
- Breaks down every scheme into citizen-friendly facts: **Eligibility (पात्रता)**, **Benefits (लाभ)**, **Required Documents (आवश्यक दस्तावेज़)**, **How to Apply (आवेदन प्रक्रिया)**, and **Official Portal Link**.
- Grounds every rupee amount, age limit, and portal reference in verified public scheme data, avoiding hallucinated claims.

---

## 2. Data Source & Licence

- **Primary Seed Source:** [`smartduketech/indian-government-schemes-2025`](https://huggingface.co/datasets/smartduketech/indian-government-schemes-2025) (maintained by SmartDuke Technologies, parsed from `myscheme.gov.in`, snapshot July 2026).
- **Licence:** **Creative Commons Attribution 4.0 International (`CC-BY-4.0`)** — permits adaptation, translation, and redistribution with attribution.
- **Safety & Compliance:** Contains only public government scheme rules and benefits. No personal data, confidential records, or unsafe content.

### Curated Datasets in This Repository
| File | Description | Rows |
|---|---|---:|
| `data/source_schemes_metadata.json` | Verified CC-BY-4.0 source records with full provenance & official URLs | 150 |
| `data/seed_civic_schemes_en.csv` | Baseline English `prompt,completion` dataset across Central & State schemes | 150 |
| `data/seed_civic_schemes_hi.csv` | Curated Hindi baseline `prompt,completion` CSV (ready for Adaption upload) | 50 |
| `data/seed_civic_schemes_hi_bilingual.csv` | Hindi + English paired reference table with `slug`, `state`, `category`, and `official_url` | 50 |
| `data/adapted_civic_schemes_hi.csv` | Track A: Adaption Adaptive Data CSV (`enhanced_prompt`, `enhanced_completion`, `persona_injection`) | 50 |
| `data/adapted_civic_schemes_hi_v2.csv` | Track A post-audit cleaned v2 dataset with Hindi spelling fixes & human audit worksheet | 50 |
| `data/adapted_civic_schemes_localized_300.csv` | Track B: 150 schemes localized to India Hindi (`150 original` + `150 hi-Deva-IN`) | 300 |

---

## 3. How We Used Adaption (Two Deliberate Iterations)

1. **Seed Preparation (`scripts/fetch_seed_data.py` & `scripts/build_hindi_seed.py`):**
   - Filtered 150 Central & Hindi-belt schemes (Central, Jharkhand, Rajasthan, Madhya Pradesh, Chhattisgarh, Haryana, Delhi, Uttarakhand, Bihar, Uttar Pradesh) from the CC-BY-4.0 source, cleaning HTML entities (`&amp;`, `<br>`).
   - Built a 50-row native Hindi baseline (`data/seed_civic_schemes_hi.csv`, avg. 35.8 words/answer, 0% bulleted structure, missing document checklists on 94% of rows) plus a 150-row English baseline (`data/seed_civic_schemes_en.csv`).
2. **Track A — Native Hindi Enhancement (`sahayak_hi_civic_schemes`):**
   - **Dataset ID:** `72176299-c787-4dce-82c8-cf5ce88c2bef` | **Run ID:** `dataset-318f33da-a66b-402e-b237-cd2d4eb2098b-1796930104518` (50 rows, 1 credit)
   - **Recipes & Controls:** `deduplication=True`, `prompt_rephrase=True`, `reasoning_traces=False`, `length="detailed"`, `hallucination_mitigation=True`, 5 safety categories, and a custom Devanagari Hindi citizen-assistant blueprint enforcing 5 structured sections.
   - **Adaption Platform Score:** `6.0` (Grade `C`, percentile `7.2`) → **`7.9` (Grade `B`, percentile `17.8`)**, **`+31.7%`** (`message_quality`: `5.98 → 7.46`, `+24.7%`; `completion_quality`: `5.98 → 8.30`, `+38.8%`).
   - Post-processed into `data/adapted_civic_schemes_hi_v2.csv` after automated spell/grounding audit (`scripts/audit_and_clean_adapted.py`).
3. **Track B — Scale + Cross-Lingual India-Hindi Localization (`sahayak_en_to_hi_150`):**
   - **Dataset ID:** `27ad8900-da74-4569-a592-99155336c4bf` | **Run ID:** `dataset-73a641d1-cf88-48b9-babf-86ee539bf071-1796932867218` (150 input → **300 output rows**: `150 original` + `150 hi-Deva-IN`, 3 credits)
   - **Recipes & Localization:** `deduplication=True`, `prompt_rephrase=True`, `hallucination_mitigation=True`, `localize={"pairs": [{"country": "IN", "language": "hi"}], "sample_rate": 1.0}`.
   - **Adaption Platform Score:** `4.0` (Grade `D`, percentile `7.7`) → **`8.5` (Grade `B`, percentile `19.2`)**, **`+112.5%`** (`message_quality`: `6.35 → 8.23`, `+29.6%`; `completion_quality`: `2.15 → 8.82`, `+310.2%`).
4. **Optional AutoScientist Model Training:**
   - Not used in this submission (optional per challenge rules); instead we proved downstream task value via a 15-query held-out retrieval & response benchmark.

---

## 4. Evaluation Results (Before vs. After)

Because the Adaption platform score is supporting evidence only, we built an independent, reproducible evaluation suite (`scripts/evaluate_datasets.py`) aligning `data/adapted_civic_schemes_hi.csv` back to each seed row via original `prompt` and measuring five dimensions:
1. **Citizen-Actionable Completeness:** Coverage of Eligibility, Benefits, Documents Required, Application Process, and Official Reference.
2. **Structural Formatting Rate:** Presence of numbered steps/bullets vs. unstructured prose.
3. **Devanagari Script Purity:** Ratio of Devanagari characters (`\u0900-\u097F`) to Latin characters.
4. **Numeric Fact Retention:** Checks whether exact rupee amounts, percentages, and age limits from the seed dataset are preserved.
5. **Prompt Uniqueness:** `RapidFuzz` token-sort duplicate detection (`>= 88%` threshold).

### Measured Before vs. After Results
| Metric | Before (Seed) | After (Adaption) | Change |
|---|---:|---:|---:|
| Rows | 50 | 50 | +0 |
| Avg. Prompt Length (words) | 13.6 | 64.1 | +50.5 |
| Avg. Completion Length (words) | 35.8 | 910.2 | +874.4 |
| Devanagari Script Purity (%) | 97.68% | 92.3% | -5.4% |
| Structured Formatting Rate (%) | 0.0% | 100.0% | +100.0% |
| HTML / Scrape Artifact Rate (%) | 0.0% | 0.0% | 0.0% |
| Near-Duplicate Prompt Pairs | 0 | 0 | +0 |
| Overall Citizen Completeness (%) | 41.6% | 99.6% | +58.0% |
| Numeric Fact Retention (%) | 100.0% | 83.5% | -16.5% |

*(Track B — 150 → 300 bilingual rows, `reports/track_b_evaluation.md`: `hi-Deva-IN` subset achieved **99.1% Citizen Completeness**, **100.0% Structured Formatting**, and **94.27% Devanagari Script Purity**, up from 22.8% completeness on the raw English seed.)*

### Citizen-Actionable Section Coverage
| Section | Before (%) | After (%) | Change |
|---|---:|---:|---:|
| Eligibility | 66.0% | 100.0% | +34.0% |
| Benefits | 78.0% | 98.0% | +20.0% |
| Documents | 6.0% | 100.0% | +94.0% |
| Process | 46.0% | 100.0% | +54.0% |
| Official Ref | 12.0% | 100.0% | +88.0% |

See full generated reports in `reports/evaluation_report.md` and `reports/sample_comparison_10.md` (with English summaries for every sample row).

![Before vs After Comparison](reports/figures/adaption_and_completeness_comparison.png)

![Citizen-Actionable Section Coverage](reports/figures/section_coverage_breakdown.png)

### Downstream Assistant Evaluation (15 Held-Out Citizen Queries)
To verify task-level impact beyond static dataset scores, we tested 15 unseen colloquial Hindi, Hinglish, and English queries (`scripts/evaluate_downstream_rag.py`) against the assistant when backed by Before (`seed`) vs. After (`adapted v2`) data:

- **Retrieval Performance (Hybrid `char_wb` TF-IDF + Synonym + Unit Norm):** `Recall@1 = 100.0% (15/15)`, `Recall@3 = 100.0% (15/15)`, `MRR@5 = 1.000`
- **Actionable Answer Completeness:** `46.7%` → **`98.7%`** (`+52.0%`)
- **Structured Step/List Formatting:** `0.0%` → **`100.0%`** (`+100.0%`)
- **Avg. Response Length:** `36.6` → **`867.1` words**

Full breakdown: `reports/downstream_eval.md` | Post-audit worksheet: `reports/human_audit_worksheet.md` | Track B report: `reports/track_b_evaluation.md`.

---

## 5. Interactive Assistant Demo

Run the interactive **Sahayak-HI** Streamlit demo locally:
```bash
pip install -r requirements.txt
python -m streamlit run app.py
```
Features:
- **Ask Assistant (Hybrid TF-IDF + Bilingual Retrieval):** Hindi, Hinglish, and English search across all 150 CC-BY-4.0 schemes + 50 curated Hindi Q&A pairs (`100.0%` Recall@1 on 15 unseen citizen queries).
- **Guided Eligibility Finder (`मेरे लिए योजना खोजें`):** Matches Central + State schemes by State/UT, Citizen Profile, BPL, Disability (≥40%), and Women-only filters, with a downloadable `.txt` checklist.
- **Before vs. After Dataset Explorer Tab:** Interactive charts, Adaption metrics, and side-by-side row comparison.
- Automatically loads post-audit v2 (`data/adapted_civic_schemes_hi_v2.csv`) when present.

---

## 6. Limitations & Human Audit Findings

1. **Snapshot Currency & Web-Grounding Drift:** Source scheme benefits reflect the July 2026 CC-BY-4.0 snapshot, while Adaption's `hallucination_mitigation` web grounding occasionally updated or reframed legacy schemes (e.g., reframing the legacy OBC Pre-Matric Scholarship into the successor `PM-YASASVI` scheme). Citizens should always confirm current guidelines on `myscheme.gov.in` before applying.
2. **Numeric Representation & Audit (`83.5%` Indian-Unit-Normalized Match):** Normalizing `लाख`/`करोड़`/`हजार` phrases raised measured retention from 75.2% to 83.5%; the remaining 14 flagged rows in `reports/human_audit_worksheet.md` reflect updated web-grounded amounts or paraphrased thresholds.
3. **Language Polish:** Mechanical Hindi typos found on 3 rows (`ओबोसी`, `निर्दिृत`, `महत्वकांक्षी`) were fixed in `data/adapted_civic_schemes_hi_v2.csv`, while occasional English subheadings (`Eligibility Criteria`) remain for bilingual readability.
4. **Dialects vs. Standard Hindi:** Answers use standard Devanagari Hindi (`खड़ी बोली`), whereas rural users may speak regional dialects (Bhojpuri, Awadhi, Bundeli, Marwari, Chhattisgarhi).
5. **Model Training:** This entry evaluates dataset quality directly across two Adaption tracks and uses hybrid retrieval in the demo rather than fine-tuning custom weights via AutoScientist.

---

## 7. Team Members

- **Team Name:** `Striver`
- **Members:**
  - `Tarun Kushwaha`
  - `Kritika Jha`
