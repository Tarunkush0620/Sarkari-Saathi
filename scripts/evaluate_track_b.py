"""Evaluate Track B (150 -> 300 bilingual EN + IN/hi localized dataset)."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path

from scripts.evaluate_datasets import compute_metrics, load_csv_pairs


def main() -> None:
    seed_en = Path("data/seed/seed_civic_schemes_en.csv")
    v2_b = Path("data/adapted/adapted_civic_schemes_localized_300_v2.csv")
    track_b = v2_b if v2_b.exists() else Path("data/adapted/adapted_civic_schemes_localized_300.csv")
    report_b = Path("reports/adaption/adaption_run_report_track_b.json")

    seed_rows = load_csv_pairs(seed_en)
    before_metrics = compute_metrics("track_b_before_en_150", seed_rows)

    hi_rows: list[tuple[str, str]] = []
    en_rows: list[tuple[str, str]] = []
    all_rows: list[tuple[str, str]] = []
    with track_b.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            ep = (row.get("enhanced_prompt") or "").strip()
            ec = (row.get("enhanced_completion") or "").strip()
            all_rows.append((ep, ec))
            if row.get("target_language_code") == "hi-Deva-IN":
                hi_rows.append((ep, ec))
            else:
                en_rows.append((ep, ec))

    after_all = compute_metrics("track_b_after_300", all_rows)
    after_hi = compute_metrics("track_b_after_hi_150", hi_rows)
    after_en = compute_metrics("track_b_after_en_150", en_rows)

    adapt_rep = json.loads(report_b.read_text(encoding="utf-8")) if report_b.exists() else {}
    summary = {
        "before_en_150": asdict(before_metrics),
        "after_all_300": asdict(after_all),
        "after_hi_150": asdict(after_hi),
        "after_en_150": asdict(after_en),
        "adaption_platform_report": adapt_rep,
    }
    Path("reports/eval/track_b_evaluation.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    md = [
        "# Track B Evaluation: 150 English Schemes -> 300 Bilingual (EN + IN/hi) Rows",
        "",
        f"- **Dataset ID:** `{adapt_rep.get('dataset_id', '27ad8900-da74-4569-a592-99155336c4bf')}`",
        f"- **Adaption Platform Score:** `{adapt_rep.get('score_before')}` (Grade `{adapt_rep.get('grade_before')}`) -> **`{adapt_rep.get('score_after')}` (Grade `{adapt_rep.get('grade_after')}`)** (`+{adapt_rep.get('improvement_percent')}%`)",
        "",
        "| Metric | Before (150 EN Seed) | After All (300 Bilingual) | After Hindi Localized (`hi-Deva-IN`, 150) |",
        "|---|---:|---:|---:|",
        f"| Rows | {before_metrics.row_count} | {after_all.row_count} | {after_hi.row_count} |",
        f"| Avg. Prompt Length (words) | {before_metrics.avg_prompt_words} | {after_all.avg_prompt_words} | {after_hi.avg_prompt_words} |",
        f"| Avg. Completion Length (words) | {before_metrics.avg_completion_words} | {after_all.avg_completion_words} | {after_hi.avg_completion_words} |",
        f"| Structured Formatting Rate (%) | {before_metrics.structured_format_rate}% | {after_all.structured_format_rate}% | {after_hi.structured_format_rate}% |",
        f"| Devanagari Script Purity (%) | {before_metrics.devanagari_char_ratio}% | {after_all.devanagari_char_ratio}% | {after_hi.devanagari_char_ratio}% |",
        f"| Citizen Completeness (%) | {before_metrics.overall_completeness_pct}% | {after_all.overall_completeness_pct}% | {after_hi.overall_completeness_pct}% |",
    ]
    Path("reports/eval/track_b_evaluation.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(
        f"Track B summary: 300 rows (150 EN + 150 hi-Deva-IN), "
        f"HI Devanagari={after_hi.devanagari_char_ratio}%, "
        f"HI Structured={after_hi.structured_format_rate}%, "
        f"HI Completeness={after_hi.overall_completeness_pct}%"
    )


if __name__ == "__main__":
    main()
