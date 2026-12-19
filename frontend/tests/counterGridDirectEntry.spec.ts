import { describe, expect, it, vi } from "vitest";

import {
	counterGridItemNeedsSelection,
	resolveCounterGridSearchResults,
	resolveCounterGridDirectEntry,
} from "../src/posapp/utils/counterGridDirectEntry";

const lookup = (codeItem: any = null, barcodeItem: any = null) => ({
	getItemByCode: vi.fn(() => codeItem),
	getItemByBarcode: vi.fn(() => barcodeItem),
});

describe("Counter Grid direct entry", () => {
	it("resolves an exact item code for the direct cart path", () => {
		const item = { item_code: "02017", stock_uom: "Nos" };
		expect(resolveCounterGridDirectEntry(" 02017 ", lookup(item))).toEqual({
			kind: "direct",
			item,
			matchType: "item-code",
		});
	});

	it("prefers a unique exact barcode match", () => {
		const item = {
			item_code: "ITEM-1",
			stock_uom: "Nos",
			barcode: "12345",
		};
		expect(
			resolveCounterGridDirectEntry("12345", lookup(null, item)),
		).toEqual({
			kind: "direct",
			item,
			matchType: "barcode",
		});
	});

	it("keeps ambiguous item-code and barcode matches in the search dialog", () => {
		const result = resolveCounterGridDirectEntry(
			"12345",
			lookup({ item_code: "12345" }, { item_code: "OTHER" }),
		);
		expect(result).toEqual({ kind: "dialog", reason: "ambiguous" });
	});

	it("keeps conflicting catalog and hot catalog matches in the dialog", () => {
		expect(
			resolveCounterGridDirectEntry(
				"12345",
				lookup({ item_code: "12345" }),
				lookup(null, { item_code: "HOT-BAR" }),
			),
		).toEqual({ kind: "dialog", reason: "ambiguous" });
	});

	it("retains selection requirements when a hot match has a non-stock barcode UOM", () => {
		const catalog = { item_code: "PACKED", stock_uom: "Nos" };
		const hot = {
			...catalog,
			item_barcode: [{ barcode: "PACK-12", uom: "Box" }],
		};
		expect(
			resolveCounterGridDirectEntry(
				"PACK-12",
				lookup(null, catalog),
				lookup(null, hot),
			),
		).toMatchObject({ kind: "dialog", reason: "selection-required" });
	});

	it.each([
		[{ item_code: "TEMPLATE", has_variants: 1 }, "item-code"],
		[{ item_code: "BATCH", has_batch_no: true }, "item-code"],
		[{ item_code: "SERIAL", has_serial_no: "1" }, "item-code"],
	])(
		"requires the established selection flow for special items",
		(item, matchType) => {
			expect(
				counterGridItemNeedsSelection(
					item,
					item.item_code,
					matchType as any,
				),
			).toBe(true);
		},
	);

	it("requires review when a barcode selects a non-stock UOM", () => {
		const item = {
			item_code: "PACKED",
			stock_uom: "Nos",
			item_barcode: [{ barcode: "PACK-12", uom: "Box" }],
		};
		expect(counterGridItemNeedsSelection(item, "PACK-12", "barcode")).toBe(
			true,
		);
	});

	it("falls back for empty and unknown queries", () => {
		expect(resolveCounterGridDirectEntry("", lookup())).toEqual({
			kind: "dialog",
			reason: "empty",
		});
		expect(resolveCounterGridDirectEntry("unknown", lookup())).toEqual({
			kind: "dialog",
			reason: "not-found",
		});
	});
});


describe("exact entry after scoped search", () => {
	it("adds an exact barcode absent from the warm index", () => {
		const item = { item_code: "A", stock_uom: "Nos", item_barcode: [{ barcode: "123" }] };
		expect(resolveCounterGridSearchResults("123", [item])).toMatchObject({ kind: "direct", item, matchType: "barcode" });
	});
	it("does not auto-add fuzzy names or duplicate barcodes", () => {
		expect(resolveCounterGridSearchResults("A", [{ item_code: "AB", item_name: "A" }])).toMatchObject({ kind: "dialog" });
		expect(resolveCounterGridSearchResults("123", [{ item_code: "A", barcode: "123" }, { item_code: "B", barcode: "123" }])).toMatchObject({ kind: "dialog", reason: "ambiguous" });
	});
	it("retains batch and barcode UOM selection after server search", () => {
		expect(resolveCounterGridSearchResults("123", [{ item_code: "A", barcode: "123", has_batch_no: 1 }])).toMatchObject({ kind: "dialog", reason: "selection-required" });
		expect(resolveCounterGridSearchResults("123", [{ item_code: "A", stock_uom: "Nos", item_barcode: [{ barcode: "123", uom: "Box" }] }])).toMatchObject({ kind: "dialog", reason: "selection-required" });
	});
});
