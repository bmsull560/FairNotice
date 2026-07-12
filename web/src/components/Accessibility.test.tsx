import { describe, expect, it } from "vitest";
import { render } from "@testing-library/react";
import { axe } from "jest-axe";

import { AuthForm } from "@/components/AuthForm";
import { Dashboard } from "@/components/Dashboard";
import { FeedbackWidget } from "@/components/FeedbackWidget";
import { ReceiptView } from "@/components/ReceiptView";
import { Wizard } from "@/components/Wizard";

const mockReceipt = {
  receipt_id: "fnr-2026-test1234",
  version: "1.0.0",
  generated_at: "2026-07-10T12:00:00Z",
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
    employer_size: 450,
    separation_type: "involuntary" as const,
    household_size: 3,
    monthly_income: 0,
    current_health_coverage: true,
    has_401k: false,
    language_preference: "en" as const,
  },
  elements: {
    answer: "COBRA answer",
    next_actions: [],
    consequences: [],
    sources: [],
    authority_status: "binding_statute",
    reliance_status: {
      protected: true,
      remedies: [],
      conditions: [],
      explanation: "You may rely on this answer.",
    },
    human_escalation: { available: true, route: "live_chat" },
    challenge_route: { method: "online_form", deadline: "30_days" },
    expiration: "2026-12-31T23:59:59Z",
    change_notification: true,
  },
};

describe("Accessibility", () => {
  it("AuthForm has no detectable violations", async () => {
    const { container } = render(<AuthForm onAuthenticated={() => {}} />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it("Dashboard has no detectable violations", async () => {
    const { container } = render(
      <Dashboard receipts={[]} lang="en" onSelect={() => {}} onNew={() => {}} />
    );
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it("ReceiptView has no detectable violations", async () => {
    const { container } = render(<ReceiptView receipt={mockReceipt} lang="en" />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it("FeedbackWidget has no detectable violations", async () => {
    const { container } = render(<FeedbackWidget receiptId="fnr-123" lang="en" />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it("Wizard has no detectable violations", async () => {
    const { container } = render(<Wizard onViewDashboard={() => {}} />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
