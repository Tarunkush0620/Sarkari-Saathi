# Submission Checklist — Adaption Dataset Challenge 2026

Deadline: **December 15, 2026, 11:59 PM IST** (One team · One entry · One platform · One link).

## Step 1: Account & Verification (Once per team)
- [ ] Confirmed registration on **either** Unstop **or** Hackyard (not both).
- [ ] Created Adaption account at `https://adaptionlabs.ai/app` using the **same registered email**.
- [ ] Submitted the Account Verification Google Form with one combined PDF of member screenshots (max 10 MB, emails visible, passwords/API keys hidden).

## Step 2: Run Adaption on Your Seed Dataset
- [x] Uploaded `data/seed_civic_schemes_hi.csv` to Adaption (`dataset_id = 72176299-c787-4dce-82c8-cf5ce88c2bef`).
- [x] Ran Adaptive Data (`deduplication`, `prompt_rephrase`, `hallucination_mitigation`, 5 safety categories, custom Hindi citizen blueprint) -> **Score `6.0` (C) -> `7.9` (B) (+31.7%)**.
- [x] Exported improved dataset to `data/adapted_civic_schemes_hi.csv` and saved `reports/adaption_run_report.json`.

## Step 3: Re-run Evaluation & Refresh README
- [x] Ran `python scripts/evaluate_datasets.py` -> generated `reports/evaluation_report.md` and `reports/sample_comparison_10.md` (`41.6% -> 99.6%` citizen completeness).
- [x] Ran `python tests/test_pipeline.py` -> all 4 tests passed.
- [x] Updated `README.md` Sections 3, 4, and 6 with exact Dataset ID, Before/After metrics, and human audit findings.
- [x] Fill in your **Team Name and Team Member Names** in `README.md` Section 7 (`Striver`: Tarun Kushwaha & Kritika Jha).
- [ ] *(Optional)* Add Adaption dashboard screenshots to `reports/screenshots/`.

## Step 4: Publish Public Link & Submit Demo
1. Verify the demo locally: `streamlit run app.py`
2. Push this entire folder to a **public GitHub repository** (or Hugging Face repo). *(Do NOT commit any API keys.)*
3. *(Recommended)* Deploy `app.py` for free on **Streamlit Community Cloud** or **Hugging Face Spaces** and add the live URL to `README.md` (or record a 2-minute demo video and link it in `README.md`).
4. Open your public repo link in an **Incognito/Private browser window** to confirm judges can view everything without signing in.
5. Submit **one link** on **one platform only** (Unstop OR `https://app.hackyard.org/e/adaption-labs`) before **Dec 15, 2026, 11:59 PM IST**.
