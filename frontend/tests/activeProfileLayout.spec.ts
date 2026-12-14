import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const cache = vi.hoisted(() => ({
	getOpeningStorage: vi.fn(),
	setOpeningStorage: vi.fn(),
	getBootstrapSnapshot: vi.fn(),
	setBootstrapSnapshot: vi.fn(),
	setPrintTemplate: vi.fn(),
	setTermsAndConditions: vi.fn(),
}));
vi.mock("../src/offline/index", () => cache);
vi.mock("../src/offline/bootstrapSnapshot", () => ({
	createBootstrapSnapshotFromRegisterData: vi.fn(() => ({})),
}));
import { ensurePosProfile } from "../src/utils/pos_profile";

describe("active profile layout refresh", () => {
	const profile = {
		name: "A",
		company: "Demo",
		warehouse: "Store",
		selling_price_list: "Retail",
		modified: "1",
		posa_input_qty: 0,
	};
	const shift = { name: "S1", user: "cashier", pos_profile: "A" };
	const call = vi.fn();

	beforeEach(() => {
		vi.clearAllMocks();
		vi.stubGlobal("frappe", {
			session: { user: "cashier" },
			boot: {},
			call,
		});
		vi.stubGlobal("navigator", { onLine: true });
		cache.getOpeningStorage.mockReturnValue({
			pos_profile: profile,
			pos_opening_shift: shift,
		});
	});
	afterEach(() => {
		vi.unstubAllGlobals();
	});

	it("keeps the open shift when a different default setup is returned", async () => {
		call.mockResolvedValue({
			message: {
				...profile,
				name: "B",
				modified: "2",
				posa_input_qty: 1,
			},
		});
		expect(await ensurePosProfile()).toEqual(profile);
		expect(cache.setOpeningStorage).not.toHaveBeenCalled();
		expect(cache.setBootstrapSnapshot).not.toHaveBeenCalled();
	});
	it("replaces only the matching cached profile after a new revision", async () => {
		const updated = { ...profile, modified: "2", posa_input_qty: 1 };
		call.mockResolvedValue({ message: updated });
		expect(await ensurePosProfile()).toEqual(updated);
		expect(cache.setOpeningStorage).toHaveBeenCalledWith({
			pos_profile: updated,
			pos_opening_shift: shift,
		});
		expect(cache.setBootstrapSnapshot).toHaveBeenCalledOnce();
	});
	it("does not restore another user's cached opening on a failed request", async () => {
		cache.getOpeningStorage.mockReturnValue({
			pos_profile: profile,
			pos_opening_shift: { ...shift, user: "other" },
		});
		call.mockRejectedValue(new Error("offline"));
		const log = vi
			.spyOn(console, "error")
			.mockImplementation(() => undefined);
		expect(await ensurePosProfile()).toBeNull();
		log.mockRestore();
	});
});
