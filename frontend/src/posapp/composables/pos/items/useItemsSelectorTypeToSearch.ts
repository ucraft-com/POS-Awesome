import type { Ref } from "vue";

type UseItemsSelectorTypeToSearchArgs = {
	getContext: () => string;
	activeView: Ref<string>;
	cameraScannerActive: Ref<boolean>;
	prepareSearchInjection: () => void;
	revealItemSearchView: () => void;
	requestForegroundItemSearchFocus: () => void;
	appendSearchCharacter: (_character: string) => void;
};

const SEARCH_TRIGGER_KEY_PATTERN = /^[\p{L}\p{N}\-._/\\]$/u;

function isEditableElement(element: Element | null | undefined) {
	if (!(element instanceof HTMLElement)) {
		return false;
	}

	const contentEditable = element.getAttribute("contenteditable");
	if (
		element.isContentEditable ||
		(typeof element.contentEditable === "string" &&
			element.contentEditable.toLowerCase() !== "inherit") ||
		(contentEditable !== null && contentEditable.toLowerCase() !== "false")
	) {
		return true;
	}

	const tagName = element.tagName;
	if (tagName === "INPUT" || tagName === "TEXTAREA" || tagName === "SELECT") {
		return true;
	}

	return Boolean(
		element.closest(
			"input, textarea, select, [contenteditable='true'], [contenteditable=''], [contenteditable='plaintext-only']",
		),
	);
}

function isTypeToSearchKey(event: KeyboardEvent) {
	if (!event || event.defaultPrevented || event.repeat || event.isComposing) {
		return false;
	}
	if (event.ctrlKey || event.metaKey || event.altKey) {
		return false;
	}
	return SEARCH_TRIGGER_KEY_PATTERN.test(event.key || "");
}

function hasVisibleDialog() {
	if (typeof document === "undefined") {
		return false;
	}

	const dialogs = document.querySelectorAll("[role='dialog']");
	return Array.from(dialogs).some((dialog) => {
		if (!(dialog instanceof HTMLElement)) {
			return false;
		}
		// Desk drawers can keep their full layout size while translated off screen.
		const rect = dialog.getBoundingClientRect();
		const viewport = document.documentElement;
		if (
			rect.width <= 0 ||
			rect.height <= 0 ||
			rect.right <= 0 ||
			rect.bottom <= 0 ||
			rect.left >= viewport.clientWidth ||
			rect.top >= viewport.clientHeight
		) {
			return false;
		}
		return window.getComputedStyle(dialog).visibility === "visible";
	});
}

export function registerItemsSelectorTypeToSearch({
	getContext,
	activeView,
	cameraScannerActive,
	prepareSearchInjection,
	revealItemSearchView,
	requestForegroundItemSearchFocus,
	appendSearchCharacter,
}: UseItemsSelectorTypeToSearchArgs) {
	if (getContext() !== "pos" || typeof document === "undefined") {
		return () => {};
	}

	const handleGlobalTypeToSearchKeydown = (event: KeyboardEvent) => {
		if (!isTypeToSearchKey(event)) {
			return;
		}

		if (
			getContext() !== "pos" ||
			activeView.value === "payment" ||
			cameraScannerActive.value ||
			isEditableElement(document.activeElement) ||
			hasVisibleDialog()
		) {
			return;
		}

		event.preventDefault();
		event.stopPropagation();
		prepareSearchInjection();
		revealItemSearchView();
		requestForegroundItemSearchFocus();
		appendSearchCharacter(event.key);
	};

	document.addEventListener("keydown", handleGlobalTypeToSearchKeydown, true);

	return () => {
		document.removeEventListener("keydown", handleGlobalTypeToSearchKeydown, true);
	};
}
