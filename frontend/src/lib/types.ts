export type SourceType = "model" | "data" | "optimizer" | "manager" | "sim";
export type LabelType = "REAL" | "SIM";

export interface ProvenanceReceipt {
  id: string;
  value: number;
  formatted: string;
  unit: string;
  source: SourceType;
  model_version: string;
  timestamp: string;
  confidence_interval?: number[] | null;
  label: LabelType;
  note?: string;
}

export interface GoalParseResponse {
  goal_text: string;
  budget_inr: number;
  topics: string[];
  archetypes: string[];
  avoid_list: string[];
  allow_medical_claims: boolean;
  one_question?: {
    id: string;
    question: string;
    why_it_matters: string;
    options: { label: string; value: boolean }[];
    default: boolean;
  } | null;
  assumptions: { key: string; value: string; label: LabelType }[];
}

export interface CreatorAllocation {
  creator_id: string;
  archetype: string;
  content_type: string;
  topic_tags: string[];
  is_real: boolean;
  data_label: LabelType;
  pilot_posts: number;
  scale_posts: number;
  total_posts: number;
  cost_per_post_inr: number;
  pilot_amount_inr: number;
  scale_amount_inr: number;
  total_amount_inr: number;
  p10_views: number;
  p50_views: number;
  p90_views: number;
  p50_engagements: number;
  median_eng_rate: number;
  audit_grade: "TRUSTED" | "VERIFY" | "HIGH RISK";
  audit_flags: string[];
  brand_fit_class: string;
  trend: {
    momentum_score: number;
    growth_interval_pct: number[];
    tailwind: "growing" | "stable" | "fading";
    series: number[];
  };
  tranche_rule: string;
  regret_counterfactual: {
    baseline_creator_id: string;
    baseline_followers: number;
    baseline_equiv_p50_views: number;
    net_advantage_views: number;
    summary: string;
  };
  falsifier: {
    views_threshold: number;
    eng_pct_threshold: number;
    rule: string;
  };
  evidence_receipt: {
    source: string;
    model_version: string;
    timestamp: string;
    label: LabelType;
  };
  receipts: Record<string, ProvenanceReceipt>;
}

export interface DissentEntry {
  creator_id: string;
  conflict: string;
  trend_signal: string;
  intel_signal: string;
  auditor_signal: string;
  resolution_rule: string;
  explanation: string;
  selected: boolean;
}

export interface UnderwritingMemo {
  memo_id: string;
  file_no: string;
  version: string;
  status: string;
  created_at: string;
  charter: {
    goal_text: string;
    topics: string[];
    budget_inr: number;
    allow_medical_claims: boolean;
    avoid_list: string[];
    exclude_verify: boolean;
  };
  summary: {
    total_budget_inr: number;
    pilot_inr: number;
    scale_inr: number;
    reserve_inr: number;
    pilot_pct: number;
    scale_pct: number;
    reserve_pct: number;
    expected_p10_views: number;
    expected_p50_views: number;
    expected_p90_views: number;
    expected_p50_engagements: number;
    overall_confidence: string;
    narrative: string;
    llm_guard_status: string;
  };
  regret_summary: {
    baseline_label: string;
    baseline_picks: {
      creator_id: string;
      posts: number;
      cost: number;
      p50_views: number;
      followers: number;
    }[];
    baseline_total_spend_inr: number;
    baseline_p50_views: number;
    underwritten_p50_views: number;
    net_view_delta: number;
  };
  allocations: CreatorAllocation[];
  dissent_ledger: DissentEntry[];
  checkpoints: {
    phase: string;
    rule: string;
    threshold: string;
  }[];
  receipts: Record<string, ProvenanceReceipt>;
  all_receipts: ProvenanceReceipt[];
}

export interface ChallengeResponse {
  challenge_type: "budget_reunderwrite" | "policy_reunderwrite" | "creator_compare";
  query: string;
  diff?: {
    old_budget_inr: number;
    new_budget_inr: number;
    pilot_delta_inr: number;
    scale_delta_inr: number;
    reserve_delta_inr: number;
    expected_p50_delta: number;
    dropped_creators: CreatorAllocation[];
    shrunk_creators: {
      creator_id: string;
      old_amount_inr: number;
      new_amount_inr: number;
      delta_inr: number;
    }[];
  };
  revised_memo?: UnderwritingMemo;
  target_creator?: any;
  benchmark_creator?: any;
  net_plan_p50_delta?: number;
  explanation?: string;
  llm_guard_status?: string;
  what_if_memo?: UnderwritingMemo;
  receipts?: ProvenanceReceipt[];
}
