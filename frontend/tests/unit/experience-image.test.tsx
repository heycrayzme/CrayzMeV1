import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ExperienceImage } from "@/components/ui/experience-image";

describe("ExperienceImage fallback and optimization", () => {
  it("renders valid image with aspect wrapper, dimensions, and lazy loading by default", () => {
    render(
      <ExperienceImage
        src="/images/experiences/nature.svg"
        alt="Cubbon Park"
        categorySlug="nature"
        mediaType="ILLUSTRATION"
      />,
    );
    const img = screen.getByRole("img", { name: "Cubbon Park" }) as HTMLImageElement;
    expect(img.getAttribute("src")).toBe("/images/experiences/nature.svg");
    expect(img.getAttribute("loading")).toBe("lazy");
    expect(img.getAttribute("width")).toBe("800");
    expect(img.getAttribute("height")).toBe("450");
  });

  it("uses category illustration immediately when src is missing", () => {
    render(<ExperienceImage src={null} alt="Missing media" categorySlug="heritage" />);
    const img = screen.getByRole("img", { name: "Missing media" }) as HTMLImageElement;
    expect(img.getAttribute("src")).toBe("/images/experiences/heritage.svg");
  });

  it("switches to category fallback on error and stops after inline fallback (no retry loop)", () => {
    render(
      <ExperienceImage
        src="/media/experiences/cubbon-park/broken.png"
        alt="Broken photo"
        categorySlug="nature"
        priority
      />,
    );
    const img = screen.getByRole("img", { name: "Broken photo" }) as HTMLImageElement;
    expect(img.getAttribute("loading")).toBe("eager");
    expect(img.getAttribute("src")).toBe("/media/experiences/cubbon-park/broken.png");

    // First error -> switches once to branded category SVG
    fireEvent.error(img);
    expect(img.getAttribute("src")).toBe("/images/experiences/nature.svg");

    // Second error -> switches to inline branded card, never loops
    fireEvent.error(img);
    expect(screen.getByTestId("experience-image-wrapper").getAttribute("data-image-stage")).toBe(
      "inline",
    );
    expect(screen.getByText("Broken photo")).toBeInTheDocument();
  });
});
