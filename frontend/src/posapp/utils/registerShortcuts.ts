import { shallowRef } from "vue";

// Keep cashier switching (F4) and locking (F8) fixed on shared registers.
export const shortcutStorage = "posa.register.shortcuts.v1";
export const shortcutLabels = {
	F2: "Focus item search",
	F6: "New customer",
	F7: "Shift details",
	F9: "Open payment",
	F12: "Item workspace",
};
type Shortcut = keyof typeof shortcutLabels;
export const shortcutKeys = Object.keys(shortcutLabels) as Shortcut[];
export function shortcutMap(raw: string | null): Record<Shortcut, Shortcut> {
	const data = JSON.parse(raw ?? "{}");
	if (!data || Array.isArray(data) || typeof data !== "object")
		throw new Error("Invalid shortcut settings.");
	const values = shortcutKeys.map((key) => data[key] ?? key);
	if (
		values.some((value) => !shortcutKeys.includes(value)) ||
		new Set(values).size !== values.length
	)
		throw new Error("Assign a different function key to each action.");
	return Object.fromEntries(
		shortcutKeys.map((key, i) => [key, values[i]]),
	) as Record<Shortcut, Shortcut>;
}
function initial() {
	try {
		return shortcutMap(localStorage.getItem(shortcutStorage));
	} catch {
		return shortcutMap(null);
	}
}
const bindings = shallowRef(initial());
export function boundKey(key: Shortcut) {
	return bindings.value[key];
}
export function shortcutAction(key: string) {
	return shortcutKeys.find((action) => bindings.value[action] === key) ?? key;
}
export function saveShortcuts(data: Record<string, unknown>) {
	const raw = JSON.stringify(data);
	const next = shortcutMap(raw);
	localStorage.setItem(shortcutStorage, raw);
	bindings.value = next;
}
