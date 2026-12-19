import { expect, test } from "@playwright/test";
import { fileURLToPath, pathToFileURL } from "node:url";

const file = fileURLToPath(
	new URL("../../../docs/settings-center/prototype.html", import.meta.url),
);
const url = pathToFileURL(file).href;

test("settings design filters categories, protects drafts and preserves scope", async ({
	page,
}) => {
	await page.setViewportSize({ width: 1440, height: 1000 });
	await page.goto(url);
	await expect(
		page.getByRole("heading", { name: "Settings Center", exact: true }),
	).toBeVisible();
	await page.screenshot({
		path: test.info().outputPath("desktop.png"),
		fullPage: true,
	});
	const editRate = page.getByRole("switch", {
		name: "Allow user to edit Rate",
		exact: true,
	});
	await editRate.check();
	await expect(page.locator("#draftStatus")).toHaveText(
		"1 unsaved preview change",
	);
	await page
		.getByRole("button", { name: "Review changes", exact: true })
		.click();
	await expect(page.getByRole("dialog")).toContainText(
		"Demo Trading / Retail Counter",
	);
	await expect(page.getByRole("dialog")).toContainText("Off → On");
	await page.screenshot({
		path: test.info().outputPath("review-changes.png"),
		fullPage: true,
	});
	await page
		.getByRole("button", { name: "Back to editing", exact: true })
		.click();
	await page
		.getByLabel("Company", { exact: true })
		.selectOption("Demo Services");
	await expect(page.getByRole("dialog")).toContainText("Switch context?");
	await page
		.getByRole("button", { name: "Keep editing", exact: true })
		.click();
	await expect(page.getByLabel("Company", { exact: true })).toHaveValue(
		"Demo Trading",
	);
	await expect(editRate).toBeChecked();
	await page
		.getByLabel("Company", { exact: true })
		.selectOption("Demo Services");
	await page
		.getByRole("button", { name: "Discard & switch", exact: true })
		.click();
	await expect(editRate).not.toBeChecked();
	await expect(page.locator("#draftStatus")).toHaveText("No preview changes");
	await page
		.getByLabel("Search all settings")
		.fill("printer for this terminal");
	await expect(
		page.getByRole("heading", { name: "Search results", exact: true }),
	).toBeVisible();
	await expect(
		page.locator('[data-row="Preference.selected_printer"]'),
	).toBeVisible();
	await page.getByLabel("Search all settings").fill("no-such-setting-1938");
	await expect(
		page.getByRole("heading", { name: "No settings in this scope" }),
	).toBeVisible();
});

test("settings design separates manager policy, personal preferences and actions", async ({
	page,
}) => {
	await page.goto(url);
	await page.getByLabel("Preview role").selectOption("cashier");
	await expect(
		page.getByRole("switch", {
			name: "Allow user to edit Rate",
			exact: true,
		}),
	).toBeDisabled();
	await page.getByRole("button", { name: /^Layout & Appearance/ }).click();
	await page.getByLabel("Settings scope").selectOption("personal");
	await page.getByLabel("Theme", { exact: true }).selectOption("Dark");
	await page
		.getByRole("button", { name: "Review changes", exact: true })
		.click();
	await expect(page.getByRole("dialog")).toContainText("Current user only");
	await page
		.getByRole("button", { name: "Apply preview changes", exact: true })
		.click();
	await expect(page.locator("#toast")).toContainText(
		"No live ERPNext settings were saved",
	);
	await page.reload();
	await page.getByRole("button", { name: /^Layout & Appearance/ }).click();
	await page.getByLabel("Settings scope").selectOption("personal");
	await expect(page.getByLabel("Theme", { exact: true })).toHaveValue(
		"System",
	);
	await page.getByRole("button", { name: /^Tools & Diagnostics/ }).click();
	await page.getByLabel("Settings scope").selectOption("terminal");
	await page.getByRole("button", { name: /^Safe Refresh/ }).click();
	await expect(page.getByRole("dialog")).toContainText(
		"no maintenance, PIN, refresh or printing operation is executed",
	);
	await expect(page.locator("#draftStatus")).toHaveText("No preview changes");
});

test("settings design preserves explicit zero and protects cancelled context switches", async ({
	page,
}) => {
	await page.goto(url);
	await page
		.locator("summary")
		.filter({ hasText: "Cost protection" })
		.click();
	const margin = page.getByLabel("Minimum Margin Percentage", {
		exact: true,
	});
	await margin.fill("5");
	await margin.dispatchEvent("change");
	await page
		.getByRole("button", { name: "Review changes", exact: true })
		.click();
	await expect(page.getByRole("dialog")).toContainText("0 → 5");
	await page
		.getByRole("button", { name: "Back to editing", exact: true })
		.click();
	await page
		.getByLabel("Selling setup", { exact: true })
		.selectOption("Wholesale Desk");
	await page
		.getByRole("button", { name: "Close dialog", exact: true })
		.click();
	await expect(page.getByLabel("Selling setup", { exact: true })).toHaveValue(
		"Retail Counter",
	);
	await margin.fill("0");
	await margin.dispatchEvent("change");
	await expect(page.locator("#draftStatus")).toHaveText("No preview changes");
});

for (const width of [320, 390, 768]) {
	test(`settings design fits ${width}px without overlapping controls`, async ({
		page,
	}) => {
		await page.setViewportSize({ width, height: 844 });
		await page.goto(url);
		const geometry = await page.evaluate(() => ({
			overflow: document.documentElement.scrollWidth > window.innerWidth,
			overlap: Array.from(document.querySelectorAll(".setting")).some(
				(row) => {
					const label = row.children[0].getBoundingClientRect();
					const control = row.children[1].getBoundingClientRect();
					return (
						Math.min(label.right, control.right) -
							Math.max(label.left, control.left) >
						1
					);
				},
			),
		}));
		expect(geometry).toEqual({ overflow: false, overlap: false });
		if (width < 620) {
			await page.getByLabel("Settings category").selectOption("printing");
			await expect(
				page.getByRole("heading", {
					name: "Printing & Displays",
					exact: true,
				}),
			).toBeVisible();
		}
		await page.screenshot({
			path: test.info().outputPath(`mobile-${width}.png`),
			fullPage: true,
		});
	});
}
