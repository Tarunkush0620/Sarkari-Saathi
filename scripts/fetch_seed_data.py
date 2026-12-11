"""Fetch and curate CC-BY-4.0 Indian government welfare schemes from Hugging Face.

Source dataset: smartduketech/indian-government-schemes-2025 (CC-BY-4.0).
Outputs:
  - data/source_schemes_metadata.json: Full verified provenance records.
  - data/seed_civic_schemes_en.csv: Baseline English instruction-tuning CSV
    with `prompt` and `completion` headers for Adaption upload/localization.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

DATASET_ID = "smartduketech/indian-government-schemes-2025"
API_BASE = "https://datasets-server.huggingface.co/rows"

PRIORITY_STATES = {
    "Central",
    "Uttar Pradesh",
    "Bihar",
    "Madhya Pradesh",
    "Rajasthan",
    "Haryana",
    "Uttarakhand",
    "Jharkhand",
    "Chhattisgarh",
    "Delhi",
    "Himachal Pradesh",
}

TARGET_CATEGORIES = [
    "Agriculture",
    "Social welfare",
    "Education",
    "Health",
    "Women",
    "Business",
    "Skills",
    "Housing",
]


def clean_text(value: object) -> str:
    """Normalize HTML entities, tags, and excessive whitespace."""
    if value is None:
        return ""
    text = html.unescape(str(value))
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def fetch_batch(offset: int, length: int = 100) -> list[dict]:
    """Fetch a single batch of rows from Hugging Face Datasets Server."""
    params = urllib.parse.urlencode(
        {
            "dataset": DATASET_ID,
            "config": "default",
            "split": "train",
            "offset": offset,
            "length": length,
        }
    )
    url = f"{API_BASE}?{params}"
    req = urllib.request.Request(
        url, headers={"User-Agent": "Sahayak-HI-Dataset-Builder/1.0"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return [item["row"] for item in payload.get("rows", [])]


def score_record(row: dict) -> tuple[int, str]:
    """Return a priority score and matched bucket for stratified curation."""
    state = (row.get("state") or "").strip()
    category = (row.get("category") or "").strip()
    beneficiary = (row.get("beneficiary_type") or "").strip()

    benefits = clean_text(row.get("benefits"))
    eligibility = clean_text(row.get("eligibility_text"))
    docs = clean_text(row.get("documents_required"))
    process = clean_text(row.get("application_process"))

    if not (row.get("name") and benefits and eligibility and process):
        return (-1, "incomplete")

    # Prefer individual/citizen-facing schemes over institutional grants
    score = 0
    if state in PRIORITY_STATES:
        score += 3
    if state == "Central":
        score += 1
    if "Individual" in beneficiary or "Farmer" in beneficiary or "Student" in beneficiary:
        score += 2
    if docs:
        score += 1
    if len(benefits) > 80 and len(eligibility) > 60:
        score += 1

    bucket = "Other"
    for cat in TARGET_CATEGORIES:
        if cat.lower() in category.lower():
            bucket = cat
            break
    return (score, bucket)


def build_terse_baseline(row: dict) -> tuple[str, str]:
    """Construct a realistic terse/raw baseline prompt-completion pair (before Adaption)."""
    name = clean_text(row.get("name")).strip('" ')
    state = clean_text(row.get("state")) or "India"
    prompt = f"What is {name} ({state}) and how do I check eligibility and apply?"

    desc = clean_text(row.get("description")).split("\n")[0][:240]
    benefits = clean_text(row.get("benefits")).replace("\n", " ")[:220]
    elig = clean_text(row.get("eligibility_text")).replace("\n", " ")[:180]
    completion = f"{desc} Benefit: {benefits} Eligibility: {elig}".strip()
    return prompt, completion


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch CC-BY-4.0 Indian scheme seed data.")
    parser.add_argument("--target", type=int, default=150, help="Number of curated schemes.")
    parser.add_argument("--scan-rows", type=int, default=1200, help="Rows to scan from HF.")
    args = parser.parse_args()

    out_dir = Path("data/seed")
    out_dir.mkdir(parents=True, exist_ok=True)

    candidates_by_bucket: dict[str, list[tuple[int, dict]]] = {}
    seen_slugs: set[str] = set()

    for offset in range(0, args.scan_rows, 100):
        print(f"Fetching offset {offset}...")
        rows = fetch_batch(offset, 100)
        if not rows:
            break
        for row in rows:
            slug = (row.get("slug") or "").strip()
            if not slug or slug in seen_slugs:
                continue
            seen_slugs.add(slug)
            score, bucket = score_record(row)
            if score < 3:
                continue
            candidates_by_bucket.setdefault(bucket, []).append((score, row))
        time.sleep(0.25)

    # Sort each bucket and pick round-robin for balanced category coverage
    for bucket in candidates_by_bucket:
        candidates_by_bucket[bucket].sort(key=lambda x: x[0], reverse=True)

    selected: list[dict] = []
    buckets = list(candidates_by_bucket.keys())
    idx = 0
    while len(selected) < args.target and any(candidates_by_bucket.values()):
        bucket = buckets[idx % len(buckets)]
        if candidates_by_bucket[bucket]:
            _, row = candidates_by_bucket[bucket].pop(0)
            selected.append(
                {
                    "slug": row.get("slug"),
                    "name": clean_text(row.get("name")).strip('" '),
                    "state": clean_text(row.get("state")),
                    "ministry": clean_text(row.get("ministry")),
                    "department": clean_text(row.get("department")),
                    "category": clean_text(row.get("category")),
                    "beneficiary_type": clean_text(row.get("beneficiary_type")),
                    "description": clean_text(row.get("description")),
                    "benefits": clean_text(row.get("benefits")),
                    "eligibility_text": clean_text(row.get("eligibility_text")),
                    "documents_required": clean_text(row.get("documents_required")),
                    "application_process": clean_text(row.get("application_process")),
                    "apply_url": clean_text(row.get("apply_url")),
                    "official_url": clean_text(row.get("official_url")),
                    "eligibility_gender": row.get("eligibility_gender"),
                    "eligibility_bpl": row.get("eligibility_bpl"),
                    "eligibility_disability": row.get("eligibility_disability"),
                    "source_dataset": DATASET_ID,
                    "license": "CC-BY-4.0",
                }
            )
        idx += 1

    meta_path = out_dir / "source_schemes_metadata.json"
    meta_path.write_text(json.dumps(selected, ensure_ascii=False, indent=2), encoding="utf-8")

    csv_path = out_dir / "seed_civic_schemes_en.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["prompt", "completion"])
        for item in selected:
            p, c = build_terse_baseline(item)
            writer.writerow([p, c])

    print(f"Saved {len(selected)} schemes to {meta_path} and {csv_path}")


if __name__ == "__main__":
    main()
