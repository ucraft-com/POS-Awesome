// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import SettingsCenter from "../src/posapp/components/settings/SettingsCenter.vue";
import {
	settingValue,
	settingsOwnerLink,
	type SettingEntry,
} from "../src/posapp/services/settingsService";
const service = vi.hoisted(() => ({ context: vi.fn(), read: vi.fn() }));
vi.mock("../src/posapp/services/settingsService", async (importOriginal) => ({
	...(await importOriginal<object>()),
	settingsService: service,
}));
const row = {
	id: "POS Profile.rate",
	field: "rate",
	label: "Rate permission",
	type: "Check",
	category: "sales",
	scope: "setup",
	ui_section: "Rates",
	source_doctype: "POS Profile",
	available: true,
	status: "current",
	value: 0,
	owner: { doctype: "POS Profile", name: "A/B" },
} as SettingEntry;
const profiles = [
	{ name: "Counter A", company: "Company A" },
	{ name: "Counter B", company: "Company B" },
];
const snapshot = (name = "Counter A", value: unknown = 0) => ({
	profile: profiles.find((p) => p.name === name),
	categories: { sales: "Sales & Pricing", stock: "Stock" },
	settings: [{ ...row, value }],
	revision: name,
	read_only: true,
});
let wrapper: ReturnType<typeof mount> | undefined;
beforeEach(() => {
	vi.clearAllMocks();
	Object.defineProperty(navigator, "onLine", {
		value: true,
		configurable: true,
	});
	service.context.mockResolvedValue({ profiles });
	service.read.mockResolvedValue(snapshot());
});
afterEach(() => wrapper?.unmount());

describe("live Settings Center", () => {
	it("preserves false, zero, empty and unavailable values without invented defaults", () => {
		expect(settingValue(row)).toBe("Off");
		expect(settingValue({ ...row, type: "Int" })).toBe("0");
		expect(settingValue({ ...row, type: "Data", value: "" })).toBe(
			"Not set",
		);
		expect(
			settingValue({
				...row,
				available: false,
				status: "not_installed",
				value: 1,
			}),
		).toBe("Not installed on this site");
		expect(settingsOwnerLink(row)).toBe("/app/pos-profile/A%2FB");
	});
	it("shows current authorized values, filters and links without mounting checkout", async () => {
		wrapper = mount(SettingsCenter);
		await flushPromises();
		expect(service.read).toHaveBeenCalledWith(profiles[0]);
		expect(wrapper.text()).toContain("Off");
		await wrapper
			.get('[aria-label="Search all settings"]')
			.setValue("no-match");
		expect(wrapper.text()).toContain("No settings in this scope");
		expect(wrapper.find('input[type="checkbox"]').exists()).toBe(false);
	});
	it("clears old values on company change and discards a late response", async () => {
		wrapper = mount(SettingsCenter);
		await flushPromises();
		let resolve: (v: unknown) => void = () => {};
		service.read.mockReturnValueOnce(
			new Promise((r) => {
				resolve = r;
			}),
		);
		await wrapper.get('[aria-label="Company"]').setValue("Company B");
		expect(wrapper.text()).not.toContain("Rate permission");
		Object.defineProperty(navigator, "onLine", {
			value: false,
			configurable: true,
		});
		window.dispatchEvent(new Event("offline"));
		await flushPromises();
		resolve(snapshot("Counter B", 1));
		await flushPromises();
		expect(wrapper.text()).toContain("Connect to the server");
		expect(wrapper.text()).not.toContain("Rate permission");
	});
	it("shows authorization failure and never retains a previous snapshot", async () => {
		wrapper = mount(SettingsCenter);
		await flushPromises();
		service.context.mockRejectedValueOnce(
			new Error("Manager access required"),
		);
		await wrapper
			.findAll("button")
			.find((b) => b.text() === "Refresh settings")!
			.trigger("click");
		await flushPromises();
		expect(wrapper.get('[role="alert"]').text()).toContain(
			"Manager access required",
		);
		expect(wrapper.text()).not.toContain("Rate permission");
	});
});
