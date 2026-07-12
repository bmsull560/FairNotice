import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { RuleEditor } from "@/components/RuleEditor";
import * as adminApi from "@/lib/admin-api";
import type { EditableRule } from "@/types";

const mockRule: EditableRule = {
  rule_id: "cobra-election-60day",
  version: "3.2.1",
  status: "published",
  effective_date: "2024-01-01",
  category: "COBRA",
  description: "COBRA election rule.",
  conditions: {
    boolean: "and",
    conditions: [{ field: "employer_size", operator: "gte", value: 20 }],
  },
  actions: { answer: "Elect COBRA within 60 days." },
  sources: [{ citation: "29 U.S.C. § 1162" }],
  authority_status: "binding_statute",
  confidence: 0.98,
  maintainer: "test@example.com",
  exceptions: [],
};

describe("RuleEditor", () => {
  it("lists rules and shows rule details on selection", async () => {
    vi.spyOn(adminApi, "listEditableRules").mockResolvedValue([mockRule]);
    vi.spyOn(adminApi, "listLowConfidenceRules").mockResolvedValue([mockRule]);
    vi.spyOn(adminApi, "getPilotFeedbackReview").mockResolvedValue({
      period_days: 30,
      total_feedback: 0,
      average_rating: null,
      comprehension: { understood_yes: 0, understood_no: 0 },
      usefulness: { useful_yes: 0, useful_no: 0 },
      top_confusion_areas: [],
      summary: "No feedback received in this period.",
    });
    vi.spyOn(adminApi, "getRuleHistory").mockResolvedValue({
      rule_id: mockRule.rule_id,
      versions: [mockRule],
    });

    render(<RuleEditor />);

    await waitFor(() => {
      expect(screen.getByText("Rule Engine Editor")).toBeInTheDocument();
    });

    // Click the rule button in the Rules list (not the review queue entry).
    const ruleButton = screen.getByRole("button", {
      name: (name) => name.includes("cobra-election-60day") && name.includes("published"),
    });
    await userEvent.click(ruleButton);

    await waitFor(() => {
      expect(screen.getByText(/COBRA election rule/i)).toBeInTheDocument();
    });

    expect(screen.getByText(/Elect COBRA within 60 days/i)).toBeInTheDocument();
  });
});
