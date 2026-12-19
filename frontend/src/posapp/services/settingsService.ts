import { saveBrowser, withPreferences } from "./settingsPreferences";
import api from "./api";

export interface SettingsProfile {
	name: string;
	company: string;
}
export type SettingRow = Record<string, string | number>;
export type SettingDraft = number | string | SettingRow[];
export interface SettingColumn {
	field: string;
	label: string;
	type: "Check" | "Link" | "Read Only";
	optional?: boolean;
	choices?: string[];
}
export interface SettingEntry {
	localKey?: string;
	originalStorage?: string | null;
	columns?: SettingColumn[];
	fixed_rows?: boolean;
	id: string;
	field: string;
	label: string;
	type: string;
	description?: string;
	active_when?: string;
	reason?: string;
	required?: boolean;
	options?: string | null;
	choices?: string[];
	minimum?: number;
	maximum?: number;
	category: string;
	scope: string;
	ui_section: string;
	source_doctype: string;
	available: boolean;
	read_only: boolean;
	status: "current" | "not_installed" | "rule_library";
	value: unknown;
	owner?: { doctype: string; name: string };
}
export interface SettingsSnapshot {
	device?: {
		reference: string;
		label: string;
		printer: string;
		enabled: number;
	} | null;
	account?: {
		user: string;
		theme: string;
		language: string;
		languages: string[];
	};
	profile: SettingsProfile;
	categories: Record<string, string>;
	settings: SettingEntry[];
	revision: string;
	read_only: boolean;
}
export const settingsService = {
	save: async (
		snapshot: SettingsSnapshot,
		changes: Record<string, SettingDraft>,
	) => {
		if (
			snapshot.settings.some(
				(row) => row.localKey && row.field in changes,
			)
		)
			return saveBrowser(snapshot, changes);
		const keys = Object.keys(changes);
		const endpoint = keys.every((key) => key.startsWith("site__"))
			? "save_site_settings"
			: keys.every((key) => key.startsWith("my__"))
				? "save_my_settings"
				: keys.every((key) => key.startsWith("device__"))
					? "save_terminal_settings"
					: "save_layout_settings";
		const result = await api.call<SettingsSnapshot>(
			"posawesome.posawesome.api.settings." + endpoint,
			{
				pos_profile: snapshot.profile.name,
				company: snapshot.profile.company,
				revision: snapshot.revision,
				changes: JSON.stringify(changes),
			},
		);
		return withPreferences(result);
	},
	context: () =>
		api.call<{ profiles: SettingsProfile[]; active_profile?: string | null }>(
			"posawesome.posawesome.api.settings.get_settings_context",
		),
	read: (profile: SettingsProfile) =>
		api
			.call<SettingsSnapshot>(
				"posawesome.posawesome.api.settings.get_settings",
				{ pos_profile: profile.name, company: profile.company },
			)
			.then(withPreferences),
};

export function settingsOwnerLink(row: SettingEntry): string | null {
	if (row.status === "rule_library") return "/app/scale-barcode-settings";
	if (!row.owner) return null;
	const slug = row.owner.doctype.toLowerCase().replaceAll(" ", "-");
	return `/app/${encodeURIComponent(slug)}/${encodeURIComponent(row.owner.name)}`;
}

export function settingValue(row: SettingEntry): string {
	if (!row.available)
		return row.status === "not_installed"
			? "Not installed on this site"
			: "Select a rule in ERPNext";
	if (row.value === null || row.value === undefined || row.value === "")
		return "Not set";
	if (row.columns && Array.isArray(row.value)) {
		const columns = row.columns;
		return (
			row.value
				.map((item) =>
					columns
						.map(
							(col) =>
								col.label +
								" " +
								(col.type === "Check"
									? item[col.field]
										? "✓"
										: "✗"
									: item[col.field] || "—"),
						)
						.join(" · "),
				)
				.join(" / ") || "No rows"
		);
	}
	if (row.type === "Check")
		return Number(row.value) === 1 || row.value === true ? "On" : "Off";
	return typeof row.value === "object"
		? JSON.stringify(row.value, null, 2)
		: String(row.value);
}
