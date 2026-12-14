import { expect, it, vi } from "vitest";
import {
	createLayoutRefresh,
	layoutSwitches,
} from "../src/posapp/utils/layoutRefresh";

function fixture() {
	const profile = {
		name: "Retail",
		company: "Store",
		modified: "old",
		warehouse: "Main",
		posa_display_item_code: 1,
	};
	const shift = { name: "Opening", pos_profile: "Retail", user: "seller" };
	const opening = { pos_profile: { ...profile }, pos_opening_shift: shift };
	const state = { profile, shift, opening, user: "seller", idle: true };
	const fresh = {
		pos_opening_shift: { ...shift },
		pos_profile: {
			...profile,
			...Object.fromEntries(layoutSwitches.map((k, i) => [k, i % 2])),
			modified: "new",
			warehouse: "Other",
		},
	};
	const persist = vi.fn();
	const fetch = vi.fn(async () => fresh);
	const controller = createLayoutRefresh(() => state, fetch, persist);
	return { state, fresh, persist, fetch, ...controller };
}
it("refreshes only the eight flags and preserves the cached revision and warehouse", async () => {
	const f = fixture();
	await Promise.all([f.refresh(), f.refresh()]);
	expect(f.fetch).toHaveBeenCalledTimes(1);
	expect(f.state.profile).toMatchObject({
		modified: "old",
		warehouse: "Main",
		posa_display_item_code: 0,
	});
	expect(f.persist.mock.calls[0][0].pos_profile).toEqual(f.state.profile);
	expect(f.state.opening.pos_profile.posa_display_item_code).toBe(1);
});
it("skips a busy register and retries at idle", async () => {
	const f = fixture();
	f.state.idle = false;
	await f.refresh();
	expect(f.fetch).not.toHaveBeenCalled();
	f.state.idle = true;
	await f.refresh();
	expect(f.persist).toHaveBeenCalledOnce();
});
it.each(["sale", "user", "company", "shift", "invalid", "unmount", "cache"])(
	"rejects a stale response after %s",
	async (reason) => {
		const f = fixture();
		const pending = f.refresh();
		if (reason === "sale") f.state.idle = false;
		if (reason === "user") f.state.user = "different";
		if (reason === "company") f.fresh.pos_profile.company = "Other";
		if (reason === "shift") f.fresh.pos_opening_shift.name = "closed";
		if (reason === "invalid")
			f.fresh.pos_profile.posa_display_item_code = 3;
		if (reason === "unmount") f.stop();
		if (reason === "cache") f.state.opening = { ...f.state.opening };
		await pending;
		expect(f.persist).not.toHaveBeenCalled();
		expect(f.state.profile.posa_display_item_code).toBe(1);
	},
);
