import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { listNotifications, type UserNotification } from "@/lib/change-api";
import { formatCountdown, getExpirationStatus } from "@/lib/date";
import { t, type Language } from "@/lib/i18n";
import type { Receipt } from "@/types";

interface DashboardProps {
  receipts: Receipt[];
  lang: Language;
  onSelect: (receipt: Receipt) => void;
  onNew: () => void;
}

export function Dashboard({ receipts, lang, onSelect, onNew }: DashboardProps) {
  const [notifications, setNotifications] = useState<UserNotification[]>([]);
  const [error, setError] = useState<string | null>(null);

  async function loadNotifications() {
    if (receipts.length === 0) return;
    setError(null);
    try {
      const data = await listNotifications();
      setNotifications(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load notifications");
    }
  }

  useEffect(() => {
    loadNotifications();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [receipts.length]);

  const affectedReceiptIds = new Set(notifications.map((n) => n.receipt_id));
  const sorted = [...receipts].sort(
    (a, b) =>
      new Date(a.elements.expiration).getTime() -
      new Date(b.elements.expiration).getTime()
  );

  return (
    <div className="max-w-4xl mx-auto p-4 md:p-8 space-y-6">
      <header className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-serif text-slate-900">{t(lang, "appTitle")}</h1>
          <p className="text-slate-600">{t(lang, "dashboardTitle")}</p>
        </div>
        <button
          type="button"
          onClick={onNew}
          className="inline-flex items-center justify-center rounded-md text-sm font-medium h-10 px-4 py-2 bg-trust-blue text-white hover:bg-trust-blue/90 focus-ring"
        >
          {t(lang, "newReceipt")}
        </button>
      </header>

      {notifications.length > 0 && (
        <Card className="border-caution-amber/50 bg-caution-amber/5">
          <CardHeader>
            <CardTitle className="text-base">{t(lang, "notificationsTitle")}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {notifications.map((n) => (
              <div
                key={n.notification_id}
                className="flex flex-col md:flex-row md:items-center md:justify-between gap-2 text-sm"
              >
                <div>
                  <p className="font-medium text-slate-800">{n.title}</p>
                  <p className="text-slate-600">{n.message}</p>
                  <p className="text-caution-amber">
                    {t(lang, "correctionDeadline")}:{" "}
                    {new Date(n.correction_deadline).toLocaleDateString(lang)}
                  </p>
                </div>
                {n.status !== "acknowledged" && (
                  <Badge variant="secondary">{t(lang, "notificationUnread")}</Badge>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {error && (
        <div role="alert" className="rounded-md bg-urgency-red/10 text-urgency-red p-3 text-sm">
          {error}
          <Button variant="outline" size="sm" onClick={loadNotifications} className="ml-3">
            Retry
          </Button>
        </div>
      )}

      {sorted.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center text-slate-600">
            {t(lang, "noReceipts")}
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4">
          {sorted.map((receipt) => (
            <ReceiptCard
              key={receipt.receipt_id}
              receipt={receipt}
              lang={lang}
              hasNotification={affectedReceiptIds.has(receipt.receipt_id)}
              onClick={() => onSelect(receipt)}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function ReceiptCard({
  receipt,
  lang,
  hasNotification,
  onClick,
}: {
  receipt: Receipt;
  lang: Language;
  hasNotification: boolean;
  onClick: () => void;
}) {
  const status = getExpirationStatus(receipt.elements.expiration);
  const statusClasses = {
    active: "bg-reliance-green/10 text-reliance-green border-reliance-green/30",
    warning: "bg-caution-amber/10 text-caution-amber border-caution-amber/30",
    critical: "bg-urgency-red/10 text-urgency-red border-urgency-red/30",
    expired: "bg-slate-200 text-slate-600 border-slate-300",
  };

  return (
    <button
      type="button"
      onClick={onClick}
      className="text-left w-full focus-ring"
    >
      <Card className="hover:shadow-md transition-shadow">
        <CardHeader>
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-2">
            <div className="flex items-center gap-2">
              <CardTitle className="text-base font-serif">
                {receipt.life_event.replace(/_/g, " ").replace(/\b\w/g, (l) => l.toUpperCase())}
              </CardTitle>
              {hasNotification && (
                <Badge className="bg-caution-amber text-white">{t(lang, "notificationBadge")}</Badge>
              )}
            </div>
            <span
              className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${statusClasses[status]}`}
            >
              {formatCountdown(receipt.elements.expiration)}
            </span>
          </div>
        </CardHeader>
        <CardContent className="pt-0">
          <p className="text-sm text-slate-600">ID: {receipt.receipt_id}</p>
          <p className="text-sm text-slate-600">
            Jurisdiction: {receipt.jurisdiction}
          </p>
          <p className="text-sm text-slate-600">
            Valid through: {new Date(receipt.elements.expiration).toLocaleDateString(lang)}
          </p>
          {status === "warning" && (
            <p className="text-sm text-caution-amber mt-2">{t(lang, "expiringSoon")}</p>
          )}
          {status === "critical" && (
            <p className="text-sm text-urgency-red mt-2">{t(lang, "urgent")}</p>
          )}
          {receipt.elements.change_notification && (
            <p className="text-sm text-trust-blue mt-2">{t(lang, "changeMonitoring")}</p>
          )}
        </CardContent>
      </Card>
    </button>
  );
}
