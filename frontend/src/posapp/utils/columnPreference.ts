export function columnOrderStorageKey(
	profile: any,
	user: string,
	table: string,
): string {
	if (!profile?.name) return "";
	return `posawesome:column-order:v1:${JSON.stringify([user || window.frappe?.session?.user || "", profile.company || "", profile.name, profile.warehouse || "", table])}`;
}

export function columnWidthStorageKey(order: string) {
	return !order
		? ""
		: order.startsWith("posawesome:column-order:")
			? order.replace(
					"posawesome:column-order:",
					"posawesome:column-widths:",
				)
			: order + ":widths";
}
