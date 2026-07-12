import type { EditableRule } from "@/types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const API_KEY = import.meta.env.VITE_API_KEY || "dev-key-1";

async function fetchAdmin(path: string, options: RequestInit = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": API_KEY,
      ...options.headers,
    },
  });
  if (!response.ok) {
    const text = await response.text().catch(() => "Unknown error");
    throw new Error(`Admin API error ${response.status}: ${text}`);
  }
  return response.json();
}

export interface PilotFeedbackReview {
  period_days: number;
  total_feedback: number;
  average_rating: number | null;
  comprehension: {
    understood_yes: number;
    understood_no: number;
  };
  usefulness: {
    useful_yes: number;
    useful_no: number;
  };
  top_confusion_areas: Array<[string, number]>;
  summary: string;
}

export function listLowConfidenceRules(threshold = 1.0): Promise<EditableRule[]> {
  return fetchAdmin(`/admin/rules/review/low-confidence?threshold=${threshold}`);
}

export function getPilotFeedbackReview(days = 30): Promise<PilotFeedbackReview> {
  return fetchAdmin(`/admin/rules/review/pilot-feedback?days=${days}`);
}

export function listEditableRules(): Promise<EditableRule[]> {
  return fetchAdmin("/admin/rules");
}

export function getEditableRule(ruleId: string): Promise<EditableRule> {
  return fetchAdmin(`/admin/rules/${ruleId}`);
}

export function getRuleHistory(ruleId: string): Promise<{ rule_id: string; versions: EditableRule[] }> {
  return fetchAdmin(`/admin/rules/${ruleId}/versions`);
}

export function createRule(rule: Omit<EditableRule, "created_at" | "updated_at">): Promise<EditableRule> {
  return fetchAdmin("/admin/rules", {
    method: "POST",
    body: JSON.stringify(rule),
  });
}

export function createDraft(ruleId: string, maintainer: string): Promise<EditableRule> {
  return fetchAdmin(`/admin/rules/${ruleId}/draft?maintainer=${encodeURIComponent(maintainer)}`, {
    method: "POST",
  });
}

export function submitForApproval(ruleId: string): Promise<EditableRule> {
  return fetchAdmin(`/admin/rules/${ruleId}/submit`, { method: "POST" });
}

export function approveRule(ruleId: string, approver: string, notes?: string): Promise<EditableRule> {
  const params = new URLSearchParams({ approver });
  if (notes) params.set("notes", notes);
  return fetchAdmin(`/admin/rules/${ruleId}/approve?${params.toString()}`, { method: "POST" });
}

export function archiveRule(ruleId: string): Promise<EditableRule> {
  return fetchAdmin(`/admin/rules/${ruleId}/archive`, { method: "POST" });
}
