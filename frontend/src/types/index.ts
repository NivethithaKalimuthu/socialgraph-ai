export type Level = "critical" | "high" | "medium" | "low";
export interface User { id: number; email: string; name: string }
export interface Dataset { id: number; name: string; is_demo: number; accounts: number; posts: number; interactions: number; created_at: string }
export interface Analysis { id: number; dataset_id: number; dataset_name: string; is_demo: number; created_at: string; summary: Summary }
export interface Summary {
  accounts: number; posts: number; groups: number; levels: Record<Level, number>;
  individually_flagged: number; group_flagged: number; both_flagged: number; message_labels: Record<string, number>;
}
export interface AccountRow {
  id: string; username: string; score: number; level: Level; priority: string; confidence: number;
  group_id: number | null; threat_types: string[]; behaviour_score: number; components: Record<string, number | null>;
  matches?: string[]; duplicate_ratio?: number;
}
export interface AccountDetail extends Omit<AccountRow, "behaviour_score"> {
  is_demo: number; evidence: string[];
  behaviour: { label: string; score: number; confidence: number; anomaly_score: number; missing_features: number; explanation_method: string;
    top_features: { feature: string; value: number | null; contribution: number }[] };
  messages: { text: string; created_at: string | null; label: string; threat_score: number }[];
}
export interface Group {
  id: number; size: number; members: string[]; usernames: string[]; coordination_score: number; risk_score: number; level: Level;
  priority: string; cohesion: number; dbscan_support: number; individually_flagged: number; status: string; explanation: string[];
  patterns: Record<string, { pair_share: number; mean_strength: number }>;
}
export interface Scores { precision: number; recall: number; f1: number; false_positive_rate: number }
export interface Evaluation { labelled_accounts: number; individual: Scores; group: Scores; either: Scores }
export interface Alert { id: number; priority: string; level: Level; kind: "account" | "group"; target: string; title: string; detail: string; status: string; analysis_id: number; is_demo: number; created_at: string }
export interface GraphData { nodes: { data: { id: string; label: string; risk: number } }[]; edges: { data: { id: string; source: string; target: string; kind: string; weight: number } }[]; truncated: boolean }
export interface Dashboard {
  analysis: Analysis | null;
  cards: { accounts: number; suspicious: number; scam_messages: number; phishing_messages: number; groups: number; high_alerts: number };
  risk_distribution: Record<Level, number>; timeline: { date: string; flagged: number; other: number }[];
  top_accounts: AccountRow[]; alerts: Alert[]; evaluation: Evaluation | null;
}
export interface MessageResult {
  label: string; predicted_label: string; confidence: number; uncertain: boolean; known_word_ratio: number; threat_score: number;
  class_scores: Record<string, number>; top_terms: { term: string; contribution: number }[];
  links: { url: string; host: string; score: number; reasons: string[] }[]; times_seen_before: number;
}
export interface ModelMetrics extends Partial<Scores> { status?: string; accuracy?: number; false_negative_rate?: number; roc_auc?: number; test_samples?: number; confusion_matrix?: number[][]; labels?: string[] }
export interface ModelReports {
  reports: Record<string, { data_source: string; selected_model: string; models: Record<string, ModelMetrics>; group_level?: Record<string, number>; feature_importance?: Record<string, number> }>;
  monitoring: { predictions: number; uncertain_rate: number | null; mean_confidence: number | null; labels: Record<string, number> };
}
