export type ExpirationStatus = "active" | "warning" | "critical" | "expired";

export function getExpirationStatus(expiration: string): ExpirationStatus {
  const days = daysUntil(expiration);
  if (days < 0) return "expired";
  if (days <= 7) return "critical";
  if (days <= 30) return "warning";
  return "active";
}

export function daysUntil(date: string): number {
  const now = new Date();
  const then = new Date(date);
  const ms = then.getTime() - now.getTime();
  return Math.ceil(ms / (1000 * 60 * 60 * 24));
}

export function formatCountdown(expiration: string): string {
  const days = daysUntil(expiration);
  if (days < 0) return "Expired";
  if (days === 0) return "Expires today";
  if (days === 1) return "1 day left";
  return `${days} days left`;
}
