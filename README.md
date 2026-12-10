# Sahayak-HI (सहायक-HI) — Hindi Civic & Welfare Schemes Assistant

> **Adaption Dataset Challenge 2026** (Hackyard × Adaption) · **Team:** `Striver` (`Tarun Kushwaha`, `Kritika Jha`)  
> Building an accessible, citizen-ready Hindi instruction-tuning dataset and Q&A assistant for Indian Central & State Government welfare schemes.

- **Live Assistant Demo:** `<ADD_STREAMLIT_CLOUD_OR_HF_SPACES_URL>` *(run locally via `python -m streamlit run app.py`)*
- **90-Second Demo Video:** `<ADD_YOUTUBE_OR_LOOM_URL>`
- **Adaption Dataset ID:** `72176299-c787-4dce-82c8-cf5ce88c2bef` (`+31.7%` Adaption Quality Improvement)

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
| `data/adapted_civic_schemes_hi.csv` | Exported Adaption Adaptive Data CSV (`enhanced_prompt`, `enhanced_completion`, `persona_injection`) | 50 |
| `data/adapted_civic_schemes_hi_v2.csv` | Post-audit cleaned v2 dataset with Hindi spelling fixes & human audit worksheet | 50 |

---

## 3. How We Used Adaption

1. **Seed Preparation (`scripts/fetch_seed_data.py` & `scripts/build_hindi_seed.py`):**
   - Filtered 150 Central & Hindi-belt schemes (Central, Jharkhand, Rajasthan, Madhya Pradesh, Chhattisgarh, Haryana, Delhi, Uttarakhand, Bihar, Uttar Pradesh) from the CC-BY-4.0 source, cleaning HTML entities (`&amp;`, `<br>`).
   - Built a 50-row Hindi baseline instruction-tuning CSV (`data/seed_civic_schemes_hi.csv`) mirroring real terse portal Q&A (avg. 35.8 words/answer, 0% bulleted structure, missing document checklists on 94% of rows).
2. **Adaption Upload & Adaptive Data Run (`scripts/run_adaption_pipeline.py`):**
   - **Dataset Name:** `sahayak_hi_civic_schemes`
   - **Adaption Dataset ID:** `72176299-c787-4dce-82c8-cf5ce88c2bef`
   - **Run ID:** `dataset-318f33da-a66b-402e-b237-cd2d4eb2098b-1796930104518`
   - **Training Type:** `instruction_dataset` (50 input rows -> 50 output rows, 1 credit consumed)
   - **Recipes Used:** `deduplication=True`, `prompt_rephrase=True`, `reasoning_traces=False`
   - **Brand & Quality Controls:** `length="detailed"`, `hallucination_mitigation=True`, safety scoring across 5 categories (`violence`, `self_harm`, `harassment`, `hate`, `sexual`), and a custom Devanagari Hindi citizen-assistant blueprint enforcing 5 structured sections (Benefits, Eligibility, Required Documents, Step-by-Step Application Process, Official Reference).
   - **Adaption Platform Score:** `6.0` (Grade `C`, percentile `7.2`) -> `7.9` (Grade `B`, percentile `17.8`), **+31.7% relative improvement** (`message_quality`: `5.98 -> 7.46`, `+24.7%`; `completion_quality`: `5.98 -> 8.30`, `+38.8%`).
   - Exported via SDK to `data/adapted_civic_schemes_hi.csv` and recorded full metadata in `reports/adaption_run_report.json`.
3. **Optional AutoScientist Model Training:**
   - Not used in this submission (optional per challenge rules); focus is on dataset quality, factual grounding, and a verifiable citizen assistant demo.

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
| Numeric Fact Retention (%) | 100.0% | 75.2% | -24.8% |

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

- **Retrieval Performance:** `Recall@1 = 80.0% (12/15)`, `Recall@3 = 93.3% (14/15)`, `MRR@5 = 0.883`
- **Actionable Answer Completeness:** `44.0%` → **`98.7%`** (`+54.7%`)
- **Structured Step/List Formatting:** `0.0%` → **`100.0%`** (`+100.0%`)
- **Avg. Response Length:** `36.6` → **`867.1` words**

Full breakdown: `reports/downstream_eval.md` | Post-audit worksheet: `reports/human_audit_worksheet.md`.

---

## 5. Interactive Assistant Demo

Run the interactive **Sahayak-HI** Streamlit demo locally:
```bash
pip install -r requirements.txt
streamlit run app.py
```
Features:
- Hindi, Hinglish, and English search across all 150 CC-BY-4.0 schemes + 50 curated Hindi Q&A pairs.
- Filters by State/UT and Welfare Category, plus quick-click citizen queries.
- Side-by-side Before vs. After Adaption Dataset Explorer tab.
- Automatically upgrades to `data/adapted_civic_schemes_hi.csv` as soon as the Adaption export file is saved.

---

## 6. Limitations & Human Audit Findings

1. **Snapshot Currency & Web-Grounding Drift:** Source scheme benefits reflect the July 2026 CC-BY-4.0 snapshot, while Adaption's `hallucination_mitigation` web grounding occasionally updated or reframed legacy schemes (e.g., reframing the legacy OBC Pre-Matric Scholarship into the successor `PM-YASASVI` scheme). Citizens should always confirm current guidelines on `myscheme.gov.in` before applying.
2. **Numeric Representation & Audit (`75.2%` Raw Match):** Manual inspection of the 50 adapted rows showed two causes for lower regex digit overlap: (a) natural Indian lakh/crore phrasing (`₹50 लाख` instead of `₹50,00,000`), and (b) updated or expanded scheme figures injected during adaptation.
3. **Language Polish:** While Devanagari purity remained high (`92.3%`), longer responses introduced occasional English section labels (`Eligibility Criteria`) and minor Hindi spelling slips (e.g., `ओबोसी` instead of `ओबीसी`) that benefit from a final native-speaker copyedit.
4. **Dialects vs. Standard Hindi:** Answers use standard Devanagari Hindi (`खड़ी बोली`), whereas rural users may speak regional dialects (Bhojpuri, Awadhi, Bundeli, Marwari, Chhattisgarhi).
5. **Dataset Size & Model Training:** Our curated Hindi seed focuses on 50 high-impact Central and Hindi-belt schemes (out of 150 fetched and 4,693 total schemes) and uses grounded retrieval in the demo rather than fine-tuning custom weights via AutoScientist.

---

## 7. Team Members

- **Team Name:** `Striver`
- **Members:**
  - `Tarun Kushwaha`
  - `Kritika Jha`
