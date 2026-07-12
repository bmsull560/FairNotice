import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { submitFeedback, type EquityDimensions, type FeedbackSubmission } from "@/lib/analytics-api";
import { t, type Language } from "@/lib/i18n";

interface FeedbackWidgetProps {
  receiptId: string;
  lang: Language;
  onSubmitted?: () => void;
  includeEquityDimensions?: boolean;
}

const EQUITY_FIELDS: Array<keyof EquityDimensions> = [
  "language_preference",
  "literacy_level",
  "disability_status",
  "income_bracket",
  "geographic_region",
  "race_ethnicity",
  "age_cohort",
  "digital_access_level",
];

export function FeedbackWidget({ receiptId, lang, onSubmitted, includeEquityDimensions = false }: FeedbackWidgetProps) {
  const [rating, setRating] = useState<number | null>(null);
  const [understood, setUnderstood] = useState<boolean | null>(null);
  const [useful, setUseful] = useState<boolean | null>(null);
  const [confusionArea, setConfusionArea] = useState("");
  const [comment, setComment] = useState("");
  const [equity, setEquity] = useState<EquityDimensions>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (rating === null) {
      setError(t(lang, "feedbackRatingRequired"));
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const submission: FeedbackSubmission = {
        receipt_id: receiptId,
        rating,
        understood_next_steps: understood,
        found_receipt_useful: useful,
        confusion_area: confusionArea || null,
        comment: comment || null,
        equity_dimensions: includeEquityDimensions ? equity : undefined,
      };
      await submitFeedback(submission);
      setSubmitted(true);
      onSubmitted?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : t(lang, "feedbackSubmitFailed"));
    } finally {
      setLoading(false);
    }
  }

  if (submitted) {
    return (
      <div className="rounded-md bg-reliance-green/10 text-reliance-green p-4 text-sm" role="status">
        {t(lang, "feedbackThanks")}
      </div>
    );
  }

  return (
    <Card className="border border-slate-200 shadow-sm">
      <CardHeader>
        <CardTitle className="text-lg font-serif">{t(lang, "feedbackTitle")}</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label>{t(lang, "feedbackRatingLabel")}</Label>
            <div className="flex gap-2" role="radiogroup" aria-label={t(lang, "feedbackRatingLabel")}>
              {[1, 2, 3, 4, 5].map((value) => (
                <button
                  key={value}
                  type="button"
                  onClick={() => setRating(value)}
                  className={`w-10 h-10 rounded-full border text-sm font-medium ${
                    rating === value
                      ? "bg-trust-blue text-white border-trust-blue"
                      : "bg-white text-slate-700 border-slate-300 hover:border-trust-blue"
                  }`}
                  aria-pressed={rating === value}
                >
                  {value}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Label>{t(lang, "feedbackUnderstoodLabel")}</Label>
            <div className="flex gap-3">
              <Button
                type="button"
                variant={understood === true ? "default" : "outline"}
                size="sm"
                onClick={() => setUnderstood(true)}
              >
                {t(lang, "yes")}
              </Button>
              <Button
                type="button"
                variant={understood === false ? "default" : "outline"}
                size="sm"
                onClick={() => setUnderstood(false)}
              >
                {t(lang, "no")}
              </Button>
            </div>
          </div>

          <div className="space-y-2">
            <Label>{t(lang, "feedbackUsefulLabel")}</Label>
            <div className="flex gap-3">
              <Button
                type="button"
                variant={useful === true ? "default" : "outline"}
                size="sm"
                onClick={() => setUseful(true)}
              >
                {t(lang, "yes")}
              </Button>
              <Button
                type="button"
                variant={useful === false ? "default" : "outline"}
                size="sm"
                onClick={() => setUseful(false)}
              >
                {t(lang, "no")}
              </Button>
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="confusion-area">{t(lang, "feedbackConfusionLabel")}</Label>
            <input
              id="confusion-area"
              type="text"
              value={confusionArea}
              onChange={(e) => setConfusionArea(e.target.value)}
              className="w-full text-sm border border-slate-300 rounded-md px-3 py-2"
              placeholder={t(lang, "feedbackConfusionPlaceholder")}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="feedback-comment">{t(lang, "feedbackCommentLabel")}</Label>
            <Textarea
              id="feedback-comment"
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder={t(lang, "feedbackCommentPlaceholder")}
              rows={3}
            />
          </div>

          {includeEquityDimensions && (
            <div className="space-y-3 border-t border-slate-200 pt-4">
              <p className="text-sm font-medium text-slate-700">{t(lang, "feedbackEquityTitle")}</p>
              <p className="text-xs text-slate-500">{t(lang, "feedbackEquityHint")}</p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {EQUITY_FIELDS.map((field) => (
                  <div key={field} className="space-y-1">
                    <Label htmlFor={`equity-${field}`} className="text-xs capitalize">
                      {field.replace(/_/g, " ")}
                    </Label>
                    <input
                      id={`equity-${field}`}
                      type="text"
                      value={equity[field] || ""}
                      onChange={(e) =>
                        setEquity((prev) => ({ ...prev, [field]: e.target.value || null }))
                      }
                      className="w-full text-sm border border-slate-300 rounded-md px-3 py-2"
                      placeholder={t(lang, "feedbackEquityPlaceholder")}
                    />
                  </div>
                ))}
              </div>
            </div>
          )}

          {error && (
            <p role="alert" className="text-sm text-urgency-red">{error}</p>
          )}

          <Button
            type="submit"
            disabled={loading}
            className="bg-trust-blue hover:bg-trust-blue/90"
          >
            {loading ? t(lang, "loading") : t(lang, "feedbackSubmit")}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
