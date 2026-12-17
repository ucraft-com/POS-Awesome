import { afterEach, describe, expect, it, vi } from "vitest";
import {
	canShareReceipt,
	receiptFile,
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
	it("requires consent and an international number and encodes only the reviewed message", () => {
		expect(whatsappChat("+1 (202) 555-0134", "Ref #1 & 2", true)).toBe(
			"https://wa.me/12025550134?text=Ref%20%231%20%26%202",
		);
		expect(whatsappChat("12025550134", "Receipt", false)).toBe("");
		for (const phone of [
			"",
			"+01",
			"12025550134?text=other",
			"1234567890123456",
		]) {
			expect(whatsappChat(phone, "Receipt", true)).toBe("");
		}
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
