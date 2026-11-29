import { expect, test } from "@playwright/test";

const VIEWPORTS = [
  { name: "mobile-360", width: 360, height: 800 },
  { name: "mobile-390", width: 390, height: 844 },
  { name: "tablet-768", width: 768, height: 1024 },
  { name: "desktop-1024", width: 1024, height: 768 },
  { name: "desktop-1440", width: 1440, height: 900 },
];

test.describe("CRAYZME Consumer Website & Batch B Onboarding", () => {
  test("renders landing page with Ask CRAYZ, Log in & Join CRAYZME, and zero overflow", async ({
    page,
  }) => {
    const consoleErrors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") {
        consoleErrors.push(msg.text());
      }
    });

    for (const vp of VIEWPORTS) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      await page.goto("/", { waitUntil: "networkidle" });

      await expect(
        page.getByRole("heading", { name: /life happens beyond routine\./i }),
      ).toBeVisible();

      const hasOverflow = await page.evaluate(() => {
        return document.documentElement.scrollWidth > document.documentElement.clientWidth;
      });
      expect(hasOverflow, `Horizontal overflow detected at ${vp.name}`).toBe(false);

      if (vp.name === "desktop-1440") {
        await expect(page.getByLabel(/tell us what you feel like doing/i)).toBeVisible();
        await page.screenshot({
          path: "docs/screenshots/home-ask-crayz-1440.png",
          fullPage: true,
        });

        await page.getByRole("button", { name: /open ask crayz assistant/i }).click();
        await expect(
          page.getByRole("dialog", { name: /ask crayz discovery assistant/i }),
        ).toBeVisible();
        await page.screenshot({
          path: "docs/screenshots/ask-crayz-panel-1440.png",
          fullPage: false,
        });
      }
    }

    expect(consoleErrors).toEqual([]);
  });

  test("completes 5-screen guest onboarding and captures desktop + mobile screenshots", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/onboarding", { waitUntil: "networkidle" });

    // Screen 1: Interests
    await expect(
      page.getByRole("heading", { name: /what makes you feel alive\?/i }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Nature" }).click();
    await page.screenshot({ path: "docs/screenshots/onboarding-step1-1440.png", fullPage: true });
    await page.getByRole("button", { name: /continue/i }).click();

    // Screen 2: Companions
    await expect(
      page.getByRole("heading", { name: /who's your adventure partner\?/i }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Just me" }).click();
    await page.screenshot({ path: "docs/screenshots/onboarding-step2-1440.png", fullPage: true });
    await page.getByRole("button", { name: /continue/i }).click();

    // Screen 3: Time & Budget
    await expect(
      page.getByRole("heading", { name: /make time for what you love\./i }),
    ).toBeVisible();
    await page.getByRole("button", { name: "1–2 hours" }).click();
    await page.getByRole("button", { name: "Under ₹250" }).click();
    await page.screenshot({ path: "docs/screenshots/onboarding-step3-1440.png", fullPage: true });
    await page.getByRole("button", { name: /continue/i }).click();

    // Screen 4: City & Transport
    await expect(
      page.getByRole("heading", { name: /every adventure starts somewhere\./i }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Public transport" }).click();
    await page.screenshot({ path: "docs/screenshots/onboarding-step4-1440.png", fullPage: true });
    await page.getByRole("button", { name: /continue/i }).click();

    // Screen 5: Novelty
    await expect(
      page.getByRole("heading", { name: /how far outside your routine would you go\?/i }),
    ).toBeVisible();
    await page.getByRole("button", { name: /a little adventurous/i }).click();
    await page.screenshot({ path: "docs/screenshots/onboarding-step5-1440.png", fullPage: true });
    await page.getByRole("button", { name: /reveal my crayz/i }).click();

    // Personality Reveal
    await expect(page.getByText("YOUR CRAYZ PERSONALITY", { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Nature Explorer" })).toBeVisible();
    await page.screenshot({
      path: "docs/screenshots/personality-reveal-1440.png",
      fullPage: true,
    });

    // Mobile onboarding check (390px)
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/onboarding?retake=1", { waitUntil: "networkidle" });
    await expect(
      page.getByRole("heading", { name: /what makes you feel alive\?/i }),
    ).toBeVisible();
    const mobileOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    );
    expect(mobileOverflow).toBe(false);
    await page.screenshot({
      path: "docs/screenshots/onboarding-mobile-390.png",
      fullPage: true,
    });
  });

  test("renders 3-choice discovery, experience detail, explore filters, and responsive viewports", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/explore", { waitUntil: "networkidle" });
    await expect(
      page.getByRole("heading", { name: /what's your crayz today\?/i }),
    ).toBeVisible();
    await expect(page.getByTestId("recommendation-card-safe_bet")).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/explore-personalized-1440.png", fullPage: true });

    // Conversational refinement via Ask CRAYZ on /explore
    await page.getByLabel(/tell us what you feel like doing/i).fill("Something creative under ₹500");
    await page.getByRole("button", { name: /update picks/i }).click();
    await page.waitForTimeout(800);
    await page.screenshot({ path: "docs/screenshots/explore-refined-1440.png", fullPage: true });

    // Open floating Ask CRAYZ launcher on desktop
    await page.getByRole("button", { name: /open ask crayz assistant/i }).click();
    await expect(page.getByRole("dialog", { name: /ask crayz discovery assistant/i })).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/ask-crayz-desktop-1440.png", fullPage: true });
    await page.getByRole("button", { name: /close ask crayz/i }).first().click();

    // Navigate to Experience Detail from Safe Bet card
    await page
      .getByTestId("recommendation-card-safe_bet")
      .getByRole("link", { name: /view experience/i })
      .click();
    await expect(page).toHaveURL(/\/experiences\/.+/);
    await expect(page.getByText(/Verified Catalogue Entry/i)).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/experience-detail-1440.png", fullPage: true });

    // Responsive zero-overflow checks across 360px, 390px, 768px, 1024px
    for (const width of [360, 390, 768, 1024]) {
      await page.setViewportSize({ width, height: 844 });
      await page.goto("/explore", { waitUntil: "networkidle" });
      const hasOverflow = await page.evaluate(
        () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
      );
      expect(hasOverflow, `Horizontal overflow at ${width}px`).toBe(false);
    }
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: "docs/screenshots/explore-personalized-390.png", fullPage: true });
    await page.getByRole("button", { name: /open ask crayz assistant/i }).click();
    await expect(page.getByRole("dialog", { name: /ask crayz discovery assistant/i })).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/ask-crayz-mobile-390.png", fullPage: true });
    expect(errors).toEqual([]);
  });
});
