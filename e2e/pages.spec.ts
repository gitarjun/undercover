import { expect, test } from "@playwright/test";

test("the queue links to a complete claim and the instructions", async ({
  page,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Claims queue" }),
  ).toBeVisible();
  await expect(page.getByRole("row")).toHaveCount(26);
  const statusCounts = page.getByRole("region", {
    name: "Queue status counts",
  });
  await expect(
    statusCounts.getByText("Waiting", { exact: true }),
  ).toBeVisible();
  await expect(statusCounts.getByText("25", { exact: true })).toBeVisible();

  await page.getByRole("link", { name: "CLM-1001" }).click();
  await expect(page).toHaveURL(/\/claims\/CLM-1001$/);
  await expect(page.getByText(/My flight home from Rome/)).toBeVisible();

  await page.getByRole("link", { name: "Instructions" }).click();
  await expect(page).toHaveURL(/\/instructions$/);
  await expect(page.getByText("UnderCover Agent instructions")).toBeVisible();
  await expect(page.getByRole("textbox")).toHaveCount(0);
  await expect(page.getByRole("button")).toHaveCount(0);
});

test("the claim page shows all business records", async ({ page }) => {
  await page.goto("/claims/CLM-1002");
  await expect(page.getByText(/I flew from Milwaukee to Prague/)).toBeVisible();
  await expect(page.locator(".subtle-card")).toHaveCount(6);
  await expect(page.locator(".document")).toHaveCount(3);
  await expect(
    page
      .getByRole("heading", { name: "Claimed items" })
      .locator("..")
      .getByText("$1,150.00", { exact: true }),
  ).toBeVisible();
  await expect(page.getByRole("heading", { name: "Policy" })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Earlier claims" }),
  ).toBeVisible();
});

test("a missing claim has a clear empty state", async ({ page }) => {
  await page.goto("/claims/CLM-9999");
  await expect(
    page.getByRole("heading", { name: "Claim not found" }),
  ).toBeVisible();
});

test("the brand supports light and dark mode", async ({ page }) => {
  await page.goto("/");
  const light = await page.locator("body").evaluate((element) => ({
    background: getComputedStyle(element).backgroundColor,
    font: getComputedStyle(element).fontFamily,
  }));
  expect(light.background).toBe("rgb(240, 244, 245)");
  expect(light.font).toContain("Instrument Sans");
  await expect(page.locator(".mono").first()).toHaveCSS(
    "font-family",
    /JetBrains Mono/,
  );

  await page.emulateMedia({ colorScheme: "dark" });
  await expect(page.locator("body")).toHaveCSS(
    "background-color",
    "rgb(4, 35, 46)",
  );
});

test("the dashboard pages have no console errors", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("pageerror", (error) => {
    errors.push(error.message);
  });

  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Claims queue" }),
  ).toBeVisible();
  await page.goto("/claims/CLM-1002");
  await expect(page.getByRole("heading", { name: "Tom Becker" })).toBeVisible();
  await page.goto("/instructions");
  await expect(
    page.getByRole("heading", { name: "Instructions" }),
  ).toBeVisible();

  expect(errors).toEqual([]);
});
