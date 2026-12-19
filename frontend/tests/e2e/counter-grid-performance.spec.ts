import { randomUUID } from "node:crypto";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";

import {
	chromium,
	expect,
	test,
	type Page,
	type Request,
} from "@playwright/test";

import {
	cleanupProvisionedTerminalCashier,
	clickWithTerminalUnlockRetry,
	ensureAuthoritativeTerminalUnlock,
	unlockTerminalDialogIfVisible,
} from "./helpers/terminalAuth";

const ENABLED = process.env.POSA_COUNTER_GRID_PERF_E2E === "1";
const POS_PATH = process.env.POSA_SMOKE_PATH || "/desk/posapp";
const PROFILE =
	process.env.POSA_COUNTER_GRID_POS_PROFILE || "POS Awesome - MedPlus";
const ITEM_CODE = process.env.POSA_COUNTER_GRID_PERF_ITEM || "02017";
const SEARCH_QUERY = process.env.POSA_COUNTER_GRID_PERF_SEARCH || "arinac";
const SAMPLE_COUNT = Math.max(
	1,
	Number(process.env.POSA_COUNTER_GRID_PERF_RUNS || 30),
);
const SERVER_QUERIES = process.env.POSA_COUNTER_GRID_PERF_SERVER_QUERIES?.split(
	"|",
)
	.map((query) => query.trim())
	.filter(Boolean);
const BARCODE = process.env.POSA_COUNTER_GRID_PERF_BARCODE;
const CASH_METHOD = process.env.POSA_COUNTER_GRID_PERF_CASH_METHOD;
const WARMUP_COUNT = 2;
const P95_LIMIT_MS = Number(
	process.env.POSA_COUNTER_GRID_SUBMISSION_P95_MS || 2000,
);
const SEARCH_P95_LIMIT_MS = Number(
	// Transitional 2026-07-13 release gate; optimization runs can override this
	// with 1000 without weakening live stock freshness in production.
	process.env.POSA_COUNTER_GRID_SEARCH_P95_MS || 2000,
);

test.skip(
	!ENABLED,
	"Set POSA_COUNTER_GRID_PERF_E2E=1 to run real submission performance tests.",
);

test.afterEach(async ({ page }) => {
	await cleanupProvisionedTerminalCashier(page);
});

async function callFrappe<T = any>(
	page: Page,
	method: string,
	args: Record<string, unknown> = {},
) {
	return page.evaluate(
		async ({ callMethod, callArgs }) => {
			const response = await (window as any).frappe.call({
				method: callMethod,
				args: callArgs,
			});
			return response?.message;
		},
		{ callMethod: method, callArgs: args },
	) as Promise<T>;
}

function itemSearchQuery(request: Request) {
	if (
		!new URL(request.url()).pathname.endsWith(
			"/posawesome.posawesome.api.items.get_items",
		)
	) {
		return null;
	}
	const body = request.postData();
	if (!body) return new URL(request.url()).searchParams.get("search_value");
	if (request.headers()["content-type"]?.includes("application/json")) {
		return JSON.parse(body).search_value;
	}
	return new URLSearchParams(body).get("search_value");
}

async function waitForPos(page: Page) {
	page.setDefaultTimeout(10_000);
	await page.goto(POS_PATH, { waitUntil: "domcontentloaded" });
	if (/\/login/.test(page.url())) {
		throw new Error(
			"Counter Grid performance E2E requires POSA_SMOKE_SID or login credentials.",
		);
	}
	await ensureAuthoritativeTerminalUnlock(page);
	await expect(page.getByTestId("counter-grid-pos")).toBeVisible({
		timeout: 90_000,
	});
	await expect(page.locator(".loading-overlay")).toHaveCount(0, {
		timeout: 90_000,
	});
}

async function addSingleItem(page: Page, query = ITEM_CODE) {
	const entry = page.getByTestId("counter-grid-item-entry");
	await entry.fill(query);
	const startedAt = await page.evaluate(() => performance.now());
	await entry.press("Enter");
	const search = page.getByTestId("pos-item-search").locator("input");
	const cartRow = page.getByTestId(`cart-row-${ITEM_CODE}`).first();
	const outcome = await Promise.race([
		cartRow
			.waitFor({ state: "visible", timeout: 30_000 })
			.then(() => "direct"),
		search
			.waitFor({ state: "visible", timeout: 30_000 })
			.then(() => "dialog"),
	]);
	if (outcome === "direct") {
		const elapsed = await page.evaluate(
			(start) => performance.now() - start,
			startedAt,
		);
		return { lookupMs: elapsed, cartMs: elapsed, path: outcome };
	}

	await expect(search).toBeFocused({ timeout: 15_000 });
	await expect(
		page.locator(".items-selector-shell--counter-dialog"),
	).toHaveAttribute("data-search-ready-query", query, {
		timeout: 30_000,
	});
	const result = page.getByTestId(`pos-item-row-${ITEM_CODE}`);
	await expect(result).toBeVisible({ timeout: 30_000 });
	await expect(result).toHaveAttribute("aria-selected", "true");
	const lookupMs = await page.evaluate(
		(start) => performance.now() - start,
		startedAt,
	);
	await search.press("Enter");
	await expect(cartRow).toBeVisible({ timeout: 30_000 });
	const cartMs = await page.evaluate(
		(start) => performance.now() - start,
		startedAt,
	);
	return { lookupMs, cartMs, path: outcome };
}

async function establishWarmOnlineState(page: Page) {
	await page.evaluate(() => {
		(window as any).serverOnline = true;
	});
	await expect
		.poll(
			() =>
				page.evaluate(
					() =>
						navigator.onLine &&
						(window as any).serverOnline === true,
				),
			{ timeout: 15_000 },
		)
		.toBe(true);
}

async function findSubmittedInvoiceByRequestId(
	page: Page,
	doctype: string,
	requestId: string,
) {
	const rows = await callFrappe<
		Array<{ name: string; posa_client_request_id: string }>
	>(page, "frappe.client.get_list", {
		doctype,
		filters: {
			docstatus: 1,
			posa_client_request_id: requestId,
		},
		fields: ["name", "posa_client_request_id"],
		limit_page_length: 1,
	});
	return rows?.[0] || null;
}

async function hasInvoiceOutboxEntry(page: Page, requestId: string) {
	return page.evaluate(
		async ({ databaseName, clientRequestId }) => {
			const database = await new Promise<IDBDatabase>(
				(resolve, reject) => {
					const request = indexedDB.open(databaseName);
					request.onsuccess = () => resolve(request.result);
					request.onerror = () => reject(request.error);
				},
			);
			try {
				if (!database.objectStoreNames.contains("invoice_outbox")) {
					return false;
				}
				return await new Promise<boolean>((resolve, reject) => {
					const transaction = database.transaction(
						"invoice_outbox",
						"readonly",
					);
					const index = transaction
						.objectStore("invoice_outbox")
						.index("client_request_id");
					const request = index.get(clientRequestId);
					request.onsuccess = () => resolve(Boolean(request.result));
					request.onerror = () => reject(request.error);
				});
			} finally {
				database.close();
			}
		},
		{
			databaseName: "posawesome_offline",
			clientRequestId: requestId,
		},
	);
}

async function hasDurableInvoiceIntent(page: Page, requestId: string) {
	const journaled = await page.evaluate(
		(id) =>
			localStorage.getItem(
				`posa_invoice_intent_${encodeURIComponent(id)}`,
			) !== null,
		requestId,
	);
	return journaled || hasInvoiceOutboxEntry(page, requestId);
}

async function resolveInvoiceDoctype(page: Page) {
	const profile = await callFrappe<Record<string, any>>(
		page,
		"frappe.client.get_value",
		{
			doctype: "POS Profile",
			filters: { name: PROFILE },
			fieldname: ["create_pos_invoice_instead_of_sales_invoice"],
		},
	);
	return Number(profile?.create_pos_invoice_instead_of_sales_invoice || 0)
		? "POS Invoice"
		: "Sales Invoice";
}

async function cancelInvoice(page: Page, doctype: string, name: string) {
	if (!name) return;
	await callFrappe(page, "frappe.client.cancel", { doctype, name });
}

function percentile95(values: number[]) {
	const sorted = [...values].sort((left, right) => left - right);
	return sorted[Math.max(0, Math.ceil(sorted.length * 0.95) - 1)] || 0;
}

function percentile50(values: number[]) {
	const sorted = [...values].sort((left, right) => left - right);
	return sorted[Math.max(0, Math.ceil(sorted.length * 0.5) - 1)] || 0;
}

test("cold browser reaches an unlocked Counter Grid with stock and pricing ready", async ({
	browser,
	page,
	baseURL,
}, testInfo) => {
	const runs = Number(process.env.POSA_COUNTER_GRID_PERF_COLD_RUNS || 0);
	test.skip(
		runs === 0,
		"Set POSA_COUNTER_GRID_PERF_COLD_RUNS to measure fresh browser contexts.",
	);
	expect(Number.isSafeInteger(runs) && runs > 0).toBe(true);
	expect(baseURL).toBeTruthy();
	test.setTimeout((runs + 1) * 120_000);

	await page.setViewportSize({ width: 1280, height: 720 });
	await waitForPos(page);
	const { cookies } = await page.context().storageState();
	const samples = [];

	for (let run = 1; run <= runs; run++) {
		const context = await browser.newContext({
			baseURL,
			viewport: { width: 1280, height: 720 },
			storageState: { cookies, origins: [] },
		});
		try {
			const coldPage = await context.newPage();
			let navigationCount = 0;
			coldPage.on("framenavigated", (frame) => {
				if (frame === coldPage.mainFrame()) navigationCount++;
			});
			const startedAt = performance.now();
			await coldPage.goto(POS_PATH, { waitUntil: "domcontentloaded" });
			expect(new URL(coldPage.url()).pathname).not.toBe("/login");
			await expect(coldPage.getByTestId("counter-grid-pos")).toBeVisible({
				timeout: 90_000,
			});
			await expect(
				coldPage.getByTestId("counter-grid-item-entry"),
			).toBeEditable();
			await expect(coldPage.locator(".loading-overlay")).toHaveCount(0, {
				timeout: 90_000,
			});
			await expect(
				coldPage.locator('[data-test="terminal-lock-dialog"]'),
			).toBeHidden({ timeout: 30_000 });
			const inputReadyMs = performance.now() - startedAt;

			await Promise.all([
				expect(
					coldPage.getByTestId("counter-grid-health-pricing"),
				).toHaveText("Pricing ready", { timeout: 90_000 }),
				expect(
					coldPage.getByTestId("counter-grid-health-stock"),
				).toHaveText("Stock ready", { timeout: 90_000 }),
			]);
			const stockAndPricingReadyMs = performance.now() - startedAt;
			const startupTimeouts = await coldPage.evaluate(() =>
				((window as any).__POS_STARTUP_TRACE__?.snapshot() || [])
					.filter(
						(event: { status: string }) =>
							event.status === "timeout",
					)
					.map((event: { phase: string }) => event.phase),
			);
			samples.push({
				run,
				inputReadyMs,
				stockAndPricingReadyMs,
				navigationCount,
				startupTimeouts,
			});
		} finally {
			await context.close();
		}
	}

	const input = samples.map((sample) => sample.inputReadyMs);
	const stockAndPricing = samples.map(
		(sample) => sample.stockAndPricingReadyMs,
	);
	const report = JSON.stringify(
		{
			profile: PROFILE,
			sampleCount: samples.length,
			inputReadyP50Ms: percentile50(input),
			inputReadyP95Ms: percentile95(input),
			stockAndPricingReadyP50Ms: percentile50(stockAndPricing),
			stockAndPricingReadyP95Ms: percentile95(stockAndPricing),
			samples,
		},
		null,
		2,
	);
	await testInfo.attach("counter-grid-cold-start", {
		body: report,
		contentType: "application/json",
	});
	await writeFile("test-results/counter-grid-cold-start.json", report);
});

test("warm server-backed item search stays below the p95 target", async ({
	page,
}) => {
	test.setTimeout(5 * 60_000);
	await page.setViewportSize({ width: 1280, height: 720 });
	await waitForPos(page);
	const samples: Array<{
		run: number;
		warmup: boolean;
		latencyMs: number;
		searchDurationMs: number;
		resultCount: number;
		query: string;
	}> = [];

	for (let run = 0; run < WARMUP_COUNT + SAMPLE_COUNT; run += 1) {
		const query = SERVER_QUERIES?.[run] || SEARCH_QUERY;
		const entry = page.getByTestId("counter-grid-item-entry");
		await entry.fill(query);
		const startedAt = await page.evaluate(() => performance.now());
		const [response] = await Promise.all([
			page.waitForResponse(
				(response) => itemSearchQuery(response.request()) === query,
				{ timeout: 10_000 },
			),
			entry.press("Enter"),
		]);
		expect(response.ok()).toBe(true);
		await response.finished();

		const selector = page.locator(".items-selector-shell--counter-dialog");
		await expect(selector).toHaveAttribute(
			"data-search-ready-query",
			query,
		);
		const finishedAt = await page.evaluate(() => performance.now());
		const details = {
			resultCount: await selector
				.locator('[data-testid^="pos-item-row-"]')
				.count(),
			searchDurationMs: response.request().timing().responseEnd,
		};

		expect(details.resultCount).toBeGreaterThan(0);
		samples.push({
			run: run + 1,
			warmup: run < WARMUP_COUNT,
			latencyMs: Number((finishedAt - startedAt).toFixed(2)),
			searchDurationMs: Number(details.searchDurationMs.toFixed(2)),
			resultCount: details.resultCount,
			query,
		});

		await page.getByRole("button", { name: "Close item search" }).click();
		await expect(entry).toBeFocused({ timeout: 15_000 });
	}

	const measuredSamples = samples.filter((sample) => !sample.warmup);
	const measured = measuredSamples.map((sample) => sample.latencyMs);
	const requestDurations = measuredSamples.map(
		(sample) => sample.searchDurationMs,
	);
	const p95Ms = percentile95(measured);
	const report = {
		profile: PROFILE,
		warmupCount: WARMUP_COUNT,
		sampleCount: measured.length,
		p95LimitMs: SEARCH_P95_LIMIT_MS,
		p50Ms: percentile50(measured),
		p95Ms,
		requestP50Ms: percentile50(requestDurations),
		requestP95Ms: percentile95(requestDurations),
		minMs: Math.min(...measured),
		maxMs: Math.max(...measured),
		averageMs: Number(
			(
				measured.reduce((total, value) => total + value, 0) /
				measured.length
			).toFixed(2),
		),
		samples,
	};
	await writeFile(
		"test-results/counter-grid-search-performance.json",
		`${JSON.stringify(report, null, 2)}\n`,
		"utf8",
	);

	expect(
		p95Ms,
		`Warm server-backed search p95 ${p95Ms}ms exceeded ${SEARCH_P95_LIMIT_MS}ms.`,
	).toBeLessThanOrEqual(SEARCH_P95_LIMIT_MS);
});

async function startBrowserCartTiming(page: Page) {
	return page
		.getByTestId("counter-grid-item-entry")
		.evaluateHandle((input, itemCode) => {
			const selector = `[data-testid="${CSS.escape(`cart-row-${itemCode}`)}"]`;
			const visible = new Promise<number | null>((resolve) => {
				input.addEventListener(
					"keydown",
					(event) => {
						if (event.key !== "Enter") {
							resolve(null);
							return;
						}
						const start = performance.now();
						const checkFrame = () => {
							const row = document.querySelector(selector);
							if (
								row?.getClientRects().length &&
								getComputedStyle(row).visibility === "visible"
							) {
								resolve(performance.now() - start);
							} else if (performance.now() - start < 10_000) {
								requestAnimationFrame(checkFrame);
							} else {
								resolve(null);
							}
						};
						requestAnimationFrame(checkFrame);
					},
					{ capture: true, once: true },
				);
			});
			return { visible };
		}, ITEM_CODE);
}

test("cached barcode scan adds the item to the cart within the p95 target", async ({
	page,
}, testInfo) => {
	test.skip(
		!BARCODE,
		"Set POSA_COUNTER_GRID_PERF_BARCODE to an existing barcode for the fixture item.",
	);
	test.setTimeout(5 * 60_000);
	await page.setViewportSize({ width: 1280, height: 720 });
	await waitForPos(page);
	const navigationToReadyMs = await page.evaluate(() => performance.now());
	const cartRow = page.getByTestId(`cart-row-${ITEM_CODE}`).first();
	const samples = [];

	try {
		for (let run = 0; run < WARMUP_COUNT + SAMPLE_COUNT; run++) {
			const lookups: string[] = [];
			const recordLookup = (request: Request) => {
				const path = new URL(request.url()).pathname;
				if (/\.items\.get_items(?:_from_barcode)?$/.test(path))
					lookups.push(path);
			};
			await expect(cartRow).toHaveCount(0);
			const browserTiming = await startBrowserCartTiming(page);
			page.on("request", recordLookup);
			try {
				const timings = await addSingleItem(page, BARCODE);
				const browserCartMs = await browserTiming.evaluate(
					(timing) => timing.visible,
				);
				if (browserCartMs === null)
					throw new Error(
						"Browser did not observe a visible cart row",
					);
				samples.push({
					run: run + 1,
					warmup: run < WARMUP_COUNT,
					...timings,
					browserCartMs,
					lookups,
				});
			} finally {
				page.off("request", recordLookup);
				await browserTiming.dispose();
			}
			if (run === 0) {
				const quantity = cartRow.getByRole("textbox", {
					name: "Quantity",
				});
				await quantity.fill("2");
				await quantity.press("Enter");
				await expect(quantity).toHaveValue(/^2(?:\.0+)?$/);
			}
			await cartRow.getByRole("button", { name: "Remove item" }).click();
		}
	} catch (error) {
		await writeFile(
			"test-results/counter-grid-barcode-partial.json",
			JSON.stringify(
				{ profile: PROFILE, navigationToReadyMs, samples },
				null,
				2,
			),
		);
		throw error;
	}

	const measured = samples.filter((sample) => !sample.warmup);
	const latencies = measured.map((sample) => sample.cartMs);
	const lookupLatencies = measured.map((sample) => sample.lookupMs);
	const report = {
		profile: PROFILE,
		navigationToReadyMs,
		browserCartP50Ms: percentile50(
			measured.map((sample) => sample.browserCartMs),
		),
		browserCartP95Ms: percentile95(
			measured.map((sample) => sample.browserCartMs),
		),
		lookupP50Ms: percentile50(lookupLatencies),
		lookupP95Ms: percentile95(lookupLatencies),
		sampleCount: measured.length,
		p50Ms: percentile50(latencies),
		p95Ms: percentile95(latencies),
		samples,
	};
	await testInfo.attach("cached-barcode-performance", {
		body: JSON.stringify(report, null, 2),
		contentType: "application/json",
	});
	await writeFile(
		"test-results/counter-grid-barcode-performance.json",
		JSON.stringify(report, null, 2),
	);
	expect(measured.every((sample) => sample.path === "direct")).toBe(true);
	expect(measured.flatMap((sample) => sample.lookups)).toEqual([]);
	expect(report.browserCartP95Ms).toBeLessThan(100);
});

test("warm one-item cash submission stays below the p95 target", async ({
	page,
}) => {
	test.setTimeout(15 * 60_000);
	await page.setViewportSize({ width: 1280, height: 720 });
	await waitForPos(page);
	const invoiceDoctype = await resolveInvoiceDoctype(page);
	await page.evaluate(() => {
		(window as any).__posaSubmissionPerfEvents = [];
		(window as any).__posaSubmissionDispatchEvents = [];
		window.addEventListener(
			"posa:invoice-submit-dispatched",
			(event: Event) => {
				(window as any).__posaSubmissionDispatchEvents.push(
					(event as CustomEvent).detail,
				);
			},
		);
		window.addEventListener(
			"posa:invoice-submit-response",
			(event: Event) => {
				(window as any).__posaSubmissionPerfEvents.push(
					(event as CustomEvent).detail,
				);
			},
		);
	});
	const samples: Array<{
		run: number;
		warmup: boolean;
		latencyMs: number;
		invoice: string;
		requestId: string;
		dispatchLatencyMs?: number;
		responseLatencyMs?: number;
		uiFinalizeMs?: number;
		wasSubmitted?: boolean;
		queued?: boolean;
		docstatus?: number;
		status?: number;
		ledgerState?: string;
		ledgerConfirmationMs: number;
		paymentRefreshNotices: number;
	}> = [];
	const uncancelled = new Set<string>();

	try {
		for (let run = 0; run < WARMUP_COUNT + SAMPLE_COUNT; run += 1) {
			await establishWarmOnlineState(page);
			await addSingleItem(page);
			await unlockTerminalDialogIfVisible(page);
			const paymentRefreshNotice = page.getByRole("status").filter({
				hasText:
					"Payment methods refreshed. Please review before proceeding.",
			});
			const paymentRefreshNotices = await paymentRefreshNotice.count();
			for (let index = 0; index < paymentRefreshNotices; index++) {
				const notice = paymentRefreshNotice.first();
				if (!(await notice.isVisible())) break;
				await notice
					.getByRole("button", { name: "Close", exact: true })
					.click();
			}
			await clickWithTerminalUnlockRetry(
				page,
				page.getByTestId("invoice-action-pay"),
			);
			const paymentRoot = page.getByTestId("payment-root");
			await expect(paymentRoot).toBeVisible({ timeout: 30_000 });
			if (CASH_METHOD) {
				await paymentRoot
					.getByRole("button", { name: CASH_METHOD, exact: true })
					.click();
			}
			const submit = page.getByTestId("payment-submit");
			await expect(submit).toBeEnabled({ timeout: 15_000 });
			await establishWarmOnlineState(page);

			const eventCount = await page.evaluate(
				() => (window as any).__posaSubmissionPerfEvents.length,
			);
			const dispatchCount = await page.evaluate(
				() => (window as any).__posaSubmissionDispatchEvents.length,
			);
			const startedAt = await page.evaluate(() => performance.now());
			await submit.click();
			await expect
				.poll(
					() =>
						page.evaluate(
							() =>
								(window as any).__posaSubmissionDispatchEvents
									.length,
						),
					{ timeout: 15_000 },
				)
				.toBeGreaterThan(dispatchCount);
			await expect
				.poll(
					() =>
						page.evaluate(
							() =>
								(window as any).__posaSubmissionPerfEvents
									.length,
						),
					{ timeout: 30_000 },
				)
				.toBeGreaterThan(eventCount);
			const response = await page.evaluate(
				(index) => (window as any).__posaSubmissionPerfEvents[index],
				eventCount,
			);
			const dispatch = await page.evaluate(
				(index) =>
					(window as any).__posaSubmissionDispatchEvents[index],
				dispatchCount,
			);
			expect(response.requestId).toBeTruthy();
			expect(response.invoice).toBeTruthy();
			await expect(paymentRoot).toBeHidden({ timeout: 30_000 });
			const entry = page.getByTestId("counter-grid-item-entry");
			await expect(entry).toBeVisible({
				timeout: 30_000,
			});
			await expect(entry).toHaveValue("");
			await expect(entry).toBeFocused();
			await expect(
				page.locator('[data-testid^="cart-row-"]'),
			).toHaveCount(0);
			if (!response.wasSubmitted) {
				expect(
					await hasDurableInvoiceIntent(page, response.requestId),
				).toBe(true);
			}
			const finishedAt = await page.evaluate(() => performance.now());

			let submittedInvoice: Awaited<
				ReturnType<typeof findSubmittedInvoiceByRequestId>
			> = null;
			await expect
				.poll(
					async () => {
						submittedInvoice =
							await findSubmittedInvoiceByRequestId(
								page,
								invoiceDoctype,
								response.requestId,
							);
						return submittedInvoice?.name || "";
					},
					{ timeout: 60_000 },
				)
				.toBe(response.invoice);
			const ledgerConfirmedAt = await page.evaluate(() =>
				performance.now(),
			);
			const invoiceName = submittedInvoice?.name || "";
			uncancelled.add(invoiceName);

			samples.push({
				run: run + 1,
				warmup: run < WARMUP_COUNT,
				latencyMs: Number((finishedAt - startedAt).toFixed(2)),
				invoice: invoiceName,
				requestId: response.requestId,
				dispatchLatencyMs: Number(
					(dispatch.timestamp - startedAt).toFixed(2),
				),
				responseLatencyMs: Number(
					(response.timestamp - dispatch.timestamp).toFixed(2),
				),
				uiFinalizeMs: Number(
					(finishedAt - response.timestamp).toFixed(2),
				),
				wasSubmitted: response.wasSubmitted,
				queued: response.queued,
				docstatus: response.docstatus,
				status: response.status,
				ledgerState: response.ledgerState,
				paymentRefreshNotices,
				ledgerConfirmationMs: Number(
					(ledgerConfirmedAt - startedAt).toFixed(2),
				),
			});

			await cancelInvoice(page, invoiceDoctype, invoiceName);
			uncancelled.delete(invoiceName);
		}
	} catch (error) {
		await writeFile(
			"test-results/counter-grid-submission-partial.json",
			JSON.stringify({ profile: PROFILE, samples }, null, 2),
		);
		throw error;
	} finally {
		for (const invoiceName of uncancelled) {
			await cancelInvoice(page, invoiceDoctype, invoiceName).catch(
				() => {},
			);
		}
	}

	const measured = samples
		.filter((sample) => !sample.warmup)
		.map((sample) => sample.latencyMs);
	const p95Ms = percentile95(measured);
	const report = {
		profile: PROFILE,
		itemCode: ITEM_CODE,
		invoiceDoctype,
		ledgerConfirmationP50Ms: percentile50(
			samples
				.filter((sample) => !sample.warmup)
				.map((sample) => sample.ledgerConfirmationMs),
		),
		ledgerConfirmationP95Ms: percentile95(
			samples
				.filter((sample) => !sample.warmup)
				.map((sample) => sample.ledgerConfirmationMs),
		),
		warmupCount: WARMUP_COUNT,
		sampleCount: measured.length,
		p95LimitMs: P95_LIMIT_MS,
		p50Ms: percentile50(measured),
		p95Ms,
		minMs: Math.min(...measured),
		maxMs: Math.max(...measured),
		averageMs: Number(
			(
				measured.reduce((total, value) => total + value, 0) /
				measured.length
			).toFixed(2),
		),
		samples,
	};
	await writeFile(
		"test-results/counter-grid-submission-performance.json",
		`${JSON.stringify(report, null, 2)}\n`,
		"utf8",
	);

	expect(
		p95Ms,
		`Warm one-item submission p95 ${p95Ms}ms exceeded ${P95_LIMIT_MS}ms.`,
	).toBeLessThanOrEqual(P95_LIMIT_MS);
});

test("live invoice outbox replays after a committed response is lost", async ({
	page,
	browser,
	baseURL,
}) => {
	test.skip(
		process.env.POSA_COUNTER_GRID_REPLAY_E2E !== "1",
		"Set POSA_COUNTER_GRID_REPLAY_E2E=1 to run live response-loss verification.",
	);
	const replayUser = process.env.POSA_COUNTER_GRID_REPLAY_USER;
	const replayPassword = process.env.POSA_COUNTER_GRID_REPLAY_PASSWORD;
	expect(
		Boolean(replayUser) === Boolean(replayPassword),
		"Set both replay login variables",
	).toBe(true);
	await page.setViewportSize({ width: 1280, height: 720 });
	await waitForPos(page);
	const doctype = await resolveInvoiceDoctype(page);
	await addSingleItem(page, BARCODE);
	await unlockTerminalDialogIfVisible(page);
	const notice = page
		.getByRole("status")
		.filter({
			hasText:
				"Payment methods refreshed. Please review before proceeding.",
		})
		.first();
	if (await notice.isVisible())
		await notice
			.getByRole("button", { name: "Close", exact: true })
			.click();
	await clickWithTerminalUnlockRetry(
		page,
		page.getByTestId("invoice-action-pay"),
	);
	const root = page.getByTestId("payment-root");
	await expect(root).toBeVisible();
	await root.getByRole("button", { name: "Cash", exact: true }).click();
	await establishWarmOnlineState(page);

	const submitPath =
		"**/api/method/posawesome.posawesome.api.invoices.submit_invoice";
	const replayMethod =
		"posawesome.posawesome.api.offline_sync.invoices.submit_invoice_outbox_entry";
	const replayPath = "**/api/method/" + replayMethod;
	let payload: Record<string, unknown> = {};
	let response: { name?: string } | undefined;
	let requestId = "";
	let originalName = "";
	await page.route(replayPath, (route) => route.abort("failed"));
	await page.route(
		submitPath,
		async (route) => {
			const params = new URLSearchParams(
				route.request().postData() || "",
			);
			const invoice = JSON.parse(params.get("invoice") || "{}");
			const data = JSON.parse(params.get("data") || "{}");
			requestId =
				invoice.posa_client_request_id ||
				data.posa_client_request_id ||
				data.client_request_id;
			payload = { client_request_id: requestId, invoice, data };
			const result = await route.fetch();
			response = (await result.json()).message;
			await route.abort("connectionreset");
		},
		{ times: 1 },
	);

	const secondTerminal =
		replayUser && replayPassword
			? await browser.newContext({
					baseURL,
					storageState: { cookies: [], origins: [] },
				})
			: undefined;
	try {
		let replayPage = page;
		if (secondTerminal && replayUser && replayPassword) {
			const login = await secondTerminal.request.post(
				"/api/method/login",
				{
					form: { usr: replayUser, pwd: replayPassword },
				},
			);
			expect(login.ok(), "Independent terminal login").toBe(true);
			const firstSid = (await page.context().cookies()).find(
				({ name }) => name === "sid",
			);
			const secondSid = (await secondTerminal.cookies()).find(
				({ name }) => name === "sid",
			);
			expect(
				Boolean(
					firstSid && secondSid && firstSid.value !== secondSid.value,
				),
			).toBe(true);
			replayPage = await secondTerminal.newPage();
			await replayPage.goto(POS_PATH, { waitUntil: "domcontentloaded" });
			await replayPage.waitForFunction(
				() => typeof (window as any).frappe?.call === "function",
			);
			expect(
				await callFrappe(replayPage, "frappe.auth.get_logged_user"),
			).toBe(replayUser);
		}
		await root.getByTestId("payment-submit").click();
		await expect
			.poll(() => response?.name || "", { timeout: 30_000 })
			.not.toBe("");
		expect(requestId).toBeTruthy();
		originalName = response?.name || "";
		await expect
			.poll(
				async () =>
					(
						await findSubmittedInvoiceByRequestId(
							page,
							doctype,
							requestId,
						)
					)?.name,
				{ timeout: 40_000 },
			)
			.toBe(originalName);
		await expect
			.poll(() => hasDurableInvoiceIntent(page, requestId))
			.toBe(true);
		const readInvoice = () =>
			callFrappe(page, "frappe.client.get", {
				doctype,
				name: originalName,
			});
		const before = await readInvoice();
		const ledgerRows = (
			ledgerDoctype: string,
			fields: string[],
			filters: Record<string, unknown>,
		) =>
			callFrappe(page, "frappe.client.get_list", {
				doctype: ledgerDoctype,
				fields,
				filters: {
					voucher_type: doctype,
					voucher_no: originalName,
					is_cancelled: 0,
					...filters,
				},
				order_by: "name asc",
				limit_page_length: 0,
			});
		const readStock = () =>
			ledgerRows("Stock Ledger Entry", ["name", "actual_qty"], {
				item_code: ITEM_CODE,
			});
		const readGl = () =>
			ledgerRows("GL Entry", ["name", "account", "debit", "credit"], {});
		const stockBefore = secondTerminal ? await readStock() : undefined;
		const glBefore = secondTerminal ? await readGl() : undefined;
		if (secondTerminal) {
			expect(stockBefore).toHaveLength(1);
			expect(Number(stockBefore[0].actual_qty)).toBe(
				-Number(before.items[0].stock_qty),
			);
			const payment = before.payments.find(
				(row: { mode_of_payment: string }) =>
					row.mode_of_payment === "Cash",
			);
			expect(payment?.account).toBeTruthy();
			const cashRows = glBefore.filter(
				(row: { account: string }) => row.account === payment.account,
			);
			expect(cashRows).toHaveLength(1);
			expect(Number(cashRows[0].debit) - Number(cashRows[0].credit)).toBe(
				Number(before.base_paid_amount),
			);
		}
		await page.unroute(replayPath);
		const results = await Promise.all([
			callFrappe(page, replayMethod, payload),
			callFrappe(replayPage, replayMethod, payload),
		]);
		for (const replay of results) {
			expect(replay.acknowledged).toBe(true);
			expect(replay.invoice.name).toBe(originalName);
			expect(replay.client_request_id).toBe(requestId);
		}
		const after = await readInvoice();
		expect([
			after.posting_date,
			after.posting_time,
			after.grand_total,
			after.paid_amount,
		]).toEqual([
			before.posting_date,
			before.posting_time,
			before.grand_total,
			before.paid_amount,
		]);
		const count = await callFrappe(page, "frappe.client.get_count", {
			doctype,
			filters: { docstatus: 1, posa_client_request_id: requestId },
		});
		expect(count).toBe(1);
		if (secondTerminal) {
			expect(await readStock()).toEqual(stockBefore);
			expect(await readGl()).toEqual(glBefore);
			console.log(
				"Separate authenticated sessions preserved one stock movement and one cash GL posting.",
			);
		}
		console.log(
			"POS-05 confirmed lost response, durable intent, and two acknowledged retries for exactly one submitted invoice.",
		);
	} finally {
		await page.unroute(replayPath);
		await secondTerminal?.close();
		await cancelInvoice(
			page,
			doctype,
			originalName || response?.name || "",
		);
	}
});

const offlineReplayCases = [
	{
		title: "offline sale survives a Chromium restart and replays once",
		conflict: null,
	},
	{
		title: "offline replay retains a stock conflict in Invoice Sync",
		conflict: "stock",
	},
	{
		title: "offline replay retains a credit conflict in Invoice Sync",
		conflict: "credit",
	},
] as const;

for (const { title, conflict } of offlineReplayCases) {
	test(title, ({ context, baseURL, page }) =>
		verifyOfflineReplay({ context, baseURL, page }, conflict),
	);
}

async function verifyOfflineReplay(
	{
		context,
		baseURL,
		page: observer,
	}: { context: BrowserContext; baseURL?: string; page: Page },
	conflict: (typeof offlineReplayCases)[number]["conflict"],
) {
	test.skip(
		(conflict
			? process.env.POSA_COUNTER_GRID_CONFLICT_E2E
			: process.env.POSA_COUNTER_GRID_RESTART_E2E) !== "1",
		"Enable the corresponding live offline replay test for a disposable fixture.",
	);
	test.setTimeout(150_000);
	const cashier = process.env.POSA_E2E_CASHIER;
	const pin = process.env.POSA_E2E_CASHIER_PIN;
	expect(
		cashier && pin,
		"A prepared fixture cashier and PIN are required",
	).toBeTruthy();
	const directory = await mkdtemp(join(tmpdir(), "posa-restart-"));
	const cookies = await context.cookies();
	const launch = () =>
		chromium.launchPersistentContext(directory, {
			baseURL,
			viewport: { width: 1280, height: 720 },
		});
	let browser = await launch();
	let page = browser.pages()[0];
	let invoiceName = "";
	let requestId = "";
	let undoConflict: (() => Promise<unknown>) | undefined;
	let restoreCreditSale: (() => Promise<unknown>) | undefined;
	type QueuedSale = {
		payload: {
			invoice: {
				posa_client_request_id: string;
				posting_date: string;
				posting_time: string;
				grand_total: number;
				company: string;
				customer: string;
				items: { warehouse: string }[];
			};
		};
	};
	const readQueue = () =>
		page.evaluate(
			() =>
				new Promise<QueuedSale[]>((resolve, reject) => {
					const request = indexedDB.open("posawesome_offline");
					request.onerror = () => reject(request.error);
					request.onsuccess = () => {
						const db = request.result;
						if (!db.objectStoreNames.contains("write_queue")) {
							db.close();
							resolve([]);
							return;
						}
						const read = db
							.transaction("write_queue")
							.objectStore("write_queue")
							.getAll();
						read.onsuccess = () => {
							db.close();
							resolve(
								read.result.filter(
									(row) =>
										row.entity_type === "invoice" &&
										row.status !== "synced",
								),
							);
						};
						read.onerror = () => {
							db.close();
							reject(read.error);
						};
					};
				}),
		);
	try {
		if (conflict) {
			await observer.goto(POS_PATH, {
				waitUntil: "domcontentloaded",
			});
			await observer.waitForFunction(
				() => typeof (window as any).frappe?.call === "function",
			);
		}
		if (conflict === "credit") {
			const profile = await callFrappe(observer, "frappe.client.get", {
				doctype: "POS Profile",
				name: PROFILE,
			});
			const setCreditSale = (value: number) =>
				callFrappe(observer, "frappe.client.set_value", {
					doctype: "POS Profile",
					name: PROFILE,
					fieldname: "posa_allow_credit_sale",
					value,
				});
			restoreCreditSale = () =>
				setCreditSale(profile.posa_allow_credit_sale);
			await setCreditSale(1);
		}
		await browser.addCookies(cookies);
		await waitForPos(page);
		await expect(
			page.getByTestId("counter-grid-health-pricing"),
		).toHaveText("Pricing ready", { timeout: 60_000 });
		await expect(page.getByTestId("counter-grid-health-stock")).toHaveText(
			"Stock ready",
			{ timeout: 60_000 },
		);
		await page.getByRole("button", { name: "Open actions menu" }).click();
		await page.getByText("Lock Screen", { exact: true }).click();
		await expect(
			page.locator('[data-test="terminal-lock-dialog"]'),
		).toBeVisible();
		const lock = page.locator('[data-test="terminal-lock-dialog"]');
		await lock
			.locator(".employee-switch-dialog__option")
			.filter({ hasText: cashier! })
			.click();
		await lock.getByRole("textbox", { name: "Cashier PIN" }).fill(pin!);
		await expect(lock).toBeHidden({ timeout: 15_000 });
		console.log("Cashier PIN verified online.");
		await expect(
			page.locator('[data-test="terminal-lock-dialog"]'),
		).toBeHidden();
		await addSingleItem(page, BARCODE);
		console.log("Item in cart before disconnect.");
		await browser.setOffline(true);
		await expect
			.poll(() => page.evaluate(() => navigator.onLine))
			.toBe(false);
		await clickWithTerminalUnlockRetry(
			page,
			page.getByTestId("invoice-action-pay"),
		);
		const root = page.getByTestId("payment-root");
		await expect(root).toBeVisible();
		if (conflict === "credit") {
			await root.getByText("Credit Sale?", { exact: true }).click();
		} else {
			await root
				.getByRole("button", { name: "Cash", exact: true })
				.click();
		}
		await root.getByTestId("payment-submit").click();
		console.log("Pressed Submit while offline.");
		await expect(
			page.getByText("Invoice saved offline", { exact: true }),
		).toBeVisible();
		await expect.poll(async () => (await readQueue()).length).toBe(1);
		const [entry] = await readQueue();
		const invoice = entry.payload.invoice;
		requestId = invoice.posa_client_request_id;
		expect(requestId).toBeTruthy();
		expect(invoice.posting_date).toBeTruthy();
		expect(invoice.posting_time).toBeTruthy();
		console.log("Offline browser queued the sale.");
		if (conflict) {
			if (conflict === "stock") {
				const profile = await callFrappe(
					observer,
					"frappe.client.get",
					{
						doctype: "POS Profile",
						name: PROFILE,
					},
				);
				const warehouse =
					invoice.items[0].warehouse || profile.warehouse;
				expect(warehouse).toBeTruthy();
				const [bin] = await callFrappe(
					observer,
					"frappe.client.get_list",
					{
						doctype: "Bin",
						filters: { item_code: ITEM_CODE, warehouse },
						fields: ["actual_qty"],
					},
				);
				expect(Number(bin.actual_qty)).toBeGreaterThan(0);
				const issue = await callFrappe(
					observer,
					"frappe.client.insert",
					{
						doc: {
							doctype: "Stock Entry",
							stock_entry_type: "Material Issue",
							purpose: "Material Issue",
							company: invoice.company,
							items: [
								{
									item_code: ITEM_CODE,
									qty: bin.actual_qty,
									s_warehouse: warehouse,
									expense_account: profile.expense_account,
									cost_center: profile.cost_center,
								},
							],
						},
					},
				);
				undoConflict = async () => {
					const current = await callFrappe(
						observer,
						"frappe.client.get",
						{
							doctype: "Stock Entry",
							name: issue.name,
						},
					);
					if (current.docstatus === 1) {
						await callFrappe(observer, "frappe.client.cancel", {
							doctype: "Stock Entry",
							name: issue.name,
						});
					} else if (current.docstatus === 0) {
						await callFrappe(observer, "frappe.client.delete", {
							doctype: "Stock Entry",
							name: issue.name,
						});
					}
				};
				await callFrappe(observer, "frappe.client.submit", {
					doc: issue,
				});
			} else {
				const customer = await callFrappe(
					observer,
					"frappe.client.get",
					{
						doctype: "Customer",
						name: invoice.customer,
					},
				);
				const originalLimits = customer.credit_limits || [];
				const limits = originalLimits.filter(
					(row: { company: string }) =>
						row.company !== invoice.company,
				);
				await callFrappe(observer, "frappe.client.save", {
					doc: {
						...customer,
						credit_limits: [
							...limits,
							{ company: invoice.company, credit_limit: 1 },
						],
					},
				});
				undoConflict = async () => {
					const current = await callFrappe(
						observer,
						"frappe.client.get",
						{ doctype: "Customer", name: invoice.customer },
					);
					await callFrappe(observer, "frappe.client.save", {
						doc: { ...current, credit_limits: originalLimits },
					});
				};
			}
			const replayResponse = page.waitForResponse(
				(response) =>
					response.url().endsWith(".submit_invoice_outbox_entry"),
				{ timeout: 60_000 },
			);
			await browser.setOffline(false);
			const rejection = await replayResponse;
			expect(rejection.ok()).toBe(false);
			const responseBody = await rejection.json();
			expect(responseBody._server_messages).toMatch(
				conflict === "stock" ? /available_qty/ : /credit limit/i,
			);
			await page
				.getByRole("button", { name: /View invoice sync/i })
				.first()
				.click();
			const row = page
				.getByRole("dialog")
				.getByRole("row")
				.filter({ hasText: requestId });
			await expect(row).toBeVisible();
			const error =
				conflict === "stock"
					? /has only 0 in stock.*requested 1/i
					: /^Please contact your administrator to extend the credit limits/i;
			await expect(
				row.locator('[data-test="invoice-sync-error"]'),
			).toContainText(error);
			await expect(
				row.getByRole("button", { name: "Retry", exact: true }),
			).toBeVisible();
			expect(
				await findSubmittedInvoiceByRequestId(
					observer,
					"Sales Invoice",
					requestId,
				),
			).toBeNull();
			return;
		}
		await browser.close();

		browser = await launch();
		await browser.addCookies(cookies);
		page = browser.pages()[0];
		const replayPath =
			"**/api/method/posawesome.posawesome.api.offline_sync.invoices.submit_invoice_outbox_entry";
		let releaseReplay!: () => void;
		const replayGate = new Promise<void>((resolve) => {
			releaseReplay = resolve;
		});
		await browser.route(replayPath, async (route) => {
			await replayGate;
			await route.continue();
		});
		try {
			await page.goto(POS_PATH, { waitUntil: "domcontentloaded" });
			await expect
				.poll(async () =>
					(await readQueue()).some(
						(row) =>
							row.payload.invoice.posa_client_request_id ===
							requestId,
					),
				)
				.toBe(true);
			console.log("Restarted Chromium retained the queued identity.");
		} finally {
			releaseReplay();
		}
		await expect
			.poll(
				async () => {
					invoiceName =
						(
							await findSubmittedInvoiceByRequestId(
								page,
								"Sales Invoice",
								requestId,
							)
						)?.name || "";
					return invoiceName;
				},
				{ timeout: 60_000 },
			)
			.not.toBe("");
		const actual = await callFrappe(page, "frappe.client.get", {
			doctype: "Sales Invoice",
			name: invoiceName,
		});
		expect(actual.posting_date).toBe(invoice.posting_date);
		expect(String(actual.posting_time).split(".")[0]).toBe(
			String(invoice.posting_time).split(".")[0],
		);
		expect(actual.grand_total).toBe(invoice.grand_total);
		expect(actual.paid_amount).toBeCloseTo(invoice.grand_total, 2);
		expect(
			await callFrappe(page, "frappe.client.get_count", {
				doctype: "Sales Invoice",
				filters: {
					docstatus: 1,
					posa_client_request_id: requestId,
				},
			}),
		).toBe(1);
		await expect
			.poll(async () =>
				(await readQueue()).some(
					(row) =>
						row.payload.invoice.posa_client_request_id ===
						requestId,
				),
			)
			.toBe(false);
		console.log(
			"Reconnected: exactly one submitted invoice preserved the queue time and amount.",
		);
	} finally {
		try {
			if (conflict && requestId) {
				const submitted = await findSubmittedInvoiceByRequestId(
					observer,
					"Sales Invoice",
					requestId,
				);
				if (submitted)
					await cancelInvoice(
						observer,
						"Sales Invoice",
						submitted.name,
					);
			} else if (invoiceName) {
				await cancelInvoice(page, "Sales Invoice", invoiceName);
			}
		} finally {
			try {
				await browser.close();
			} finally {
				try {
					await undoConflict?.();
				} finally {
					try {
						await restoreCreditSale?.();
					} finally {
						await rm(directory, {
							recursive: true,
							force: true,
						});
					}
				}
			}
		}
	}
}

test("cashier collects a credit sale in two payments", async ({ page }) => {
	test.skip(
		process.env.POSA_COUNTER_GRID_COLLECTION_E2E !== "1",
		"Enable collections verification on a disposable fixture.",
	);
	await page.setViewportSize({ width: 1280, height: 800 });
	await waitForPos(page);
	const profile = await callFrappe(page, "frappe.client.get", {
		doctype: "POS Profile",
		name: PROFILE,
	});
	const fields = [
		"posa_allow_credit_sale",
		"posa_show_customer_balance",
		"posa_use_pos_awesome_payments",
		"posa_allow_make_new_payments",
		"posa_allow_reconcile_payments",
	];
	const setProfileFields = (values: Record<string, number>) =>
		callFrappe(page, "frappe.client.set_value", {
			doctype: "POS Profile",
			name: PROFILE,
			fieldname: values,
		});
	const readDocument = (doctype: string, name: string) =>
		callFrappe(page, "frappe.client.get", { doctype, name });
	const paymentEntries: string[] = [];
	let invoiceName = "";
	try {
		await setProfileFields(
			Object.fromEntries(fields.map((key) => [key, 1])),
		);
		await waitForPos(page);
		await page
			.getByRole("button", { name: "Credit summary", exact: true })
			.click();
		const creditDialog = page.getByRole("dialog").filter({
			hasText: "Customer credit summary",
		});
		await expect(creditDialog).toContainText(profile.company);
		await expect(creditDialog).toContainText("Outstanding invoices");
		await creditDialog
			.getByRole("button", { name: "Close", exact: true })
			.click();
		await expect(creditDialog).toBeHidden();
		await addSingleItem(page, BARCODE);
		await establishWarmOnlineState(page);
		await clickWithTerminalUnlockRetry(
			page,
			page.getByTestId("invoice-action-pay"),
		);
		const root = page.getByTestId("payment-root");
		await root.getByText("Credit Sale?", { exact: true }).click();
		await root.getByText("7 days", { exact: true }).click();
		const dueDate = root.getByPlaceholder("Due Date");
		await expect(dueDate).toHaveValue(/^\d{2}-\d{2}-\d{4}$/);
		const [day, month, year] = (await dueDate.inputValue()).split("-");

		const saleResponse = page.waitForResponse((response) =>
			response.url().endsWith(".invoices.submit_invoice"),
		);
		await root.getByTestId("payment-submit").click();
		const sale = await (await saleResponse).json();
		invoiceName = sale.message?.name || "";
		expect(invoiceName).toBeTruthy();
		const invoice = await readDocument("Sales Invoice", invoiceName);
		expect(invoice.docstatus).toBe(1);
		expect(invoice.due_date).toBe([year, month, day].join("-"));
		const expectedDue = new Date(invoice.posting_date + "T00:00:00Z");
		expectedDue.setUTCDate(expectedDue.getUTCDate() + 7);
		expect(invoice.due_date).toBe(expectedDue.toISOString().slice(0, 10));
		expect(invoice.debit_to).toBeTruthy();
		expect(Number(invoice.paid_amount)).toBe(0);
		const total = Number(invoice.grand_total);
		expect(Number(invoice.outstanding_amount)).toBeCloseTo(total, 2);
		expect(total).toBeGreaterThan(1);

		await expect(root).toBeHidden();
		await page
			.getByRole("button", { name: "Invoices", exact: true })
			.click();
		const invoiceManagement = page.getByTestId("invoice-management-dialog");
		await invoiceManagement.getByRole("tab", { name: /Unpaid/ }).click();
		await invoiceManagement
			.getByRole("button", { name: "List", exact: true })
			.click();
		await invoiceManagement
			.getByRole("row")
			.filter({ hasText: invoiceName })
			.getByRole("button", { name: "Add payment to invoice" })
			.click();
		await expect(
			page.getByRole("button", { name: "Receive", exact: true }),
		).toBeVisible();

		const paymentMethod =
			"posawesome.posawesome.api.payment_entry.process_pos_payment";
		const paymentPath = "/api/method/" + paymentMethod;
		const paymentResponse = () =>
			page.waitForResponse(
				(response) => response.url().endsWith(paymentPath),
				{ timeout: 30_000 },
			);
		let remaining = total;
		for (const amount of [1, Number((total - 1).toFixed(2))]) {
			const invoiceRow = page
				.getByRole("row")
				.filter({ hasText: invoiceName });
			const selected = invoiceRow.getByRole("checkbox");
			if (remaining === total) {
				await expect(selected).toBeChecked();
			} else {
				await expect(selected).not.toBeChecked();
				await invoiceRow.click();
			}

			const cashCard = page.locator(".new-payment-card").filter({
				has: page.getByText("Cash", { exact: true }),
			});
			await cashCard.getByRole("spinbutton").fill(String(amount));
			const responsePromise = paymentResponse();
			await page
				.getByRole("button", { name: "Submit", exact: true })
				.click();
			const response = await responsePromise;
			const result = await response.json();
			const entries = result.message?.new_payments_entry || [];
			paymentEntries.push(
				...entries.map((entry: { name: string }) => entry.name),
			);
			expect(entries).toHaveLength(1);
			const payment = await readDocument(
				"Payment Entry",
				entries[0].name,
			);
			expect(payment.docstatus).toBe(1);
			expect(payment.paid_from).toBe(invoice.debit_to);
			expect(payment.company).toBe(invoice.company);
			expect(payment.references).toHaveLength(1);
			expect(payment.references[0].reference_name).toBe(invoiceName);
			expect(Number(payment.references[0].allocated_amount)).toBeCloseTo(
				amount,
				2,
			);
			remaining -= amount;
			await expect
				.poll(async () =>
					Number(
						(await readDocument("Sales Invoice", invoiceName))
							.outstanding_amount,
					),
				)
				.toBeCloseTo(remaining, 2);
			const summary = page
				.locator(".modal.show")
				.filter({ hasText: entries[0].name });
			await summary.locator(".btn-modal-close").click();
			await expect(summary).toBeHidden();
			if (amount === 1 && remaining > 0) {
				const creditSummary = await callFrappe(
					page,
					"posawesome.posawesome.api.customers.get_customer_credit_summary",
					{
						customer: invoice.customer,
						pos_profile: PROFILE,
						company: invoice.company,
					},
				);
				expect(
					creditSummary.outstanding[invoice.party_account_currency],
				).toBeCloseTo(remaining, 2);
				expect(creditSummary.overdue).toEqual({});
				expect(creditSummary.last_payment).toMatchObject({
					amount,
					currency: invoice.party_account_currency,
				});
				const request = response.request();
				const form = new URLSearchParams(request.postData() || "");
				const payload = JSON.parse(form.get("payload") || "{}");
				expect(payload.company).toBe(invoice.company);
				expect(payload.selected_invoices).toHaveLength(1);
				payload.selected_invoices[0].outstanding_amount = remaining;
				payload.total_selected_invoices = remaining;
				const assertRejected = async (
					company: string,
					reason: RegExp,
				) => {
					const client_request_id = randomUUID();
					const rejected = await page.request.post(paymentPath, {
						headers: {
							"X-Frappe-CSRF-Token": (await request.allHeaders())[
								"x-frappe-csrf-token"
							],
						},
						form: {
							payload: JSON.stringify({
								...payload,
								company,
								client_request_id,
							}),
						},
					});
					expect(rejected.status()).toBe(403);
					const error = await rejected.json();
					expect(error._server_messages).toMatch(reason);
					expect(
						await callFrappe(page, "frappe.client.get_count", {
							doctype: "Payment Entry",
							filters: {
								posa_client_request_id: client_request_id,
							},
						}),
					).toBe(0);
					const unchanged = await readDocument(
						"Sales Invoice",
						invoiceName,
					);
					expect(Number(unchanged.outstanding_amount)).toBeCloseTo(
						remaining,
						2,
					);
				};
				const [otherCompany] = await callFrappe(
					page,
					"frappe.client.get_list",
					{
						doctype: "Company",
						fields: ["name"],
						filters: { name: ["!=", invoice.company] },
						limit_page_length: 1,
					},
				);
				await assertRejected(
					otherCompany?.name || "Unrelated POS fixture company",
					/not available for company/i,
				);
				const cashier = process.env.POSA_E2E_CASHIER;
				const pin = process.env.POSA_E2E_CASHIER_PIN;
				expect(
					cashier && pin,
					"Prepared fixture cashier credentials are required",
				).toBeTruthy();
				await callFrappe(
					page,
					"posawesome.posawesome.api.employees.lock_terminal",
					{
						pos_profile: PROFILE,
					},
				);
				try {
					await assertRejected(
						invoice.company,
						/terminal is locked/i,
					);
				} finally {
					const unlocked = await callFrappe(
						page,
						"posawesome.posawesome.api.employees.verify_terminal_employee_pin",
						{ pos_profile: PROFILE, user: cashier, pin },
					);
					expect(unlocked.terminal_state.locked).toBe(false);
				}
			}
		}
	} finally {
		try {
			for (const paymentName of paymentEntries.reverse()) {
				await cancelInvoice(page, "Payment Entry", paymentName);
			}
			await cancelInvoice(page, "Sales Invoice", invoiceName);
		} finally {
			await setProfileFields(
				Object.fromEntries(
					fields.map((key) => [key, Number(profile[key] || 0)]),
				),
			);
		}
	}
});

test("retail checkout and wholesale details share the same cart on tablet", async ({
	page,
}) => {
	test.skip(
		process.env.POSA_COUNTER_GRID_PRESETS_E2E !== "1",
		"Enable the layout check on a disposable Counter Grid fixture.",
	);
	await page.setViewportSize({ width: 1280, height: 800 });
	await waitForPos(page);
	const profile = await callFrappe(page, "frappe.client.get", {
		doctype: "POS Profile",
		name: PROFILE,
	});
	const setProfileFields = (values: Record<string, number>) =>
		callFrappe(page, "frappe.client.set_value", {
			doctype: "POS Profile",
			name: PROFILE,
			fieldname: values,
		});
	try {
		await setProfileFields({
			posa_allow_credit_sale: 1,
			posa_default_card_view: 1,
			posa_allow_customer_purchase_order: 1,
		});
		await waitForPos(page);
		const entry = page.getByTestId("counter-grid-item-entry");
		await page.keyboard.press("F2");
		await expect(entry).toBeFocused();
		await addSingleItem(page, BARCODE);
		const row = page.getByTestId(`cart-row-${ITEM_CODE}`);
		const quantity = row.getByRole("textbox", { name: "Quantity" });
		await quantity.fill("2");
		await quantity.press("Enter");
		await expect(quantity).toHaveValue(/^2(?:\.0+)?$/);

		await establishWarmOnlineState(page);
		await page.keyboard.press("F9");
		const payment = page.getByTestId("payment-root");
		await expect(payment).toBeVisible();
		await payment
			.getByRole("button", { name: "Cash", exact: true })
			.click();
		await expect(
			payment.getByTestId("payment-submit-print"),
		).toHaveAttribute("aria-keyshortcuts", /Control\+Shift\+Enter/);
		await payment.getByTestId("payment-cancel").click();
		await expect(payment).toBeHidden();

		await page.setViewportSize({ width: 1024, height: 800 });
		await expect(page.getByTestId("counter-grid-pos")).toBeVisible();
		await expect(quantity).toHaveValue(/^2(?:\.0+)?$/);

		await page.setViewportSize({ width: 1000, height: 800 });
		const card = page.getByTestId("classic-invoice");
		await expect(card).toHaveCount(1);
		await expect(page.getByTestId("counter-grid-pos")).toHaveCount(0);
		await expect(page.locator(".items-card-container")).toBeVisible();
		await page.locator(".mobile-pos-dock__item--cart").click();
		await expect(card).toBeVisible();
		await expect(
			card.getByRole("combobox", { name: "Customer", exact: true }),
		).toBeVisible();
		await expect(quantity).toHaveValue(/^2(?:\.0+)?$/);
		await expect(row.locator('[data-column-key="uom"]')).toBeVisible();
		await expect(row.locator('[data-column-key="rate"]')).toBeVisible();
		await clickWithTerminalUnlockRetry(
			page,
			card.getByTestId("invoice-action-pay"),
		);
		await expect(
			payment.getByRole("textbox", {
				name: "Purchase Order",
				exact: true,
			}),
		).toBeVisible();
		await payment.getByText("Credit Sale?", { exact: true }).click();
		await payment.getByText("7 days", { exact: true }).click();
		await expect(payment.getByPlaceholder("Due Date")).toHaveValue(
			/^\d{2}-\d{2}-\d{4}$/,
		);
		await payment.getByTestId("payment-cancel").click();
		await expect(payment).toBeHidden();
		await page.setViewportSize({ width: 1280, height: 800 });
		await expect(entry).toBeVisible();
		await expect(quantity).toHaveValue(/^2(?:\.0+)?$/);
		await row.getByRole("button", { name: "Remove item" }).click();
		await expect(row).toHaveCount(0);
	} finally {
		await setProfileFields({
			posa_allow_credit_sale: Number(profile.posa_allow_credit_sale || 0),
			posa_default_card_view: Number(profile.posa_default_card_view || 0),
			posa_allow_customer_purchase_order: Number(
				profile.posa_allow_customer_purchase_order || 0,
			),
		});
	}
});

test("purchase management shows partial receipt quantities", async ({
	page,
}) => {
	const order = process.env.POSA_E2E_PARTIAL_PURCHASE_ORDER;
	test.skip(
		!order,
		"Provide the disposable purchase order with five ordered and two received.",
	);
	await page.setViewportSize({ width: 1280, height: 800 });
	await waitForPos(page);
	await page
		.getByRole("button", { name: "Toggle navigation drawer" })
		.click();
	await page
		.locator(".drawer-custom")
		.getByText("Purchase Order", { exact: true })
		.click();
	await page
		.getByRole("button", { name: "Purchase Mgmt", exact: true })
		.click();
	const row = page
		.locator(".purchase-management-table")
		.getByRole("row")
		.filter({ hasText: order! });
	await row.getByRole("button", { name: "View details" }).click();
	const preview = page.getByRole("dialog").filter({
		has: page.locator(".purchase-management-preview"),
	});
	await expect(
		preview.getByRole("columnheader", { name: "Received", exact: true }),
	).toBeVisible();
	const cells = preview
		.getByRole("row")
		.filter({ hasText: ITEM_CODE })
		.getByRole("cell");
	await expect(cells.nth(1)).toHaveText("5");
	await expect(cells.nth(2)).toHaveText("2");
	await expect(cells.nth(3)).toHaveText("3");
	await page.keyboard.press("Escape");
	await expect(preview).toBeHidden();
	await row.getByRole("button", { name: "Receive", exact: true }).click();
	await expect(
		page.locator(".purchase-action-table").getByRole("spinbutton"),
	).toHaveValue("3");
});

test("posting controls wrap inside a narrow card", async ({ page }) => {
	test.skip(
		process.env.POSA_CARD_WRAP_E2E !== "1",
		"Enable the live card width check.",
	);
	await page.setViewportSize({ width: 1280, height: 800 });
	await waitForPos(page);
	const profile = await callFrappe(page, "frappe.client.get", {
		doctype: "POS Profile",
		name: PROFILE,
	});
	const fields = [
		"posa_allow_change_posting_date",
		"posa_show_customer_balance",
		"posa_enable_price_list_dropdown",
		"posa_allow_multi_currency",
		"posa_use_delivery_charges",
		"posa_allow_sales_order",
	];
	const configure = (values: Record<string, number>) =>
		callFrappe(page, "frappe.client.set_value", {
			doctype: "POS Profile",
			name: PROFILE,
			fieldname: values,
		});
	try {
		await configure(Object.fromEntries(fields.map((field) => [field, 1])));
		await waitForPos(page);
		const header = page.locator(".pos-header-bar");
		await expect(
			header.getByRole("button", { name: "Credit summary", exact: true }),
		).toBeVisible();
		for (const direction of ["ltr", "rtl"]) {
			for (const width of [220, 320, 440, 620]) {
				await header.evaluate(
					(element, options) => {
						const card = element as HTMLElement;
						card.style.width = options.width + "px";
						card.style.maxWidth = "100%";
						card.dir = options.direction;
						const amount = card.querySelector(".balance-amount");
						if (amount) amount.textContent = "Rs21,715.520";
					},
					{ width, direction },
				);
				const layout = await header.evaluate((element) => {
					const columns = [
						...element.querySelectorAll(":scope > .v-row > div"),
					].map((column) => column.getBoundingClientRect());
					const overlap = columns.some((left, index) =>
						columns
							.slice(index + 1)
							.some(
								(right) =>
									Math.min(left.right, right.right) -
										Math.max(left.left, right.left) >
										1 &&
									Math.min(left.bottom, right.bottom) -
										Math.max(left.top, right.top) >
										1,
							),
					);
					const balance =
						element.querySelector(".balance-container")!;
					return {
						overlap,
						overflow: element.scrollWidth > element.clientWidth + 1,
						balanceOverflow:
							balance.scrollWidth > balance.clientWidth + 1,
					};
				});
				expect(layout, direction + " width " + width).toEqual({
					overlap: false,
					overflow: false,
					balanceOverflow: false,
				});
				if (width === 620) {
					const height = await header.evaluate(
						(element) => element.getBoundingClientRect().height,
					);
					expect(height, "posting card stays compact").toBeLessThan(
						160,
					);
					const inline = await header.evaluate((element) => {
						const balance = element
							.querySelector(".balance-chip")!
							.getBoundingClientRect();
						const button = element
							.querySelector(".balance-container .v-btn")!
							.getBoundingClientRect();
						return Math.abs(balance.top - button.top);
					});
					expect(inline).toBeLessThan(12);
				}
			}
		}
		for (const width of [220, 320, 440, 620]) {
			const cards = page.locator(
				".invoice-section-card:not(.invoice-items-card)",
			);
			for (const card of await cards.all()) {
				await card.evaluate((element, value) => {
					const target = element as HTMLElement;
					target.style.width = value + "px";
					target.style.maxWidth = "100%";
				}, width);
				const overlap = await card.evaluate((element) => {
					const columns = [
						...element.querySelectorAll(
							".v-row > [class*='v-col']",
						),
					].map((node) => node.getBoundingClientRect());
					return columns.some((left, index) =>
						columns
							.slice(index + 1)
							.some(
								(right) =>
									Math.min(left.right, right.right) -
										Math.max(left.left, right.left) >
										1 &&
									Math.min(left.bottom, right.bottom) -
										Math.max(left.top, right.top) >
										1,
							),
					);
				});
				expect(overlap, "card width " + width).toBe(false);
			}
		}
	} finally {
		await configure(
			Object.fromEntries(
				fields.map((field) => [field, Number(profile[field] || 0)]),
			),
		);
	}
});

test("invoice items scroll while customer cards stay visible", async ({ page }) => {
	test.skip(process.env.POSA_ITEMS_SCROLL_E2E !== "1", "Enable the item viewport check.");
	await page.setViewportSize({ width: 1280, height: 800 });
	await waitForPos(page);
	await addSingleItem(page, BARCODE);
	const layout = page.locator(".invoice-card-layout");
	await expect(layout).toHaveClass(/invoice-card-layout--bounded/);
	for (const width of [1280, 1000]) {
		await page.setViewportSize({ width, height: 900 });
		if (width < 1024) await page.locator(".mobile-pos-dock__item--cart").click();
		await expect(layout).toHaveClass(/invoice-card-layout--bounded/);
		const result = await layout.evaluate(async (element) => {
			const headers = Array.from(element.querySelectorAll('[data-invoice-card="customer"], [data-invoice-card="posting"]'));
			const table = element.querySelector<HTMLElement>(".posa-items-table-container")!;
			const before = headers.map((header) => header.getBoundingClientRect().top);
			const content = document.createElement("div");
			content.style.height = "1600px";
			table.append(content);
			table.scrollTop = 500;
			await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()));
			const result = {
				scrolled: table.scrollTop > 0,
				headerMoved: headers.some((header, index) => Math.abs(header.getBoundingClientRect().top - before[index]) > 1),
				height: table.clientHeight,
			};
			content.remove();
			return result;
		});
		expect(result.scrolled).toBe(true);
		expect(result.headerMoved).toBe(false);
		expect(result.height).toBeGreaterThan(80);
	}
	await page.setViewportSize({ width: 600, height: 800 });
	await expect(layout).not.toHaveClass(/invoice-card-layout--bounded/);
	await page.setViewportSize({ width: 1280, height: 800 });
	await expect(layout).toHaveClass(/invoice-card-layout--bounded/);
	await page.getByTestId(`cart-row-${ITEM_CODE}`).getByRole("button", { name: "Remove item" }).click();
});


test("header cards align with stacked customer fields", async ({ page }) => {
	test.skip(process.env.POSA_CARD_ALIGN_E2E !== "1", "Enable matching card geometry check.");
	await page.setViewportSize({ width: 1920, height: 950 });
	await waitForPos(page);
	const profile = await callFrappe(page, "frappe.client.get", { doctype: "POS Profile", name: PROFILE });
	const settings = {
		posa_ui_template: "Classic",
		posa_allow_change_posting_date: 1,
		posa_show_customer_balance: 1,
		posa_enable_price_list_dropdown: 1,
		posa_allow_sales_order: 1,
		posa_allow_multi_currency: 0,
		posa_use_delivery_charges: 0,
	};
	const configure = (values: Record<string, unknown>) => callFrappe(page, "frappe.client.set_value", {
		doctype: "POS Profile", name: PROFILE, fieldname: values,
	});
	try {
		await configure(settings);
		await page.goto(POS_PATH, { waitUntil: "domcontentloaded" });
		await ensureAuthoritativeTerminalUnlock(page);
		await expect(page.getByTestId("classic-invoice")).toBeVisible({ timeout: 90_000 });
		await expect(page.locator(".loading-overlay")).toHaveCount(0, { timeout: 90_000 });
		const customer = page.locator('[data-invoice-card="customer"] > .invoice-section-card');
		const posting = page.locator('[data-invoice-card="posting"] > .invoice-section-card');
		for (const direction of ["ltr", "rtl"]) {
			await page.locator('.invoice-card-layout').evaluate((element, value) => { element.dir = value; }, direction);
			await expect.poll(async () => {
				const left = await customer.boundingBox();
				const right = await posting.boundingBox();
				return Math.max(Math.abs(left!.width - right!.width), Math.abs(left!.height - right!.height), Math.abs(left!.y - right!.y));
			}).toBeLessThan(2);
			const fields = customer.locator('.invoice-customer-section > [class*="v-col"]');
			const first = await fields.nth(0).boundingBox();
			const second = await fields.nth(1).boundingBox();
			expect(second!.y).toBeGreaterThanOrEqual(first!.y + first!.height);
			expect(Math.abs(first!.width - second!.width)).toBeLessThan(2);
			const bounds = await customer.boundingBox();
			expect(bounds!.height).toBeLessThan(210);
			expect(bounds!.y + bounds!.height - (second!.y + second!.height)).toBeLessThan(45);
		}
		await page.screenshot({ path: test.info().outputPath("matching-header-cards.png"), fullPage: true });
	} finally {
		await configure(Object.fromEntries(Object.keys(settings).map((key) => [key, profile[key]])));
	}
});


test("safe refresh completes a delayed navigation without reporting failure", async ({ page }) => {
	test.skip(process.env.POSA_SAFE_REFRESH_E2E !== "1", "Enable real reload verification.");
	await page.setViewportSize({ width: 1280, height: 800 });
	await waitForPos(page);
	await expect(page.getByTestId("counter-grid-health-stock")).toHaveText("Stock ready", { timeout: 90_000 });
	await expect(page.getByTestId("counter-grid-health-pricing")).toHaveText("Pricing ready", { timeout: 90_000 });
	await page.evaluate(() => {
		localStorage.setItem("posa_safe_refresh_probe", "retained");
		window.dispatchEvent(new CustomEvent("posa:request-safe-refresh", { detail: {}, cancelable: true }));
	});
	const dialog = page.locator('.v-dialog .v-card').filter({ hasText: "Safe Refresh" });
	// Periodic background sync may legitimately hold the gate; retry checks, never bypass it.
	await expect(async () => {
		const retry = dialog.getByRole("button", { name: "Retry checks", exact: true });
		if (await retry.isVisible()) await retry.click();
		await expect(dialog.getByRole("button", { name: "Refresh safely", exact: true })).toBeEnabled({ timeout: 1000 });
	}).toPass({ timeout: 30_000 });
	let release!: () => void;
	const gate = new Promise<void>((resolve) => { release = resolve; });
	const target = new URL(page.url()).pathname;
	await page.route((url) => url.pathname === target, async (route) => {
		const response = await route.fetch({ maxRedirects: 0 });
		await gate;
		await route.fulfill({ response });
	}, { times: 1 });
	try {
		// Capture from the old document: locator actions wait for pending navigation to finish.
		const delayedState = page.evaluate(() => new Promise<{ notice: string; retryEnabled: boolean; text: string }>((resolve) => {
			window.addEventListener("beforeunload", () => {
				window.setTimeout(() => {
					const card = Array.from(document.querySelectorAll('.v-dialog .v-card')).find((element) => element.textContent?.includes("Safe Refresh"))!;
					const retry = Array.from(card.querySelectorAll('button')).find((button) => button.textContent?.includes("Retry refresh"));
					resolve({ notice: card.querySelector('[role="status"]')?.textContent || "", retryEnabled: Boolean(retry && !retry.disabled), text: card.textContent || "" });
				}, 6500);
			}, { once: true });
		}));
		const requested = page.waitForRequest((request) => request.isNavigationRequest());
		await dialog.getByRole("button", { name: "Refresh safely", exact: true }).click({ noWaitAfter: true });
		await requested;
		const state = await delayedState;
		expect(state.notice).toContain("Reload is taking longer than usual");
		expect(state.text).not.toContain("The browser did not finish reloading");
		expect(state.retryEnabled).toBe(true);
		const committed = page.waitForEvent("domcontentloaded");
		release();
		await committed;
		await ensureAuthoritativeTerminalUnlock(page);
		await expect(page.getByTestId("counter-grid-pos")).toBeVisible({ timeout: 90_000 });
		expect(await page.evaluate(() => localStorage.getItem("posa_safe_refresh_probe"))).toBe("retained");
		await expect(page.locator('.v-dialog .v-card').filter({ hasText: "Safe Refresh" })).toHaveCount(0);
	} finally {
		release();
		await page.unrouteAll({ behavior: "wait" });
		await page.evaluate(() => localStorage.removeItem("posa_safe_refresh_probe"));
	}
});


test("counter headers stay inline and barcode Enter adds without search", async ({ page }) => {
	test.skip(process.env.POSA_COUNTER_HEADER_SCAN_E2E !== "1" || !BARCODE, "Enable Counter Grid header/scan verification.");
	await page.setViewportSize({ width: 1740, height: 950 });
	await waitForPos(page);
	const profile = await callFrappe(page, "frappe.client.get", { doctype: "POS Profile", name: PROFILE });
	const fields = ["posa_allow_change_posting_date", "posa_show_customer_balance", "posa_enable_price_list_dropdown", "posa_allow_sales_order"];
	const configure = (values: Record<string, unknown>) => callFrappe(page, "frappe.client.set_value", { doctype: "POS Profile", name: PROFILE, fieldname: values });
	const originalItem = await callFrappe(page, "frappe.client.get", { doctype: "Item", name: ITEM_CODE });
	const barcode = String(Date.now()) + "7";
	const setBarcodes = (barcodes: unknown[]) => callFrappe(page, "frappe.client.set_value", { doctype: "Item", name: ITEM_CODE, fieldname: { barcodes } });
	try {
		await configure(Object.fromEntries(fields.map((field) => [field, 1])));
		await waitForPos(page);
		for (const width of [1740, 1280, 1024]) {
			await page.setViewportSize({ width, height: 950 });
			const layout = page.locator('.invoice-card-layout');
			await expect(layout).toHaveClass(/invoice-card-layout--inline-headers/);
			await expect.poll(async () => layout.evaluate((element) => {
				const navbar = document.querySelector('[data-test="pos-navbar"]')!.getBoundingClientRect();
				return element.querySelector("[data-invoice-card]")!.getBoundingClientRect().top - navbar.bottom;
			})).toBeGreaterThanOrEqual(0);
			const height = await layout.locator('[data-invoice-card="posting"]').evaluate((element) => element.getBoundingClientRect().height);
			expect(height).toBeLessThan(width === 1740 ? 90 : 160);
			if (width === 1740) {
				for (const selector of ['.invoice-customer-section', '.pos-header-bar']) {
					const spread = await layout.locator(selector).evaluate((element) => {
						const columns = element.matches('.pos-header-bar') ? element.querySelectorAll(':scope > .v-row > div') : element.children;
						const top = Array.from(columns).map((column) => column.getBoundingClientRect().top);
						return Math.max(...top) - Math.min(...top);
					});
					expect(spread).toBeLessThan(10);
				}
			}
		}
		await page.setViewportSize({ width: 1740, height: 950 });
		await expect(page.getByTestId("counter-grid-health-stock")).toHaveText("Stock ready", { timeout: 90_000 });
		await expect(page.getByTestId("counter-grid-health-pricing")).toHaveText("Pricing ready", { timeout: 90_000 });
		await setBarcodes([...(originalItem.barcodes || []), { barcode, uom: originalItem.stock_uom }]);
		for (const query of [BARCODE!, barcode]) {
			const entry = page.getByTestId("counter-grid-item-entry");
			await entry.fill(query);
			await entry.press("Enter");
			const row = page.getByTestId(`cart-row-${ITEM_CODE}`);
			await expect(row).toBeVisible({ timeout: 30_000 });
			await expect(page.locator('.counter-item-search-dialog.v-overlay--active')).toHaveCount(0);
			await expect.poll(async () => page.locator('[data-invoice-card="customer"]').evaluate((element) => {
				return element.getBoundingClientRect().top - document.querySelector('[data-test="pos-navbar"]')!.getBoundingClientRect().bottom;
			})).toBeGreaterThanOrEqual(0);
			await expect(row.getByRole("textbox", { name: "Quantity" })).toHaveValue(/^1(?:\.0+)?$/);
			await row.getByRole("button", { name: "Remove item" }).click();
		}
		await page.screenshot({ path: test.info().outputPath("counter-inline-header.png"), fullPage: true });
	} finally {
		await setBarcodes(originalItem.barcodes || []);
		await configure(Object.fromEntries(fields.map((field) => [field, Number(profile[field] || 0)])));
	}
});
