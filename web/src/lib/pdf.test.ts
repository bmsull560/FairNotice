import { describe, expect, it } from "vitest";

import { generateReceiptPDF } from "@/lib/pdf";
import type { Receipt } from "@/types";

const mockReceipt: Receipt = {
  receipt_id: "fnr-2026-pdf",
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
    next_actions: [],
    consequences: [],
    sources: [{ citation: "29 U.S.C. § 1162" }],
    authority_status: "binding_statute",
    reliance_status: {
      protected: true,
      remedies: [],
      conditions: [],
      explanation: "You may rely.",
    },
    human_escalation: { available: true, route: "live_chat" },
    challenge_route: { method: "online_form", deadline: "30_days" },
    expiration: "2026-12-31T23:59:59Z",
    change_notification: true,
  },
};

describe("pdf", () => {
  it("generates a jsPDF document", () => {
    const doc = generateReceiptPDF(mockReceipt, "en");
    expect(doc).toBeDefined();
    expect(doc.internal).toBeDefined();
  });
});
