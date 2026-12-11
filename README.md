# Sahayak-HI (सहायक-HI) — Hindi Civic & Welfare Schemes Assistant

> **Adaption Dataset Challenge 2026** (Hackyard × Adaption) · **Team:** `Striver` (`Tarun Kushwaha`, `Kritika Jha`)  
> Building an accessible, citizen-ready Hindi instruction-tuning dataset and Q&A assistant for Indian Central & State Government welfare schemes.

- **Live Assistant Demo:** https://sarkari-saathi-mujq.vercel.app/ *(React + TypeScript + FastAPI on Vercel)*
- **Recorded Demo Walkthrough:** [reports/demo/sarkari_saathi_demo.mp4](reports/demo/sarkari_saathi_demo.mp4) *(1440×900 H.264 walkthrough across all tabs)*
- **Adaption Dataset IDs:** Track A `72176299-c787-4dce-82c8-cf5ce88c2bef` (`+31.7%`) · Track B `27ad8900-da74-4569-a592-99155336c4bf` (`+112.5%`, `150 → 300` bilingual `IN/hi`)

### 30-Second Judge Summary
| Dimension | Before (Seed) | After (Adaption + Audit v2) | Evidence |
|---|---:|---:|---|
| **Adaption Track A (50 Hindi)** | `6.0` (Grade `C`) | **`7.9`** (Grade `B`, **`+31.7%`**) | [adaption_run_report.json](reports/adaption/adaption_run_report.json) |
| **Adaption Track B (150 → 300 IN/hi)** | `4.0` (Grade `D`) | **`8.5`** (Grade `B`, **`+112.5%`**) | [adaption_run_report_track_b.json](reports/adaption/adaption_run_report_track_b.json) |
| **Citizen Completeness (Track A / Track B HI)** | `41.6%` / `22.8%` | **`99.6%`** / **`99.1%`** | [evaluation_report.md](reports/eval/evaluation_report.md) · [track_b_evaluation.md](reports/eval/track_b_evaluation.md) |
| **Structured Formatting & Numeric Retention** | `0.0%` / `100.0%` | **`100.0%`** / **`92.1%`** | [human_audit_worksheet.md](reports/audit/human_audit_worksheet.md) |
| **15-Query Held-Out Assistant Eval** | `46.7%` completeness | **`100.0%` Recall@1**, **`98.7%`** completeness | [downstream_eval.md](reports/eval/downstream_eval.md) |
| **10-Sample Human & Grounding Audit** | — | **`4.9/5` Accuracy · `5.0/5` Hindi · `0` leaks** | [sample_comparison_10.md](reports/audit/sample_comparison_10.md) |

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
| [data/seed/source_schemes_metadata.json](data/seed/source_schemes_metadata.json) | Verified CC-BY-4.0 source records with full provenance & official URLs | 150 |
| [data/seed/seed_civic_schemes_en.csv](data/seed/seed_civic_schemes_en.csv) | Baseline English `prompt,completion` dataset across Central & State schemes | 150 |
| [data/seed/seed_civic_schemes_hi.csv](data/seed/seed_civic_schemes_hi.csv) | Curated Hindi baseline `prompt,completion` CSV (ready for Adaption upload) | 50 |
| [data/seed/seed_civic_schemes_hi_bilingual.csv](data/seed/seed_civic_schemes_hi_bilingual.csv) | Hindi + English paired reference table with `slug`, `state`, `category`, and `official_url` | 50 |
| [data/adapted/adapted_civic_schemes_hi.csv](data/adapted/adapted_civic_schemes_hi.csv) | Track A: Raw Adaption Adaptive Data CSV (`enhanced_prompt`, `enhanced_completion`) | 50 |
| [data/adapted/adapted_civic_schemes_hi_v2.csv](data/adapted/adapted_civic_schemes_hi_v2.csv) | Track A post-audit cleaned v2 dataset (0 stray token leaks, 5 source-grounded corrections) | 50 |
| [data/adapted/adapted_civic_schemes_localized_300.csv](data/adapted/adapted_civic_schemes_localized_300.csv) | Track B: Raw Adaption localized export (`150 original` + `150 hi-Deva-IN`) | 300 |
| [data/adapted/adapted_civic_schemes_localized_300_v2.csv](data/adapted/adapted_civic_schemes_localized_300_v2.csv) | Track B post-audit cleaned v2 export (0 stray token leaks across all 150 `hi-Deva-IN` rows) | 300 |
| [data/adapted/track_b_hi_mapped.json](data/adapted/track_b_hi_mapped.json) | 150/150 Hungarian-matched Track B `hi-Deva-IN` responses powering full demo coverage | 150 |

### Workspace Structure
```text
Hackyard/
├── api.py                     # FastAPI backend serving TF-IDF API & TypeScript SPA
├── app.py                     # Streamlit fallback UI (Ask Assistant, Eligibility Finder, Eval)
├── README.md                  # Challenge submission write-up
├── SUBMISSION_CHECKLIST.md    # Final verification & submission checklist
├── requirements.txt           # Python dependencies
├── web/                       # React + TypeScript + Tailwind CSS frontend (Vite)
│   ├── public/figures/        # Chart assets served by the SPA
│   └── src/                   # Typed UI components, markdown renderer & client search
├── data/
│   ├── seed/                  # Original CC-BY-4.0 metadata & baseline CSVs
│   └── adapted/               # Track A & Track B Adaption exports + cleaned v2 datasets
├── reports/
│   ├── adaption/              # Adaption SDK run metadata & platform scores
│   ├── audit/                 # 10-row comparison & native-speaker grounding audit
│   ├── eval/                  # Automated dataset & 15-query downstream eval reports
│   ├── figures/               # Publication-grade Before/After PNG charts
│   └── screenshots/           # Drop Adaption dashboard/Measure screenshots here
├── scripts/                   # Reproducible fetch, Adaption, clean, eval & chart scripts
└── tests/                     # Automated integrity, retrieval & zero-leak test suite
```

---

## 3. How We Used Adaption (Two Deliberate Iterations)

1. **Seed Preparation (`scripts/fetch_seed_data.py` & `scripts/build_hindi_seed.py`):**
   - Filtered 150 Central & Hindi-belt schemes (Central, Jharkhand, Rajasthan, Madhya Pradesh, Chhattisgarh, Haryana, Delhi, Uttarakhand, Bihar, Uttar Pradesh) from the CC-BY-4.0 source, cleaning HTML entities (`&amp;`, `<br>`).
   - Built a 50-row native Hindi baseline (`data/seed/seed_civic_schemes_hi.csv`, avg. 35.8 words/answer, 0% bulleted structure, missing document checklists on 94% of rows) plus a 150-row English baseline (`data/seed/seed_civic_schemes_en.csv`).
2. **Track A — Native Hindi Enhancement (`sahayak_hi_civic_schemes`):**
   - **Dataset ID:** `72176299-c787-4dce-82c8-cf5ce88c2bef` | **Run ID:** `dataset-318f33da-a66b-402e-b237-cd2d4eb2098b-1796930104518` (50 rows, 1 credit)
   - **Recipes & Controls:** `deduplication=True`, `prompt_rephrase=True`, `reasoning_traces=False`, `length="detailed"`, `hallucination_mitigation=True`, 5 safety categories, and a custom Devanagari Hindi citizen-assistant blueprint enforcing 5 structured sections.
   - **Adaption Platform Score:** `6.0` (Grade `C`, percentile `7.2`) → **`7.9` (Grade `B`, percentile `17.8`)**, **`+31.7%`** (`message_quality`: `5.98 → 7.46`, `+24.7%`; `completion_quality`: `5.98 → 8.30`, `+38.8%`).
   - Post-processed into `data/adapted/adapted_civic_schemes_hi_v2.csv` after automated spell/grounding audit (`scripts/audit_and_clean_adapted.py`).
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

### Measured Before vs. After Results (Track A Post-Audit `v2`)
| Metric | Before (Seed) | After (Adaption v2) | Change |
|---|---:|---:|---:|
| Rows | 50 | 50 | +0 |
| Avg. Prompt Length (words) | 13.6 | 64.2 | +50.6 |
| Avg. Completion Length (words) | 35.8 | 914.8 | +879.0 |
| Devanagari Script Purity (%) | 97.68% | 92.26% | -5.4% |
| Structured Formatting Rate (%) | 0.0% | 100.0% | +100.0% |
| HTML / Scrape Artifact Rate (%) | 0.0% | 0.0% | 0.0% |
| Near-Duplicate Prompt Pairs | 0 | 0 | +0 |
| Overall Citizen Completeness (%) | 41.6% | 99.6% | +58.0% |
| Numeric Fact Retention (%) | 100.0% | 92.1% | -7.9% |

*(Track B — 150 → 300 bilingual rows, [reports/eval/track_b_evaluation.md](reports/eval/track_b_evaluation.md): `hi-Deva-IN` subset achieved **99.1% Citizen Completeness**, **100.0% Structured Formatting**, and **94.28% Devanagari Script Purity**, up from 22.8% completeness on the raw English seed.)*

### Citizen-Actionable Section Coverage
| Section | Before (%) | After (%) | Change |
|---|---:|---:|---:|
| Eligibility | 66.0% | 100.0% | +34.0% |
| Benefits | 78.0% | 98.0% | +20.0% |
| Documents | 6.0% | 100.0% | +94.0% |
| Process | 46.0% | 100.0% | +54.0% |
| Official Ref | 12.0% | 100.0% | +88.0% |

See full generated reports in [reports/eval/evaluation_report.md](reports/eval/evaluation_report.md) and [reports/audit/sample_comparison_10.md](reports/audit/sample_comparison_10.md) (with English summaries for every sample row).

![Before vs After Comparison](reports/figures/adaption_and_completeness_comparison.png)

![Citizen-Actionable Section Coverage](reports/figures/section_coverage_breakdown.png)

### Downstream Assistant Evaluation (15 Held-Out Citizen Queries)
To verify task-level impact beyond static dataset scores, we tested 15 unseen colloquial Hindi, Hinglish, and English queries (`scripts/evaluate_downstream_rag.py`) against the assistant when backed by Before (`seed`) vs. After (`adapted v2`) data:

- **Retrieval Performance (Hybrid `char_wb` TF-IDF + Synonym + Unit Norm):** `Recall@1 = 100.0% (15/15)`, `Recall@3 = 100.0% (15/15)`, `MRR@5 = 1.000`
- **Actionable Answer Completeness:** `46.7%` → **`98.7%`** (`+52.0%`)
- **Structured Step/List Formatting:** `0.0%` → **`100.0%`** (`+100.0%`)
- **Avg. Response Length:** `36.6` → **`867.1` words**

Full breakdown: [reports/eval/downstream_eval.md](reports/eval/downstream_eval.md) | Post-audit worksheet: [reports/audit/human_audit_worksheet.md](reports/audit/human_audit_worksheet.md) | Track B report: [reports/eval/track_b_evaluation.md](reports/eval/track_b_evaluation.md).

### Adaption Platform Evidence (Dashboard & Measure Screenshots)
All screenshots below were captured directly from the Adaption Labs dashboard and Measure views (no API keys or billing credentials exposed). See [reports/screenshots/README.md](reports/screenshots/README.md) for captions and dataset/run IDs.

![Adaption Dashboard Overview](reports/screenshots/01_adaption_dashboard.png)

| Track B — Overview (`india_govt_scheme_qa`, +112.5%) | Track B — Grade D → B & Percentile 7.6 → 19.2 |
|---|---|
| ![Track B Overview](reports/screenshots/02_track_b_overview.png) | ![Track B Grade and Percentile](reports/screenshots/03_track_b_grade_percentile.png) |

| Track A — Overview (`india_welfare_qa_hindi`, +31.7%) | Track A — Grade C → B & Percentile 7.2 → 17.8 |
|---|---|
| ![Track A Overview](reports/screenshots/04_track_a_overview.png) | ![Track A Grade and Percentile](reports/screenshots/05_track_a_grade_percentile.png) |

| Track A — Practical Information Charts | Track A — Topic & Beneficiary Breakdown |
|---|---|
| ![Track A Practical Info Charts](reports/screenshots/06_track_a_practical_info_charts.jpg) | ![Track A Topic and Beneficiary Charts](reports/screenshots/07_track_a_topic_beneficiary_charts.jpg) |

---

## 5. Interactive Assistant Demo (TypeScript + FastAPI & Streamlit)

### Option A — React + TypeScript + FastAPI App (Recommended)
```bash
pip install -r requirements.txt
cd web && npm install && npm run build && cd ..
python -B -m uvicorn api:app --host 0.0.0.0 --port 8000
```
Open `http://localhost:8000` (configured for Vercel multi-service deployment via root `vercel.json`: `/api/*` → FastAPI `app`, `/*` → Vite `web`).

### Option B — Streamlit App & Local Pipeline Tools
```bash
pip install -r requirements-dev.txt
python -B -m streamlit run app.py
```
Features:
- **100% Hindi Coverage (150/150 Schemes):** Combines the 50 Track A post-audit `v2` answers with all 100 remaining schemes from Track B `hi-Deva-IN` localization (`data/adapted/track_b_hi_mapped.json`).
- **Ask Assistant (Hybrid TF-IDF + Bilingual Retrieval):** Hindi, Hinglish, and English search across all 150 CC-BY-4.0 schemes (`100.0%` Recall@1 on 15 unseen citizen queries).
- **Guided Eligibility Finder (`मेरे लिए योजना खोजें`):** Matches Central + State schemes by State/UT, Citizen Profile, BPL, Disability (≥40%), and Women-only filters, with a downloadable `.txt` checklist.
- **Before vs. After Dataset Explorer Tab:** Interactive charts, Adaption metrics, and side-by-side row comparison.

---

## 6. Limitations & Human Audit Findings

1. **Snapshot Currency & Web-Grounding Drift:** Source scheme benefits reflect the July 2026 CC-BY-4.0 snapshot, while Adaption's `hallucination_mitigation` web grounding reframed or altered figures on 5 rows (`bhmnsp`, `bydbta`, `cbssc-tl`, `csspremsobcsi`, `akgbcsy`). We explicitly prepended verified CC-BY-4.0 `[स्रोत सत्यापन सुधार]` banners in `data/adapted/adapted_civic_schemes_hi_v2.csv`.
2. **Numeric Representation & Audit (`92.1%` Post-Audit Retention):** Normalizing `लाख`/`करोड़`/`हजार` phrases and adding source-grounding banners brought retention from 75.2% → 83.5% → **92.1%**; remaining flagged diffs in `reports/audit/human_audit_worksheet.md` are minor age/class shorthand paraphrases.
3. **Multilingual Token-Leak Cleanup (`0` Remaining):** Auditing `v2` caught and repaired stray CJK/Cyrillic/Arabic/Telugu subtokens and spelling slips across 17 rows (verified `0` remaining stray leaks; 10-row stratified audit averages: **Factual Accuracy 4.9/5, Hindi Naturalness 5.0/5, Citizen Clarity 5.0/5, Actionability 4.9/5**).
4. **Dialects vs. Standard Hindi:** Answers use standard Devanagari Hindi (`खड़ी बोली`), whereas rural users may speak regional dialects (Bhojpuri, Awadhi, Bundeli, Marwari, Chhattisgarhi).
5. **Model Training:** This entry evaluates dataset quality directly across two Adaption tracks and uses hybrid retrieval in the demo rather than fine-tuning custom weights via AutoScientist.

---

## 7. Team Members

- **Team Name:** `Striver`
- **Members:**
  - `Tarun Kushwaha`
  - `Kritika Jha`
