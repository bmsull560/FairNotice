import { useEffect, useState } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import {
  getEvaluationReport,
  getMetrics,
  type EvaluationReportResponse,
  type MetricsResponse,
} from "@/lib/analytics-api";
import { t, type Language } from "@/lib/i18n";

const EQUITY_DIMENSIONS = [
  "language_preference",
  "literacy_level",
  "disability_status",
  "income_bracket",
  "geographic_region",
  "race_ethnicity",
  "age_cohort",
  "digital_access_level",
];

export function AnalyticsDashboard({ lang }: { lang: Language }) {
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null);
  const [report, setReport] = useState<EvaluationReportResponse | null>(null);
  const [dimension, setDimension] = useState<string | "">("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [m, r] = await Promise.all([
          getMetrics(null, null, dimension || null),
          getEvaluationReport(),
        ]);
        if (!cancelled) {
          setMetrics(m);
          setReport(r);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : t(lang, "errorGeneric"));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [lang, dimension]);

  if (loading) {
    return <p className="text-slate-600">{t(lang, "loading")}</p>;
  }

  if (error) {
    return <p role="alert" className="text-urgency-red">{error}</p>;
  }

  if (!metrics || metrics.summary.total_receipts === 0) {
    return <p className="text-slate-600">{t(lang, "analyticsNoData")}</p>;
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-serif">{t(lang, "analyticsTitle")}</h1>

      {report && (
        <Card className="bg-slate-50">
          <CardHeader>
            <CardTitle className="text-lg font-serif">{t(lang, "evaluationReportTitle")}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <MetricCard
                label={t(lang, "evaluationComprehensionLabel")}
                value={
                  report.outcome_metrics.user_comprehension_score.value != null
                    ? `${(report.outcome_metrics.user_comprehension_score.value * 100).toFixed(0)}%`
                    : "N/A"
                }
              />
              <MetricCard
                label={t(lang, "evaluationReceiptsLabel")}
                value={report.process_metrics.total_receipts.toString()}
              />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-700">{t(lang, "evaluationRecommendations")}</p>
              <ul className="list-disc list-inside text-sm text-slate-700 mt-1 space-y-1">
                {report.recommendations.map((rec, idx) => (
                  <li key={idx}>{rec}</li>
                ))}
              </ul>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <MetricCard
          label={t(lang, "analyticsEscalationRate")}
          value={`${(metrics.summary.escalation_rate * 100).toFixed(1)}%`}
        />
        <MetricCard
          label={t(lang, "analyticsAverageRating")}
          value={metrics.summary.average_rating?.toString() ?? "N/A"}
        />
        <MetricCard
          label={t(lang, "feedbackUsefulLabel")}
          value={`${metrics.feedback_indicators.found_receipt_useful_yes} yes / ${metrics.feedback_indicators.found_receipt_useful_no} no`}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg font-serif">{t(lang, "analyticsMostAsked")}</CardTitle>
        </CardHeader>
        <CardContent>
          <ul className="divide-y divide-slate-200">
            {metrics.most_asked.map((item, idx) => (
              <li key={idx} className="py-2 flex justify-between text-sm">
                <span className="text-slate-700">
                  {item.jurisdiction} — {item.life_event}
                </span>
                <span className="font-medium">{item.count}</span>
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg font-serif">{t(lang, "analyticsEscalationCategories")}</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="divide-y divide-slate-200">
              {Object.entries(metrics.escalation_categories).map(([category, count]) => (
                <li key={category} className="py-2 flex justify-between text-sm">
                  <span className="text-slate-700 capitalize">{category.replace("_", " ")}</span>
                  <span className="font-medium">{count}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg font-serif">{t(lang, "analyticsConfusionPatterns")}</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="divide-y divide-slate-200">
              {Object.entries(metrics.confusion_patterns).map(([area, count]) => (
                <li key={area} className="py-2 flex justify-between text-sm">
                  <span className="text-slate-700 capitalize">{area.replace("_", " ")}</span>
                  <span className="font-medium">{count}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg font-serif">{t(lang, "equityAnalysisTitle")}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-3">
            <Label htmlFor="equity-dimension" className="text-sm text-slate-700">
              {t(lang, "equityDimensionLabel")}
            </Label>
            <select
              id="equity-dimension"
              value={dimension}
              onChange={(e) => setDimension(e.target.value)}
              className="text-sm border border-slate-300 rounded-md px-3 py-2"
            >
              <option value="">{t(lang, "equityDimensionNone")}</option>
              {EQUITY_DIMENSIONS.map((dim) => (
                <option key={dim} value={dim}>
                  {dim.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          </div>

          {dimension && metrics.equity_disaggregation[dimension] ? (
            <ul className="divide-y divide-slate-200">
              {Object.entries(metrics.equity_disaggregation[dimension]).map(([bucket, values]) => (
                <li key={bucket} className="py-2 text-sm">
                  <div className="flex justify-between">
                    <span className="font-medium capitalize">{bucket.replace("_", " ")}</span>
                    <span className="text-slate-600">{values.count} responses</span>
                  </div>
                  <div className="text-slate-600 mt-1">
                    Avg rating {values.average_rating ?? "N/A"} · Understood{" "}
                    {values.understood_yes}/{values.understood_yes + values.understood_no}
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-600">{t(lang, "equityAnalysisHint")}</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <Card>
      <CardContent className="p-6">
        <p className="text-sm text-slate-600">{label}</p>
        <p className="text-2xl font-serif mt-1">{value}</p>
      </CardContent>
    </Card>
  );
}
