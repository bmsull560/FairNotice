import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  approveRule,
  archiveRule,
  createDraft,
  getPilotFeedbackReview,
  getRuleHistory,
  listEditableRules,
  listLowConfidenceRules,
  submitForApproval,
  type PilotFeedbackReview,
} from "@/lib/admin-api";
import type { EditableRule } from "@/types";

export function RuleEditor() {
  const [rules, setRules] = useState<EditableRule[]>([]);
  const [selected, setSelected] = useState<EditableRule | null>(null);
  const [history, setHistory] = useState<EditableRule[]>([]);
  const [lowConfidence, setLowConfidence] = useState<EditableRule[]>([]);
  const [feedbackReview, setFeedbackReview] = useState<PilotFeedbackReview | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  async function loadRules() {
    try {
      setLoading(true);
      const [data, flagged, review] = await Promise.all([
        listEditableRules(),
        listLowConfidenceRules(),
        getPilotFeedbackReview(),
      ]);
      setRules(data);
      setLowConfidence(flagged);
      setFeedbackReview(review);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load rules");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadRules();
  }, []);

  async function selectRule(rule: EditableRule) {
    setSelected(rule);
    try {
      const hist = await getRuleHistory(rule.rule_id);
      setHistory(hist.versions);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load history");
    }
  }

  async function handleAction(action: () => Promise<EditableRule>, label: string) {
    if (!selected) return;
    try {
      setLoading(true);
      await action();
      setMessage(`${label} succeeded`);
      await loadRules();
      const updated = rules.find((r) => r.rule_id === selected.rule_id);
      if (updated) await selectRule(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : `${label} failed`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-5xl mx-auto p-4 md:p-8 space-y-6">
      <header>
        <h1 className="text-3xl font-serif text-slate-900">Rule Engine Editor</h1>
        <p className="text-slate-600">Author, version, and publish legal rules.</p>
      </header>

      {error && (
        <div role="alert" className="rounded-md bg-urgency-red/10 text-urgency-red p-3 text-sm">
          {error}
        </div>
      )}
      {message && (
        <div role="status" className="rounded-md bg-reliance-green/10 text-reliance-green p-3 text-sm">
          {message}
        </div>
      )}

      {(lowConfidence.length > 0 || feedbackReview) && (
        <div className="grid md:grid-cols-2 gap-6">
          <Card className="bg-caution-amber/5 border-caution-amber/30">
            <CardHeader>
              <CardTitle className="text-lg">Review Queue: Low-Confidence Rules</CardTitle>
            </CardHeader>
            <CardContent>
              {lowConfidence.length === 0 ? (
                <p className="text-sm text-slate-600">No published rules below confidence threshold.</p>
              ) : (
                <ul className="divide-y divide-slate-200">
                  {lowConfidence.map((rule) => (
                    <li key={rule.rule_id} className="py-2 text-sm">
                      <div className="flex justify-between">
                        <span className="font-medium">{rule.rule_id}</span>
                        <span className="text-caution-amber font-medium">
                          {(rule.confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                      <div className="text-slate-500">{rule.maintainer}</div>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>

          {feedbackReview && (
            <Card className="bg-trust-blue/5 border-trust-blue/30">
              <CardHeader>
                <CardTitle className="text-lg">
                  Pilot Feedback Review ({feedbackReview.period_days} days)
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <p className="text-sm text-slate-700">{feedbackReview.summary}</p>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-slate-500">Avg rating</p>
                    <p className="font-medium">{feedbackReview.average_rating ?? "N/A"}/5</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Understood next steps</p>
                    <p className="font-medium">
                      {feedbackReview.comprehension.understood_yes} yes /{" "}
                      {feedbackReview.comprehension.understood_no} no
                    </p>
                  </div>
                </div>
                {feedbackReview.top_confusion_areas.length > 0 && (
                  <div>
                    <p className="text-sm text-slate-500">Top confusion areas</p>
                    <ul className="list-disc list-inside text-sm text-slate-700">
                      {feedbackReview.top_confusion_areas.map(([area, count]) => (
                        <li key={area}>
                          {area.replace("_", " ")} ({count})
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      )}

      <div className="grid md:grid-cols-3 gap-6">
        <Card className="md:col-span-1">
          <CardHeader>
            <CardTitle className="text-lg">Rules</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {rules.map((rule) => (
              <button
                key={rule.rule_id}
                type="button"
                onClick={() => selectRule(rule)}
                className={`w-full text-left p-3 rounded-md border transition-colors ${
                  selected?.rule_id === rule.rule_id
                    ? "bg-slate-100 border-trust-blue"
                    : "bg-white border-slate-200 hover:bg-slate-50"
                }`}
              >
                <div className="font-medium text-slate-800">{rule.rule_id}</div>
                <div className="text-xs text-slate-500">
                  v{rule.version} · {rule.status}
                </div>
              </button>
            ))}
          </CardContent>
        </Card>

        <div className="md:col-span-2 space-y-6">
          {selected ? (
            <>
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-lg">{selected.rule_id}</CardTitle>
                    <span
                      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
                        selected.status === "published"
                          ? "bg-reliance-green/10 text-reliance-green border-reliance-green/30"
                          : selected.status === "pending"
                          ? "bg-caution-amber/10 text-caution-amber border-caution-amber/30"
                          : selected.status === "draft"
                          ? "bg-trust-blue/10 text-trust-blue border-trust-blue/30"
                          : "bg-slate-200 text-slate-600 border-slate-300"
                      }`}
                    >
                      {selected.status}
                    </span>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-1">
                      <Label>Category</Label>
                      <Input value={selected.category} readOnly />
                    </div>
                    <div className="space-y-1">
                      <Label>Version</Label>
                      <Input value={selected.version} readOnly />
                    </div>
                  </div>

                  <div className="space-y-1">
                    <Label>Description</Label>
                    <Textarea value={selected.description} readOnly rows={3} />
                  </div>

                  <div className="space-y-1">
                    <Label>Answer</Label>
                    <Textarea value={selected.actions.answer} readOnly rows={3} />
                  </div>

                  <div className="space-y-1">
                    <Label>Conditions ({selected.conditions.boolean})</Label>
                    <ul className="list-disc list-inside text-sm text-slate-700">
                      {selected.conditions.conditions.map((c, idx) => (
                        <li key={idx}>
                          {c.field} {c.operator} {String(c.value)}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="space-y-1">
                    <Label>Sources</Label>
                    <ul className="list-disc list-inside text-sm text-slate-700">
                      {selected.sources.map((s, idx) => (
                        <li key={idx}>{s.citation}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="flex flex-wrap gap-3 pt-4">
                    <Button
                      type="button"
                      variant="outline"
                      disabled={loading}
                      onClick={() =>
                        handleAction(
                          () => createDraft(selected.rule_id, "editor@agency.gov"),
                          "Create draft"
                        )
                      }
                    >
                      Create draft
                    </Button>
                    {selected.status === "draft" && (
                      <Button
                        type="button"
                        disabled={loading}
                        onClick={() =>
                          handleAction(() => submitForApproval(selected.rule_id), "Submit")
                        }
                      >
                        Submit for approval
                      </Button>
                    )}
                    {selected.status === "pending" && (
                      <Button
                        type="button"
                        disabled={loading}
                        onClick={() =>
                          handleAction(
                            () => approveRule(selected.rule_id, "approver@agency.gov"),
                            "Approve"
                          )
                        }
                      >
                        Approve & publish
                      </Button>
                    )}
                    <Button
                      type="button"
                      variant="outline"
                      disabled={loading}
                      onClick={() =>
                        handleAction(() => archiveRule(selected.rule_id), "Archive")
                      }
                    >
                      Archive
                    </Button>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">Version History</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    {history.map((v) => (
                      <div
                        key={`${v.rule_id}-${v.version}`}
                        className="flex justify-between text-sm border-b border-slate-100 py-2"
                      >
                        <span>v{v.version} · {v.status}</span>
                        <span className="text-slate-500">
                          {v.approved_by ? `Approved by ${v.approved_by}` : v.maintainer}
                        </span>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </>
          ) : (
            <Card>
              <CardContent className="p-8 text-center text-slate-600">
                Select a rule to view details and manage its lifecycle.
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
