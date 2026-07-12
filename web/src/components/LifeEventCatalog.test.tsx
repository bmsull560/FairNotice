import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { LIFE_EVENT_CATEGORIES } from "@/lib/life-events";

import { LifeEventCatalog } from "./LifeEventCatalog";

describe("LifeEventCatalog", () => {
  it("renders all categories and events", () => {
    render(
      <LifeEventCatalog
        lang="en"
        onSelect={vi.fn()}
      />
    );

    expect(screen.getByTestId("life-event-catalog")).toBeInTheDocument();
    expect(screen.getByText("Employment")).toBeInTheDocument();
    expect(screen.getByText("Family")).toBeInTheDocument();
    expect(screen.getByText("Health")).toBeInTheDocument();
    expect(screen.getByText("Housing")).toBeInTheDocument();
    expect(screen.getByText("Benefits")).toBeInTheDocument();

    expect(screen.getByText("I lost my job")).toBeInTheDocument();
    expect(screen.getByText("I've been diagnosed with a disability")).toBeInTheDocument();
  });

  it("selects a pilot event when clicked", async () => {
    const onSelect = vi.fn();
    const user = userEvent.setup();

    render(<LifeEventCatalog lang="en" onSelect={onSelect} />);

    const button = screen.getByRole("button", { name: /I lost my job/i });
    await user.click(button);
    expect(onSelect).toHaveBeenCalledWith("involuntary_job_loss");
  });

  it("disables non-pilot events", () => {
    render(<LifeEventCatalog lang="en" onSelect={vi.fn()} />);

    const phase3Button = screen.getByRole("button", {
      name: /I'm starting a business/i,
    });
    expect(phase3Button).toBeDisabled();
  });

  it("matches the exported category count", () => {
    render(<LifeEventCatalog lang="en" onSelect={vi.fn()} />);

    const totalEvents = LIFE_EVENT_CATEGORIES.reduce(
      (sum, category) => sum + category.events.length,
      0
    );
    expect(screen.getAllByRole("button")).toHaveLength(totalEvents);
  });
});
