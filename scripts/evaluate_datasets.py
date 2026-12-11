"""Independent before/after evaluation suite for Sahayak-HI civic datasets.

Evaluates the seed Hindi dataset (`data/seed_civic_schemes_hi.csv`) and, when
available, compares it against the Adaption-improved export
(`data/adapted_civic_schemes_hi.csv`). Also validates grounding against
`data/source_schemes_metadata.json`.

Outputs:
  - reports/evaluation_summary.json
  - reports/evaluation_report.md
  - reports/sample_comparison_10.md
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

from rapidfuzz import fuzz

DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
LATIN_RE = re.compile(r"[A-Za-z]")
HTML_ARTIFACT_RE = re.compile(r"(&amp;|&gt;|&lt;|<br\s*/?>|<[^>]+>)", re.IGNORECASE)
BULLET_OR_STEP_RE = re.compile(r"(^|\n)\s*(?:[-*•]|\d+[.)]|चरण\s*\d+|Step\s*\d+)", re.IGNORECASE)
NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")

SECTION_PATTERNS: dict[str, list[str]] = {
    "eligibility": ["पात्रता", "आयु", "आय", "निवासी", "शर्त", "योग्य", "उम्र", "वर्ष", "eligible", "age"],
    "benefits": ["लाभ", "सहायता", "₹", "रुपये", "सब्सिडी", "पेंशन", "बीमा", "ऋण", "छात्रवृत्ति", "अनुदान"],
    "documents": ["दस्तावेज़", "दस्तावेज", "आधार", "राशन", "प्रमाणपत्र", "पासबुक", "बैंक खाता", "पहचान", "फोटो", "documents"],
    "process": ["आवेदन", "पोर्टल", "ऑनलाइन", "कार्यालय", "पंजीकरण", "चरण", "वेबसाइट", "ऑफलाइन", "apply", "portal"],
    "official_ref": ["आधिकारिक", "myscheme", "gov.in", "विभाग", "नियंत्रण", "सत्यापित", "अधिकारी", "official"],
}


@dataclass
class DatasetMetrics:
    name: str
    row_count: int
    avg_prompt_words: float
    avg_completion_words: float
    min_completion_words: int
    max_completion_words: int
    devanagari_char_ratio: float
    lexical_diversity_ttr: float
    structured_format_rate: float
    html_artifact_rate: float
    near_duplicate_prompt_pairs: int
    section_coverage_pct: dict[str, float]
    overall_completeness_pct: float
    grounding_number_retention_pct: float | None = None


def load_csv_pairs(path: Path) -> list[tuple[str, str]]:
    """Load prompt/completion pairs, auto-detecting Adaption enhanced columns."""
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError(f"Empty CSV header in {path}")
        fields = {c.strip(): c for c in reader.fieldnames}

        p_col = next(
            (fields[k] for k in ("enhanced_prompt", "prompt", "instruction", "question") if k in fields),
            None,
        )
        c_col = next(
            (
                fields[k]
                for k in ("enhanced_completion", "completion", "response", "output", "answer")
                if k in fields
            ),
            None,
        )
        if not p_col or not c_col:
            raise ValueError(
                f"Could not locate prompt/completion columns in {path}. Found: {reader.fieldnames}"
            )

        rows: list[tuple[str, str]] = []
        for row in reader:
            p = (row.get(p_col) or "").strip()
            c = (row.get(c_col) or "").strip()
            if p or c:
                rows.append((p, c))
        return rows


def load_adapted_aligned(
    path: Path, seed_bilingual: list[dict]
) -> tuple[list[tuple[str, str]], dict[str, tuple[str, str]]]:
    """Load Adaption export and align rows to seed_bilingual via original `prompt`."""
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError(f"Empty CSV header in {path}")
        fields = {c.strip(): c for c in reader.fieldnames}
        orig_p_col = fields.get("prompt")
        ep_col = next(
            (fields[k] for k in ("enhanced_prompt", "prompt", "instruction") if k in fields),
            None,
        )
        ec_col = next(
            (fields[k] for k in ("enhanced_completion", "completion", "response", "output") if k in fields),
            None,
        )
        if not ep_col or not ec_col:
            raise ValueError(f"Missing prompt/completion columns in {path}: {reader.fieldnames}")

        raw_rows = list(reader)

    by_orig_prompt: dict[str, tuple[str, str]] = {}
    all_pairs: list[tuple[str, str]] = []
    for row in raw_rows:
        ep = (row.get(ep_col) or "").strip()
        ec = (row.get(ec_col) or "").strip()
        all_pairs.append((ep, ec))
        if orig_p_col:
            op = (row.get(orig_p_col) or "").strip()
            if op:
                by_orig_prompt[op] = (ep, ec)

    if by_orig_prompt and seed_bilingual:
        aligned = [by_orig_prompt.get(m["prompt"].strip(), ("", "")) for m in seed_bilingual]
        if any(ep or ec for ep, ec in aligned):
            return aligned, by_orig_prompt
    return all_pairs, by_orig_prompt


def word_tokens(text: str) -> list[str]:
    return [w for w in re.split(r"\s+", text.strip()) if w]


def devanagari_ratio(texts: Iterable[str]) -> float:
    dev = 0
    latin = 0
    for t in texts:
        dev += len(DEVANAGARI_RE.findall(t))
        latin += len(LATIN_RE.findall(t))
    total = dev + latin
    return round((dev / total) * 100, 2) if total else 0.0


def count_near_duplicates(prompts: list[str], threshold: int = 88) -> int:
    dups = 0
    for i in range(len(prompts)):
        for j in range(i + 1, len(prompts)):
            if fuzz.token_sort_ratio(prompts[i], prompts[j]) >= threshold:
                dups += 1
    return dups


def normalize_number(raw: str) -> str:
    return raw.replace(",", "").rstrip(".")


UNIT_SCALE_RE = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*(लाख|करोड़|करोड़|हजार|हज़ार|lakh|lakhs|crore|crores|thousand)",
    re.IGNORECASE,
)


def extract_normalized_numbers(text: str, min_digits: int = 1) -> set[str]:
    """Extract numeric values, normalizing Indian lakh/crore/thousand phrases."""
    values: set[str] = set()
    multipliers = {
        "लाख": 100_000,
        "lakh": 100_000,
        "lakhs": 100_000,
        "करोड़": 10_000_000,
        "करोड़": 10_000_000,
        "crore": 10_000_000,
        "crores": 10_000_000,
        "हजार": 1_000,
        "हज़ार": 1_000,
        "thousand": 1_000,
    }
    for num_str, unit in UNIT_SCALE_RE.findall(text):
        cleaned = normalize_number(num_str)
        try:
            scaled = round(float(cleaned) * multipliers[unit.lower()])
            values.add(str(scaled))
        except ValueError:
            pass

    for raw in NUMBER_RE.findall(text):
        cleaned = normalize_number(raw)
        if len(cleaned) >= min_digits:
            values.add(cleaned)
            if "." in cleaned:
                try:
                    fval = float(cleaned)
                    if fval.is_integer():
                        values.add(str(int(fval)))
                except ValueError:
                    pass
    return values


def compute_metrics(
    name: str,
    rows: list[tuple[str, str]],
    seed_bilingual: list[dict] | None = None,
) -> DatasetMetrics:
    prompts = [p for p, _ in rows]
    completions = [c for _, c in rows]

    p_lens = [len(word_tokens(p)) for p in prompts]
    c_lens = [len(word_tokens(c)) for c in completions]

    all_comp_tokens = [tok.lower() for c in completions for tok in word_tokens(c)]
    ttr = round((len(set(all_comp_tokens)) / len(all_comp_tokens)) * 100, 2) if all_comp_tokens else 0.0

    structured = sum(1 for c in completions if BULLET_OR_STEP_RE.search(c) or "\n" in c)
    html_dirty = sum(1 for p, c in rows if HTML_ARTIFACT_RE.search(p) or HTML_ARTIFACT_RE.search(c))

    sec_counts = {sec: 0 for sec in SECTION_PATTERNS}
    for c in completions:
        c_low = c.lower()
        for sec, kws in SECTION_PATTERNS.items():
            if any(kw in c_low for kw in kws):
                sec_counts[sec] += 1

    n = len(rows) or 1
    sec_pct = {sec: round((cnt / n) * 100, 1) for sec, cnt in sec_counts.items()}
    overall_completeness = round(sum(sec_pct.values()) / len(sec_pct), 1)

    retention_pct: float | None = None
    if seed_bilingual and len(seed_bilingual) == len(rows):
        matched_nums = 0
        total_nums = 0
        for row_meta, (_, comp) in zip(seed_bilingual, rows):
            seed_nums = extract_normalized_numbers(row_meta.get("completion", ""), min_digits=2)
            comp_nums = extract_normalized_numbers(comp, min_digits=1)
            total_nums += len(seed_nums)
            matched_nums += len(seed_nums & comp_nums)
        if total_nums > 0:
            retention_pct = round((matched_nums / total_nums) * 100, 1)

    return DatasetMetrics(
        name=name,
        row_count=len(rows),
        avg_prompt_words=round(sum(p_lens) / n, 1),
        avg_completion_words=round(sum(c_lens) / n, 1),
        min_completion_words=min(c_lens) if c_lens else 0,
        max_completion_words=max(c_lens) if c_lens else 0,
        devanagari_char_ratio=devanagari_ratio(prompts + completions),
        lexical_diversity_ttr=ttr,
        structured_format_rate=round((structured / n) * 100, 1),
        html_artifact_rate=round((html_dirty / n) * 100, 1),
        near_duplicate_prompt_pairs=count_near_duplicates(prompts),
        section_coverage_pct=sec_pct,
        overall_completeness_pct=overall_completeness,
        grounding_number_retention_pct=retention_pct,
    )


def build_markdown_report(
    before: DatasetMetrics,
    after: DatasetMetrics | None,
    adaption_report: dict | None,
) -> str:
    lines = [
        "# Sahayak-HI Dataset Evaluation Report",
        "",
        "Independent evaluation complementing Adaption's platform score.",
        "",
    ]

    if adaption_report:
        lines.extend(
            [
                "## 1. Adaption Platform Score (Supporting Evidence)",
                "",
                f"- **Dataset ID:** `{adaption_report.get('dataset_id', 'N/A')}`",
                f"- **Quality Score Before:** `{adaption_report.get('score_before', 'N/A')}` (Grade: `{adaption_report.get('grade_before', 'N/A')}`)",
                f"- **Quality Score After:** `{adaption_report.get('score_after', 'N/A')}` (Grade: `{adaption_report.get('grade_after', 'N/A')}`)",
                f"- **Relative Improvement:** `{adaption_report.get('improvement_percent', 'N/A')}%`",
                "",
            ]
        )

    lines.append("## 2. Independent Quality & Completeness Metrics")
    lines.append("")

    if after is None:
        lines.extend(
            [
                "> **Status:** Baseline evaluation only (`data/adapted_civic_schemes_hi.csv` not yet present).",
                "> Run Adaption Adaptive Data on `data/seed_civic_schemes_hi.csv` and save the export to `data/adapted_civic_schemes_hi.csv`, then re-run `python scripts/evaluate_datasets.py`.",
                "",
                "| Metric | Baseline (Before Adaption) |",
                "|---|---:|",
                f"| Rows | {before.row_count} |",
                f"| Avg. Prompt Length (words) | {before.avg_prompt_words} |",
                f"| Avg. Completion Length (words) | {before.avg_completion_words} |",
                f"| Devanagari Script Purity (%) | {before.devanagari_char_ratio}% |",
                f"| Structured Formatting Rate (%) | {before.structured_format_rate}% |",
                f"| HTML / Scrape Artifact Rate (%) | {before.html_artifact_rate}% |",
                f"| Near-Duplicate Prompt Pairs | {before.near_duplicate_prompt_pairs} |",
                f"| Overall Citizen Completeness (%) | {before.overall_completeness_pct}% |",
                f"| Numeric Fact Retention (%) | {before.grounding_number_retention_pct}% |",
                "",
                "### Citizen-Actionable Section Coverage (Baseline)",
                "",
                "| Section | Coverage (%) |",
                "|---|---:|",
            ]
        )
        for sec, val in before.section_coverage_pct.items():
            lines.append(f"| {sec.replace('_', ' ').title()} | {val}% |")
    else:
        def delta_str(b: float, a: float, suffix: str = "") -> str:
            diff = round(a - b, 1)
            sign = "+" if diff > 0 else ""
            return f"{sign}{diff}{suffix}"

        lines.extend(
            [
                "| Metric | Before (Seed) | After (Adaption) | Change |",
                "|---|---:|---:|---:|",
                f"| Rows | {before.row_count} | {after.row_count} | {after.row_count - before.row_count:+d} |",
                f"| Avg. Prompt Length (words) | {before.avg_prompt_words} | {after.avg_prompt_words} | {delta_str(before.avg_prompt_words, after.avg_prompt_words)} |",
                f"| Avg. Completion Length (words) | {before.avg_completion_words} | {after.avg_completion_words} | {delta_str(before.avg_completion_words, after.avg_completion_words)} |",
                f"| Devanagari Script Purity (%) | {before.devanagari_char_ratio}% | {after.devanagari_char_ratio}% | {delta_str(before.devanagari_char_ratio, after.devanagari_char_ratio, '%')} |",
                f"| Structured Formatting Rate (%) | {before.structured_format_rate}% | {after.structured_format_rate}% | {delta_str(before.structured_format_rate, after.structured_format_rate, '%')} |",
                f"| HTML / Scrape Artifact Rate (%) | {before.html_artifact_rate}% | {after.html_artifact_rate}% | {delta_str(before.html_artifact_rate, after.html_artifact_rate, '%')} |",
                f"| Near-Duplicate Prompt Pairs | {before.near_duplicate_prompt_pairs} | {after.near_duplicate_prompt_pairs} | {after.near_duplicate_prompt_pairs - before.near_duplicate_prompt_pairs:+d} |",
                f"| Overall Citizen Completeness (%) | {before.overall_completeness_pct}% | {after.overall_completeness_pct}% | {delta_str(before.overall_completeness_pct, after.overall_completeness_pct, '%')} |",
                f"| Numeric Fact Retention (%) | {before.grounding_number_retention_pct}% | {after.grounding_number_retention_pct}% | {delta_str(before.grounding_number_retention_pct or 0.0, after.grounding_number_retention_pct or 0.0, '%')} |",
                "",
                "### Citizen-Actionable Section Coverage (Before vs. After)",
                "",
                "| Section | Before (%) | After (%) | Change |",
                "|---|---:|---:|---:|",
            ]
        )
        for sec in before.section_coverage_pct:
            b_val = before.section_coverage_pct[sec]
            a_val = after.section_coverage_pct[sec]
            lines.append(
                f"| {sec.replace('_', ' ').title()} | {b_val}% | {a_val}% | {delta_str(b_val, a_val, '%')} |"
            )

    return "\n".join(lines) + "\n"


def build_sample_table(
    before_rows: list[tuple[str, str]],
    after_rows: list[tuple[str, str]] | None,
    bilingual_meta: list[dict],
    sample_count: int = 10,
) -> str:
    step = max(1, len(before_rows) // sample_count)
    indices = list(range(0, len(before_rows), step))[:sample_count]

    lines = [
        "# 10-Sample Row Inspection (Hindi + English Reference)",
        "",
        "Stratified sample across Central and State welfare schemes for transparent human review.",
        "",
    ]

    for idx in indices:
        meta = bilingual_meta[idx] if idx < len(bilingual_meta) else {}
        bp, bc = before_rows[idx]
        lines.extend(
            [
                f"## Sample {idx + 1}: {meta.get('scheme_name', 'Scheme')} ({meta.get('state', 'India')})",
                f"- **Category:** {meta.get('category', 'N/A')}",
                f"- **English Question:** {meta.get('english_prompt', 'N/A')}",
                f"- **Hindi Prompt (Before):** {bp}",
                f"- **Hindi Completion (Before):** {bc}",
                f"- **English Baseline Summary:** {meta.get('english_completion', 'N/A')}",
            ]
        )
        if after_rows and idx < len(after_rows):
            ap, ac = after_rows[idx]
            lines.extend(
                [
                    f"- **Hindi Prompt (After Adaption):** {ap}",
                    f"- **Hindi Completion (After Adaption):** {ac}",
                ]
            )
        lines.append(f"- **Official Reference:** {meta.get('official_url', 'N/A')}")
        lines.append("")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Before/After Hindi civic datasets.")
    parser.add_argument("--before", default="data/seed/seed_civic_schemes_hi.csv")
    parser.add_argument("--after", default="data/adapted/adapted_civic_schemes_hi_v2.csv")
    parser.add_argument("--bilingual", default="data/seed/seed_civic_schemes_hi_bilingual.csv")
    parser.add_argument("--adaption-report", default="reports/adaption/adaption_run_report.json")
    parser.add_argument("--out-dir", default="reports/eval")
    parser.add_argument("--audit-dir", default="reports/audit")
    args = parser.parse_args()

    before_path = Path(args.before)
    after_path = Path(args.after)
    bilingual_path = Path(args.bilingual)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    audit_dir = Path(args.audit_dir)
    audit_dir.mkdir(parents=True, exist_ok=True)

    before_rows = load_csv_pairs(before_path)
    bilingual_meta: list[dict] = []
    if bilingual_path.exists():
        with bilingual_path.open("r", encoding="utf-8-sig", newline="") as f:
            bilingual_meta = list(csv.DictReader(f))

    before_metrics = compute_metrics("before_seed", before_rows, bilingual_meta)

    after_rows: list[tuple[str, str]] | None = None
    after_metrics: DatasetMetrics | None = None
    if after_path.exists():
        after_rows, _ = load_adapted_aligned(after_path, bilingual_meta)
        after_metrics = compute_metrics("after_adaption", after_rows, bilingual_meta)

    adaption_report = None
    rep_path = Path(args.adaption_report)
    if rep_path.exists():
        adaption_report = json.loads(rep_path.read_text(encoding="utf-8"))

    summary = {
        "before": asdict(before_metrics),
        "after": asdict(after_metrics) if after_metrics else None,
        "adaption_platform_report": adaption_report,
    }
    (out_dir / "evaluation_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "evaluation_report.md").write_text(
        build_markdown_report(before_metrics, after_metrics, adaption_report),
        encoding="utf-8",
    )
    (audit_dir / "sample_comparison_10.md").write_text(
        build_sample_table(before_rows, after_rows, bilingual_meta),
        encoding="utf-8",
    )
    print(f"Wrote evaluation reports to {out_dir}")
    print(f"Baseline completeness: {before_metrics.overall_completeness_pct}%")
    if after_metrics:
        print(f"After Adaption completeness: {after_metrics.overall_completeness_pct}%")


if __name__ == "__main__":
    main()
