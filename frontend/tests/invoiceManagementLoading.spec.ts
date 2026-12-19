// @vitest-environment jsdom

import { describe, expect, it, vi } from "vitest";

vi.mock("../src/posapp/composables/core/useTheme", () => ({
	useTheme: () => ({ isDark: { value: false } }),
}));

vi.mock("../src/posapp/composables/core/useResponsive", () => ({
	useResponsive: () => ({ windowWidth: { value: 1400 } }),
}));

vi.mock("../src/offline/index", () => ({ isOffline: () => false }));

vi.mock("../src/posapp/plugins/print", () => ({
	appendDebugPrintParam: (url: string) => url,
	isDebugPrintEnabled: () => false,
	silentPrint: vi.fn(),
	watchPrintWindow: vi.fn(),
}));

vi.mock("../src/posapp/services/qzTray", () => ({
	printDocumentViaQz: vi.fn(),
}));

import InvoiceManagement from "../src/posapp/components/pos/flows/InvoiceManagement.vue";

describe("InvoiceManagement tab loading", () => {
	it("loads only the active tab and shares history data with returns", async () => {
		const context = {
			invoiceManagementDialog: true,
			activeTab: "history",
			loadingTab: null,
			loadedTabs: {
				history: true,
				partial: true,
				drafts: true,
				returns: true,
			},
			resetPagination: vi.fn(),
			invalidateInvoicePages: vi.fn(),
			resetLoadedTabs: (InvoiceManagement as any).methods.resetLoadedTabs,
			refreshActiveTab: (InvoiceManagement as any).methods
				.refreshActiveTab,
			loadHistory: vi.fn().mockResolvedValue(undefined),
			loadUnpaidInvoices: vi.fn().mockResolvedValue(undefined),
			loadDrafts: vi.fn().mockResolvedValue(undefined),
			$nextTick: vi.fn(),
		};

		await (InvoiceManagement as any).methods.refreshAll.call(context);

		expect(context.loadHistory).toHaveBeenCalledTimes(1);
		expect(context.loadUnpaidInvoices).not.toHaveBeenCalled();
		expect(context.loadDrafts).not.toHaveBeenCalled();
		expect(context.loadedTabs.history).toBe(true);
		expect(context.loadedTabs.returns).toBe(true);
		expect(context.loadedTabs.partial).toBe(false);
		expect(context.loadedTabs.drafts).toBe(false);
	});
});

describe("All profiles invoice paging", () => {
	const { methods, computed, watch } = InvoiceManagement as any;
	function setup() {
		return {
			...methods,
			activeTab: "history",
			allProfiles: true,
			invoiceManagementDialog: true,
			posProfile: { name: "Counter", company: "Store" },
			historySearch: "  INV-01 ",
			historyStatus: "Paid",
			historyDateFrom: "2026-01-01",
			pageRevision: 0,
			loadedTabs: {},
			tabPages: { history: 4 },
			invoicePages: {},
			refreshRepairCandidates: vi.fn(),
		};
	}
	it("uses the server count and full totals without slicing the page twice", async () => {
		const ctx = setup();
		ctx.pageFilters = computed.pageFilters.call(ctx);
		const rows = [{ name: "INV-010" }];
		const totals = { gross: 123456 };
		const call = vi
			.fn()
			.mockResolvedValue({
				message: { rows, count: 150000, page: 4, totals },
			});
		vi.stubGlobal("frappe", { call });
		try {
			await ctx.refreshActiveTab();
			expect(call).toHaveBeenCalledWith({
				method: "posawesome.posawesome.api.invoice_pages.list_invoice_page",
				args: expect.objectContaining({
					tab: "history",
					pos_profile: "Counter",
					company: "Store",
					search: "INV-01",
					page: 4,
					status: "Paid",
					from_date: "2026-01-01",
				}),
			});
			expect(computed.historyCount.call(ctx)).toBe(150000);
			expect(computed.historyTotals.call(ctx)).toEqual(totals);
			expect(computed.paginatedHistoryInvoices.call(ctx)).toBe(rows);
			expect(ctx.loadedTabs).toEqual({ history: true });
			expect(ctx.refreshRepairCandidates).toHaveBeenCalledWith(rows, 0);
		} finally {
			vi.unstubAllGlobals();
		}
	});
	it("ignores an obsolete response and debounces typing from page one", async () => {
		vi.useFakeTimers();
		const ctx = setup();
		ctx.ensureActiveTabLoaded = vi.fn();
		const initial = computed.pageFilters.call(ctx);
		ctx.pageFilters = initial;
		vi.stubGlobal("frappe", {
			call: vi.fn().mockResolvedValue({ message: { rows: [], page: 4 } }),
		});
		try {
			const pending = ctx.loadInvoicePage("history");
			watch.pageFilters.call(ctx, { ...initial, search: "A" }, initial);
			watch.pageFilters.call(ctx, { ...initial, search: "AB" }, initial);
			await pending;
			expect(ctx.invoicePages).toEqual({});
			expect(ctx.tabPages.history).toBe(1);
			vi.advanceTimersByTime(249);
			expect(ctx.ensureActiveTabLoaded).not.toHaveBeenCalled();
			vi.advanceTimersByTime(1);
			expect(ctx.ensureActiveTabLoaded).toHaveBeenCalledTimes(1);
		} finally {
			vi.useRealTimers();
			vi.unstubAllGlobals();
		}
	});
});
