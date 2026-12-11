"""Held-out 15-query downstream assistant evaluation (Before vs. After Adaption).

Tests realistic unseen citizen queries (colloquial Hindi, Hinglish, and English)
not copied from the training prompts, measuring:
  1. Retrieval Accuracy: Recall@1, Recall@3, and MRR@5.
  2. End-to-End Answer Actionability on the Top-1 retrieved answer returned by
     the assistant when backed by Before (`seed`) vs. After (`adapted v2`).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import load_records, rank_records  # noqa: E402
from scripts.evaluate_datasets import BULLET_OR_STEP_RE, SECTION_PATTERNS, word_tokens  # noqa: E402

# 15 unseen citizen queries paired with expected scheme slug(s)
HELD_OUT_QUERIES: list[dict] = [
    {
        "query": "मैं गांव में रहता हूँ और भूमिहीन मजदूर हूँ, दुर्घटना या मृत्यु बीमा कौन सी योजना देगी?",
        "expected_slugs": ["aaby"],
        "lang": "hi",
    },
    {
        "query": "60 साल की उम्र के बाद हर महीने 1000 से 5000 रुपये पेंशन किस योजना में मिलती है?",
        "expected_slugs": ["apy"],
        "lang": "hi",
    },
    {
        "query": "ESIC वाली प्राइवेट नौकरी छूटने पर कितने दिन तक बेरोजगारी भत्ता मिलता है?",
        "expected_slugs": ["abvky"],
        "lang": "hi-en",
    },
    {
        "query": "गाँव के गरीब बेरोजगार युवाओं को मुफ्त ट्रेनिंग और नौकरी दिलाने वाली योजना कौन सी है?",
        "expected_slugs": ["ddugku"],
        "lang": "hi",
    },
    {
        "query": "मेरी इकलौती बेटी ने CBSE 10वीं में 78% नंबर लाए हैं और 11वीं में पढ़ती है, छात्रवृत्ति मिलेगी?",
        "expected_slugs": ["msssgc"],
        "lang": "hi-en",
    },
    {
        "query": "40% से ज्यादा दिव्यांग छात्र डिप्लोमा इंजीनियरिंग कर रहा है, सालाना कितनी स्कॉलरशिप मिलेगी?",
        "expected_slugs": ["sak-dip", "sak-deg"],
        "lang": "hi",
    },
    {
        "query": "झारखंड में कच्चा मकान है, तीन कमरों का पक्का घर बनाने के लिए कितनी मदद मिलती है?",
        "expected_slugs": ["aay"],
        "lang": "hi",
    },
    {
        "query": "राजस्थान में महिला को खुद का बिजनेस शुरू करने के लिए कितना लोन और मार्जिन मनी मिलती है?",
        "expected_slugs": ["imspesy"],
        "lang": "hi",
    },
    {
        "query": "मध्य प्रदेश में गरीब परिवार का बिजली बिल 150 यूनिट से कम आता है, कौन सी छूट है?",
        "expected_slugs": ["agjy"],
        "lang": "hi",
    },
    {
        "query": "मध्य प्रदेश में कुपोषित छोटे बच्चों का NRC में मुफ्त इलाज किस योजना से होता है?",
        "expected_slugs": ["bsymp"],
        "lang": "hi-en",
    },
    {
        "query": "छत्तीसगढ़ में महिला मजदूरों को मुफ्त सिलाई मशीन किस योजना के तहत मिलती है?",
        "expected_slugs": ["aksmsy"],
        "lang": "hi",
    },
    {
        "query": "छत्तीसगढ़ में महिलाओं के इलाज के लिए घर के पास मोबाइल मेडिकल वैन कैंप कौन सी योजना है?",
        "expected_slugs": ["ddmcs"],
        "lang": "hi",
    },
    {
        "query": "हरियाणा में 1.80 लाख से कम आय वाले परिवार में मृत्यु होने पर मुआवजा योजना क्या है?",
        "expected_slugs": ["dayalu"],
        "lang": "hi",
    },
    {
        "query": "दिल्ली के सरकारी अस्पताल में गंभीर बीमारी के मुफ्त इलाज के लिए 5 लाख सहायता किस योजना में है?",
        "expected_slugs": ["dak"],
        "lang": "hi",
    },
    {
        "query": "Delhi SC ST OBC minority loan 6 percent interest small shop",
        "expected_slugs": ["dsy"],
        "lang": "en",
    },
]


def score_answer_actionability(answer_text: str) -> tuple[float, bool, int]:
    low = answer_text.lower()
    hits = sum(1 for kws in SECTION_PATTERNS.values() if any(kw in low for kw in kws))
    completeness = round((hits / len(SECTION_PATTERNS)) * 100, 1)
    is_structured = bool(BULLET_OR_STEP_RE.search(answer_text) or "\n" in answer_text)
    words = len(word_tokens(answer_text))
    return completeness, is_structured, words


def main() -> None:
    records, _, _ = load_records()

    # Load cleaned v2 if present, else adapted_civic_schemes_hi.csv already in records
    r1_hits = 0
    r3_hits = 0
    mrr_sum = 0.0

    before_comp_scores: list[float] = []
    after_comp_scores: list[float] = []
    before_struct_cnt = 0
    after_struct_cnt = 0
    before_words: list[int] = []
    after_words: list[int] = []

    per_query_results: list[dict] = []

    for item in HELD_OUT_QUERIES:
        q = item["query"]
        expected = set(item["expected_slugs"])
        matches = rank_records(records, q, "All", "All", top_k=5)
        ranked_slugs = [r["slug"] for _, r in matches]

        rank_pos = next((idx + 1 for idx, s in enumerate(ranked_slugs) if s in expected), None)
        if rank_pos == 1:
            r1_hits += 1
        if rank_pos is not None and rank_pos <= 3:
            r3_hits += 1
        if rank_pos is not None:
            mrr_sum += 1.0 / rank_pos

        top_rec = matches[0][1] if matches else {}
        b_ans = top_rec.get("hi_completion_before") or top_rec.get("en_completion", "")
        a_ans = top_rec.get("hi_completion_after") or b_ans

        b_comp, b_struct, b_w = score_answer_actionability(b_ans)
        a_comp, a_struct, a_w = score_answer_actionability(a_ans)

        before_comp_scores.append(b_comp)
        after_comp_scores.append(a_comp)
        before_struct_cnt += int(b_struct)
        after_struct_cnt += int(a_struct)
        before_words.append(b_w)
        after_words.append(a_w)

        per_query_results.append(
            {
                "query": q,
                "expected_slugs": item["expected_slugs"],
                "top1_slug": top_rec.get("slug"),
                "top1_name": top_rec.get("scheme_name"),
                "hit_rank": rank_pos,
                "before_completeness_pct": b_comp,
                "after_completeness_pct": a_comp,
                "before_words": b_w,
                "after_words": a_w,
            }
        )

    n = len(HELD_OUT_QUERIES)
    summary = {
        "query_count": n,
        "retrieval_recall_at_1_pct": round((r1_hits / n) * 100, 1),
        "retrieval_recall_at_3_pct": round((r3_hits / n) * 100, 1),
        "retrieval_mrr_at_5": round(mrr_sum / n, 3),
        "before_avg_completeness_pct": round(sum(before_comp_scores) / n, 1),
        "after_avg_completeness_pct": round(sum(after_comp_scores) / n, 1),
        "before_structured_pct": round((before_struct_cnt / n) * 100, 1),
        "after_structured_pct": round((after_struct_cnt / n) * 100, 1),
        "before_avg_words": round(sum(before_words) / n, 1),
        "after_avg_words": round(sum(after_words) / n, 1),
        "per_query": per_query_results,
    }

    out_dir = Path("reports/eval")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "downstream_eval.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    md_lines = [
        "# Downstream Assistant Evaluation (15 Held-Out Citizen Queries)",
        "",
        "Tests colloquial Hindi, Hinglish, and English queries not seen in the dataset prompts.",
        "",
        "## Retrieval Performance",
        f"- **Recall@1:** {summary['retrieval_recall_at_1_pct']}% ({r1_hits}/{n})",
        f"- **Recall@3:** {summary['retrieval_recall_at_3_pct']}% ({r3_hits}/{n})",
        f"- **MRR@5:** {summary['retrieval_mrr_at_5']}",
        "",
        "## End-to-End Top-1 Answer Quality (Before vs. After Adaption)",
        "",
        "| Metric | Backed by Seed (Before) | Backed by Adaption (After) | Change |",
        "|---|---:|---:|---:|",
        f"| Actionable Completeness (%) | {summary['before_avg_completeness_pct']}% | {summary['after_avg_completeness_pct']}% | +{round(summary['after_avg_completeness_pct'] - summary['before_avg_completeness_pct'], 1)}% |",
        f"| Structured Step/List Formatting (%) | {summary['before_structured_pct']}% | {summary['after_structured_pct']}% | +{round(summary['after_structured_pct'] - summary['before_structured_pct'], 1)}% |",
        f"| Avg. Response Length (words) | {summary['before_avg_words']} | {summary['after_avg_words']} | +{round(summary['after_avg_words'] - summary['before_avg_words'], 1)} |",
        "",
        "## Query-by-Query Results",
        "",
        "| # | Unseen Citizen Query | Retrieved Top-1 | Rank | Before Comp. | After Comp. |",
        "|---:|---|---|---:|---:|---:|",
    ]
    for idx, res in enumerate(per_query_results, start=1):
        md_lines.append(
            f"| {idx} | {res['query']} | `{res['top1_slug']}` | {res['hit_rank'] or 'Miss'} | {res['before_completeness_pct']}% | {res['after_completeness_pct']}% |"
        )

    (out_dir / "downstream_eval.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(
        f"Downstream eval complete: Recall@1={summary['retrieval_recall_at_1_pct']}%, "
        f"Recall@3={summary['retrieval_recall_at_3_pct']}%, "
        f"Answer Completeness {summary['before_avg_completeness_pct']}% -> {summary['after_avg_completeness_pct']}%"
    )


if __name__ == "__main__":
    main()
