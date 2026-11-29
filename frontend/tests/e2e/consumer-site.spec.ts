import { expect, test } from "@playwright/test";

const VIEWPORTS = [
  { name: "mobile-360", width: 360, height: 800 },
  { name: "mobile-390", width: 390, height: 844 },
  { name: "tablet-768", width: 768, height: 1024 },
  { name: "desktop-1024", width: 1024, height: 768 },
  { name: "desktop-1440", width: 1440, height: 900 },
];

test.describe("CRAYZME Consumer Website", () => {
  test("renders landing page with Log in & Join CRAYZME and zero overflow", async ({ page }) => {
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
        await expect(page.getByRole("link", { name: "Log in" })).toBeVisible();
        await expect(page.getByRole("link", { name: "Join CRAYZME" })).toBeVisible();
        await page.screenshot({
          path: "docs/screenshots/home-desktop-1440.png",
          fullPage: true,
        });
      }
      if (vp.name === "mobile-390") {
        await page.screenshot({
          path: "docs/screenshots/home-mobile-390.png",
          fullPage: true,
        });
        await page.getByRole("button", { name: /open navigation menu/i }).click();
        await expect(page.getByRole("link", { name: "Log in" })).toBeVisible();
        await expect(page.getByRole("link", { name: "Join CRAYZME" })).toBeVisible();
        await page.screenshot({
          path: "docs/screenshots/mobile-nav-390.png",
          fullPage: false,
        });
      }
    }

    expect(consoleErrors).toEqual([]);
  });

  test("renders login, signup, onboarding welcome, and protected profile prompt", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    await page.goto("/login", { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { name: /welcome back, explorer\./i })).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/login-desktop-1440.png", fullPage: true });

    await page.goto("/signup", { waitUntil: "networkidle" });
    await expect(
      page.getByRole("heading", { name: /your next adventure starts here\./i }),
    ).toBeVisible();
    await page.screenshot({ path: "docs/screenshots/signup-desktop-1440.png", fullPage: true });

    await page.goto("/onboarding", { waitUntil: "networkidle" });
    await expect(
      page.getByRole("heading", { name: /let's discover your crayz\./i }),
    ).toBeVisible();
    await page.screenshot({
      path: "docs/screenshots/onboarding-welcome-1440.png",
      fullPage: true,
    });

    await page.goto("/profile", { waitUntil: "networkidle" });
    await expect(
      page.getByRole("heading", { name: /sign in to access your personal space/i }),
    ).toBeVisible();
  });

  test("navigates to Explore and renders honest empty state from live backend", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/explore", { waitUntil: "networkidle" });

    await expect(
      page.getByRole("heading", { name: /explore verified experiences/i }),
    ).toBeVisible();
    await expect(
      page.getByText(/verified bengaluru experiences are being reviewed/i),
    ).toBeVisible();
  });
});
