import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { ReceiptView } from "@/components/ReceiptView";
import * as escalationApi from "@/lib/escalation-api";
import * as authApi from "@/lib/auth-api";
import type { Receipt } from "@/types";

const mockReceipt: Receipt = {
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
    separation_type: "involuntary",
    household_size: 3,
    monthly_income: 0,
    current_health_coverage: true,
    has_401k: false,
    language_preference: "en",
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

describe("ReceiptView", () => {
  it("renders receipt content", () => {
    render(<ReceiptView receipt={mockReceipt} lang="en" />);
    expect(screen.getByText(/Your Fair Notice Receipt/i)).toBeInTheDocument();
    expect(screen.getByText(/COBRA answer/i)).toBeInTheDocument();
  });

  it("submits an escalation after consent", async () => {
    const user = userEvent.setup();
    const createSpy = vi.spyOn(escalationApi, "createEscalation").mockResolvedValue({
      case_id: "esc-2026-001",
      category: "factual",
      priority: "normal",
      status: "open",
      created_at: "2026-07-10T12:00:00Z",
      sla_target: "2026-07-10T14:00:00Z",
      receipt_id: mockReceipt.receipt_id,
      reason: "Need to correct a fact",
      claimed_by: null,
      resolution: null,
    });

    render(<ReceiptView receipt={mockReceipt} lang="en" />);

    await user.click(screen.getByRole("button", { name: /Speak with a Navigator/i }));

    const reasonInput = screen.getByLabelText(/What do you need help with/i);
    await user.type(reasonInput, "Need to correct a fact");

    const consentCheckbox = screen.getByLabelText(
      /I consent to share my receipt and answers/i
    );
    await user.click(consentCheckbox);

    await user.click(screen.getByRole("button", { name: /Request navigator help/i }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith({
        receipt_id: mockReceipt.receipt_id,
        reason: "Need to correct a fact",
        user_consent: true,
      });
    });

    expect(screen.getByText(/Escalation submitted\. Case ID: esc-2026-001/i)).toBeInTheDocument();
  });

  it("shows an error if consent is missing", async () => {
    const user = userEvent.setup();
    render(<ReceiptView receipt={mockReceipt} lang="en" />);

    await user.click(screen.getByRole("button", { name: /Speak with a Navigator/i }));
    await user.click(screen.getByRole("button", { name: /Request navigator help/i }));

    expect(screen.getByText(/Consent is required/i)).toBeInTheDocument();
  });

  it("creates a share link when the share button is clicked", async () => {
    const user = userEvent.setup();
    const shareSpy = vi.spyOn(authApi, "shareReceipt").mockResolvedValue({
      share_token: "token-123",
      share_url: "http://localhost:8000/r/token-123?expires_at=2026-07-17T12:00:00Z",
      expires_at: "2026-07-17T12:00:00Z",
    });

    render(<ReceiptView receipt={mockReceipt} lang="en" />);

    await user.click(screen.getByRole("button", { name: /Share receipt/i }));

    await waitFor(() => {
      expect(shareSpy).toHaveBeenCalledWith(mockReceipt.receipt_id);
    });

    expect(screen.getByDisplayValue("http://localhost:8000/r/token-123?expires_at=2026-07-17T12:00:00Z")).toBeInTheDocument();
    expect(screen.getByText(/Share link created/i)).toBeInTheDocument();
  });
});
