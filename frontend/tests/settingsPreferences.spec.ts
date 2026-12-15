// @vitest-environment jsdom
import { beforeEach, expect, it, vi } from "vitest";
import {
	withPreferences,
	saveBrowser,
} from "../src/posapp/services/settingsPreferences";
import { invoiceCardLayoutKey } from "../src/posapp/utils/invoiceCardLayout";
import { SETTINGS_KEY } from "../src/posapp/utils/itemSelectorSettings";
import { PRINTER_STORAGE_KEY } from "../src/posapp/utils/printerPreference";
import type { SettingsSnapshot } from "../src/posapp/services/settingsService";
vi.mock("qz-tray", () => ({ default: {} }));
const snapshot: SettingsSnapshot = {
	profile: { name: "Till A", company: "AC" },
	settings: [],
	categories: {},
	read_only: false,
	revision: "A",
	account: {
		user: "A",
		languages: ["en"],
		language: "en",
		theme: "Automatic",
	},
};
beforeEach(() => localStorage.clear());
it("preserves unrelated selector preferences and rejects stale tabs", async () => {
	localStorage.setItem(SETTINGS_KEY, JSON.stringify({ items_per_page: 48 }));
	const data = await withPreferences(snapshot);
	await saveBrowser(data, { item__hide_qty_decimals: 1 });
	expect(JSON.parse(localStorage.getItem(SETTINGS_KEY)!)).toEqual({
		items_per_page: 48,
		hide_qty_decimals: true,
	});
	await expect(
		saveBrowser(data, { item__hide_qty_decimals: 0 }),
	).rejects.toThrow(/changed/);
});
it("restores only the reviewed user's layout on the selected profile", async () => {
	const keys = [
		invoiceCardLayoutKey("A", "Till A"),
		invoiceCardLayoutKey("B", "Till A"),
		invoiceCardLayoutKey("A", "Till B"),
	];
	keys.forEach((key) => localStorage.setItem(key, "[]"));
	const data = await withPreferences(snapshot);
	const field = data.settings.find((row) => row.localKey === keys[0])!.field;
	await saveBrowser(data, { [field]: "Default" });
	expect(keys.map((key) => localStorage.getItem(key))).toEqual([
		null,
		"[]",
		"[]",
	]);
});
it("rejects mixed saves and changes only the QZ name without connecting", async () => {
	const data = await withPreferences(snapshot);
	await expect(
		saveBrowser(data, { local__printer: "Till", my__language: "en" }),
	).rejects.toThrow();
	const updated = await saveBrowser(data, { local__printer: "Till" });
	expect(localStorage.getItem(PRINTER_STORAGE_KEY)).toBe("Till");
	await saveBrowser(updated, { local__printer: "" });
	expect(localStorage.getItem(PRINTER_STORAGE_KEY)).toBeNull();
});
it("leaves invalid selector data untouched", async () => {
	localStorage.setItem(SETTINGS_KEY, "broken");
	const data = await withPreferences(snapshot);
	expect(data.settings.some((r) => r.field.startsWith("item__"))).toBe(false);
	expect(localStorage.getItem(SETTINGS_KEY)).toBe("broken");
});
it("isolates verified terminal settings from browser preferences", async () => {
	const data = await withPreferences({
		...snapshot,
		device: { reference: "abc", label: "Till", printer: "QZ", enabled: 1 },
	});
	const rows = (await withPreferences(data)).settings.filter(
		(row) => row.scope === "device",
	);
	expect(rows.map((row) => row.value)).toEqual(["Till", "QZ", 1]);
	expect(rows.every((row) => !row.localKey)).toBe(true);
	expect(
		(await withPreferences(snapshot)).settings.some(
			(row) => row.scope === "device",
		),
	).toBe(false);
});
