"""Automated verification tests for Sahayak-HI dataset, evaluation, and retrieval."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import filter_eligible_schemes, load_records, rank_records  # noqa: E402
from scripts.evaluate_datasets import compute_metrics, load_csv_pairs  # noqa: E402


def test_seed_hindi_csv_integrity() -> None:
    seed_csv = ROOT / "data" / "seed" / "seed_civic_schemes_hi.csv"
    assert seed_csv.exists()
    with seed_csv.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 50
    for row in rows:
        assert row["prompt"].strip()
        assert row["completion"].strip()


def test_bilingual_provenance_matches_metadata() -> None:
    meta = json.loads((ROOT / "data" / "seed" / "source_schemes_metadata.json").read_text(encoding="utf-8"))
    slugs = {m["slug"] for m in meta}
    assert len(meta) == 150

    with (ROOT / "data" / "seed" / "seed_civic_schemes_hi_bilingual.csv").open("r", encoding="utf-8", newline="") as f:
        bilingual = list(csv.DictReader(f))
    assert len(bilingual) == 50
    for row in bilingual:
        assert row["slug"] in slugs
        assert row["license"] == "CC-BY-4.0"


def test_evaluation_metrics_run_cleanly() -> None:
    rows = load_csv_pairs(ROOT / "data" / "seed" / "seed_civic_schemes_hi.csv")
    with (ROOT / "data" / "seed" / "seed_civic_schemes_hi_bilingual.csv").open("r", encoding="utf-8", newline="") as f:
        bilingual = list(csv.DictReader(f))
    metrics = compute_metrics("test_seed", rows, bilingual)
    assert metrics.row_count == 50
    assert 90.0 <= metrics.devanagari_char_ratio <= 100.0
    assert metrics.html_artifact_rate == 0.0
    assert metrics.near_duplicate_prompt_pairs == 0


def test_assistant_retrieval_hindi_and_english() -> None:
    records, has_adapted, _ = load_records()
    assert len(records) == 150
    assert has_adapted is True
    assert sum(1 for r in records if r["hi_completion_after"]) == 150

    hi_matches = rank_records(records, "झारखंड में पक्का घर बनाने की योजना", "All", "All", top_k=3)
    assert hi_matches
    assert any("abua" in r["scheme_name"].lower() or "birsa" in r["scheme_name"].lower() for _, r in hi_matches)
    abua = next(r for r in records if r["slug"] == "aay")
    assert "अबुआ" in abua["hi_completion_after"]

    assert (ROOT / "data" / "adapted" / "adapted_civic_schemes_hi_v2.csv").exists()
    assert (ROOT / "data" / "adapted" / "adapted_civic_schemes_localized_300_v2.csv").exists()
    assert (ROOT / "reports" / "eval" / "downstream_eval.json").exists()
    assert (ROOT / "reports" / "eval" / "track_b_evaluation.json").exists()
    assert (ROOT / "reports" / "figures" / "adaption_and_completeness_comparison.png").exists()
    assert (ROOT / "reports" / "figures" / "section_coverage_breakdown.png").exists()

    import re
    unusual = re.compile(r"[^\u0900-\u097FA-Za-z0-9\s.,:;!?()\[\]{}\-–—'\"/₹%&+*#•।\n\r`~|<>=@_×]")
    for r in records:
        if r["hi_completion_after"]:
            assert not unusual.findall(r["hi_completion_after"]), f"Stray chars in {r['slug']}"

    ds = json.loads((ROOT / "reports" / "eval" / "downstream_eval.json").read_text(encoding="utf-8"))
    assert ds["retrieval_recall_at_1_pct"] == 100.0

    en_matches = rank_records(records, "Atal Pension Yojana", "All", "All", top_k=3)
    assert en_matches
    assert en_matches[0][1]["slug"] == "apy"


def test_eligibility_finder_filters() -> None:
    records, _, _ = load_records()
    jharkhand_housing = filter_eligible_schemes(
        records,
        user_state="Jharkhand",
        profile="सभी (All Citizens)",
        bpl_only=False,
        disability_only=False,
        women_only=False,
    )
    assert any(r["slug"] == "aay" for r in jharkhand_housing)

    women_only = filter_eligible_schemes(
        records,
        user_state="Rajasthan",
        profile="महिला / स्वयं सहायता समूह (Women / SHG)",
        bpl_only=False,
        disability_only=False,
        women_only=True,
    )
    assert women_only
    assert all(str(r.get("eligibility_gender") or "").lower() in {"female", "women"} for r in women_only)


if __name__ == "__main__":
    test_seed_hindi_csv_integrity()
    print("PASS: test_seed_hindi_csv_integrity")
    test_bilingual_provenance_matches_metadata()
    print("PASS: test_bilingual_provenance_matches_metadata")
    test_evaluation_metrics_run_cleanly()
    print("PASS: test_evaluation_metrics_run_cleanly")
    test_assistant_retrieval_hindi_and_english()
    print("PASS: test_assistant_retrieval_hindi_and_english")
    test_eligibility_finder_filters()
    print("PASS: test_eligibility_finder_filters")
    print("ALL TESTS PASSED")

