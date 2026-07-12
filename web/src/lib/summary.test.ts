import { describe, expect, it } from "vitest";

import { generatePlainTextSummary } from "@/lib/summary";
import type { Receipt } from "@/types";

const mockReceipt: Receipt = {
  receipt_id: "fnr-2026-summary",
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
    employer_size: 50,
    separation_type: "involuntary",
    household_size: 1,
    monthly_income: 0,
    current_health_coverage: false,
    has_401k: false,
    language_preference: "en",
  },
  elements: {
    answer: "Elect COBRA within 60 days.",
    next_actions: [
      {
        description: "Elect COBRA",
        deadline: "2026-08-14T00:00:00",
        where: null,
        resource_url: null,
      },
    ],
    consequences: [
      { description: "You forfeit coverage.", severity: "critical" },
    ],
    sources: [{ citation: "29 U.S.C. § 1162" }],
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

describe("summary", () => {
  it("includes receipt ID and answer", () => {
    const text = generatePlainTextSummary(mockReceipt, "en");
    expect(text).toContain("fnr-2026-summary");
    expect(text).toContain("Elect COBRA within 60 days.");
  });

  it("includes next actions with deadlines", () => {
    const text = generatePlainTextSummary(mockReceipt, "en");
    expect(text).toContain("Elect COBRA");
    expect(text).toContain("by 8/14/2026");
  });

  it("includes sources and reliance explanation", () => {
    const text = generatePlainTextSummary(mockReceipt, "en");
    expect(text).toContain("29 U.S.C. § 1162");
    expect(text).toContain("You may rely on this answer.");
  });
});
