import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";

import { DependencyMap } from "@/components/DependencyMap";
import * as dependencyApi from "@/lib/dependency-api";

const mockGraph = {
  nodes: [
    {
      id: "cobra-election-60day",
      type: "rule" as const,
      label: "COBRA Continuation Coverage",
      jurisdiction: "OH",
      life_event: "involuntary_job_loss",
      version: "3.2.1",
      authority_status: "binding_statute",
      confidence: 0.98,
      maintainer: "dol-cobra-unit@agency.gov",
    },
    {
      id: "29 U.S.C. § 1162",
      type: "source" as const,
      label: "29 U.S.C. § 1162",
      url: null,
      description: "Continuation coverage requirements.",
    },
    {
      id: "qualified-event-definition",
      type: "dependency" as const,
      label: "Qualified Event Definition",
    },
  ],
  edges: [
    { source: "cobra-election-60day", target: "29 U.S.C. § 1162", type: "cites" as const },
    { source: "cobra-election-60day", target: "qualified-event-definition", type: "depends_on" as const },
  ],
};

const mockChain = {
  receipt_id: "fnr-2026-test1234",
  jurisdiction: "OH",
  life_event: "involuntary_job_loss",
  legal_version: {
    statutes: "usc-2026-07-01",
    regulations: "cfr-2026-07-01",
    guidance: "agency-guidance-2026-07-01",
    decisions: "court-feed-2026-07-01",
  },
  applied_rules: [
    {
      rule_id: "cobra-election-60day",
      category: "COBRA Continuation Coverage",
      version: "3.2.1",
      authority_status: "binding_statute",
      confidence: 0.98,
      sources: [{ citation: "29 U.S.C. § 1162" }],
      dependencies: ["qualified-event-definition"],
    },
  ],
  all_sources: [{ citation: "29 U.S.C. § 1162" }],
};

describe("DependencyMap", () => {
  it("renders the dependency graph", async () => {
    vi.spyOn(dependencyApi, "getDependencyGraph").mockResolvedValue(mockGraph);
    vi.spyOn(dependencyApi, "getReceiptAuthorityChain").mockResolvedValue(mockChain);

    render(<DependencyMap lang="en" receiptId="fnr-2026-test1234" />);

    await waitFor(() => {
      expect(screen.getByText(/Dependency Map Explorer/i)).toBeInTheDocument();
    });

    expect(screen.getByText(/Authority Chain for This Receipt/i)).toBeInTheDocument();
    expect(screen.getAllByText(/COBRA Continuation Coverage/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/29 U\.S\.C\. § 1162/i).length).toBeGreaterThanOrEqual(1);
  });

  it("renders without a receipt chain when no receipt id is provided", async () => {
    vi.spyOn(dependencyApi, "getDependencyGraph").mockResolvedValue(mockGraph);

    render(<DependencyMap lang="en" />);

    await waitFor(() => {
      expect(screen.getByText(/Dependency Map Explorer/i)).toBeInTheDocument();
    });

    expect(screen.queryByText(/Authority Chain for This Receipt/i)).not.toBeInTheDocument();
  });
});
