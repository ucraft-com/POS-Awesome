import { buildInvoicePdfUrl } from "./invoiceSharing";

export interface Receipt {
	name: string;
	doctype: string;
	docstatus: number;
	pos_profile: string;
	contact_mobile?: string;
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

export function whatsappChat(phone: string, message: string, consent: boolean) {
	const number = phone
		.trim()
		.replace(/[\s()-]/g, "")
		.replace(/^\+/, "");
	if (!consent || !/^[1-9]\d{6,14}$/.test(number) || !message.trim())
		return "";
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
