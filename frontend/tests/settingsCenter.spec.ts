// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import SettingsCenter from "../src/posapp/components/settings/SettingsCenter.vue";
import {
	settingValue,
	settingsOwnerLink,
	type SettingEntry,
} from "../src/posapp/services/settingsService";
const push = vi.hoisted(() => vi.fn());
vi.mock("vue-router", () => ({ useRouter: () => ({ push }) }));
const service = vi.hoisted(() => ({
	context: vi.fn(),
	read: vi.fn(),
	save: vi.fn(),
}));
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

it("reviews a disabled switch, protects the setup and keeps rejected changes for correction", async () => {
	const initial = {
		...snapshot(),
		read_only: false,
		settings: [{ ...row, read_only: false, value: 1 }],
	};
	service.read.mockResolvedValueOnce(initial);
	service.save
		.mockRejectedValueOnce(new Error("Settings changed"))
		.mockResolvedValueOnce(snapshot());
	wrapper = mount(SettingsCenter);
	await flushPromises();
	const dialog = wrapper.get("dialog").element as HTMLDialogElement;
	dialog.showModal = () => {
		dialog.open = true;
	};
	dialog.close = () => {
		dialog.open = false;
	};
	await wrapper.get("input[type=checkbox]").setValue(false);
	expect(
		wrapper.get('[aria-label="Company"]').attributes("disabled"),
	).toBeDefined();
	expect(service.save).not.toHaveBeenCalled();
	await wrapper.get(".draft-bar .review").trigger("click");
	expect(dialog.open).toBe(true);
	expect(dialog.textContent).toContain("Company A / Counter A");
	expect(dialog.textContent).toContain("On → Off");
	await wrapper.get("dialog .review").trigger("click");
	await flushPromises();
	expect(dialog.textContent).toContain("Settings changed");
	expect(service.save).toHaveBeenCalledWith(initial, { rate: 0 });
	await wrapper.get("dialog .review").trigger("click");
	await flushPromises();
	expect(dialog.open).toBe(false);
	expect(wrapper.find(".draft-bar").exists()).toBe(false);
	expect(wrapper.text()).toContain("Settings saved");
	expect(push).not.toHaveBeenCalled();
	await wrapper.get(".back-pos").trigger("click");
	expect(push).toHaveBeenCalledWith("/pos");
});

it("reviews credit and partial payment together without changing either implicitly", async () => {
	const fields = ["posa_allow_credit_sale", "posa_allow_partial_payment"];
	service.read.mockResolvedValueOnce({
		...snapshot(),
		read_only: false,
		settings: fields.map((field) => ({
			...row,
			field,
			id: field,
			label: field,
			read_only: false,
		})),
	});
	wrapper = mount(SettingsCenter);
	await flushPromises();
	const credit = wrapper.get('[aria-label="posa_allow_credit_sale"]');
	const partial = wrapper.get('[aria-label="posa_allow_partial_payment"]');
	await credit.setValue(true);
	expect(wrapper.get(".draft-bar strong").text()).toBe("1 unsaved change");
	expect((partial.element as HTMLInputElement).checked).toBe(false);
	expect(
		wrapper.get(".draft-bar .review").attributes("disabled"),
	).toBeDefined();
	expect(wrapper.get(".draft-bar").text()).toContain("Allow Partial Payment");
	await partial.setValue(true);
	expect(
		wrapper.get(".draft-bar .review").attributes("disabled"),
	).toBeUndefined();
	expect(wrapper.get(".draft-bar").text()).toContain("2 unsaved changes");
	expect(service.save).not.toHaveBeenCalled();
});

it("opens a requested authorized profile and rejects an unknown target without fallback", async () => {
	try {
		window.history.replaceState(null, "", "?profile=Counter%20B");
		service.read.mockResolvedValueOnce(snapshot("Counter B"));
		wrapper = mount(SettingsCenter);
		await flushPromises();
		expect(service.read).toHaveBeenCalledWith(profiles[1]);
		wrapper.unmount();
		service.read.mockClear();
		window.history.replaceState(null, "", "?profile=Unknown");
		wrapper = mount(SettingsCenter);
		await flushPromises();
		expect(service.read).not.toHaveBeenCalled();
		expect(wrapper.text()).toContain("access was denied");
	} finally {
		window.history.replaceState(null, "", "/");
	}
});

it("opens selling setup first, supports the overview and searches other scopes", async () => {
	const data = snapshot();
	data.settings.push({
		...row,
		field: "site_option",
		id: "app.site_option",
		label: "Site option",
		scope: "app",
	});
	service.read.mockResolvedValueOnce(data);
	wrapper = mount(SettingsCenter);
	await flushPromises();
	expect(wrapper.text()).not.toContain("Site option");
	await wrapper.get(".settings-sidebar button").trigger("click");
	expect(wrapper.text()).toContain("Configure your POS");
	await wrapper.get(".overview-grid button").trigger("click");
	expect(wrapper.text()).toContain("Rate permission");
	await wrapper
		.get('[aria-label="Search all settings"]')
		.setValue("site_option");
	expect(wrapper.text()).toContain("Site option");
});

it("returns to POS only after a reviewed save succeeds", async () => {
	const initial = {
		...snapshot(),
		read_only: false,
		settings: [{ ...row, read_only: false }],
	};
	service.read.mockResolvedValueOnce(initial);
	service.save
		.mockRejectedValueOnce(new Error("Conflict"))
		.mockResolvedValueOnce(snapshot());
	wrapper = mount(SettingsCenter);
	await flushPromises();
	const dialog = wrapper.get("dialog").element as HTMLDialogElement;
	dialog.showModal = () => {
		dialog.open = true;
	};
	dialog.close = () => {
		dialog.open = false;
	};
	await wrapper.get("input[type=checkbox]").setValue(true);
	expect(wrapper.get(".back-pos").attributes("disabled")).toBeDefined();
	await wrapper.get(".draft-bar .review").trigger("click");
	await wrapper.get(".save-return").trigger("click");
	await flushPromises();
	expect(push).not.toHaveBeenCalled();
	expect(dialog.textContent).toContain("Conflict");
	await wrapper.get(".save-return").trigger("click");
	await flushPromises();
	expect(push).toHaveBeenCalledTimes(1);
	expect(push).toHaveBeenCalledWith("/pos");
});

it("prefers the active shift and explains a narrow Retail window before saving", async () => {
	service.context.mockResolvedValueOnce({ profiles, active_profile: "Counter B" });
	service.read.mockResolvedValueOnce({
		...snapshot("Counter B"),
		read_only: false,
		settings: [{
			...row, field: "posa_ui_template", type: "Select", label: "POS Interface",
			options: "Classic\nPOS Awesome Retail", value: "Classic", read_only: false,
		}],
	});
	wrapper = mount(SettingsCenter);
	await flushPromises();
	expect(service.read).toHaveBeenCalledWith(profiles[1]);
	await wrapper.get('[aria-label="POS Interface"]').setValue("POS Awesome Retail");
	expect(wrapper.get("dialog").text()).toContain("1100 px");
	const original = window.innerWidth;
	try {
		window.innerWidth = 1100;
		window.dispatchEvent(new Event("resize"));
		await flushPromises();
		expect(wrapper.get("dialog").text()).not.toContain("Required width");
	} finally {
		window.innerWidth = original;
	}
});
