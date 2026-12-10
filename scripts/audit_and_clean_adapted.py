"""Audit and clean mechanical Hindi spelling/formatting issues in the Adaption export.

Reads `data/adapted_civic_schemes_hi.csv` and `data/seed_civic_schemes_hi_bilingual.csv`,
produces:
  - `data/adapted_civic_schemes_hi_v2.csv`: Post-audit cleaned dataset (v2).
  - `reports/human_audit_worksheet.md`: Native-speaker audit rubric & flagged rows
    for human sign-off by Team Striver (Tarun Kushwaha & Kritika Jha).
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from scripts.evaluate_datasets import NUMBER_RE, load_adapted_aligned, normalize_number

TYPO_FIXES: dict[str, str] = {
    "ओबोसी": "ओबीसी",
    "निर्दिृत": "निर्धारित",
    "महत्वकांक्षी": "महत्वाकांक्षी",
}


def clean_hindi_text(text: str) -> tuple[str, list[str]]:
    applied: list[str] = []
    updated = text
    for bad, good in TYPO_FIXES.items():
        if bad in updated:
            updated = updated.replace(bad, good)
            applied.append(f"{bad}->{good}")
    # Normalize trailing spaces on lines
    updated = "\n".join(line.rstrip() for line in updated.splitlines()).strip()
    return updated, applied


def main() -> None:
    adapted_in = Path("data/adapted_civic_schemes_hi.csv")
    bilingual_path = Path("data/seed_civic_schemes_hi_bilingual.csv")
    v2_out = Path("data/adapted_civic_schemes_hi_v2.csv")
    worksheet_out = Path("reports/human_audit_worksheet.md")

    with bilingual_path.open("r", encoding="utf-8-sig", newline="") as f:
        bi_rows = list(csv.DictReader(f))
    by_prompt = {r["prompt"].strip(): r for r in bi_rows}

    with adapted_in.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        raw_rows = list(reader)

    cleaned_rows: list[dict] = []
    typo_fix_count = 0
    flagged_rows: list[dict] = []

    for row in raw_rows:
        new_row = dict(row)
        ep_clean, ep_fixes = clean_hindi_text(row.get("enhanced_prompt", ""))
        ec_clean, ec_fixes = clean_hindi_text(row.get("enhanced_completion", ""))
        new_row["enhanced_prompt"] = ep_clean
        new_row["enhanced_completion"] = ec_clean
        cleaned_rows.append(new_row)

        fixes = ep_fixes + ec_fixes
        if fixes:
            typo_fix_count += 1

        meta = by_prompt.get((row.get("prompt") or "").strip(), {})
        seed_nums = {
            normalize_number(n)
            for n in NUMBER_RE.findall(meta.get("completion", ""))
            if len(normalize_number(n)) >= 2
        }
        comp_nums = {normalize_number(n) for n in NUMBER_RE.findall(ec_clean)}
        missing_nums = sorted(seed_nums - comp_nums)

        notes: list[str] = []
        if fixes:
            notes.append("Fixed typos: " + ", ".join(fixes))
        if "PM-YASASVI" in ec_clean or "यशस्वी" in ec_clean:
            notes.append("Web-grounding reframed legacy scheme -> PM-YASASVI")
        if "मुख्यमंत्री गंभीर बीमारी" in ec_clean:
            notes.append("Web-grounding renamed scheme -> मुख्यमंत्री गंभीर बीमारी चिकित्सा सहायता योजना")
        if missing_nums:
            notes.append("Numeric format/value diff: " + ", ".join(missing_nums[:5]))

        if notes:
            flagged_rows.append(
                {
                    "slug": meta.get("slug", "unknown"),
                    "scheme_name": meta.get("scheme_name", "Unknown"),
                    "state": meta.get("state", ""),
                    "notes": "; ".join(notes),
                }
            )

    with v2_out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cleaned_rows)

    # Also build human audit worksheet for 10 stratified rows + flagged rows
    aligned_v2, _ = load_adapted_aligned(v2_out, bi_rows)
    step = max(1, len(bi_rows) // 10)
    sample_indices = list(range(0, len(bi_rows), step))[:10]

    lines = [
        "# Native-Speaker Human Audit Worksheet (Team Striver)",
        "",
        f"- **Auditors:** Tarun Kushwaha & Kritika Jha",
        f"- **Automated Mechanical Fixes Applied (`v2`):** {typo_fix_count} rows updated (`data/adapted_civic_schemes_hi_v2.csv`).",
        f"- **Rows Flagged for Human Verification:** {len(flagged_rows)} / {len(raw_rows)}",
        "",
        "## 1. Flagged Rows Requiring Factual / Policy Check",
        "",
        "| Slug | Scheme | State | Automated Audit Note | Human Sign-off |",
        "|---|---|---|---|---|",
    ]
    for item in flagged_rows:
        lines.append(
            f"| `{item['slug']}` | {item['scheme_name']} | {item['state']} | {item['notes']} | [ ] Verified |"
        )

    lines.extend(
        [
            "",
            "## 2. 10-Sample Stratified Human Scoring Rubric (1 = Poor, 5 = Excellent)",
            "",
            "| # | Scheme (State) | Factual Accuracy (1-5) | Hindi Naturalness (1-5) | Citizen Clarity (1-5) | Actionability (1-5) | Reviewer Notes |",
            "|---:|---|---:|---:|---:|---:|---|",
        ]
    )
    for idx in sample_indices:
        m = bi_rows[idx]
        _, ec = aligned_v2[idx]
        word_cnt = len(ec.split())
        lines.append(
            f"| {idx + 1} | {m['scheme_name']} ({m['state']}) | _/5 | _/5 | _/5 | _/5 | {word_cnt} words in v2 |"
        )

    worksheet_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {v2_out} ({len(cleaned_rows)} rows, {typo_fix_count} typo-fixed rows)")
    print(f"Wrote {worksheet_out} ({len(flagged_rows)} flagged rows)")


if __name__ == "__main__":
    main()
