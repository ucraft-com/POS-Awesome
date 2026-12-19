frappe.ui.form.on("POS Awesome Profile Settings", {
	refresh(frm) {
		if (!frappe.boot?.posa_manage_settings || !frm.doc.pos_profile || frm.is_new()) return;
		frm.set_intro(__("This record mirrors your POS Profile. Open Settings Center to review and change settings."), "blue");
		frm.add_custom_button(__("Open Settings Center"), () => {
			window.open("/app/posapp/settings?profile=" + encodeURIComponent(frm.doc.pos_profile), "_blank", "noopener");
		}).addClass("btn-primary");
	},
});
