import { expect, it, vi } from "vitest";
import { updateSavedInterface } from "../src/posapp/services/savedInterface";

const { getOpeningStorage, setOpeningStorage, useUIStore } = vi.hoisted(() => ({
	getOpeningStorage: vi.fn(),
	setOpeningStorage: vi.fn(),
	useUIStore: vi.fn(),
}));
vi.mock("../src/offline/index", () => ({
	getOpeningStorage,
	setOpeningStorage,
	startupInitPromise: Promise.resolve(),
}));
vi.mock("../src/posapp/stores/uiStore", () => ({ useUIStore }));

it("seeds only the current cashier's matching profile and preserves its full revision", async () => {
	vi.stubGlobal("window", { frappe: { session: { user: "cashier" } } });
	try {
		const profile = { name: "Shop", company: "A" };
		const cached = {
			...profile,
			modified: "before",
			posa_ui_template: "Classic",
		};
		const shift = { user: "cashier", pos_profile: "Shop", company: "A" };
		const ui = { posProfile: { ...cached }, posOpeningShift: shift };
		getOpeningStorage.mockReturnValue({
			pos_profile: cached,
			pos_opening_shift: shift,
		});
		useUIStore.mockReturnValue(ui);
		await updateSavedInterface(
			{ ...profile, company: "B" },
			"POS Awesome Retail",
		);
		await updateSavedInterface(
			{ ...profile, name: "Other" },
			"POS Awesome Retail",
		);
		shift.user = "other";
		await updateSavedInterface(profile, "POS Awesome Retail");
		expect(setOpeningStorage).not.toHaveBeenCalled();
		expect(ui.posProfile).toEqual(cached);
		shift.user = "cashier";
		await updateSavedInterface(profile, "POS Awesome Retail");
		expect(ui.posProfile.posa_ui_template).toBe("POS Awesome Retail");
		expect(setOpeningStorage).toHaveBeenCalledWith({
			pos_profile: { ...cached, posa_ui_template: "POS Awesome Retail" },
			pos_opening_shift: shift,
		});
	} finally {
		vi.unstubAllGlobals();
	}
});
