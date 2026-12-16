// @vitest-environment jsdom

import { afterEach, describe, expect, it, vi } from "vitest";
import { ref } from "vue";

import { registerItemsSelectorTypeToSearch } from "../src/posapp/composables/pos/items/useItemsSelectorTypeToSearch";

describe("POS type to search", () => {
	let unregister: () => void;

	afterEach(() => {
		unregister();
		document.body.replaceChildren();
		vi.restoreAllMocks();
	});

	function setup() {
		vi.spyOn(document.documentElement, "clientWidth", "get").mockReturnValue(1200);
		vi.spyOn(document.documentElement, "clientHeight", "get").mockReturnValue(800);
		const dialog = document.createElement("div");
		dialog.setAttribute("role", "dialog");
		document.body.append(dialog);
		const bounds = vi.spyOn(dialog, "getBoundingClientRect");
		const args = {
			getContext: () => "pos",
			activeView: ref("items"),
			cameraScannerActive: ref(false),
			prepareSearchInjection: vi.fn(),
			revealItemSearchView: vi.fn(),
			requestForegroundItemSearchFocus: vi.fn(),
			appendSearchCharacter: vi.fn(),
		};
		unregister = registerItemsSelectorTypeToSearch(args);
		return { dialog, bounds, ...args };
	}

	function type() {
		const event = new KeyboardEvent("keydown", { key: "a", bubbles: true, cancelable: true });
		document.activeElement?.dispatchEvent(event);
		return event.defaultPrevented;
	}

	it("starts search with the first character only while the Desk drawer is closed", () => {
		const { bounds, requestForegroundItemSearchFocus, appendSearchCharacter } = setup();
		bounds.mockReturnValue(new DOMRect(1200, 0, 380, 800));
		expect(type()).toBe(true);
		bounds.mockReturnValue(new DOMRect(1199, 0, 380, 800));
		expect(type()).toBe(false);
		expect(requestForegroundItemSearchFocus).toHaveBeenCalledTimes(1);
		expect(appendSearchCharacter.mock.calls).toEqual([["a"]]);
	});

	it("respects editable fields, payment and camera scanning even with a hidden dialog", () => {
		const { dialog, bounds, activeView, cameraScannerActive } = setup();
		bounds.mockReturnValue(new DOMRect(0, 0, 380, 800));
		dialog.style.visibility = "hidden";
		const input = document.createElement("input");
		document.body.append(input);
		input.focus();
		expect(type()).toBe(false);
		input.blur();
		activeView.value = "payment";
		expect(type()).toBe(false);
		activeView.value = "items";
		cameraScannerActive.value = true;
		expect(type()).toBe(false);
		cameraScannerActive.value = false;
		expect(type()).toBe(true);
	});
});
