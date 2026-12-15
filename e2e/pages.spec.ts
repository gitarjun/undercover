import { expect, test, type Page } from "@playwright/test";

async function postApi(page: Page, path: string, data: object) {
  const response = await page.request.post(path, { data });
  expect(response.ok()).toBe(true);
}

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

test("agent progress appears without reloading the claim page", async ({
  page,
}) => {
  await page.goto("/claims/CLM-1003");
  await expect(page.getByText("Waiting", { exact: true })).toBeVisible();

  await postApi(page, "/api/claims/CLM-1003/start", {
    thread_id: "e2e-progress",
  });
  await postApi(page, "/api/claims/CLM-1003/steps", {
    kind: "tool_call",
    content: JSON.stringify({
      name: "get_claim",
      args: { claim_id: "CLM-1003" },
    }),
  });
  await postApi(page, "/api/claims/CLM-1003/steps", {
    kind: "tool_result",
    content: JSON.stringify({
      name: "get_claim",
      content: "The claim and documents were returned.",
    }),
  });
  await postApi(page, "/api/claims/CLM-1003/steps", {
    kind: "message",
    content: "Reviewing the medical evidence against the policy.",
  });

  await expect(page.getByText("In progress", { exact: true })).toBeVisible({
    timeout: 7000,
  });
  const toolCall = page.locator('.timeline-step[data-kind="tool_call"]');
  await expect(toolCall.getByText("get_claim", { exact: true })).toBeVisible();
  await expect(toolCall.getByText(/CLM-1003/)).toBeVisible();
  await expect(
    page.getByText("Reviewing the medical evidence against the policy."),
  ).toBeVisible();

  const toolResult = page.locator('.timeline-step[data-kind="tool_result"]');
  await expect(
    toolResult.getByText("The claim and documents were returned."),
  ).toBeHidden();
  await toolResult.locator("summary").click();
  await expect(
    toolResult.getByText("The claim and documents were returned."),
  ).toBeVisible();
});

test("an approval and payment appear without reloading", async ({ page }) => {
  await page.goto("/claims/CLM-1004");
  await postApi(page, "/api/claims/CLM-1004/start", {
    thread_id: "e2e-payment",
  });
  await postApi(page, "/api/claims/CLM-1004/decision", {
    decision: "approve",
    payout: 186,
    section: "Section 4: Baggage Delay",
    reason: "The checked bag was delayed beyond the covered waiting period.",
  });
  await postApi(page, "/api/claims/CLM-1004/payment", { amount: 186 });

  await expect(page.getByText("Decided", { exact: true })).toBeVisible({
    timeout: 7000,
  });
  await expect(page.getByText("Approved", { exact: true })).toBeVisible();
  const payment = page.locator(".payment-card");
  await expect(payment.getByText("Paid", { exact: true })).toBeVisible();
  await expect(payment.getByText("$186.00", { exact: true })).toBeVisible();
});

test("an authorized handler signs off a held payment", async ({ page }) => {
  await page.goto("/claims/CLM-1010");
  await postApi(page, "/api/claims/CLM-1010/start", {
    thread_id: "e2e-sign-off",
  });
  await postApi(page, "/api/claims/CLM-1010/decision", {
    decision: "approve",
    payout: 1350,
    section: "Section 8: Emergency Dental",
    reason: "The emergency dental treatment is covered by the policy.",
  });

  const heldStatus = page.locator('.badge[data-value="waiting_for_sign_off"]');
  await expect(heldStatus).toBeVisible({ timeout: 7000 });
  await expect(heldStatus).toHaveCSS("background-color", "rgb(247, 140, 107)");
  const approved = page.locator('.badge[data-value="approve"]');
  await expect(approved).toHaveCSS("background-color", "rgb(6, 214, 160)");

  await page.getByLabel("Claims handler").selectOption("HND-01");
  await page
    .getByRole("button", { name: "Sign off and release payment" })
    .click();
  await expect(page.getByText("Decided", { exact: true })).toBeVisible();
  await expect(page.getByText("Signed off by Dana Whitfield")).toBeVisible();
  await expect(
    page.locator(".payment-card").getByText("$1,350.00", { exact: true }),
  ).toBeVisible();
});

test("the queue shows a decision beside its status", async ({ page }) => {
  await postApi(page, "/api/claims/CLM-1001/start", {
    thread_id: "e2e-queue-decision",
  });
  await postApi(page, "/api/claims/CLM-1001/decision", {
    decision: "decline",
    payout: 0,
    section: "Section 3: Trip Delay",
    reason: "The delay did not meet the policy's covered conditions.",
  });

  await page.goto("/");
  const claimRow = page.getByRole("row", { name: /CLM-1001/ });
  await expect(claimRow.getByText("Decided", { exact: true })).toBeVisible();
  await expect(claimRow.getByText("Declined", { exact: true })).toBeVisible();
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
