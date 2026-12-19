import { buildInvoicePdfUrl } from "./invoiceSharing";

export interface Receipt {
	name: string;
	doctype: string;
	docstatus: number;
	pos_profile: string;
	company?: string;
	posting_date?: string;
	currency?: string;
	grand_total?: number;
	rounded_total?: number;
	items?: Array<{
		item_name?: string;
		item_code?: string;
		qty?: number;
		amount?: number;
	}>;
}

export function canShareReceipt(
	doc: Receipt | undefined,
	profile: string,
	offline: boolean,
) {
	return (
		!offline &&
		!!profile &&
		!!doc?.name &&
		doc.pos_profile === profile &&
		doc.docstatus === 1 &&
		["Sales Invoice", "POS Invoice"].includes(doc.doctype)
	);
}

export function whatsappChat(phone: string, message: string) {
	const number = phone
		.trim()
		.replace(/[\s()-]/g, "")
		.replace(/^\+/, "");
	if (!/^[1-9]\d{6,14}$/.test(number) || !message.trim()) return "";
	return (
		"https://wa.me/" +
		number +
		"?text=" +
		encodeURIComponent(message.trim())
	);
}

export async function receiptFile(
	doc: Receipt,
	format: string,
	letterHead: string | undefined,
	signal: AbortSignal,
) {
	const path = buildInvoicePdfUrl({
		doctype: doc.doctype,
		name: doc.name,
		format,
		noLetterhead: letterHead ? 0 : 1,
	});
	const res = await fetch(
		path +
			(letterHead ? "&letterhead=" + encodeURIComponent(letterHead) : ""),
		{ signal, cache: "no-store" },
	);
	if (!res.ok) throw new Error("PDF request failed");
	const blob = await res.blob();
	if ((await blob.slice(0, 5).text()) !== "%PDF-")
		throw new Error("Invalid receipt PDF");
	return new File([blob], doc.name.replace(/[\\/]/g, "-") + ".pdf", {
		type: "application/pdf",
	});
}

export function receiptMessage(doc: Receipt, t: (s: string) => string) {
	const lines = [
		doc.company,
		t("Receipt") + " " + doc.name,
		doc.posting_date,
	];
	const items = doc.items || [];
	for (const row of items.slice(0, 8)) {
		const name = (row.item_name || row.item_code || "")
			.replace(/\s+/g, " ")
			.slice(0, 48);
		lines.push(
			[row.qty, name, row.amount].filter((v) => v != null).join(" · "),
		);
	}
	if (items.length > 8)
		lines.push("+" + (items.length - 8) + " " + t("more items"));
	const total = doc.rounded_total || doc.grand_total;
	if (total != null) lines.push([t("Total"), doc.currency, total].join(" "));
	return lines.filter(Boolean).join("\n");
}
