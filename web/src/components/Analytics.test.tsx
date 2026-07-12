import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { AnalyticsDashboard } from "@/components/AnalyticsDashboard";
import { FeedbackWidget } from "@/components/FeedbackWidget";
import * as analyticsApi from "@/lib/analytics-api";

const mockMetrics = {
  period: { start: "2026-07-01T00:00:00Z", end: "2026-07-10T00:00:00Z" },
  filters: { jurisdiction: null, life_event: null, dimension: null },
  summary: {
    total_receipts: 10,
    total_escalations: 2,
    total_feedback_submissions: 4,
    escalation_rate: 0.2,
    average_rating: 4.5,
  },
  most_asked: [
    { jurisdiction: "OH", life_event: "involuntary_job_loss", count: 8 },
    { jurisdiction: "TX", life_event: "first_hire", count: 2 },
  ],
  escalation_categories: { factual: 1, legal: 1 },
  confusion_patterns: { deadlines: 2, general: 1 },
  feedback_indicators: {
    found_receipt_useful_yes: 4,
    found_receipt_useful_no: 0,
    understood_next_steps_yes: 3,
    understood_next_steps_no: 1,
  },
  equity_disaggregation: {},
};

const mockReport = {
  report_type: "pilot_evaluation",
  pilot_id: "pilot-phase-1",
  generated_at: "2026-07-10T00:00:00Z",
  scope: {
    participating_jurisdictions: ["OH"],
    life_events_covered: ["involuntary_job_loss"],
  },
  outcome_metrics: {
    user_comprehension_score: { value: 0.8, target: ">80%", source: "post_receipt_feedback" },
  },
  process_metrics: {
    total_receipts: 10,
    total_escalations: 2,
    escalation_rate: 0.2,
    average_rating: 4.5,
    most_asked: mockMetrics.most_asked,
    confusion_patterns: mockMetrics.confusion_patterns,
  },
  equity_analysis: {},
  recommendations: ["Review confusion patterns"],
};

describe("FeedbackWidget", () => {
  it("submits feedback with a rating", async () => {
    const user = userEvent.setup();
    const submitSpy = vi.spyOn(analyticsApi, "submitFeedback").mockResolvedValue({ feedback_id: "fb-1" });
    const onSubmitted = vi.fn();

    render(<FeedbackWidget receiptId="fnr-123" lang="en" onSubmitted={onSubmitted} />);

    await user.click(screen.getByRole("button", { name: "4" }));
    await user.click(screen.getByText(/Send feedback/i));

    await waitFor(() => {
      expect(submitSpy).toHaveBeenCalledWith(
        expect.objectContaining({ receipt_id: "fnr-123", rating: 4 })
      );
    });

    expect(onSubmitted).toHaveBeenCalled();
    expect(screen.getByText(/Thank you for your feedback/i)).toBeInTheDocument();
  });

  it("requires a rating before submitting", async () => {
    const user = userEvent.setup();
    vi.spyOn(analyticsApi, "submitFeedback").mockResolvedValue({ feedback_id: "fb-1" });

    render(<FeedbackWidget receiptId="fnr-123" lang="en" />);
    await user.click(screen.getByText(/Send feedback/i));

    expect(screen.getByText(/Please select a rating/i)).toBeInTheDocument();
  });
});

describe("AnalyticsDashboard", () => {
  it("renders metrics from the API", async () => {
    vi.spyOn(analyticsApi, "getMetrics").mockResolvedValue(mockMetrics);
    vi.spyOn(analyticsApi, "getEvaluationReport").mockResolvedValue(mockReport);

    render(<AnalyticsDashboard lang="en" />);

    await waitFor(() => {
      expect(screen.getByText(/Analytics Dashboard/i)).toBeInTheDocument();
    });

    expect(screen.getByText("20.0%")).toBeInTheDocument();
    expect(screen.getByText("4.5")).toBeInTheDocument();
    expect(screen.getByText(/OH — involuntary_job_loss/i)).toBeInTheDocument();
  });

  it("shows a message when no data exists", async () => {
    vi.spyOn(analyticsApi, "getMetrics").mockResolvedValue({
      ...mockMetrics,
      summary: { ...mockMetrics.summary, total_receipts: 0 },
    });
    vi.spyOn(analyticsApi, "getEvaluationReport").mockResolvedValue(mockReport);

    render(<AnalyticsDashboard lang="en" />);

    await waitFor(() => {
      expect(screen.getByText(/No analytics data yet/i)).toBeInTheDocument();
    });
  });
});
