// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { flushPromises, shallowMount } from "@vue/test-utils";

const offlineMocks = vi.hoisted(() => ({
	getInvoiceRecoveryRows: vi.fn(),
	retryInvoiceRecovery: vi.fn(),
	reconcileRecoveryInvoice: vi.fn(),
	deleteUnsentRecoveryInvoice: vi.fn(async () => undefined),
	getPendingOfflineInvoiceCount: vi.fn(() => 0),
}));

vi.mock("../src/offline/index", () => offlineMocks);

import OfflineInvoicesDialog from "../src/posapp/components/OfflineInvoices.vue";

describe("OfflineInvoicesDialog queue refresh", () => {
	beforeEach(() => {
		offlineMocks.getInvoiceRecoveryRows.mockReset();
		vi.stubGlobal("__", (value: string) => value);
		(window as any).get_currency_symbol = () => "Rs";
	});

	afterEach(() => {
		vi.unstubAllGlobals();
		delete (window as any).get_currency_symbol;
	});

	it("does not claim that pending sales are cleared while the queue is loading or unreadable", async () => {
		let rejectLoad!: (error: Error) => void;
		offlineMocks.getInvoiceRecoveryRows.mockReturnValueOnce(
			new Promise((_, reject) => (rejectLoad = reject)),
		);
		const wrapper = shallowMount(OfflineInvoicesDialog, {
			props: { modelValue: true },
			global: { renderStubDefaultSlot: true },
		});

		expect(wrapper.text()).not.toContain("No pending invoices");
		rejectLoad(new Error("Offline storage cannot be read"));
		await flushPromises();
		expect(wrapper.get('[data-test="invoice-recovery-error"]').text()).toContain("Offline storage cannot be read");
		expect(wrapper.text()).not.toContain("No pending invoices");
	});

	it("reloads the visible list when the shared pending count changes after sync", async () => {
		offlineMocks.getInvoiceRecoveryRows
			.mockReturnValueOnce([
				{
					invoice: {
						customer: "Walk-In",
						posting_date: "2026-09-04",
						grand_total: 270,
					},
				},
			])
			.mockReturnValueOnce([]);

		const wrapper = shallowMount(OfflineInvoicesDialog, {
			props: {
				modelValue: false,
				pendingCount: 1,
			},
		});

		await wrapper.setProps({ modelValue: true });
		expect(offlineMocks.getInvoiceRecoveryRows).toHaveBeenCalledTimes(1);

		await wrapper.setProps({ pendingCount: 0 });
		expect(offlineMocks.getInvoiceRecoveryRows).toHaveBeenCalledTimes(2);
	});
});
