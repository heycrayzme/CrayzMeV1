import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";

vi.mock("next/navigation", () => ({
  usePathname: () => "/explore",
}));

describe("Navigation and Footer", () => {
  it("toggles mobile navigation drawer accessibly", () => {
    render(<Navbar />);

    const menuButton = screen.getByRole("button", { name: /open navigation menu/i });
    expect(menuButton).toHaveAttribute("aria-expanded", "false");

    fireEvent.click(menuButton);
    expect(menuButton).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("navigation", { name: /mobile navigation/i })).toBeInTheDocument();
  });

  it("renders CRAYZME brand taglines and draft legal links in footer", () => {
    render(<Footer />);

    expect(screen.getByText("Follow what you love.")).toBeInTheDocument();
    expect(screen.getByText(/experiences beyond routine/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /privacy policy \(draft\)/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /terms of use \(draft\)/i })).toBeInTheDocument();
  });
});
