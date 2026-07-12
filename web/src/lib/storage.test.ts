import { beforeEach, describe, expect, it } from "vitest";

import { clearReceipts, getReceipts, saveReceipt } from "@/lib/storage";
import type { Receipt } from "@/types";

const mockReceipt: Receipt = {
  receipt_id: "fnr-2026-storage1",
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
    answer: "Test answer",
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
    expiration: "2026-12-31T23:59:59Z",
    change_notification: true,
  },
};

describe("storage", () => {
  beforeEach(() => {
    clearReceipts();
  });

  it("saves and retrieves receipts", () => {
    saveReceipt(mockReceipt);
    const receipts = getReceipts();
    expect(receipts).toHaveLength(1);
    expect(receipts[0].receipt_id).toBe("fnr-2026-storage1");
  });

  it("deduplicates receipts by id", () => {
    saveReceipt(mockReceipt);
    saveReceipt({ ...mockReceipt, jurisdiction: "CA" });
    const receipts = getReceipts();
    expect(receipts).toHaveLength(1);
    expect(receipts[0].jurisdiction).toBe("CA");
  });

  it("clears receipts", () => {
    saveReceipt(mockReceipt);
    clearReceipts();
    expect(getReceipts()).toHaveLength(0);
  });
});
