import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { Wizard } from "@/components/Wizard";
import * as api from "@/lib/api";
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
    has_401k: true,
    language_preference: "es",
  },
  elements: {
    answer: "COBRA answer",
    next_actions: [
      {
        description: "Elect COBRA",
        deadline: "2026-08-14T00:00:00",
        where: "Employer",
        resource_url: null,
      },
    ],
    consequences: [
      {
        description: "You forfeit coverage",
        severity: "critical",
      },
    ],
    sources: [{ citation: "29 U.S.C. § 1162" }],
    authority_status: "binding_statute",
    reliance_status: {
      protected: true,
      remedies: ["penalty_protection"],
      conditions: ["good_faith_disclosure"],
      explanation: "You may rely on this answer.",
    },
    human_escalation: { available: true, route: "live_chat" },
    challenge_route: { method: "online_form", deadline: "30_days" },
    expiration: "2026-12-31T23:59:59Z",
    change_notification: true,
  },
};

const mockHireReceipt: Receipt = {
  ...mockReceipt,
  life_event: "hiring_first_employee",
  jurisdiction: "TX",
  facts_assumed: {
    ...mockReceipt.facts_assumed,
    jurisdiction: "TX",
    life_event: "hiring_first_employee",
  },
  elements: {
    ...mockReceipt.elements,
    answer: "EIN and I-9 answer",
  },
};

async function selectJobLoss(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole("radio", { name: /I lost my job|Perdí mi trabajo/i }));
  await user.click(screen.getByRole("button", { name: /Next|Siguiente/i }));
}

async function selectFirstHire(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole("radio", { name: /hiring my first employee|Voy a contratar/i }));
  await user.click(screen.getByRole("button", { name: /Next|Siguiente/i }));
}

describe("Wizard", () => {
  it("renders the language step by default", () => {
    render(<Wizard onViewDashboard={() => {}} />);
    expect(screen.getByText("FairNotice")).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: /English/i })).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: /Español/i })).toBeInTheDocument();
  });

  it("supports Spanish language selection", async () => {
    const user = userEvent.setup();
    render(<Wizard onViewDashboard={() => {}} />);

    await user.click(screen.getByRole("radio", { name: /Español/i }));
    await user.click(screen.getByRole("button", { name: /Siguiente/i }));
    await selectJobLoss(user);

    expect(screen.getByText(/¿En qué estado trabaja?/i)).toBeInTheDocument();
  });

  it("blocks unsupported states with adaptive validation", async () => {
    const user = userEvent.setup();
    render(<Wizard onViewDashboard={() => {}} />);

    await user.click(screen.getByRole("button", { name: /Next/i }));
    await selectJobLoss(user);
    const stateInput = screen.getByLabelText(/What state do you work in/i);
    await user.clear(stateInput);
    await user.type(stateInput, "CA");
    await user.click(screen.getByRole("button", { name: /Next/i }));

    expect(screen.getByText(/currently supports Ohio, Texas, and Florida/i)).toBeInTheDocument();
  });

  it("navigates through all steps and submits a job-loss receipt", async () => {
    const user = userEvent.setup();
    const submitSpy = vi.spyOn(api, "submitAnswers").mockResolvedValue(mockReceipt);

    render(<Wizard onViewDashboard={() => {}} />);

    // Language step
    await user.click(screen.getByRole("button", { name: /Next/i }));

    // Life event step
    await selectJobLoss(user);

    // State step
    const stateInput = screen.getByLabelText(/What state do you work in/i);
    await user.clear(stateInput);
    await user.type(stateInput, "OH");
    await user.click(screen.getByRole("button", { name: /Next/i }));

    // Separation step
    const dateInput = screen.getByLabelText(/When did your employment end/i);
    await user.type(dateInput, "2026-06-15");

    const employerInput = screen.getByLabelText(/How many employees does your employer have/i);
    await user.clear(employerInput);
    await user.type(employerInput, "450");

    await user.click(screen.getByRole("button", { name: /Next/i }));

    // Household step
    const householdInput = screen.getByLabelText(/How many people are in your household/i);
    await user.clear(householdInput);
    await user.type(householdInput, "3");
    await user.click(screen.getByRole("button", { name: /Next/i }));

    // Review step
    expect(screen.getByText(/Please review your answers/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Get your Fair Notice Receipt/i }));

    await waitFor(() => {
      expect(submitSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          jurisdiction: "OH",
          life_event: "involuntary_job_loss",
          employer_size: 450,
          household_size: 3,
          separation_date: "2026-06-15",
        })
      );
    });

    expect(screen.getByText(/Your Fair Notice Receipt/i)).toBeInTheDocument();
    expect(screen.getByText(/COBRA answer/i)).toBeInTheDocument();
  });

  it("navigates through all steps and submits a first-hire receipt", async () => {
    const user = userEvent.setup();
    const submitSpy = vi.spyOn(api, "submitAnswers").mockResolvedValue(mockHireReceipt);

    render(<Wizard onViewDashboard={() => {}} />);

    // Language step
    await user.click(screen.getByRole("button", { name: /Next/i }));

    // Life event step
    await selectFirstHire(user);

    // State step
    const stateInput = screen.getByLabelText(/What state is your business in/i);
    await user.clear(stateInput);
    await user.type(stateInput, "TX");
    await user.click(screen.getByRole("button", { name: /Next/i }));

    // Hire step
    const dateInput = screen.getByLabelText(/employee's start date/i);
    await user.type(dateInput, "2026-06-01");

    const employerInput = screen.getByLabelText(/How many employees does your business currently have/i);
    await user.clear(employerInput);
    await user.type(employerInput, "1");

    await user.click(screen.getByRole("button", { name: /Next/i }));

    // Review step
    expect(screen.getByText(/Please review your answers/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Get your Fair Notice Receipt/i }));

    await waitFor(() => {
      expect(submitSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          jurisdiction: "TX",
          life_event: "hiring_first_employee",
          employer_size: 1,
          separation_date: "2026-06-01",
        })
      );
    });

    expect(screen.getByText(/Your Fair Notice Receipt/i)).toBeInTheDocument();
    expect(screen.getByText(/EIN and I-9 answer/i)).toBeInTheDocument();
  });

  it("validates required separation fields", async () => {
    const user = userEvent.setup();
    render(<Wizard onViewDashboard={() => {}} />);

    await user.click(screen.getByRole("button", { name: /Next/i }));
    await selectJobLoss(user);

    const stateInput = screen.getByLabelText(/What state do you work in/i);
    await user.clear(stateInput);
    await user.type(stateInput, "OH");
    await user.click(screen.getByRole("button", { name: /Next/i }));

    await user.click(screen.getByRole("button", { name: /Next/i }));

    expect(screen.getByText(/required/i)).toBeInTheDocument();
  });
});
