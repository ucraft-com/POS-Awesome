import {
	shortcutKeys,
	shortcutStorage,
	shortcutLabels,
	shortcutMap,
	saveShortcuts,
} from "../utils/registerShortcuts";
import {
	columnOrderStorageKey,
	columnWidthStorageKey,
} from "../utils/columnPreference";
import { PRINTER_STORAGE_KEY } from "../utils/printerPreference";
import type {
	SettingEntry,
	SettingsSnapshot,
	SettingDraft,
} from "./settingsService";
import {
	SETTINGS_KEY,
	saveItemSelectorSettings,
} from "../utils/itemSelectorSettings";
import { buttonLayoutKey } from "../utils/buttonLayout";
import { invoiceCardLayoutKey } from "../utils/invoiceCardLayout";

const flags = {
	hide_qty_decimals: ["Hide quantity decimals", false],
	hide_zero_rate_items: ["Hide zero-rate items", false],
	show_last_invoice_rate: ["Show last invoice rate", true],
} as const;

export function preferenceGroup(row: SettingEntry) {
	return row.localKey || row.scope;
}

function parseSelector(raw: string | null) {
	const data = JSON.parse(raw ?? "{}");
	if (!data || typeof data !== "object" || Array.isArray(data))
		throw new Error("Invalid saved item settings.");
	return data;
}

export async function withPreferences(
	snapshot: SettingsSnapshot,
): Promise<SettingsSnapshot> {
	const account = snapshot.account;
	if (!account) return snapshot;
	const rows: SettingEntry[] = [];
	const add = (
		field: string,
		label: string,
		value: unknown,
		type: string,
		extra: Partial<SettingEntry> = {},
	) => {
		rows.push({
			field,
			id: field,
			label,
			type,
			value,
			scope: "personal",
			category: "personal",
			source_doctype: "User",
			ui_section: account.user,
			read_only: false,
			available: true,
			status: "current",
			...extra,
		});
	};
	add("my__language", "Interface language", account.language, "Select", {
		options: account.languages.join("\n"),
	});
	add("my__theme", "Theme", account.theme, "Select", {
		options: "Automatic\nLight\nDark",
	});
	const profile = snapshot.profile.name;
	const device = snapshot.device;
	if (device) {
		const context = {
			scope: "device",
			category: "device",
			source_doctype: "POS Awesome Terminal",
			ui_section: profile + " · " + device.reference,
		};
		add("device__label", "Terminal name", device.label, "Data", {
			...context,
			description:
				"Give this verified device a name before saving its registration.",
		});
		add("device__printer", "Terminal QZ printer", device.printer, "Data", {
			...context,
			description:
				"Enter the exact QZ printer name. Leave empty to use existing printer preferences.",
		});
		add(
			"device__enabled",
			"Use terminal printer",
			device.enabled,
			"Check",
			{
				...context,
				description:
					"Applies online on this verified device for this company and selling setup. Disable to return to the usual printer.",
			},
		);
	}

	const layoutKeys: [string, string][] = [
		[invoiceCardLayoutKey(account.user, profile), "Invoice cards"],
		...["classic", "counter-grid", "retail"].map(
			(view): [string, string] => [
				buttonLayoutKey(account.user, profile, view),
				"Action buttons · " + view,
			],
		),
	];
	const warehouse = snapshot.settings.find(
		(row) => row.id === "POS Profile.warehouse" && row.available,
	);
	if (warehouse) {
		for (const [table, title] of [
			["invoice", "Invoice"],
			["selector:pos", "Item selector"],
		] as const) {
			const key = columnOrderStorageKey(
				{ ...snapshot.profile, warehouse: warehouse.value },
				account.user,
				table,
			);
			layoutKeys.push(
				[key, title + " column order"],
				[columnWidthStorageKey(key), title + " column widths"],
			);
		}
	}
	try {
		for (const [key, label] of layoutKeys) {
			if (!key || !label) continue;
			const raw = localStorage.getItem(key);
			add(
				"layout__" + rows.length,
				label,
				raw === null ? "Default" : "Customized",
				"Select",
				{
					localKey: key,
					originalStorage: raw,
					read_only: raw === null,
					options: "Customized\nDefault",
					source_doctype: "Browser",
					ui_section: account.user + " · " + profile,
					description:
						"Choose Default to remove this saved layout after review. Use Customize in POS to rearrange it.",
				},
			);
		}
		const printer = localStorage.getItem(PRINTER_STORAGE_KEY);
		const browser = {
			scope: "terminal",
			category: "terminal",
			source_doctype: "Browser",
			ui_section: "This browser · shared across profiles",
		};
		add("local__printer", "Saved QZ printer", printer ?? "", "Data", {
			...browser,
			localKey: PRINTER_STORAGE_KEY,
			originalStorage: printer,
			description:
				"Enter the exact printer name or clear to restore fallback selection. Profile-specific print paths may prefer their configured printer. This does not connect or print.",
		});
		const savedKeys = localStorage.getItem(shortcutStorage);
		const bindings = shortcutMap(savedKeys);
		for (const action of shortcutKeys) {
			add(
				"shortcut__" + action,
				shortcutLabels[action],
				bindings[action],
				"Select",
				{
					...browser,
					localKey: shortcutStorage,
					originalStorage: savedKeys,
					options: shortcutKeys.join("\n"),
					ui_section: "Keyboard shortcuts · this browser",
					description: "Default" + " · " + action,
				},
			);
		}
		const raw = localStorage.getItem(SETTINGS_KEY);
		const items = parseSelector(raw);
		for (const [key, [label, fallback]] of Object.entries(flags)) {
			add(
				"item__" + key,
				label,
				Number(typeof items[key] === "boolean" ? items[key] : fallback),
				"Check",
				{ ...browser, localKey: SETTINGS_KEY, originalStorage: raw },
			);
		}
	} catch {
		add(
			"local__unavailable",
			"Browser preferences",
			"Browser storage unavailable or unreadable",
			"Data",
			{
				read_only: true,
				scope: "terminal",
				category: "terminal",
				source_doctype: "Browser",
				ui_section: "This browser",
			},
		);
	}
	return {
		...snapshot,
		read_only: false,
		categories: {
			...snapshot.categories,
			personal: "My preferences",
			terminal: "This browser",
			...(device ? { device: "Registered terminal" } : {}),
		},
		settings: [
			...snapshot.settings.filter(
				(row) =>
					!["personal", "terminal", "device"].includes(row.scope),
			),
			...rows,
		],
	};
}

export async function saveBrowser(
	snapshot: SettingsSnapshot,
	changes: Record<string, SettingDraft>,
) {
	const rows = snapshot.settings.filter((row) => row.field in changes);
	const key = rows[0]?.localKey;
	if (
		!key ||
		rows.length !== Object.keys(changes).length ||
		rows.some((row) => row.localKey !== key || row.read_only)
	)
		throw new Error("Choose one browser preference group.");
	const qz =
		rows[0]?.field === "local__printer" ? await import("./qzTray") : null;
	const raw = localStorage.getItem(key);
	if (raw !== rows[0]?.originalStorage)
		throw new Error("Browser settings changed. Refresh and review again.");
	if (qz) {
		const value = changes.local__printer;
		if (
			typeof value !== "string" ||
			value.length > 140 ||
			/[<>]/.test(value)
		)
			throw new Error("Invalid printer name.");
		qz.savePrinterName(value);
		if (qz.getSavedPrinterName() !== value)
			throw new Error("Could not save the printer.");
		qz.selectedQzPrinter.value = value;
	} else if (key === shortcutStorage) {
		const bindings = shortcutMap(raw);
		for (const action of shortcutKeys) {
			const name = "shortcut__" + action;
			if (name in changes) {
				const next = changes[name];
				if (!shortcutKeys.some((value) => value === next))
					throw new Error("Invalid shortcut.");
				Object.assign(bindings, { [action]: next });
			}
		}
		saveShortcuts(bindings);
	} else if (key === SETTINGS_KEY) {
		const data = parseSelector(raw);
		for (const row of rows) {
			const field = row.field.slice("item__".length);
			const value = changes[row.field];
			if (
				!Object.prototype.hasOwnProperty.call(flags, field) ||
				(value !== 0 && value !== 1)
			)
				throw new Error("Invalid item setting.");
			data[field] = Boolean(value);
		}
		if (!saveItemSelectorSettings(data))
			throw new Error("Could not save item settings.");
	} else if (
		rows[0]?.field.startsWith("layout__") &&
		changes[rows[0].field] === "Default"
	) {
		localStorage.removeItem(key);
	} else throw new Error("Unsupported preference.");
	return withPreferences(snapshot);
}
