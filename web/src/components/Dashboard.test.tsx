import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";

import { Dashboard } from "@/components/Dashboard";
import type { Receipt } from "@/types";

function makeReceipt(id: string, expirationDays: number): Receipt {
  const expiration = new Date();
  expiration.setDate(expiration.getDate() + expirationDays);

  return {
    receipt_id: id,
    version: "1.0.0",
    generated_at: new Date().toISOString(),
    legal_version: {
      statutes: "usc-2026-07-01",
      regulations: "cfr-2026-07-01",
      guidance: "agency-guidance-2026-07-01",
      decisions: "court-feed-2026-07-01",
    },
    life_event: "involuntary_job_loss",
    jurisdiction: "OH",
    facts_assumed: {
      jurisdiction: "OH",
      life_event: "involuntary_job_loss",
      separation_date: "2026-06-15",
      employer_size: 50,
      separation_type: "involuntary",
      household_size: 1,
      monthly_income: 0,
      current_health_coverage: false,
      has_401k: false,
      language_preference: "en",
    },
    elements: {
      answer: "Answer",
      next_actions: [],
      consequences: [],
      sources: [],
      authority_status: "binding_statute",
      reliance_status: {
        protected: true,
        remedies: [],
        conditions: [],
        explanation: "You may rely.",
      },
      human_escalation: { available: true, route: "live_chat" },
      challenge_route: { method: "online_form", deadline: "30_days" },
      expiration: expiration.toISOString(),
      change_notification: true,
    },
  };
}

describe("Dashboard", () => {
  it("renders empty state", () => {
    render(
      <Dashboard receipts={[]} lang="en" onSelect={vi.fn()} onNew={vi.fn()} />
    );
    expect(screen.getByText(/No receipts yet/i)).toBeInTheDocument();
  });

  it("renders receipt cards with countdowns", () => {
    const receipts = [makeReceipt("fnr-active", 60), makeReceipt("fnr-critical", 3)];
    render(
      <Dashboard receipts={receipts} lang="en" onSelect={vi.fn()} onNew={vi.fn()} />
    );

    expect(screen.getByText((content) => content.includes("fnr-active"))).toBeInTheDocument();
    expect(screen.getByText((content) => content.includes("fnr-critical"))).toBeInTheDocument();
    expect(screen.getByText(/Urgent/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Change monitoring active/i)).toHaveLength(2);
  });

  it("calls onNew when new receipt button is clicked", async () => {
    const onNew = vi.fn();
    render(
      <Dashboard receipts={[]} lang="en" onSelect={vi.fn()} onNew={onNew} />
    );

    const button = screen.getByRole("button", { name: /New receipt/i });
    button.click();
    expect(onNew).toHaveBeenCalled();
  });
});
