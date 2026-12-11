"""Generate publication-grade Before vs. After PNG charts for README and app."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def main() -> None:
    reports_dir = Path("reports")
    fig_dir = reports_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    eval_summary = json.loads((reports_dir / "eval" / "evaluation_summary.json").read_text(encoding="utf-8"))
    adaption_a = json.loads((reports_dir / "adaption" / "adaption_run_report.json").read_text(encoding="utf-8"))
    track_b = json.loads((reports_dir / "eval" / "track_b_evaluation.json").read_text(encoding="utf-8"))
    adaption_b = track_b["adaption_platform_report"]
    downstream_rep = json.loads((reports_dir / "eval" / "downstream_eval.json").read_text(encoding="utf-8"))

    before = eval_summary["before"]
    after = eval_summary["after"]

    plt.rcParams.update(
        {
            "font.sans-serif": ["DejaVu Sans", "Arial"],
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
        }
    )

    # Chart 1: Dual-Track Adaption Scores + Independent & Downstream Metrics
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0), gridspec_kw={"width_ratios": [1.05, 1.35]})
    fig.patch.set_facecolor("white")

    adapt_labels = [
        "Track A Overall\n50 HI\n(+31.7%)",
        "Track A Compl.\n50 HI\n(+38.8%)",
        "Track B Overall\n150→300\n(+112.5%)",
        "Track B Compl.\n150→300\n(+310.2%)",
    ]
    adapt_before = [
        adaption_a["score_before"],
        adaption_a["raw_results"]["summary"]["completion_quality"]["before"],
        adaption_b["score_before"],
        adaption_b["raw_results"]["summary"]["completion_quality"]["before"],
    ]
    adapt_after = [
        adaption_a["score_after"],
        adaption_a["raw_results"]["summary"]["completion_quality"]["after"],
        adaption_b["score_after"],
        adaption_b["raw_results"]["summary"]["completion_quality"]["after"],
    ]

    x1 = np.arange(len(adapt_labels))
    w = 0.35
    b1 = ax1.bar(x1 - w / 2, adapt_before, w, label="Before (Seed)", color="#94A3B8")
    b2 = ax1.bar(x1 + w / 2, adapt_after, w, label="After (Adaption)", color="#0F766E")
    ax1.set_ylim(0, 11.4)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(adapt_labels, fontsize=8.8)
    ax1.set_ylabel("Score (out of 10)", fontsize=10)
    ax1.set_title("Adaption Platform Scores (Track A & Track B)", fontsize=11.5, fontweight="bold", pad=26)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, fontsize=9)

    for bar in b1:
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.18, f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=8.2, color="#475569")
    for bar in b2:
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.18, f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color="#0F766E")

    ind_labels = [
        "Track A\nCompleteness\n(50 HI)",
        "Track B HI\nCompleteness\n(150 hi-IN)",
        "Downstream\nCompleteness\n(15 Queries)",
        "Downstream\nRecall@1\n(Hybrid TF-IDF)",
    ]
    ind_before = [
        before["overall_completeness_pct"],
        track_b["before_en_150"]["overall_completeness_pct"],
        downstream_rep["before_avg_completeness_pct"],
        downstream_rep["retrieval_recall_at_1_pct"],
    ]
    ind_after = [
        after["overall_completeness_pct"],
        track_b["after_hi_150"]["overall_completeness_pct"],
        downstream_rep["after_avg_completeness_pct"],
        downstream_rep["retrieval_recall_at_1_pct"],
    ]

    x2 = np.arange(len(ind_labels))
    b3 = ax2.bar(x2 - w / 2, ind_before, w, label="Before / Baseline", color="#94A3B8")
    b4 = ax2.bar(x2 + w / 2, ind_after, w, label="After (Adaption / Upgraded)", color="#0284C7")
    ax2.set_ylim(0, 116)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(ind_labels, fontsize=9.0)
    ax2.set_ylabel("Percentage (%)", fontsize=10)
    ax2.set_title("Independent Rubric & Downstream Assistant Quality", fontsize=11.5, fontweight="bold", pad=26)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, fontsize=9)

    for idx, bar in enumerate(b3):
        if idx == 3:
            # Recall@1 applies to the unified retriever, show single centered label on After bar
            bar.set_alpha(0.0)
            continue
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.8, f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=8.3, color="#475569")
    for idx, bar in enumerate(b4):
        if idx == 3:
            bar.set_x(x2[idx] - w / 2)
            bar.set_width(w)
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.8, f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#0369A1")

    fig.suptitle("Sahayak-HI (Team Striver) — Dual-Track Adaption & Downstream Benchmark", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    chart1_path = fig_dir / "adaption_and_completeness_comparison.png"
    plt.savefig(chart1_path, dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Citizen-Actionable Section Coverage Breakdown (Track A)
    sec_keys = list(before["section_coverage_pct"].keys())
    sec_labels = ["Eligibility", "Benefits", "Required\nDocuments", "Application\nProcess", "Official\nReference"]
    sec_b = [before["section_coverage_pct"][k] for k in sec_keys]
    sec_a = [after["section_coverage_pct"][k] for k in sec_keys]

    fig2, ax = plt.subplots(figsize=(9.5, 4.4))
    fig2.patch.set_facecolor("white")
    xs = np.arange(len(sec_labels))
    sb1 = ax.bar(xs - w / 2, sec_b, w, label="Before (Seed CSV)", color="#94A3B8")
    sb2 = ax.bar(xs + w / 2, sec_a, w, label="After (Adaption Adaptive Data)", color="#0F766E")
    ax.set_ylim(0, 116)
    ax.set_xticks(xs)
    ax.set_xticklabels(sec_labels, fontsize=10)
    ax.set_ylabel("Dataset Row Coverage (%)", fontsize=10)
    ax.set_title("Citizen-Actionable Information Coverage Across 50 Hindi Schemes", fontsize=12, fontweight="bold", pad=28)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, fontsize=9.5)

    for bar in sb1:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.8, f"{bar.get_height():.0f}%", ha="center", va="bottom", fontsize=9, color="#475569")
    for bar in sb2:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.8, f"{bar.get_height():.0f}%", ha="center", va="bottom", fontsize=9, fontweight="bold", color="#0F766E")

    plt.tight_layout()
    chart2_path = fig_dir / "section_coverage_breakdown.png"
    plt.savefig(chart2_path, dpi=200, bbox_inches="tight")
    plt.close(fig2)

    print(f"Generated charts: {chart1_path}, {chart2_path}")


if __name__ == "__main__":
    main()
