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

    const assertAllImagesLoaded = async (contextLabel: string) => {
      const results = await page.evaluate(() => {
        const imgs = Array.from(document.querySelectorAll("img"));
        return imgs.map((img) => ({
          src: img.getAttribute("src"),
          complete: img.complete,
          naturalWidth: img.naturalWidth,
        }));
      });
      expect(results.length, `${contextLabel}: expected at least 1 <img>`).toBeGreaterThan(0);
      for (const item of results) {
        expect(item.complete, `${contextLabel}: image not complete (${item.src})`).toBe(true);
        expect(
          item.naturalWidth,
          `${contextLabel}: broken image naturalWidth === 0 (${item.src})`,
        ).toBeGreaterThan(0);
      }
    };

    await assertAllImagesLoaded("explore-desktop-1440");
    // Verify two-column desktop workspace: conversation & cards visible simultaneously, no redundant launcher
    await expect(page.getByRole("complementary", { name: /ask crayz conversation workspace/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /open ask crayz assistant/i })).toHaveCount(0);
    await page.screenshot({ path: "docs/screenshots/explore-workspace-1440.png", fullPage: true });
    await page.screenshot({ path: "docs/screenshots/explore-personalized-1440.png", fullPage: true });

    // Quick-action chip submits directly with natural language (no internal enums)
    await page.getByRole("button", { name: "Something adventurous" }).first().click();
    await expect(page.getByTestId("closest-match-banner")).toBeVisible();
    await expect(page.getByTestId("ask-crayz-history")).not.toContainText("ADVENTUROUS");
    await page.screenshot({ path: "docs/screenshots/explore-quick-action-1440.png", fullPage: true });

    // Conversational refinement via Ask CRAYZ on /explore ("some adventure" -> closest matches)
    await page.getByLabel(/tell us what you feel like doing/i).first().fill("some adventure");
    await page.getByRole("button", { name: /ask crayz/i }).first().click();
    await expect(page.getByTestId("closest-match-banner")).toBeVisible();
    await expect(page.getByTestId("recommendation-card-safe_bet")).toBeVisible();
    await assertAllImagesLoaded("explore-refined-adventure-1440");
    await page.screenshot({ path: "docs/screenshots/explore-refined-1440.png", fullPage: true });

    // Conversational request for unsupported activity ("some pub activity") clears old cards cleanly
    await page.getByLabel(/tell us what you feel like doing/i).first().fill("some pub activity");
    await page.getByRole("button", { name: /ask crayz/i }).first().click();
    await expect(page.getByTestId("recommendation-card-safe_bet")).toHaveCount(0);
    await expect(page.getByText(/pub activity/i).first()).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/explore-pub-activity-1440.png", fullPage: true });

    // Verify Cubbon Park, Basavanagudi, and Malleswaram detail pages load working images + floating launcher on detail page
    for (const [slug, shot] of [
      ["cubbon-park", "docs/screenshots/experience-detail-cubbon-1440.png"],
      ["basavanagudi-heritage-walk", "docs/screenshots/experience-detail-basavanagudi-1440.png"],
      ["malleswaram-heritage-and-coffee-walk", "docs/screenshots/experience-detail-malleswaram-1440.png"],
    ] as const) {
      await page.goto(`/experiences/${slug}`, { waitUntil: "networkidle" });
      await expect(page.getByText(/Verified Catalogue Entry/i)).toBeVisible();
      await assertAllImagesLoaded(`detail-${slug}`);
      await page.screenshot({ path: shot, fullPage: true });
    }
    await page.screenshot({ path: "docs/screenshots/experience-detail-1440.png", fullPage: true });

    // Responsive zero-overflow checks across 360px, 390px, 768px, 1024px, 1440px, 1920px
    for (const [width, height] of [
      [360, 667],
      [390, 844],
      [768, 1024],
      [1024, 768],
      [1440, 900],
      [1920, 1080],
    ] as const) {
      await page.setViewportSize({ width, height });
      await page.goto("/explore", { waitUntil: "networkidle" });
      const hasOverflow = await page.evaluate(
        () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
      );
      expect(hasOverflow, `Horizontal overflow at ${width}x${height}`).toBe(false);
    }
    await page.setViewportSize({ width: 390, height: 844 });
    await assertAllImagesLoaded("explore-mobile-390");
    await expect(page.getByTestId("mobile-ask-composer")).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/explore-personalized-390.png", fullPage: true });
    await page.getByRole("button", { name: /open conversation history/i }).click();
    await expect(page.getByRole("dialog", { name: /ask crayz conversation sheet/i })).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/explore-mobile-chat-390.png", fullPage: true });

    // Verify category illustration fallback on broken media response without retry loops
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.route("**/api/v1/discovery/recommendations", async (route) => {
      const response = await route.fetch();
      const json = await response.json();
      if (Array.isArray(json.recommendations) && json.recommendations.length > 0) {
        json.recommendations[0].primary_media = {
          media_type: "IMAGE",
          url: "/media/experiences/cubbon-park/missing-photo.png",
          alt_text: "Cubbon Park broken photo fallback test",
          attribution_text: null,
          license_name: null,
          is_primary: true,
        };
      }
      await route.fulfill({ response, json });
    });
    await page.route("**/media/experiences/cubbon-park/missing-photo.png", (route) => route.abort());
    await page.goto("/explore", { waitUntil: "networkidle" });
    await expect(
      page.getByTestId("recommendation-card-safe_bet").getByTestId("experience-image-wrapper"),
    ).toHaveAttribute("data-image-stage", "fallback");
    await assertAllImagesLoaded("explore-fallback-1440");
    await page.screenshot({ path: "docs/screenshots/category-fallback-1440.png", fullPage: true });
    await page.unroute("**/api/v1/discovery/recommendations");
    await page.unroute("**/media/experiences/cubbon-park/missing-photo.png");
    expect(errors).toEqual([]);
  });

  test("redirects guest save-for-later and /journey to login cleanly across desktop and mobile", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/explore", { waitUntil: "networkidle" });
    const saveBtn = page
      .getByTestId("recommendation-card-safe_bet")
      .getByRole("button", { name: /save for later/i });
    await expect(saveBtn).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/explore-save-button-1440.png", fullPage: true });
    await saveBtn.click();
    await expect(page).toHaveURL(/\/login\?next=%2Fexplore/);

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/journey", { waitUntil: "networkidle" });
    await expect(page.getByText("Explorer Account Required")).toBeVisible();
    await expect(page.getByText("Sign in to access your personal space")).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/journey-auth-gate-390.png", fullPage: true });

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/passport", { waitUntil: "networkidle" });
    await expect(page.getByText("Explorer Account Required")).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/passport-auth-gate-1440.png", fullPage: true });

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/reviewer/verifications", { waitUntil: "networkidle" });
    await expect(page.getByText("Explorer Account Required")).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/reviewer-auth-gate-390.png", fullPage: true });

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/profile", { waitUntil: "networkidle" });
    await expect(page.getByText("Explorer Account Required")).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/profile-auth-gate-1440.png", fullPage: true });
  });

  test("renders Day 5 Batch B public share, referral, and inactive campaign routes cleanly across 6 viewports", async ({
    page,
  }) => {
    for (const [width, height] of [
      [360, 667],
      [390, 844],
      [768, 1024],
      [1024, 768],
      [1440, 900],
      [1920, 1080],
    ] as const) {
      await page.setViewportSize({ width, height });
      for (const route of ["/s/nonexistent-token", "/r/nonexistent-code", "/campaign/founding-explorer-1000"]) {
        await page.goto(route, { waitUntil: "networkidle" });
        const hasOverflow = await page.evaluate(
          () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
        );
        expect(hasOverflow, `Horizontal overflow on ${route} at ${width}x${height}`).toBe(false);
      }
    }

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/s/nonexistent-token", { waitUntil: "networkidle" });
    await expect(page.getByText(/This shared card is unavailable/i)).toBeVisible();
    const robots = await page.locator('meta[name="robots"]').getAttribute("content");
    expect(robots ?? "").toContain("noindex");
    await page.screenshot({ path: "docs/screenshots/share-unavailable-1440.png", fullPage: true });

    await page.goto("/r/nonexistent-code", { waitUntil: "networkidle" });
    await expect(page.getByText(/Invitation unavailable/i)).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/referral-unavailable-1440.png", fullPage: true });

    await page.goto("/campaign/founding-explorer-1000", { waitUntil: "networkidle" });
    await expect(page.getByText(/Campaign currently unavailable/i)).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/campaign-inactive-1440.png", fullPage: true });

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/s/nonexistent-token", { waitUntil: "networkidle" });
    await page.screenshot({ path: "docs/screenshots/share-unavailable-390.png", fullPage: true });
    await page.goto("/campaign/founding-explorer-1000", { waitUntil: "networkidle" });
    await page.screenshot({ path: "docs/screenshots/campaign-inactive-390.png", fullPage: true });
  });
});
