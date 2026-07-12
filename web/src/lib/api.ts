import type { FactPattern, Receipt } from "@/types";
import { getSessionToken } from "./auth-api";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const API_KEY = import.meta.env.VITE_API_KEY || "dev-key-1";

export async function submitAnswers(facts: FactPattern): Promise<Receipt> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "X-API-Key": API_KEY,
  };
  const sessionToken = getSessionToken();
  if (sessionToken) {
    headers["X-Session-Token"] = sessionToken;
  }

  const response = await fetch(`${API_BASE_URL}/answers`, {
    method: "POST",
    headers,
    body: JSON.stringify(facts),
  });

  if (!response.ok) {
    const text = await response.text().catch(() => "Unknown error");
    throw new Error(`API error ${response.status}: ${text}`);
  }

  return response.json() as Promise<Receipt>;
}
