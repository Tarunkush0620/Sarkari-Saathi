# Submission Checklist — Adaption Dataset Challenge 2026

Deadline: **December 15, 2026, 11:59 PM IST** (One team · One entry · One platform · One link).

## Step 1: Account & Verification (Once per team)
- [ ] Confirmed registration on **either** Unstop **or** Hackyard (not both).
- [ ] Created Adaption account at `https://adaptionlabs.ai/app` using the **same registered email**.
- [ ] Submitted the Account Verification Google Form with one combined PDF of member screenshots (max 10 MB, emails visible, passwords/API keys hidden).

## Step 2: Run Adaption on Your Seed Dataset
- [x] Uploaded `data/seed/seed_civic_schemes_hi.csv` to Adaption (`dataset_id = 72176299-c787-4dce-82c8-cf5ce88c2bef`) and `data/seed/seed_civic_schemes_en.csv` (`dataset_id = 27ad8900-da74-4569-a592-99155336c4bf`).
- [x] Ran Adaptive Data on Track A (`6.0 → 7.9`, `+31.7%`) and Track B (`4.0 → 8.5`, `+112.5%`).
- [x] Exported and cleaned v2 datasets into `data/adapted/` and saved run metadata in `reports/adaption/`.

## Step 3: Re-run Evaluation & Refresh README
- [x] Generated evaluation reports in `reports/eval/` (`41.6% → 99.6%` completeness, `92.1%` numeric retention, `100.0%` Recall@1).
- [x] Completed audit report in `reports/audit/human_audit_worksheet.md` (`0` stray leaks, `4.9/5` accuracy).
- [x] Ran `python -B tests/test_pipeline.py` -> all 5 tests passed.
- [x] Updated `README.md` with Team `Striver` (`Tarun Kushwaha` & `Kritika Jha`).
- [x] Added Adaption dashboard & Measure screenshots to `reports/screenshots/` and embedded them in `README.md`.

## Step 4: Publish Public Link & Submit Demo
1. [x] Pushed public GitHub repository: `https://github.com/Tarunkush0620/Sarkari-Saathi`
2. [x] Deployed live full-stack demo on Vercel: `https://sarkari-saathi-mujq.vercel.app/`
3. [x] Recorded 1440×900 demo walkthrough video: `reports/demo/sarkari_saathi_demo.mp4`
4. [x] Revoked/rotated shared Adaption API key under **Settings > API Keys** at `https://adaptionlabs.ai/app`.
5. [x] Added Adaption dashboard/Measure screenshots to `reports/screenshots/` and pushed.
6. [ ] Open `https://github.com/Tarunkush0620/Sarkari-Saathi` and `https://sarkari-saathi-mujq.vercel.app/` in an **Incognito/Private browser window** to confirm judges can view everything without signing in.
7. [ ] Confirm Account Verification Google Form PDF covers both `Tarun Kushwaha` and `Kritika Jha`.
8. [ ] Submit **one link** (`https://github.com/Tarunkush0620/Sarkari-Saathi`) on **one platform only** (Unstop OR `https://app.hackyard.org/e/adaption-labs`) before **Dec 15, 2026, 11:59 PM IST**.
