import type { Receipt } from "@/types";

const STORAGE_KEY = "fairnotice_receipts";

export function saveReceipt(receipt: Receipt): void {
  const existing = getReceipts();
  const next = [receipt, ...existing.filter((r) => r.receipt_id !== receipt.receipt_id)];
  localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
}

export function getReceipts(): Receipt[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as Receipt[]) : [];
  } catch {
    return [];
  }
}

export function getReceipt(id: string): Receipt | undefined {
  return getReceipts().find((r) => r.receipt_id === id);
}

export function clearReceipts(): void {
  localStorage.removeItem(STORAGE_KEY);
}
