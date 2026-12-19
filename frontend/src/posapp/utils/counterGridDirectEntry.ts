export type CounterGridDirectEntryItem = Record<string, any> & {
	item_code?: string | null;
	stock_uom?: string | null;
};

export type CounterGridDirectEntryResolution =
	| {
			kind: "direct";
			item: CounterGridDirectEntryItem;
			matchType: "item-code" | "barcode";
	  }
	| {
			kind: "dialog";
			reason: "empty" | "not-found" | "ambiguous" | "selection-required";
			item?: CounterGridDirectEntryItem;
	  };

type CounterGridDirectEntryLookup = {
	getItemByCode: (
		query: string,
	) => CounterGridDirectEntryItem | null | undefined;
	getItemByBarcode: (
		query: string,
	) => CounterGridDirectEntryItem | null | undefined;
};

const enabled = (value: unknown) =>
	value === true ||
	value === 1 ||
	value === "1" ||
	String(value || "").toLowerCase() === "true";

const itemIdentity = (item: CounterGridDirectEntryItem | null | undefined) =>
	String(item?.item_code || item?.name || "").trim();

const matchedBarcodeUom = (item: CounterGridDirectEntryItem, query: string) => {
	const normalizedQuery = query.trim().toLowerCase();
	const barcodeRows = [
		...(Array.isArray(item.item_barcode) ? item.item_barcode : []),
		...(Array.isArray(item.barcodes) ? item.barcodes : []),
	];
	const row = barcodeRows.find((candidate: any) => {
		const value =
			typeof candidate === "string" ? candidate : candidate?.barcode;
		return (
			String(value || "")
				.trim()
				.toLowerCase() === normalizedQuery
		);
	});
	return typeof row === "object" && row ? String(row.uom || "").trim() : "";
};

export const counterGridItemNeedsSelection = (
	item: CounterGridDirectEntryItem,
	query: string,
	matchType: "item-code" | "barcode",
) => {
	if (
		enabled(item.has_variants) ||
		enabled(item.is_template) ||
		enabled(item.has_batch_no) ||
		enabled(item.has_serial_no)
	) {
		return true;
	}

	if (matchType !== "barcode") return false;
	const barcodeUom = matchedBarcodeUom(item, query);
	const stockUom = String(item.stock_uom || item.uom || "").trim();
	return Boolean(barcodeUom && stockUom && barcodeUom !== stockUom);
};

export function resolveCounterGridDirectEntry(
	rawQuery: unknown,
	...lookups: CounterGridDirectEntryLookup[]
): CounterGridDirectEntryResolution {
	const query = String(rawQuery || "").trim();
	if (!query) return { kind: "dialog", reason: "empty" };

	const matches = lookups
		.flatMap((lookup) => [
			{
				item: lookup.getItemByBarcode(query),
				matchType: "barcode" as const,
			},
			{
				item: lookup.getItemByCode(query),
				matchType: "item-code" as const,
			},
		])
		.filter((match) => match.item != null);
	const item = matches[0]?.item;
	if (!item) return { kind: "dialog", reason: "not-found" };

	if (
		matches.some((match) => itemIdentity(match.item) !== itemIdentity(item))
	) {
		return { kind: "dialog", reason: "ambiguous" };
	}
	if (
		matches.some(
			(match) =>
				match.item &&
				counterGridItemNeedsSelection(
					match.item,
					query,
					match.matchType,
				),
		)
	) {
		return { kind: "dialog", reason: "selection-required", item };
	}

	const matchType = matches.some((match) => match.matchType === "barcode")
		? "barcode"
		: "item-code";
	return { kind: "direct", item, matchType };
}


/** Search may return fuzzy matches: only an unambiguous exact code/barcode can add directly. */
export function resolveCounterGridSearchResults(query: unknown, items: CounterGridDirectEntryItem[] = []): CounterGridDirectEntryResolution {
	const term = String(query || "").trim().toLowerCase();
	const lookups = items.map((item) => ({
		getItemByCode: () => itemIdentity(item).toLowerCase() === term ? item : null,
		getItemByBarcode: () => {
			const barcodes = [item.barcode, ...(Array.isArray(item.item_barcode) ? item.item_barcode : []), ...(Array.isArray(item.barcodes) ? item.barcodes : [])];
			return barcodes.some((row) => String(typeof row === "object" ? row?.barcode || "" : row || "").trim().toLowerCase() === term) ? item : null;
		},
	}));
	return resolveCounterGridDirectEntry(query, ...lookups);
}
