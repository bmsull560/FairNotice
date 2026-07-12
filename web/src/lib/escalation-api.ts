import type { Receipt } from "@/types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const API_KEY = import.meta.env.VITE_API_KEY || "dev-key-1";

interface CreateEscalationInput {
  receipt_id: string;
  reason: string;
  user_consent: boolean;
}

interface EscalationCase {
  case_id: string;
  receipt_id: string;
  category: string;
  priority: string;
  status: string;
  created_at: string;
  sla_target: string;
  reason: string | null;
  claimed_by: string | null;
  resolution: string | null;
}

async function apiFetch(path: string, options?: RequestInit): Promise<unknown> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": API_KEY,
      ...(options?.headers || {}),
    },
  });

  if (!response.ok) {
    const text = await response.text().catch(() => "Unknown error");
    throw new Error(`API error ${response.status}: ${text}`);
  }

  return response.json();
}

export async function createEscalation(input: CreateEscalationInput): Promise<EscalationCase> {
  return apiFetch("/escalations", {
    method: "POST",
    body: JSON.stringify(input),
  }) as Promise<EscalationCase>;
}

export async function listOpenEscalations(): Promise<EscalationCase[]> {
  return apiFetch("/escalations") as Promise<EscalationCase[]>;
}

export async function claimEscalation(caseId: string, navigatorId: string): Promise<EscalationCase> {
  return apiFetch(`/escalations/${caseId}/claim`, {
    method: "POST",
    body: JSON.stringify({ navigator_id: navigatorId }),
  }) as Promise<EscalationCase>;
}

export async function resolveEscalation(
  caseId: string,
  resolution: string,
  updatedReceipt?: Receipt
): Promise<EscalationCase> {
  return apiFetch(`/escalations/${caseId}/resolve`, {
    method: "POST",
    body: JSON.stringify({
      resolution,
      updated_receipt_id: updatedReceipt?.receipt_id,
    }),
  }) as Promise<EscalationCase>;
}
