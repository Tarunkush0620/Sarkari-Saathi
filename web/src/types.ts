export interface SchemeRecord {
  slug: string;
  scheme_name: string;
  state: string;
  category: string;
  hi_prompt_before: string;
  hi_completion_before: string;
  hi_prompt_after: string;
  hi_completion_after: string;
  en_prompt: string;
  en_completion: string;
  official_url: string;
  benefits: string;
  eligibility_text: string;
  documents_required: string;
  application_process: string;
  beneficiary_type: string;
  eligibility_gender: string | null;
  eligibility_bpl: boolean | null;
  eligibility_disability: boolean | null;
  in_hindi_curated: boolean;
  hindi_source: string;
  score?: number;
}

export interface DatasetMetrics {
  name: string;
  row_count: number;
  avg_prompt_words: number;
  avg_completion_words: number;
  devanagari_char_ratio: number;
  structured_format_rate: number;
  html_artifact_rate: number;
  near_duplicate_prompt_pairs: number;
  section_coverage_pct: Record<string, number>;
  overall_completeness_pct: number;
  grounding_number_retention_pct?: number | null;
}

export interface EvalBundle {
  track_a: {
    before: DatasetMetrics;
    after: DatasetMetrics;
    adaption_platform_report: {
      dataset_id: string;
      grade_before: string;
      grade_after: string;
      score_before: number;
      score_after: number;
      percentile_after: number;
      improvement_percent: number;
    };
  };
  track_b: {
    before_en_150: DatasetMetrics;
    after_all_300: DatasetMetrics;
    after_hi_150: DatasetMetrics;
    adaption_platform_report: {
      dataset_id: string;
      grade_before: string;
      grade_after: string;
      score_before: number;
      score_after: number;
      percentile_after: number;
      improvement_percent: number;
    };
  };
  downstream: {
    query_count: number;
    retrieval_recall_at_1_pct: number;
    retrieval_recall_at_3_pct: number;
    retrieval_mrr_at_5: number;
    before_avg_completeness_pct: number;
    after_avg_completeness_pct: number;
    before_structured_pct: number;
    after_structured_pct: number;
    before_avg_words: number;
    after_avg_words: number;
    per_query: Array<{
      query: string;
      expected_slugs: string[];
      top1_slug: string;
      top1_name: string;
      hit_rank: number | null;
      before_completeness_pct: number;
      after_completeness_pct: number;
    }>;
  };
}
