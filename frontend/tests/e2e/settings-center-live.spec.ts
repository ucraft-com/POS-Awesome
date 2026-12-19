import { expect, test, type Page } from "@playwright/test";
import { gotoAuthenticatedPos } from "./helpers/sessionAuth";

test.skip(
	process.env.POSA_SETTINGS_E2E !== "1",
	"Set POSA_SETTINGS_E2E=1 against a disposable manager session.",
);
test.beforeEach(async ({ page }) => {
	if (process.env.POSA_SMOKE_USER && process.env.POSA_SMOKE_PASSWORD) {
		const response = await page.request.post("/api/method/login", {
			form: {
				usr: process.env.POSA_SMOKE_USER,
				pwd: process.env.POSA_SMOKE_PASSWORD,
			},
		});
		expect(response.ok()).toBe(true);
	}
});
for (const width of [1440, 768, 390]) {
	test(`settings center loads actual values without opening a shift at ${width}px`, async ({
		page,
	}) => {
		await page.setViewportSize({ width, height: 1000 });
		const writes: string[] = [];
		page.on("request", (request) => {
			if (
				/save_my_settings|save_site_settings|save_layout_settings|create_opening_voucher|save_invoice|submit_invoice|set_value/.test(
					request.url(),
				)
			)
				writes.push(request.url());
		});
		await gotoAuthenticatedPos(page, "/app/posapp/settings");
		await expect(
			page.getByRole("heading", { name: "Settings Center", exact: true }),
		).toBeVisible();
		await expect(page.locator(".settings-row").first()).toBeVisible({
			timeout: 30000,
		});
		await expect(page.locator(".settings-error")).toHaveCount(0);
		await expect(page.locator(".settings-sidebar")).toBeVisible({
			visible: width > 980,
		});
		const back = page.getByRole("button", { name: "Back to POS" });
		await expect(back).toBeEnabled();
		const switches = page.locator(".edit-flag input:enabled");
		await expect(switches.nth(1)).toBeVisible();
		// The Desk navigation drawer can occupy part of the tablet viewport.
		const { panelWidth, ...geometry } = await page.evaluate(() => ({
			panelWidth: document
				.querySelector(".settings-group")!
				.getBoundingClientRect().width,
			columns: getComputedStyle(
				document.querySelector(".settings-group")!,
			).gridTemplateColumns.split(" ").length,
			overflow:
				document.documentElement.scrollWidth > innerWidth ||
				[...document.querySelectorAll(".settings-row")].some(
					(row) => row.scrollWidth > row.clientWidth + 1,
				),
			overlap: [...document.querySelectorAll(".settings-value")].some(
				(value) => {
					const a =
						value.previousElementSibling!.getBoundingClientRect();
					const b = value.getBoundingClientRect();
					return (
						Math.min(a.right, b.right) - Math.max(a.left, b.left) >
							1 &&
						Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) >
							1
					);
				},
			),
			misplaced: [...document.querySelectorAll(".edit-flag")].some(
				(control) => {
					const heading = control.parentElement!.querySelector("h4")!;
					const name = heading.getBoundingClientRect();
					const flag = control.getBoundingClientRect();
					const gap = Math.max(
						name.left - flag.right,
						flag.left - name.right,
					);
					return (
						parseFloat(getComputedStyle(heading).fontSize) < 17 ||
						gap < 0 ||
						gap > 16 ||
						name.bottom <= flag.top ||
						flag.bottom <= name.top
					);
				},
			),
		}));
		expect(geometry).toEqual({
			columns: panelWidth >= 720 ? 2 : 1,
			overflow: false,
			overlap: false,
			misplaced: false,
		});
		const states = () =>
			switches.evaluateAll((inputs) =>
				inputs.map((input) => (input as HTMLInputElement).checked),
			);
		const before = await states();
		if (width === 1440) {
			const search = page.getByRole("searchbox");
			await search.fill("native__allow_rate_change");
			await expect(page.locator(".edit-flag input")).toBeEnabled();
			await search.fill("native__apply_discount_on");
			await expect(page.locator(".settings-value select")).toBeEnabled();
			await search.fill("default_currency");
			await expect(page.locator(".edit-reason").first()).toBeVisible();
			const filter = page.getByRole("button", { name: "Editable only" });
			await filter.click();
			await expect(page.locator(".edit-reason")).toHaveCount(0);
			await filter.click();
			await search.fill("shortcut__");
			const keys = page.locator(".settings-value select");
			await expect(keys).toHaveCount(5);
			const first = await keys.first().inputValue();
			const second = await keys.nth(1).inputValue();
			await keys.first().selectOption(second);
			await expect(page.locator(".draft-bar .review")).toBeDisabled();
			await keys.nth(1).selectOption(first);
			await expect(page.locator(".draft-bar .review")).toBeEnabled();
			await page
				.getByRole("button", { name: "Discard", exact: true })
				.click();
			await search.fill("");
		}
		await switches.nth(1).click();
		expect(await states()).toEqual(
			before.map((state, i) => (i === 1 ? !state : state)),
		);
		await expect(back).toBeDisabled();
		const changedRow = page.locator(".settings-row.changed");
		await expect(changedRow.locator(".change-marker")).toBeVisible();
		await expect(changedRow.locator("input")).toHaveAttribute(
			"aria-label",
			await changedRow.locator("h4").innerText(),
		);
		await changedRow.evaluate((row) =>
			row.scrollIntoView({ block: "center" }),
		);
		await page.screenshot({
			path: test.info().outputPath(`changed-${width}.png`),
		});
		await switches.nth(1).click();
		await expect(changedRow).toHaveCount(0);
		await page.getByLabel("Settings scope").selectOption("personal");
		await expect(
			page.getByRole("combobox", { name: "Theme", exact: true }),
		).toBeVisible();
		await page.getByLabel("Settings scope").selectOption("terminal");
		const printer = page.getByRole("textbox", { name: "Saved QZ printer" });
		await printer.fill("Test printer");
		await page.getByRole("button", { name: "Review changes" }).click();
		await expect(page.getByRole("dialog")).toContainText(
			"Only this browser",
		);
		await page.getByRole("button", { name: "Back to editing" }).click();
		await page
			.getByRole("button", { name: "Discard", exact: true })
			.click();
		await page.getByLabel("Settings scope").selectOption("all");
		await page
			.getByRole("searchbox")
			.fill("site__posa_enable_return_validity");
		const siteFlag = page.locator(".edit-flag input");
		if (await siteFlag.count()) {
			await siteFlag.click();
			await page.getByRole("searchbox").fill("posa_input_qty");
			await expect(page.locator(".edit-flag input")).toBeDisabled();
			await page.getByRole("button", { name: "Review changes" }).click();
			await expect(page.getByRole("dialog")).toContainText(
				"all companies",
			);
			await page.getByRole("button", { name: "Back to editing" }).click();
			await page
				.getByRole("button", { name: "Discard", exact: true })
				.click();
		}
		for (const field of [
			"posa_display_item_code",
			"posa_enable_cash_movement",
			"posa_hide_closing_shift",
			"hide_expected_amount",
			"use_cashback",
			"use_customer_credit",
			"posa_use_delivery_charges",
			"posa_enable_awesome_dashboard",
			"posa_enable_customer_display",
			"posa_enable_custom_branding",
			"posa_allow_supervisor_manage_gift_cards",
			"posa_input_qty",
			"posa_enable_camera_scanning",
			"posa_show_customer_balance",
			"custom_allow_create_quotation",
			"posa_enable_return_validity",
			"posa_allow_delete_offline_invoice",
			"posa_allow_user_to_edit_rate",
			"posa_allow_multi_currency",
			"posa_allow_make_new_payments",
			"posa_force_server_items",
			"posa_new_line",
			"posa_open_print_in_new_tab",
			"posa_allow_print_last_invoice",
			"posa_allow_print_draft_invoices",
			"posa_allow_select_print_format_in_payments",
			"posa_show_custom_name_marker_on_print",
		]) {
			await page.getByRole("searchbox").fill(field);
			await page.locator(".edit-flag input:enabled").click();
		}
		await page
			.getByRole("searchbox")
			.fill("posa_offline_cashier_access_hours");
		const hours = page.getByRole("spinbutton");
		const oldHours = await hours.inputValue();
		for (const invalid of ["0", "1.5", "169"]) {
			await hours.fill(invalid);
			await expect(
				page.getByRole("button", { name: "Review changes" }),
			).toBeDisabled();
		}
		await hours.fill(oldHours === "168" ? "1" : "168");
		await page.getByRole("searchbox").fill("posa_qz_printer_name");
		await page.locator(".settings-value input").fill("Receipt 01");
		await page.getByRole("searchbox").fill("posa_cash_movement_max_amount");
		await hours.fill("-1");
		await expect(
			page.getByRole("button", { name: "Review changes" }),
		).toBeDisabled();
		await hours.fill("125.75");
		await page.getByRole("searchbox").fill("posa_allowed_currencies");
		const list = page.locator(".settings-list");
		const count = await list.locator("fieldset").count();
		if (!count) {
			await list.getByRole("button", { name: "Add row" }).click();
			await expect(
				page.getByRole("button", { name: "Review changes" }),
			).toBeDisabled();
			await list.locator("select").first().selectOption({ index: 1 });
		}
		await list.locator("input").first().click();
		await expect(
			page.getByRole("button", { name: "Review changes" }),
		).toBeEnabled();
		expect(
			await page.evaluate(
				() => document.documentElement.scrollWidth <= innerWidth,
			),
		).toBe(true);
		let linksChanged = 0;
		await page.getByRole("searchbox").fill("payment_currency_overrides");
		if (await list.count()) {
			await expect(list.locator("button")).toHaveCount(0);
			const override = list.locator("select").first();
			const currency = await override.inputValue();
			await override.selectOption({ index: currency ? 0 : 1 });
			linksChanged++;
		}
		for (const field of [
			"posa_cash_mode_of_payment",
			"posa_default_payment_currency",
		]) {
			await page.getByRole("searchbox").fill(field);
			const link = page.locator(".settings-value select");
			if (await link.count()) {
				const value = await link.inputValue();
				await link.selectOption({ index: value ? 0 : 1 });
				linksChanged++;
			}
		}
		await page.getByRole("searchbox").fill("posa_camera_scan_type");
		const scan = page.getByRole("combobox", { name: "Camera Scan Type" });
		const original = await scan.inputValue();
		const selected = original === "Barcode" ? "QR Code" : "Barcode";
		await scan.selectOption(selected);
		await page.getByRole("searchbox").fill("posa_below_cost_action");
		const policy = page.locator(".settings-value select");
		const action =
			(await policy.inputValue()) === "Block"
				? "POS Supervisor Override"
				: "Block";
		await policy.selectOption(action);
		await page.getByRole("searchbox").fill("posa_max_discount_allowed");
		const discount = page.getByRole("spinbutton");
		const newDiscount =
			Number(await discount.inputValue()) === 12.375 ? "8.25" : "12.375";
		await discount.fill("101");
		await expect(
			page.getByRole("button", { name: "Review changes" }),
		).toBeDisabled();
		await discount.fill(newDiscount);
		await page.getByRole("searchbox").fill("posa_hot_catalog_limit");
		const limit = page.getByRole("spinbutton");
		const initial = await limit.inputValue();
		const changed = initial === "4321" ? "4322" : "4321";
		await limit.fill("-1");
		await expect(
			page.getByRole("button", { name: "Review changes" }),
		).toBeDisabled();
		await limit.fill(changed);
		await page.getByRole("button", { name: "Review changes" }).click();
		await expect(page.getByRole("dialog")).toContainText(
			initial + " → " + changed,
		);
		await expect(page.getByRole("dialog")).toContainText("→ Receipt 01");
		await expect(page.getByRole("dialog")).toContainText("→ 125.75");
		await expect(page.getByRole("dialog")).toContainText("→ " + action);
		await expect(page.getByRole("dialog")).toContainText(
			"→ " + newDiscount,
		);
		await expect(page.getByRole("dialog")).toContainText(
			"pending invoices",
		);
		await expect(page.getByRole("dialog").locator("strong")).toHaveCount(
			35 + linksChanged,
		);
		await expect(page.getByRole("dialog")).toContainText(
			original + " → " + selected,
		);
		await page.getByRole("button", { name: "Back to editing" }).click();
		await page
			.getByRole("button", { name: "Discard", exact: true })
			.click();
		await expect(limit).toHaveValue(initial);
		await page.getByRole("searchbox").fill("posa_allowed_currencies");
		await expect(list.locator("fieldset")).toHaveCount(count);
		await page.getByRole("searchbox").fill("posa_camera_scan_type");
		await expect(scan).toHaveValue(original);
		await page.getByRole("searchbox").fill("");
		await page.screenshot({
			path: test.info().outputPath(`settings-live-${width}.png`),
			fullPage: true,
		});
		await page
			.getByRole("searchbox", { name: "Search all settings" })
			.fill("not-a-real-setting-2143");
		await expect(page.locator(".settings-row")).toHaveCount(0);
		expect(writes).toEqual([]);
		if (width === 1440) {
			await back.click();
			await expect(page).toHaveURL(/\/posapp\/pos$/);
			await expect(page.locator('[data-test="pos-navbar"]')).toBeVisible({
				timeout: 30000,
			});
		}
	});
}

test("profile shortcut preserves native fields and toggles app sections including lists", async ({
	page,
}) => {
	await page.setViewportSize({ width: 1520, height: 980 });
	const response = await page.request.get(
		"/api/method/posawesome.posawesome.api.settings.get_settings_context",
	);
	const profile = (await response.json()).message.profiles[0].name;
	await page.goto("/desk/pos-profile/" + encodeURIComponent(profile));
	const menu = page
		.locator("button:visible")
		.filter({ hasText: "POS Awesome" })
		.first();
	await page.waitForFunction(
		() => (window as any).cur_frm?.posa_collapsed_controls?.length > 0,
	);
	expect(
		await page.evaluate(() =>
			(window as any).cur_frm.posa_collapsed_controls.every(
				(wrapper: any) => wrapper.is(":hidden"),
			),
		),
	).toBe(true);
	const compactState = () =>
		page.evaluate(() => {
			const frm = (window as any).cur_frm;
			const fields = [
				"create_pos_invoice_instead_of_sales_invoice",
				"posa_allow_user_to_edit_additional_discount",
				"posa_allowed_selling_price_lists",
				"posa_sales_persons",
				"posa_print_format_rules",
			];
			return {
				hidden: fields.filter((key) =>
					frm.fields_dict[key].$wrapper.hasClass("d-none"),
				).length,
				sections: frm.layout.sections
					.filter(
						(section: any) =>
							(section.df.fieldname?.startsWith("posa_") ||
								section.df.fieldname ===
									"pos_awesome_payments") &&
							!section.wrapper.hasClass("d-none"),
					)
					.map((section: any) => section.df.fieldname),
				nativeHidden: ["payments", "company", "warehouse"].some(
					(key) =>
						frm.fields_dict[key].$wrapper.closest(".d-none")
							.length > 0,
				),
			};
		});
	expect(await compactState()).toEqual({
		hidden: 5,
		sections: [],
		nativeHidden: false,
	});
	await menu.click();
	await page
		.getByText("Show migrated settings", { exact: true })
		.filter({ visible: true })
		.first()
		.click();
	expect(
		await page.evaluate(
			() =>
				(window as any).cur_frm.posa_collapsed_controls.length === 0 &&
				!(window as any).cur_frm.is_dirty(),
		),
	).toBe(true);
	const restored = await compactState();
	expect(restored.hidden).toBe(0);
	expect(restored.sections).toContain("posa_section_pricing_controls");
	await menu.click();
	const opened = page.context().waitForEvent("page");
	await page
		.getByText("Settings Center", { exact: true })
		.filter({ visible: true })
		.first()
		.click();
	const center = await opened;
	await expect(
		center.getByLabel("Selling setup", { exact: true }),
	).toHaveValue(profile, { timeout: 30000 });
});

test("Workspace opens Settings Center and the storage form keeps its profile", async ({
	page,
}, info) => {
	await page.setViewportSize({ width: 1440, height: 960 });
	await gotoAuthenticatedPos(page, "/desk/pos-awesome");
	const shortcut = page
		.getByText("POS Awesome Settings", { exact: true })
		.filter({ visible: true });
	await expect(shortcut).toHaveCount(1, { timeout: 20000 });
	await page.screenshot({ path: info.outputPath("workspace.png") });
	const opened = page.context().waitForEvent("page");
	await shortcut.click();
	const center = await opened;
	await expect(center.locator(".settings-row").first()).toBeVisible({
		timeout: 30000,
	});
	await expect(center.getByLabel("Settings scope")).toHaveValue("setup");
	await expect(center.locator(".settings-group h3").first()).toHaveText(
		"Price lists & rates",
	);
	await expect(center.locator(".edit-flag input").first()).toHaveCSS(
		"width",
		"44px",
	);
	await center.screenshot({ path: info.outputPath("center.png") });
	const result = await page.request.get(
		"/api/resource/POS Awesome Profile Settings",
		{
			params: {
				fields: JSON.stringify(["name", "pos_profile"]),
				limit_page_length: 1,
			},
		},
	);
	const [record] = (await result.json()).data;
	await page.goto(
		"/desk/pos-awesome-profile-settings/" + encodeURIComponent(record.name),
	);
	const linked = page.context().waitForEvent("page");
	await page
		.getByRole("button", { name: "Open Settings Center", exact: true })
		.click({ timeout: 20000 });
	const selected = await linked;
	await expect(selected.getByLabel("Selling setup")).toHaveValue(
		record.pos_profile,
		{ timeout: 30000 },
	);
	await expect(selected.locator(".settings-row").first()).toBeVisible({
		timeout: 30000,
	});
});

test("checkout hides late Desk theme headers and restores them off route", async ({
	page,
}) => {
	await gotoAuthenticatedPos(page, "/app/posapp/pos");
	const bar = page.locator(".posapp .pos-navbar-enhanced").first();
	await expect(bar).toBeVisible({ timeout: 35000 });
	await checkDeskHeaders(page);
	await expect(bar).toBeInViewport();
	await checkDeskRestored(page);
});

test("settings hides late Desk theme headers and keeps its controls clickable", async ({
	page,
}) => {
	await gotoAuthenticatedPos(page, "/desk/posapp/settings");
	const header = page.locator(".settings-header");
	await expect(header).toBeVisible({ timeout: 35000 });
	await checkDeskHeaders(page);
	for (const width of [1920, 768, 390]) {
		await page.setViewportSize({ width, height: 840 });
		await expect(header).toBeInViewport({ ratio: 1 });
		await header.locator(".back-pos").click({ trial: true });
		await header.locator("h1").click({ trial: true, position: { x: 5, y: 5 } });
	}
	await page.setViewportSize({ width: 1440, height: 900 });
	await checkDeskRestored(page);
});

async function checkDeskHeaders(page: Page) {
	await page.evaluate(() => {
		const header = document.createElement("header");
		header.id = "fixture-theme-bar";
		header.className = "navbar sticky-top";
		header.style.cssText =
			"position:fixed;inset:0 0 auto;height:48px;z-index:99999;background:#60488b";
		document.body.prepend(header);
		// Solvronix Desk uses a sibling div, not a Frappe navbar. Exercise
		// the installed theme when present and reproduce its markup on CI.
		if (!document.getElementById("st-top-toolbar")) {
			const toolbar = document.createElement("div");
			toolbar.id = "st-top-toolbar";
			toolbar.style.cssText =
				"position:fixed;top:0;width:100%;height:46px;display:flex;z-index:1060";
			document.body.prepend(toolbar);
		}
	});
	const solvronix = page.locator("body > #st-top-toolbar");
	await expect(solvronix).toHaveCount(1);
	await expect(solvronix).toHaveCSS("display", "none");
	await expect(page.locator("body")).toHaveCSS("--st-header-height", "0px");
	const theme = page.locator("#fixture-theme-bar");
	await expect(theme).toBeAttached();
	await expect(theme).toBeHidden();
}

async function checkDeskRestored(page: Page) {
	const theme = page.locator("#fixture-theme-bar");
	const solvronix = page.locator("body > #st-top-toolbar");
	await page.evaluate(() =>
		(window as any).frappe.set_route("List", "POS Profile"),
	);
	await expect(theme).toBeVisible();
	await expect(solvronix).toBeVisible();
	await expect(page.locator("body")).not.toHaveCSS(
		"--st-header-height",
		"0px",
	);
}
