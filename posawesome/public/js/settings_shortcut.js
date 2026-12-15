// Desk URL shortcuts do not have per-role filters. Keep shared workspace records intact.
$(document).one("app_ready", () => {
	if (frappe.boot?.posa_manage_settings) return;
	const style = document.createElement("style");
	style.textContent = `
		.ce-block:has([shortcut_name="POS Awesome Settings"]),
		.ce-block[data-id="posaSettingsCenter"] { display: none !important; }
	`;
	document.head.appendChild(style);
});
