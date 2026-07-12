export interface User {
  user_id: string;
  email: string;
  state_id_verified: boolean;
  created_at: string;
  privacy_settings: {
    language_preference: string;
    email_notifications: boolean;
    sms_notifications: boolean;
    share_expiry_days: number;
  };
}

export interface AuthResponse {
  session_token: string;
  user: User;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const API_KEY = import.meta.env.VITE_API_KEY || "dev-key-1";

async function apiFetch(path: string, options?: RequestInit): Promise<unknown> {
  const sessionToken = getSessionToken();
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

export function getSessionToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("fairnotice_session_token");
}

export function setSessionToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) {
    localStorage.setItem("fairnotice_session_token", token);
  } else {
    localStorage.removeItem("fairnotice_session_token");
  }
}

export async function register(email: string, password: string): Promise<AuthResponse> {
  await apiFetch("/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  // Register does not return a session token; log in immediately.
  return login(email, password);
}

export async function login(email: string, password: string): Promise<AuthResponse> {
  const data = (await apiFetch("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  })) as AuthResponse;
  setSessionToken(data.session_token);
  return data;
}

export async function logout(): Promise<void> {
  const token = getSessionToken();
  if (token) {
    await apiFetch("/auth/logout", { method: "POST" });
  }
  setSessionToken(null);
}

export async function getCurrentUser(): Promise<User | null> {
  const token = getSessionToken();
  if (!token) return null;
  try {
    return (await apiFetch("/auth/me")) as User;
  } catch {
    setSessionToken(null);
    return null;
  }
}

export async function linkReceiptToAccount(receiptId: string): Promise<void> {
  await apiFetch(`/receipts/${receiptId}/link`, { method: "POST" });
}

export async function listMyReceipts(): Promise<unknown[]> {
  return apiFetch("/receipts/mine") as Promise<unknown[]>;
}

export async function shareReceipt(receiptId: string): Promise<{ share_token: string; share_url: string; expires_at: string }> {
  return apiFetch(`/receipts/${receiptId}/share`, { method: "POST" }) as Promise<{
    share_token: string;
    share_url: string;
    expires_at: string;
  }>;
}
