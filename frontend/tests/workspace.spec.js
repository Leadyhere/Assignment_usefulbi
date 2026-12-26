import { test, expect } from "@playwright/test";
import { existsSync } from "node:fs";
if (existsSync("../.env")) process.loadEnvFile("../.env");

test("engineer investigation, independent approval, responsive real-data screens", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  async function login(username, key) {
    await page.getByLabel("Username", { exact: true }).fill(username);
    await page.getByLabel("Password", { exact: true }).fill(process.env[key]);
    await page.getByRole("button", { name: "Sign in to workspace" }).click();
    await expect(
      page.getByRole("heading", { name: "Know where you stand." }),
    ).toBeVisible();
    await expect(
      page.getByRole("img", { name: "Daily compliance percentages" }),
    ).toBeVisible();
  }
  await page.goto("/");
  await page.screenshot({
    path: "test-results/login-1280.png",
    fullPage: true,
  });
  await login("engineer", "ENGINEER_PASSWORD");
  await expect(page.locator(".bar")).toHaveCount(30);
  await page.getByLabel("Snapshot date", { exact: true }).selectOption("2026-11-23");
  await expect(page.locator(".date-stat")).toHaveText("2026-11-23");
  await expect(page.getByText("2026-11-23 snapshot, grouped for accountability")).toBeVisible();
  await page.getByLabel("Snapshot date", { exact: true }).selectOption("");
  await expect(page.locator(".date-stat")).toHaveText("2026-11-30");
  await page.screenshot({
    path: "test-results/dashboard-1280.png",
    fullPage: true,
  });
  await page.setViewportSize({ width: 375, height: 812 });
  await expect
    .poll(() =>
      page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    )
    .toBe(true);
  await page.screenshot({
    path: "test-results/dashboard-375.png",
    fullPage: true,
  });
  await page.getByRole("link", { name: "Violations", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Violation explorer", exact: true }),
  ).toBeVisible();
  await page.getByLabel("Rules", { exact: true }).selectOption("OWNER_REQUIRED");
  await expect(page.locator("tbody tr").first()).toContainText("OWNER_REQUIRED");
  await page.locator("tbody tr").first().getByRole("button", { name: "Review" }).click();
  await expect(page.getByText("Owner suggestion:")).toBeVisible();
  await expect(page.getByRole("button", { name: "Copy suggested owner to form" })).toBeVisible();
  await page.getByRole("button", { name: "Copy suggested owner to form" }).click();
  await expect(page.getByLabel("Confirmed owner tag value")).toHaveValue(/^demo-owner-/);
  await page.getByRole("button", { name: "Submit for human review" }).click();
  await expect(page.getByRole("alert")).toContainText("Confirm that you verified");
  await page.getByLabel("I verified this owner's identity before proposing a fix").check();
  await expect(page.getByRole("alert")).toContainText("Confirm that you verified");
  await page.getByLabel("Confirmed owner tag value").fill("");
  await page.getByRole("button", { name: "Investigate with local agent" }).click();
  await expect(page.getByRole("alert")).toContainText("verified owner tag value");
  await page.getByRole("button", { name: "Close review" }).click();
  const filteredResponse = page.waitForResponse((response) => {
    const url = new URL(response.url());
    return (
      url.pathname === "/api/violations" &&
      url.searchParams.get("rule") === "BUCKET_ENCRYPTION" &&
      response.request().method() === "GET"
    );
  });
  await page
    .getByLabel("Rules", { exact: true })
    .selectOption("BUCKET_ENCRYPTION");
  const filtered = await filteredResponse;
  expect(filtered.status()).toBe(200);
  const rows = (await filtered.json()).items;
  expect(rows.length).toBeGreaterThan(0);
  expect(rows.every((row) => row.rule_code === "BUCKET_ENCRYPTION")).toBe(true);
  await expect(page.getByLabel("Rules", { exact: true })).toHaveValue(
    "BUCKET_ENCRYPTION",
  );
  await expect(page.locator("tbody tr").first()).toContainText(
    "Bucket encryption",
  );
  await expect(page.getByLabel("Dates", { exact: true }).locator("option:checked"))
    .toHaveText("Latest snapshot");
  await page.getByLabel("Search resource").fill("no-such-synthetic-resource");
  await expect(page.getByText("No violations match your filters.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Next", exact: true })).toBeDisabled();
  await page.getByLabel("Search resource").fill("");
  await expect(page.locator("tbody tr").first()).toContainText("Bucket encryption");
  await page.screenshot({
    path: "test-results/violations-375.png",
    fullPage: true,
  });
  await page
    .locator("tbody tr")
    .first()
    .getByRole("button", { name: "Review", exact: true })
    .click();
  await page.getByLabel("Request type").selectOption("EXCEPTION");
  await page.getByRole("button", { name: "Investigate with local agent" }).click();
  await expect(page.getByRole("alert")).toHaveText(
    "A temporary exception needs a responsible owner, compensating controls, and a reason.",
  );
  await page.getByLabel("Request type").selectOption("FIX");
  await page
    .getByLabel("Reason / review notes")
    .fill("Browser smoke test: synthetic encryption simulation.");
  await page.getByRole("button", { name: "Submit for human review" }).click();
  const saved = page.getByRole("heading", { name: /Proposal #\d+ submitted/ });
  await expect(saved).toBeVisible();
  const id = (await saved.textContent()).match(/#(\d+)/)[1];
  await page.getByRole("button", { name: "Close review" }).click();
  await page.locator("tbody tr").first().getByRole("button", { name: "Review", exact: true }).click();
  await page.getByLabel("Request type").selectOption("EXCEPTION");
  await page.getByLabel("Responsible owner").fill("demo-owner-001");
  await page.getByLabel("Compensating controls").fill("Review daily until corrected");
  await page.getByLabel("Duration in days").fill("3");
  await page.getByLabel("Reason / review notes").fill("Short browser test exception");
  await page.getByRole("button", { name: "Submit for human review" }).click();
  const exceptionSaved = page.getByRole("heading", { name: /Proposal #\d+ submitted/ });
  await expect(exceptionSaved).toBeVisible();
  const exceptionId = (await exceptionSaved.textContent()).match(/#(\d+)/)[1];
  await page.getByRole("button", { name: "Close review" }).click();
  await page.getByRole("link", { name: "Remediations", exact: true }).click();
  await expect(page.locator("tbody")).toContainText(`#${id}`);
  await page.getByRole("link", { name: "Data quality", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Data quality", exact: true })).toBeVisible();
  await page.getByLabel("Results", { exact: true }).selectOption("false");
  await expect(page.getByText("No quality results match these filters.")).toBeVisible();
  await page.getByLabel("Results", { exact: true }).selectOption("true");
  await expect(page.locator("tbody tr").first()).toBeVisible();
  await page.screenshot({
    path: "test-results/quality-375.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Sign out" }).click();
  // Login preserves current SPA path; return to overview before officer login.
  await page.goto("/");
  await page.setViewportSize({ width: 1280, height: 900 });
  await login("approver", "APPROVER_PASSWORD");
  await page.getByRole("link", { name: "Approval queue", exact: true }).click();
  const row = page.locator("tbody tr").filter({ hasText: `#${id} / FIX` });
  await row.getByRole("button", { name: "Open", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Policy evidence" }),
  ).toBeVisible();
  await page
    .getByLabel("Decision reason")
    .fill("Independent browser verification of cited synthetic policy.");
  await page.getByRole("button", { name: "Approve simulation" }).click();
  await expect(
    page.getByRole("heading", { name: "Simulated outcome" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Close proposal" }).click();
  await page.getByRole("link", { name: "Approval queue", exact: true }).click();
  await page.locator("tbody tr").filter({ hasText: `#${exceptionId} / EXCEPTION` })
    .getByRole("button", { name: "Open", exact: true }).click();
  await page.getByLabel("Decision reason").fill("Short exception with controls reviewed");
  await page.getByRole("button", { name: "Grant exception" }).click();
  await expect(page.getByRole("dialog", { name: "Proposal review" }).locator(".pill")).toHaveText("GRANTED");
  await page.getByRole("button", { name: "Close proposal" }).click();
  await page.getByRole("link", { name: "Exceptions", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Exception expiry" })).toBeVisible();
  await expect(page.locator("tbody")).toContainText("demo-owner-001");
  await expect(page.locator("tbody")).toContainText("EXPIRING SOON");
  await page.setViewportSize({ width: 375, height: 812 });
  await expect.poll(() => page.evaluate(
    () => document.documentElement.scrollWidth <= window.innerWidth,
  )).toBe(true);
  await page.screenshot({
    path: "test-results/approval-1280.png",
    fullPage: true,
  });
  expect(errors).toEqual([]);
});
