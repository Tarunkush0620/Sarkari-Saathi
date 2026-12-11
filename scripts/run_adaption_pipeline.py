"""Run Adaption Adaptive Data optimization and export the improved dataset.

Usage:
    $env:ADAPTION_API_KEY="pt_live_..."
    python scripts/run_adaption_pipeline.py --input data/seed_civic_schemes_hi.csv --output data/adapted_civic_schemes_hi.csv
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

DEFAULT_BLUEPRINT = (
    "You are Sahayak-HI (सहायक-HI), a helpful Hindi civic-welfare assistant for Indian citizens. "
    "Respond in clear, respectful, plain Devanagari Hindi (use standard acronyms like ESIC/EPF/NSP/SSO only when helpful). "
    "Structure every answer clearly into citizen-actionable sections: "
    "1) योजना का उद्देश्य व लाभ (Benefits with exact ₹ amounts), "
    "2) पात्रता (Eligibility criteria: age, income, residence/category), "
    "3) आवश्यक दस्तावेज़ (Required documents like Aadhaar, Bank Passbook, Residence/Income/Caste certificate), "
    "4) आवेदन प्रक्रिया (Step-by-step online/offline process), "
    "5) आधिकारिक संदर्भ (Remind users to verify final details on myscheme.gov.in or the concerned department). "
    "Preserve exact rupee amounts, percentages, and age limits from the seed facts; never fabricate numbers."
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Adaption Adaptive Data via SDK.")
    parser.add_argument(
        "--input",
        default="data/seed/seed_civic_schemes_hi.csv",
        help="Input UTF-8 CSV with `prompt` and `completion` columns.",
    )
    parser.add_argument(
        "--output",
        default="data/adapted/adapted_civic_schemes_hi.csv",
        help="Destination CSV path for Adaption-improved dataset.",
    )
    parser.add_argument(
        "--report",
        default="reports/adaption/adaption_run_report.json",
        help="Path to save Adaption job metadata and scores.",
    )
    parser.add_argument(
        "--name",
        default="sahayak_hi_civic_schemes",
        help="Dataset display name on Adaption.",
    )
    parser.add_argument(
        "--max-rows",
        type=int,
        default=0,
        help="Optional max rows to process (0 = process all ingested rows).",
    )
    parser.add_argument(
        "--estimate-only",
        action="store_true",
        help="Upload and request cost estimate without launching adaptation.",
    )
    parser.add_argument(
        "--dataset-id",
        default="",
        help="Reuse an already uploaded dataset_id instead of uploading again.",
    )
    parser.add_argument(
        "--localize-country",
        default="",
        help="Optional ISO 3166-1 alpha-2 country code for Adaption localize (e.g., 'IN').",
    )
    parser.add_argument(
        "--localize-lang",
        default="",
        help="Optional ISO 639-1 language code for Adaption localize (e.g., 'hi').",
    )
    parser.add_argument(
        "--localize-rate",
        type=float,
        default=1.0,
        help="Sample rate for Adaption localize (0.0-1.0).",
    )
    parser.add_argument(
        "--skip-blueprint",
        action="store_true",
        help="Omit custom blueprint when running cross-lingual localization.",
    )
    args = parser.parse_args()

    api_key = os.environ.get("ADAPTION_API_KEY", "").strip()
    if not api_key:
        print("ADAPTION_API_KEY environment variable is required.", file=sys.stderr)
        sys.exit(1)

    from adaption import Adaption, omit
    from adaption.types import dataset_adapt_params

    client = Adaption(api_key=api_key)

    dataset_id = args.dataset_id.strip()
    if not dataset_id:
        in_path = Path(args.input)
        if not in_path.exists():
            print(f"Input file not found: {in_path}", file=sys.stderr)
            sys.exit(1)
        print(f"Uploading {in_path} to Adaption as '{args.name}'...")
        upload = client.datasets.upload_file(str(in_path), name=args.name)
        dataset_id = upload.dataset_id
        print(f"Uploaded dataset_id = {dataset_id}")

        while True:
            status = client.datasets.get_status(dataset_id)
            if status.row_count is not None:
                print(f"Ingested {status.row_count} rows (status={status.status}).")
                break
            time.sleep(2)

    column_mapping: dataset_adapt_params.ColumnMapping = {"prompt": "prompt", "completion": "completion"}
    recipe_spec: dataset_adapt_params.RecipeSpecification = {
        "recipes": {
            "deduplication": True,
            "prompt_rephrase": True,
            "reasoning_traces": False,
        }
    }
    brand_controls: dataset_adapt_params.BrandControls = {
        "length": "detailed",
        "hallucination_mitigation": True,
        "safety_categories": ["violence", "self_harm", "harassment", "hate", "sexual"],
    }
    if not args.skip_blueprint:
        brand_controls["blueprint"] = DEFAULT_BLUEPRINT

    status = client.datasets.get_status(dataset_id)
    row_count = status.row_count or 50
    job_spec: dataset_adapt_params.JobSpecification = (
        {"max_rows": min(args.max_rows, row_count)} if args.max_rows > 0 else {}
    )
    localize_spec: dataset_adapt_params.Localize | object = (
        {"pairs": [{"country": args.localize_country, "language": args.localize_lang}], "sample_rate": args.localize_rate}
        if (args.localize_country and args.localize_lang)
        else omit
    )

    est_resp = client.datasets.adapt(
        dataset_id,
        column_mapping=column_mapping,
        recipe_specification=recipe_spec,
        job_specification=job_spec,
        brand_controls=brand_controls,
        localize=localize_spec,  # type: ignore[arg-type]
        training_type="instruction_dataset",
        estimate=True,
    )
    print("Estimate response:", est_resp)

    if args.estimate_only:
        return

    print("Launching Adaptive Data run...")
    run_resp = client.datasets.adapt(
        dataset_id,
        column_mapping=column_mapping,
        recipe_specification=recipe_spec,
        job_specification=job_spec,
        brand_controls=brand_controls,
        localize=localize_spec,  # type: ignore[arg-type]
        training_type="instruction_dataset",
        estimate=False,
    )
    print("Run launched:", run_resp)

    final_status = client.datasets.wait_for_completion(dataset_id, timeout=3600)
    print(f"Processing finished: status={final_status.status}, row_count={final_status.row_count}")
    if final_status.status == "failed":
        print(f"Adaption run failed: {final_status.error_data}", file=sys.stderr)
        sys.exit(1)

    print("Waiting for evaluation scores...")
    eval_resp = client.datasets.wait_for_evaluation(dataset_id, timeout=1800)
    quality = eval_resp.quality

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    client.datasets.download(dataset_id, file_format="csv").write_to_file(str(out_path))
    print(f"Exported improved dataset to {out_path}")

    report = {
        "dataset_id": dataset_id,
        "dataset_name": args.name,
        "input_file": args.input,
        "output_file": str(out_path),
        "row_count_after": final_status.row_count,
        "recipes": recipe_spec["recipes"],
        "brand_controls": {
            "length": brand_controls["length"],
            "hallucination_mitigation": brand_controls["hallucination_mitigation"],
            "safety_categories": brand_controls["safety_categories"],
        },
        "evaluation_status": eval_resp.status,
        "grade_before": quality.grade_before if quality else None,
        "grade_after": quality.grade_after if quality else None,
        "score_before": quality.score_before if quality else None,
        "score_after": quality.score_after if quality else None,
        "percentile_after": quality.percentile_after if quality else None,
        "improvement_percent": quality.improvement_percent if quality else None,
        "raw_results": eval_resp.raw_results,
    }
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved Adaption run report to {report_path}")


if __name__ == "__main__":
    main()
