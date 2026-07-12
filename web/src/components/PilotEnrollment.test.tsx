import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { PilotEnrollment } from "@/components/PilotEnrollment";
import * as pilotApi from "@/lib/pilot-api";

describe("PilotEnrollment", () => {
  it("loads config and submits enrollment after consent", async () => {
    const user = userEvent.setup();
    vi.spyOn(pilotApi, "getPilotConfig").mockResolvedValue({
      state_code: "OH",
      state_name: "Ohio",
      primary_life_event: "involuntary_job_loss",
      supported_languages: ["en", "es"],
      branding: {},
      navigator_contact: {},
      agency_integrations: {},
      consent_text: "Ohio pilot terms",
      enabled: true,
    });
    const enrollSpy = vi.spyOn(pilotApi, "enrollInPilot").mockResolvedValue({ enrolled: true });

    render(<PilotEnrollment stateCode="OH" userId="user-1" lang="en" />);

    await waitFor(() => {
      expect(screen.getByText(/Ohio FairNotice pilot/i)).toBeInTheDocument();
    });

    await user.click(screen.getByLabelText(/I have read and agree/i));
    await user.click(screen.getByRole("button", { name: /Enroll/i }));

    await waitFor(() => {
      expect(enrollSpy).toHaveBeenCalledWith(
        expect.objectContaining({ user_id: "user-1", consent_given: true })
      );
    });

    expect(screen.getByText(/You are enrolled/i)).toBeInTheDocument();
  });

  it("requires consent before enrolling", async () => {
    const user = userEvent.setup();
    vi.spyOn(pilotApi, "getPilotConfig").mockResolvedValue({
      state_code: "OH",
      state_name: "Ohio",
      primary_life_event: "involuntary_job_loss",
      supported_languages: ["en"],
      branding: {},
      navigator_contact: {},
      agency_integrations: {},
      enabled: true,
    });

    render(<PilotEnrollment stateCode="OH" userId="user-1" lang="en" />);

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Enroll/i })).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /Enroll/i }));

    expect(screen.getByText(/Please agree to the pilot terms/i)).toBeInTheDocument();
  });
});
