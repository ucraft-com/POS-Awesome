// @vitest-environment jsdom
import { h, defineComponent } from "vue";
import { mount } from "@vue/test-utils";
import { describe, it, expect, vi } from "vitest";
import OwnerActions from "../src/posapp/components/reports/components/OwnerActions.vue";
import Reorder from "../src/posapp/components/reports/components/ReorderSuggestionsSection.vue";
vi.mock("../src/posapp/stores/syncStore", () => ({
	useSyncStore: () => ({ pendingInvoicesCount: 3 }),
}));

const stub = (tag: string) =>
	defineComponent({
		setup(_, { slots }) {
			return () => h(tag, slots.default?.());
		},
	});
const renderOptions = {
	components: {
		VCard: stub("div"),
		VBtn: stub("button"),
		VRow: stub("div"),
		VCol: stub("div"),
		VChip: stub("span"),
	},
};

describe("store operations", () => {
	it("keeps reorder review separate by warehouse and resets selection on refresh", async () => {
		const item = {
			item_code: "Tea",
			current_qty: 1,
			inbound_qty: 4,
			suggested_qty: 5,
			stock_uom: "Kg",
		};
		const wrapper = mount(Reorder, {
			global: renderOptions,
			props: {
				rangeLabel: "June",
				summary: {},
				suggestions: [
					{ ...item, warehouse: "West" },
					{ ...item, warehouse: "East" },
				],
				formatMoney: String,
				formatQuantity: String,
				formatDays: String,
				urgencyLabel: String,
				urgencyColor: String,
			},
		});
		expect(wrapper.text()).toContain("On order: 4");
		await wrapper.findAll("input")[1].setValue(true);
		await wrapper.get("button").trigger("click");
		expect(wrapper.text()).toContain("East");
		expect(wrapper.text()).not.toContain("West");
		await wrapper.setProps({
			suggestions: [{ ...item, warehouse: "North" }],
		});
		expect(wrapper.text()).toContain("North");
		expect(wrapper.find("button").exists()).toBe(false);
	});

	it("links exceptions to records and emits actions for the active dashboard", async () => {
		const handlers = {
			onInventory: vi.fn(),
			onProcurement: vi.fn(),
			onSync: vi.fn(),
		};
		const view = mount(OwnerActions, {
			attrs: handlers,
			global: renderOptions,
			props: {
				reorders: 2,
				lowStock: 1,
				month: "2026-06",
				data: {
					currency: "USD",
					sales_team: [{ person: "Demo", net: 60 }],
					overdue: [
						{
							name: "INV/1",
							doctype: "Sales Invoice",
							currency: "USD",
							outstanding_amount: 45,
							due_date: "2026-05-01",
						},
					],
					cash: [
						{
							name: "Shift 1",
							mode_of_payment: "Cash",
							difference: -2,
						},
					],
				},
			},
		});
		expect(view.findAll("a").map((a) => a.attributes("href"))).toEqual([
			"/app/sales-invoice/INV%2F1",
			"/app/pos-closing-shift/Shift%201",
		]);
		expect(view.text()).toContain("USD 60");
		for (const button of view.findAll("button"))
			await button.trigger("click");
		for (const handler of Object.values(handlers))
			expect(handler).toHaveBeenCalledTimes(1);
	});
});
