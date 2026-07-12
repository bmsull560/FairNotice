export interface Navigator {
  navigator_id: string;
  name: string;
  email: string;
  org_id: string;
  role: string;
  jurisdictions: string[];
  specializations: string[];
  languages: string[];
  active: boolean;
}

export interface RouteResult {
  routed: boolean;
  navigator_id?: string;
  name?: string;
  email?: string;
  org_id?: string;
  match_score?: number;
  fallback?: string;
  reason?: string;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const API_KEY = import.meta.env.VITE_API_KEY || "dev-key-1";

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

export async function listNavigators(
  jurisdiction?: string | null,
  language?: string | null
): Promise<Navigator[]> {
  const params = new URLSearchParams();
  if (jurisdiction) params.set("jurisdiction", jurisdiction);
  if (language) params.set("language", language);
  const query = params.toString() ? `?${params.toString()}` : "";
  return apiFetch(`/navigators/navigators${query}`) as Promise<Navigator[]>;
}

export async function routeCase(
  jurisdiction: string,
  languagePreference: string,
  specialization?: string | null
): Promise<RouteResult> {
  return apiFetch("/navigators/route", {
    method: "POST",
    body: JSON.stringify({
      jurisdiction,
      language_preference: languagePreference,
      specialization: specialization || undefined,
    }),
  }) as Promise<RouteResult>;
}

export async function getQualitySample(count = 5): Promise<
  Array<{ navigator_id: string; name: string; sampled_at: string }>
> {
  return apiFetch(`/navigators/quality/sample?count=${count}`) as Promise<
    Array<{ navigator_id: string; name: string; sampled_at: string }>
  >;
}
