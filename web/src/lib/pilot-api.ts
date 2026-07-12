export interface PilotConfig {
  state_code: string;
  state_name: string;
  primary_life_event: string;
  supported_languages: string[];
  branding: Record<string, string | null>;
  navigator_contact: Record<string, string>;
  agency_integrations: Record<string, string>;
  consent_text?: string | null;
  enabled: boolean;
}

export interface EnrollmentRequest {
  user_id: string;
  consent_given: boolean;
  consent_version: string;
  demographics?: Record<string, string | null>;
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

export async function getPilotConfig(stateCode: string): Promise<PilotConfig> {
  return apiFetch(`/pilot/config/${stateCode}`) as Promise<PilotConfig>;
}

export async function enrollInPilot(request: EnrollmentRequest): Promise<unknown> {
  return apiFetch("/pilot/enroll", {
    method: "POST",
    body: JSON.stringify(request),
  });
}

export async function getPilotToolkit(): Promise<{ checklist: string[]; configurable_fields: string[] }> {
  return apiFetch("/pilot/toolkit") as Promise<{ checklist: string[]; configurable_fields: string[] }>;
}
