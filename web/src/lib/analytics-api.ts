export interface EquityDimensions {
  language_preference?: string | null;
  literacy_level?: string | null;
  disability_status?: string | null;
  income_bracket?: string | null;
  geographic_region?: string | null;
  race_ethnicity?: string | null;
  age_cohort?: string | null;
  digital_access_level?: string | null;
}

export interface FeedbackSubmission {
  receipt_id: string;
  rating: number;
  understood_next_steps?: boolean | null;
  found_receipt_useful?: boolean | null;
  confusion_area?: string | null;
  comment?: string | null;
  equity_dimensions?: EquityDimensions;
}

export interface MetricsResponse {
  period: {
    start: string | null;
    end: string | null;
  };
  filters: {
    jurisdiction: string | null;
    life_event: string | null;
    dimension: string | null;
  };
  summary: {
    total_receipts: number;
    total_escalations: number;
    total_feedback_submissions: number;
    escalation_rate: number;
    average_rating: number | null;
  };
  most_asked: Array<{
    jurisdiction: string;
    life_event: string;
    count: number;
  }>;
  escalation_categories: Record<string, number>;
  confusion_patterns: Record<string, number>;
  feedback_indicators: {
    found_receipt_useful_yes: number;
    found_receipt_useful_no: number;
    understood_next_steps_yes: number;
    understood_next_steps_no: number;
  };
  equity_disaggregation: Record<string, Record<string, {
    count: number;
    average_rating: number | null;
    understood_yes: number;
    understood_no: number;
    useful_yes: number;
    useful_no: number;
  }>>;
}

export interface QuarterlyReportResponse {
  report_type: string;
  generated_at: string;
  metrics: MetricsResponse;
  narrative: {
    top_question: {
      jurisdiction: string;
      life_event: string;
      count: number;
    } | null;
    key_insight: string;
    recommended_actions: string[];
  };
}

export interface EvaluationReportResponse {
  report_type: string;
  pilot_id: string;
  generated_at: string;
  scope: {
    participating_jurisdictions: string[];
    life_events_covered: string[];
  };
  outcome_metrics: Record<string, {
    value: number | null;
    target: string;
    source: string;
    note?: string;
  }>;
  process_metrics: {
    total_receipts: number;
    total_escalations: number;
    escalation_rate: number;
    average_rating: number | null;
    most_asked: MetricsResponse["most_asked"];
    confusion_patterns: Record<string, number>;
  };
  equity_analysis: MetricsResponse["equity_disaggregation"];
  recommendations: string[];
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const API_KEY = import.meta.env.VITE_API_KEY || "dev-key-1";

async function apiFetch(path: string, options?: RequestInit): Promise<unknown> {
  const sessionToken = typeof window !== "undefined" ? localStorage.getItem("fairnotice_session_token") : null;
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": API_KEY,
      ...(sessionToken ? { "X-Session-Token": sessionToken } : {}),
      ...(options?.headers || {}),
    },
  });

  if (!response.ok) {
    const text = await response.text().catch(() => "Unknown error");
    throw new Error(`API error ${response.status}: ${text}`);
  }

  return response.json();
}

export async function submitFeedback(submission: FeedbackSubmission): Promise<unknown> {
  return apiFetch("/analytics/events", {
    method: "POST",
    body: JSON.stringify(submission),
  });
}

export async function getMetrics(
  jurisdiction?: string | null,
  lifeEvent?: string | null,
  dimension?: string | null
): Promise<MetricsResponse> {
  const params = new URLSearchParams();
  if (jurisdiction) params.set("jurisdiction", jurisdiction);
  if (lifeEvent) params.set("life_event", lifeEvent);
  if (dimension) params.set("dimension", dimension);
  const query = params.toString() ? `?${params.toString()}` : "";
  return apiFetch(`/analytics/metrics${query}`) as Promise<MetricsResponse>;
}

export async function getQuarterlyReport(): Promise<QuarterlyReportResponse> {
  return apiFetch("/analytics/reports/quarterly") as Promise<QuarterlyReportResponse>;
}

export async function getEvaluationReport(
  pilotId?: string | null
): Promise<EvaluationReportResponse> {
  const params = new URLSearchParams();
  if (pilotId) params.set("pilot_id", pilotId);
  const query = params.toString() ? `?${params.toString()}` : "";
  return apiFetch(`/analytics/evaluations/report${query}`) as Promise<EvaluationReportResponse>;
}
