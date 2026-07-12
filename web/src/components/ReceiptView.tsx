import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  acknowledgeNotification,
  listNotifications,
  type UserNotification,
} from "@/lib/change-api";
import { createEscalation } from "@/lib/escalation-api";
import { t, type Language } from "@/lib/i18n";
import { downloadReceiptPDF } from "@/lib/pdf";
import { generatePlainTextSummary } from "@/lib/summary";
import type { Receipt } from "@/types";
import { shareReceipt } from "@/lib/auth-api";

export function ReceiptView({
  receipt,
  lang,
  onViewAuthorityChain,
}: {
  receipt: Receipt;
  lang: Language;
  onViewAuthorityChain?: () => void;
}) {
  const { elements } = receipt;
  const [copied, setCopied] = useState(false);
  const [showEscalation, setShowEscalation] = useState(false);
  const [escalationReason, setEscalationReason] = useState("");
  const [consent, setConsent] = useState(false);
  const [escalationLoading, setEscalationLoading] = useState(false);
  const [escalationResult, setEscalationResult] = useState<{
    caseId: string;
    category: string;
  } | null>(null);
  const [escalationError, setEscalationError] = useState<string | null>(null);
  const [notifications, setNotifications] = useState<UserNotification[]>([]);
  const [notificationsError, setNotificationsError] = useState<string | null>(null);
  const [shareUrl, setShareUrl] = useState<string | null>(null);
  const [shareExpiresAt, setShareExpiresAt] = useState<string | null>(null);
  const [shareCopied, setShareCopied] = useState(false);
  const [shareLoading, setShareLoading] = useState(false);
  const [shareError, setShareError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const data = await listNotifications(receipt.receipt_id);
        if (!cancelled) {
          setNotifications(data);
          setNotificationsError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setNotificationsError(err instanceof Error ? err.message : "Failed to load notifications");
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [receipt.receipt_id]);

  async function handleAcknowledge(notificationId: string) {
    try {
      await acknowledgeNotification(notificationId);
      setNotifications((prev) =>
        prev.map((n) =>
          n.notification_id === notificationId ? { ...n, status: "acknowledged" } : n
        )
      );
    } catch (err) {
      setNotificationsError(err instanceof Error ? err.message : "Failed to acknowledge");
    }
  }

  const authorityColor =
    elements.authority_status === "binding_statute"
      ? "bg-reliance-green"
      : elements.authority_status === "agency_guidance"
      ? "bg-caution-amber"
      : "bg-slate-500";

  const summary = generatePlainTextSummary(receipt, lang);

  async function copySummary() {
    try {
      await navigator.clipboard.writeText(summary);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Ignore clipboard errors.
    }
  }

  async function handleEscalationSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!consent) {
      setEscalationError(t(lang, "escalationConsentRequired"));
      return;
    }
    setEscalationLoading(true);
    setEscalationError(null);
    try {
      const result = await createEscalation({
        receipt_id: receipt.receipt_id,
        reason: escalationReason,
        user_consent: consent,
      });
      setEscalationResult({ caseId: result.case_id, category: result.category });
      setShowEscalation(false);
    } catch (err) {
      setEscalationError(
        err instanceof Error ? err.message : t(lang, "errorGeneric")
      );
    } finally {
      setEscalationLoading(false);
    }
  }

  async function handleShare() {
    setShareLoading(true);
    setShareError(null);
    setShareUrl(null);
    try {
      const result = await shareReceipt(receipt.receipt_id);
      setShareUrl(result.share_url);
      setShareExpiresAt(result.expires_at);
    } catch (err) {
      setShareError(err instanceof Error ? err.message : t(lang, "shareReceiptFailed"));
    } finally {
      setShareLoading(false);
    }
  }

  async function copyShareUrl() {
    if (!shareUrl) return;
    try {
      await navigator.clipboard.writeText(shareUrl);
      setShareCopied(true);
      setTimeout(() => setShareCopied(false), 2000);
    } catch {
      // Ignore clipboard errors.
    }
  }

  return (
    <div className="space-y-6">
      {escalationResult && (
        <div
          role="status"
          className="rounded-md bg-reliance-green/10 text-reliance-green p-4 text-sm"
        >
          {t(lang, "escalationSubmitted").replace("{caseId}", escalationResult.caseId)}
        </div>
      )}

      <Card className="border-2 border-slate-300 shadow-sm">
        <CardHeader className="border-b border-slate-200 bg-slate-50">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-2">
            <div>
              <CardTitle className="text-xl font-serif">{t(lang, "receiptTitle")}</CardTitle>
              <p className="text-sm text-slate-600 mt-1">
                ID: {receipt.receipt_id}
              </p>
            </div>
            <div className="flex gap-2">
              <Badge variant="outline" className="uppercase font-semibold">
                {elements.authority_status}
              </Badge>
              <Badge
                className={`${authorityColor} text-white uppercase font-semibold`}
              >
                {elements.reliance_status.protected
                  ? "Reliance Protected"
                  : "Partial Reliance"}
              </Badge>
            </div>
          </div>
        </CardHeader>

        <CardContent className="space-y-6 pt-6">
          <section aria-labelledby="answer-heading">
            <h2 id="answer-heading" className="text-lg font-serif mb-2">
              {t(lang, "tagline")}
            </h2>
            <div className="whitespace-pre-line text-slate-800 bg-slate-50 p-4 rounded-md">
              {elements.answer}
            </div>
          </section>

          <section aria-labelledby="actions-heading">
            <h2 id="actions-heading" className="text-lg font-serif mb-2">
              {t(lang, "nextActions")}
            </h2>
            <ol className="list-decimal list-inside space-y-2">
              {elements.next_actions.map((action, idx) => (
                <li key={idx} className="text-slate-800">
                  {action.description}
                  {action.deadline && (
                    <span className="block text-sm text-caution-amber">
                      Deadline: {new Date(action.deadline).toLocaleDateString(lang)}
                    </span>
                  )}
                  {action.where && (
                    <span className="block text-sm text-slate-600">Where: {action.where}</span>
                  )}
                </li>
              ))}
            </ol>
          </section>

          <section aria-labelledby="consequences-heading">
            <h2 id="consequences-heading" className="text-lg font-serif mb-2">
              {t(lang, "consequences")}
            </h2>
            <ul className="list-disc list-inside space-y-2">
              {elements.consequences.map((c, idx) => (
                <li
                  key={idx}
                  className={
                    c.severity === "critical"
                      ? "text-urgency-red"
                      : "text-caution-amber"
                  }
                >
                  {c.description}
                </li>
              ))}
            </ul>
          </section>

          <section aria-labelledby="sources-heading">
            <div className="flex items-center justify-between mb-2">
              <h2 id="sources-heading" className="text-lg font-serif">
                {t(lang, "sources")}
              </h2>
              {onViewAuthorityChain && (
                <button
                  type="button"
                  onClick={onViewAuthorityChain}
                  className="text-sm text-trust-blue hover:underline"
                >
                  {t(lang, "viewAuthorityChain")}
                </button>
              )}
            </div>
            <ul className="divide-y divide-slate-200">
              {elements.sources.map((source, idx) => (
                <li key={idx} className="py-2 text-sm text-slate-700">
                  {source.citation}
                  {source.description && (
                    <span className="block text-slate-500">{source.description}</span>
                  )}
                </li>
              ))}
            </ul>
          </section>

          <section aria-labelledby="reliance-heading" className="bg-slate-50 p-4 rounded-md">
            <h2 id="reliance-heading" className="text-lg font-serif mb-2">
              {t(lang, "reliance")}
            </h2>
            <p className="text-slate-800">{elements.reliance_status.explanation}</p>
          </section>

          {notifications.length > 0 && (
            <section aria-labelledby="changes-heading" className="bg-caution-amber/5 border border-caution-amber/30 p-4 rounded-md">
              <h2 id="changes-heading" className="text-lg font-serif mb-2">
                {t(lang, "changeNotificationTitle")}
              </h2>
              <div className="space-y-4">
                {notifications.map((n) => (
                  <div key={n.notification_id} className="text-sm">
                    <p className="font-medium text-slate-800">{n.title}</p>
                    <p className="text-slate-700">{n.message}</p>
                    <p className="text-caution-amber">
                      {t(lang, "correctionDeadline")}:{" "}
                      {new Date(n.correction_deadline).toLocaleDateString(lang)}
                    </p>
                    {n.status !== "acknowledged" && (
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => handleAcknowledge(n.notification_id)}
                      >
                        {t(lang, "acknowledge")}
                      </Button>
                    )}
                  </div>
                ))}
              </div>
              {notificationsError && (
                <p role="alert" className="text-sm text-urgency-red mt-2">{notificationsError}</p>
              )}
            </section>
          )}

          <div className="flex flex-wrap gap-3 pt-4 border-t border-slate-200">
            <Button
              type="button"
              variant="outline"
              onClick={() => downloadReceiptPDF(receipt, lang)}
            >
              {t(lang, "downloadPDF")}
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={copySummary}
            >
              {copied ? t(lang, "copied") : t(lang, "copySummary")}
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={handleShare}
              disabled={shareLoading}
            >
              {shareLoading ? t(lang, "loading") : t(lang, "shareReceipt")}
            </Button>
          </div>

          {shareUrl && (
            <div className="bg-slate-50 p-4 rounded-md space-y-2">
              <p className="text-sm text-slate-800">
                {t(lang, "shareReceiptSuccess").replace(
                  "{date}",
                  shareExpiresAt ? new Date(shareExpiresAt).toLocaleDateString(lang) : ""
                )}
              </p>
              <div className="flex gap-2">
                <input
                  type="text"
                  readOnly
                  value={shareUrl}
                  className="flex-1 text-sm border border-slate-300 rounded-md px-2 py-1"
                  aria-label={t(lang, "copyShareLink")}
                />
                <Button type="button" variant="outline" size="sm" onClick={copyShareUrl}>
                  {shareCopied ? t(lang, "shareLinkCopied") : t(lang, "copyShareLink")}
                </Button>
              </div>
            </div>
          )}
          {shareError && (
            <p role="alert" className="text-sm text-urgency-red">{shareError}</p>
          )}

          <div className="pt-4 border-t border-slate-200 space-y-4">
            {!showEscalation ? (
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowEscalation(true)}
                className="w-full sm:w-auto"
              >
                {t(lang, "speakWithNavigator")}
              </Button>
            ) : (
              <form onSubmit={handleEscalationSubmit} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="escalation-reason">{t(lang, "escalationReasonLabel")}</Label>
                  <Textarea
                    id="escalation-reason"
                    value={escalationReason}
                    onChange={(e) => setEscalationReason(e.target.value)}
                    placeholder={t(lang, "escalationReasonPlaceholder")}
                    rows={3}
                  />
                </div>

                <div className="flex items-start gap-2">
                  <input
                    id="escalation-consent"
                    type="checkbox"
                    checked={consent}
                    onChange={(e) => setConsent(e.target.checked)}
                    className="mt-1"
                  />
                  <Label htmlFor="escalation-consent" className="font-normal text-sm">
                    {t(lang, "escalationConsent")}
                  </Label>
                </div>

                {escalationError && (
                  <p role="alert" className="text-sm text-urgency-red">{escalationError}</p>
                )}

                <div className="flex gap-3">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      setShowEscalation(false);
                      setEscalationError(null);
                    }}
                  >
                    {t(lang, "cancel")}
                  </Button>
                  <Button
                    type="submit"
                    disabled={escalationLoading}
                    className="bg-trust-blue hover:bg-trust-blue/90"
                  >
                    {escalationLoading ? t(lang, "loading") : t(lang, "escalationSubmit")}
                  </Button>
                </div>
              </form>
            )}

            <p className="text-sm text-slate-600">{t(lang, "needHelp")}</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
