export interface UserNotification {
  notification_id: string;
  receipt_id: string;
  event_id: string;
  type: string;
  title: string;
  message: string;
  correction_deadline: string;
  status: "unread" | "read" | "acknowledged";
  created_at: string;
  old_answer_summary: string;
  new_answer_summary: string | null;
}

export interface ChangeEvent {
  event_id: string;
  source_citation: string;
  rule_id: string | null;
  old_version: string | null;
  new_version: string | null;
  change_type: string;
  description: string;
  detected_at: string;
  applied_at: string | null;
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

export async function listNotifications(receiptId?: string): Promise<UserNotification[]> {
  const query = receiptId ? `?receipt_id=${encodeURIComponent(receiptId)}` : "";
  return apiFetch(`/changes/notifications${query}`) as Promise<UserNotification[]>;
}

export async function acknowledgeNotification(notificationId: string): Promise<UserNotification> {
  return apiFetch(`/changes/notifications/${notificationId}/acknowledge`, {
    method: "POST",
  }) as Promise<UserNotification>;
}

export async function getReceiptChanges(receiptId: string): Promise<ChangeEvent[]> {
  return apiFetch(`/changes/receipts/${receiptId}/affected-by`) as Promise<ChangeEvent[]>;
}
