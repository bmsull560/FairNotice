import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  claimEscalation,
  listOpenEscalations,
  resolveEscalation,
} from "@/lib/escalation-api";
import { listNavigators, routeCase, type Navigator, type RouteResult } from "@/lib/navigator-api";

interface EscalationCase {
  case_id: string;
  receipt_id: string;
  category: string;
  priority: string;
  status: string;
  created_at: string;
  sla_target: string;
  reason: string | null;
  claimed_by: string | null;
}

export function NavigatorQueue() {
  const [cases, setCases] = useState<EscalationCase[]>([]);
  const [navigators, setNavigators] = useState<Navigator[]>([]);
  const [routeResult, setRouteResult] = useState<RouteResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [navigatorId, setNavigatorId] = useState("navigator-1");
  const [resolutions, setResolutions] = useState<Record<string, string>>({});

  async function loadCases() {
    setLoading(true);
    setError(null);
    try {
      const [caseData, navData] = await Promise.all([
        listOpenEscalations(),
        listNavigators(),
      ]);
      setCases(caseData);
      setNavigators(navData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load cases");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadCases();
  }, []);

  async function handleClaim(caseId: string) {
    try {
      await claimEscalation(caseId, navigatorId);
      await loadCases();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to claim case");
    }
  }

  async function handleResolve(caseId: string) {
    const resolution = resolutions[caseId];
    if (!resolution?.trim()) return;
    try {
      await resolveEscalation(caseId, resolution);
      setResolutions((prev) => ({ ...prev, [caseId]: "" }));
      await loadCases();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve case");
    }
  }

  return (
    <div className="max-w-4xl mx-auto p-4 md:p-8 space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-serif text-slate-900">Navigator Queue</h1>
          <p className="text-slate-600">Open human escalation cases awaiting review.</p>
        </div>
        <Button onClick={loadCases} variant="outline" disabled={loading}>
          {loading ? "Loading..." : "Refresh"}
        </Button>
      </header>

      <div className="space-y-2">
        <Label htmlFor="navigator-id">Navigator ID</Label>
        <Input
          id="navigator-id"
          value={navigatorId}
          onChange={(e) => setNavigatorId(e.target.value)}
          className="max-w-xs"
        />
      </div>

      {error && (
        <div role="alert" className="rounded-md bg-urgency-red/10 text-urgency-red p-3 text-sm">
          {error}
        </div>
      )}

      <Card className="bg-slate-50">
        <CardHeader>
          <CardTitle className="text-lg font-serif">Navigator Network</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="text-sm text-slate-600">
            {navigators.length} active navigator{navigators.length !== 1 ? "s" : ""} available.
          </div>
          <div className="flex flex-wrap gap-2">
            {navigators.slice(0, 5).map((n) => (
              <span
                key={n.navigator_id}
                className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-trust-blue/10 text-trust-blue border border-trust-blue/20"
              >
                {n.name}
              </span>
            ))}
          </div>
          <div className="flex gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={async () => {
                try {
                  const result = await routeCase("OH", "en", "job_loss");
                  setRouteResult(result);
                } catch (err) {
                  setError(err instanceof Error ? err.message : "Routing failed");
                }
              }}
            >
              Demo route: OH / English / job loss
            </Button>
          </div>
          {routeResult && (
            <div className="text-sm text-slate-700">
              {routeResult.routed ? (
                <>
                  Routed to <strong>{routeResult.name}</strong> ({routeResult.email}) —{" "}
                  match score {routeResult.match_score}
                </>
              ) : (
                <>No match: {routeResult.reason}. Fallback: {routeResult.fallback}</>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {cases.length === 0 ? (
        <Card>
          <CardContent className="p-6 text-slate-600">No open cases.</CardContent>
        </Card>
      ) : (
        cases.map((c) => (
          <Card key={c.case_id}>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-base">Case {c.case_id}</CardTitle>
                <div className="flex gap-2">
                  <Badge variant="outline">{c.category}</Badge>
                  <Badge
                    className={
                      c.priority === "urgent"
                        ? "bg-urgency-red text-white"
                        : "bg-caution-amber text-white"
                    }
                  >
                    {c.priority}
                  </Badge>
                  <Badge variant="secondary">{c.status}</Badge>
                </div>
              </div>
              <p className="text-sm text-slate-600 mt-1">
                Receipt: {c.receipt_id}
                {c.reason && ` — ${c.reason}`}
              </p>
              <p className="text-sm text-slate-500">
                SLA target: {new Date(c.sla_target).toLocaleString()}
                {c.claimed_by && ` — Claimed by ${c.claimed_by}`}
              </p>
            </CardHeader>
            <CardContent className="space-y-3">
              {c.status === "open" && (
                <Button onClick={() => handleClaim(c.case_id)} className="bg-trust-blue hover:bg-trust-blue/90">
                  Claim case
                </Button>
              )}
              {c.status === "claimed" && (
                <div className="space-y-2">
                  <Textarea
                    placeholder="Resolution notes..."
                    value={resolutions[c.case_id] || ""}
                    onChange={(e) =>
                      setResolutions((prev) => ({
                        ...prev,
                        [c.case_id]: e.target.value,
                      }))
                    }
                    rows={2}
                  />
                  <Button
                    onClick={() => handleResolve(c.case_id)}
                    disabled={!resolutions[c.case_id]?.trim()}
                    className="bg-reliance-green hover:bg-reliance-green/90"
                  >
                    Resolve case
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        ))
      )}
    </div>
  );
}
