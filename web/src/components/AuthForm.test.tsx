import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { AuthForm } from "@/components/AuthForm";
import * as authApi from "@/lib/auth-api";

describe("AuthForm", () => {
  it("submits login credentials and calls onAuthenticated", async () => {
    const user = userEvent.setup();
    const onAuthenticated = vi.fn();

    vi.spyOn(authApi, "login").mockResolvedValue({
      session_token: "session-123",
      user: {
        user_id: "user-123",
        email: "test@example.com",
        state_id_verified: false,
        created_at: "2026-07-10T12:00:00Z",
        privacy_settings: {
          language_preference: "en",
          email_notifications: true,
          sms_notifications: false,
          share_expiry_days: 7,
        },
      },
    });
    vi.spyOn(authApi, "getCurrentUser").mockResolvedValue({
      user_id: "user-123",
      email: "test@example.com",
      state_id_verified: false,
      created_at: "2026-07-10T12:00:00Z",
      privacy_settings: {
        language_preference: "en",
        email_notifications: true,
        sms_notifications: false,
        share_expiry_days: 7,
      },
    });

    render(<AuthForm onAuthenticated={onAuthenticated} />);

    await user.type(screen.getByLabelText(/Email/i), "test@example.com");
    await user.type(screen.getByLabelText(/Password/i), "password123");
    await user.click(screen.getByRole("button", { name: /Sign in/i }));

    await waitFor(() => {
      expect(onAuthenticated).toHaveBeenCalledWith(
        expect.objectContaining({ email: "test@example.com" })
      );
    });
  });

  it("switches to registration mode and creates an account", async () => {
    const user = userEvent.setup();
    const onAuthenticated = vi.fn();

    vi.spyOn(authApi, "register").mockResolvedValue({
      session_token: "session-456",
      user: {
        user_id: "user-456",
        email: "new@example.com",
        state_id_verified: false,
        created_at: "2026-07-10T12:00:00Z",
        privacy_settings: {
          language_preference: "en",
          email_notifications: true,
          sms_notifications: false,
          share_expiry_days: 7,
        },
      },
    });
    vi.spyOn(authApi, "login").mockResolvedValue({
      session_token: "session-456",
      user: {
        user_id: "user-456",
        email: "new@example.com",
        state_id_verified: false,
        created_at: "2026-07-10T12:00:00Z",
        privacy_settings: {
          language_preference: "en",
          email_notifications: true,
          sms_notifications: false,
          share_expiry_days: 7,
        },
      },
    });
    vi.spyOn(authApi, "getCurrentUser").mockResolvedValue({
      user_id: "user-456",
      email: "new@example.com",
      state_id_verified: false,
      created_at: "2026-07-10T12:00:00Z",
      privacy_settings: {
        language_preference: "en",
        email_notifications: true,
        sms_notifications: false,
        share_expiry_days: 7,
      },
    });

    render(<AuthForm onAuthenticated={onAuthenticated} />);

    await user.click(screen.getByRole("button", { name: /Create one/i }));

    await user.type(screen.getByLabelText(/Email/i), "new@example.com");
    await user.type(screen.getByLabelText(/Password/i), "password456");
    await user.click(screen.getByRole("button", { name: /Create account/i }));

    await waitFor(() => {
      expect(onAuthenticated).toHaveBeenCalledWith(
        expect.objectContaining({ email: "new@example.com" })
      );
    });
  });

  it("displays an error when authentication fails", async () => {
    const user = userEvent.setup();
    vi.spyOn(authApi, "login").mockRejectedValue(new Error("Invalid credentials"));

    render(<AuthForm onAuthenticated={vi.fn()} />);

    await user.type(screen.getByLabelText(/Email/i), "bad@example.com");
    await user.type(screen.getByLabelText(/Password/i), "wrong");
    await user.click(screen.getByRole("button", { name: /Sign in/i }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Invalid credentials");
    });
  });
});
