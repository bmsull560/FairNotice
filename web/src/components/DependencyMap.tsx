import { useEffect, useState } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { getDependencyGraph, getReceiptAuthorityChain, type AuthorityChain, type DependencyGraph } from "@/lib/dependency-api";
import { t, type Language } from "@/lib/i18n";

interface DependencyMapProps {
  lang: Language;
  receiptId?: string | null;
}

export function DependencyMap({ lang, receiptId }: DependencyMapProps) {
  const [graph, setGraph] = useState<DependencyGraph | null>(null);
  const [chain, setChain] = useState<AuthorityChain | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [g, c] = await Promise.all([
          getDependencyGraph(),
          receiptId ? getReceiptAuthorityChain(receiptId) : Promise.resolve(null),
        ]);
        if (!cancelled) {
          setGraph(g);
          setChain(c);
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
  }, [lang, receiptId]);

  if (loading) {
    return <p className="text-slate-600">{t(lang, "loading")}</p>;
  }

  if (error) {
    return <p role="alert" className="text-urgency-red">{error}</p>;
  }

  if (!graph) {
    return null;
  }

  const ruleNodes = graph.nodes.filter((n) => n.type === "rule");

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-serif">{t(lang, "dependencyMapTitle")}</h1>

      {chain && (
        <Card className="bg-slate-50">
          <CardHeader>
            <CardTitle className="text-lg font-serif">{t(lang, "authorityChainTitle")}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-slate-600">
              {t(lang, "receiptIdLabel")}: {chain.receipt_id}
            </p>
            {chain.applied_rules.map((rule) => (
              <div key={rule.rule_id} className="border border-slate-200 rounded-md p-4 bg-white">
                <h3 className="font-medium text-slate-900">{rule.category}</h3>
                <p className="text-sm text-slate-600">
                  {rule.rule_id} (v{rule.version}) — {rule.authority_status}
                </p>
                <div className="mt-2">
                  <p className="text-sm font-medium text-slate-700">{t(lang, "sources")}</p>
                  <ul className="list-disc list-inside text-sm text-slate-600">
                    {rule.sources.map((source) => (
                      <li key={source.citation}>{source.citation}</li>
                    ))}
                  </ul>
                </div>
                {rule.dependencies.length > 0 && (
                  <div className="mt-2">
                    <p className="text-sm font-medium text-slate-700">{t(lang, "dependencies")}</p>
                    <ul className="list-disc list-inside text-sm text-slate-600">
                      {rule.dependencies.map((dep) => (
                        <li key={dep}>{dep.replace(/-/g, " ")}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg font-serif">{t(lang, "allRulesTitle")}</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {ruleNodes.map((rule) => {
              const citations = graph.edges
                .filter((e) => e.source === rule.id && e.type === "cites")
                .map((e) => e.target);
              const deps = graph.edges
                .filter((e) => e.source === rule.id && e.type === "depends_on")
                .map((e) => e.target);

              return (
                <div key={rule.id} className="border border-slate-200 rounded-md p-4">
                  <h3 className="font-medium text-slate-900">{rule.label}</h3>
                  <p className="text-sm text-slate-600">
                    {rule.id} (v{rule.version}) — {rule.authority_status}
                  </p>
                  <p className="text-sm text-slate-600">
                    {rule.jurisdiction} / {rule.life_event}
                  </p>
                  {citations.length > 0 && (
                    <div className="mt-2">
                      <p className="text-sm font-medium text-slate-700">{t(lang, "sources")}</p>
                      <ul className="list-disc list-inside text-sm text-slate-600">
                        {citations.map((citation) => (
                          <li key={citation}>{citation}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {deps.length > 0 && (
                    <div className="mt-2">
                      <p className="text-sm font-medium text-slate-700">{t(lang, "dependencies")}</p>
                      <ul className="list-disc list-inside text-sm text-slate-600">
                        {deps.map((dep) => (
                          <li key={dep}>{dep.replace(/-/g, " ")}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
