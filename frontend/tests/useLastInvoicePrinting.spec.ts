// @vitest-environment jsdom

import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
vi.mock("../src/offline/db", () => ({ isOffline: vi.fn(() => false) }));
vi.mock("../src/posapp/services/offlineReceiptPrint", () => ({
	reprintOfflineReceipt: vi.fn(async () => undefined),
}));

vi.mock("../src/posapp/plugins/print", () => ({
	appendDebugPrintParam: (url: string) => url,
	isDebugPrintEnabled: () => false,
	silentPrint: vi.fn(),
	watchPrintWindow: vi.fn(),
}));

vi.mock("../src/posapp/services/documentPrint", () => ({
	confirmDocumentPrintFallback: vi.fn(() => false),
	printDocumentViaConfiguredQz: vi.fn(),
	shouldUseConfiguredQzDocumentPrinting: (profile: { posa_silent_print?: boolean }) =>
		Boolean(profile.posa_silent_print),
	shouldUseRawDocumentPrinting: () => false,
}));

vi.mock("../src/posapp/services/exchangeReceiptPrint", () => ({
	isExchangeReceiptDocument: (doc: Record<string, any> | null | undefined) =>
		Boolean(doc?.exchange_reference && doc?.return_invoice_doc),
	printExchangeReceipt: vi.fn(),
}));

import { useLastInvoicePrinting } from "../src/posapp/composables/core/useLastInvoicePrinting";
import { printExchangeReceipt } from "../src/posapp/services/exchangeReceiptPrint";
import { useUIStore } from "../src/posapp/stores/uiStore";
import { reprintOfflineReceipt } from "../src/posapp/services/offlineReceiptPrint";
import {
	confirmDocumentPrintFallback,
	printDocumentViaConfiguredQz,
} from "../src/posapp/services/documentPrint";
import { silentPrint } from "../src/posapp/plugins/print";

describe("useLastInvoicePrinting", () => {
	it("keeps an offline request ID out of server print URLs after reconnect", async () => {
		const store = useUIStore(),
			profile = { name: "Main POS", company: "Co" } as any;
		store.setPosProfile(profile);
		store.setLastInvoice("client-request", {
			_posa_offline_request_id: "client-request",
		});
		await useLastInvoicePrinting().printLastInvoice();
		expect(reprintOfflineReceipt).toHaveBeenCalledWith(
			"client-request",
			profile,
		);
	});
	beforeEach(() => {
		setActivePinia(createPinia());
		vi.clearAllMocks();
		vi.stubGlobal("frappe", {
			urllib: { get_base_url: () => "https://example.test" },
		});
	});
	afterEach(() => vi.unstubAllGlobals());

	it("keeps the submitted invoice available for explicit reprint after an ambiguous QZ timeout", async () => {
		const store = useUIStore();
		const profile = { name: "Main POS", posa_silent_print: true } as any;
		const invoice = { name: "SINV-0001", doctype: "Sales Invoice", docstatus: 1 };
		const timeout = new Error("QZ response timed out");
		store.setPosProfile(profile);
		store.setLastInvoice(invoice.name, invoice);
		vi.mocked(printDocumentViaConfiguredQz)
			.mockRejectedValueOnce(timeout)
			.mockResolvedValueOnce(undefined);
		const { printLastInvoice } = useLastInvoicePrinting();

		await printLastInvoice();
		expect(confirmDocumentPrintFallback).toHaveBeenCalledWith(timeout, { raw: false });
		expect(silentPrint).not.toHaveBeenCalled();
		expect(store.lastInvoiceId).toBe(invoice.name);
		expect(printDocumentViaConfiguredQz).toHaveBeenCalledTimes(1);

		await printLastInvoice();
		expect(printDocumentViaConfiguredQz).toHaveBeenCalledTimes(2);
		expect(printDocumentViaConfiguredQz).toHaveBeenNthCalledWith(
			2,
			expect.objectContaining({ doctype: invoice.doctype, name: invoice.name }),
		);
	});

	it("reprints the combined receipt for the last completed exchange", async () => {
		const store = useUIStore();
		const profile = { name: "Main POS", print_format: "Standard" } as any;
		const exchange = {
			name: "SINV-NEW",
			exchange_reference: "POS-EXCH-00001",
			replacement_invoice: "SINV-NEW",
			return_invoice_doc: { name: "SINV-RETURN" },
			exchange_summary: { difference_amount: 50 },
		};
		store.setPosProfile(profile);
		store.setLastInvoice("SINV-NEW", exchange);

		await useLastInvoicePrinting().printLastInvoice();

		expect(printExchangeReceipt).toHaveBeenCalledWith(exchange, profile);
	});
});
