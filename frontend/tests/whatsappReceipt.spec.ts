import { afterEach, describe, expect, it, vi } from "vitest";
import {
	canShareReceipt,
	receiptFile,
	receiptMessage,
	whatsappChat,
} from "../src/posapp/utils/whatsappReceipt";

const doc = {
	name: "INV/001",
	pos_profile: "West",
	docstatus: 1,
	doctype: "Sales Invoice",
};
afterEach(() => vi.unstubAllGlobals());

describe("WhatsApp receipt handoff", () => {
	it("restricts sharing to submitted invoices from this profile while online", () => {
		expect(canShareReceipt(doc, "West", false)).toBe(true);
		expect(
			canShareReceipt({ ...doc, doctype: "POS Invoice" }, "West", false),
		).toBe(true);
		expect(canShareReceipt(doc, "East", false)).toBe(false);
		expect(canShareReceipt(doc, "West", true)).toBe(false);
		for (const docstatus of [0, 2]) {
			expect(canShareReceipt({ ...doc, docstatus }, "West", false)).toBe(
				false,
			);
		}
		expect(
			canShareReceipt({ ...doc, doctype: "Quotation" }, "West", false),
		).toBe(false);
	});
	it("uses the chosen international number and encodes the receipt", () => {
		expect(whatsappChat("+1 (202) 555-0134", "Ref #1 & 2")).toBe(
			"https://wa.me/12025550134?text=Ref%20%231%20%26%202",
		);
		expect(whatsappChat("12025550134", "")).toBe("");
		for (const phone of [
			"",
			"+01",
			"12025550134?text=other",
			"1234567890123456",
		]) {
			expect(whatsappChat(phone, "Receipt")).toBe("");
		}
	});
	it("uses the submitted total and limits the chat to a short receipt", () => {
		const message = receiptMessage(
			{
				...doc,
				company: "Shop",
				currency: "PKR",
				grand_total: 249.8,
				rounded_total: 250,
				items: Array(10).fill({
					item_name: "Tea",
					qty: 1,
					amount: 24.98,
				}),
			},
			(s) => s,
		);
		expect(message).toContain("Shop\nReceipt INV/001");
		expect(message).toContain("1 · Tea · 24.98");
		expect(message).toContain("+2 more items\nTotal PKR 250");
	});
	it("rejects login pages and lets the operator retry the official PDF without a new sale", async () => {
		const fetch = vi
			.fn()
			.mockResolvedValueOnce(new Response("<html>Login"))
			.mockResolvedValueOnce(new Response("%PDF-1.4"));
		vi.stubGlobal("fetch", fetch);
		const prepare = () =>
			receiptFile(
				doc,
				"Counter & Store",
				"Shop",
				new AbortController().signal,
			);
		await expect(prepare()).rejects.toThrow("Invalid receipt PDF");
		expect((await prepare()).name).toBe("INV-001.pdf");
		expect(fetch.mock.calls[1][0]).toContain(
			"name=INV%2F001&format=Counter%20%26%20Store&no_letterhead=0&letterhead=Shop",
		);
	});
});
