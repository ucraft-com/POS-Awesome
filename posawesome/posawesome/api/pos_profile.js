// Copyright (c) 20201 Youssef Restom and contributors
// For license information, please see license.txt

const set_pos_profile_queries = (frm) => {
	const set_field_query = (fieldname, query_factory) => {
		if (frm.fields_dict[fieldname]) {
			frm.set_query(fieldname, query_factory);
		}
	};

	const set_child_query = (fieldname, table_fieldname, query_factory) => {
		const table = frm.fields_dict[table_fieldname];
		if (table && table.grid) {
			frm.set_query(fieldname, table_fieldname, query_factory);
		}
	};

	set_child_query("price_list", "posa_allowed_selling_price_lists", (doc) => ({
		filters: {
			enabled: 1,
			selling: 1,
			...(!Number(doc.posa_allow_multi_currency) && doc.currency ? { currency: doc.currency } : {}),
		},
	}));

	set_field_query("posa_cash_mode_of_payment", function () {
		return {
			filters: { type: "Cash" },
		};
	});

	set_field_query("posa_default_expense_account", function (doc) {
		return {
			filters: {
				company: doc.company,
				is_group: 0,
				root_type: "Expense",
			},
		};
	});

	set_field_query("posa_back_office_cash_account", function (doc) {
		return {
			filters: {
				company: doc.company,
				is_group: 0,
				account_type: "Cash",
			},
		};
	});

	set_field_query("posa_default_source_account", function (doc) {
		return {
			filters: {
				company: doc.company,
				is_group: 0,
				account_type: "Cash",
			},
		};
	});

	set_field_query("posa_gift_card_liability_account", function (doc) {
		return {
			filters: {
				company: doc.company,
				is_group: 0,
				root_type: "Liability",
			},
		};
	});

	set_child_query("account", "posa_allowed_expense_accounts", function (doc) {
		return {
			filters: {
				company: doc.company,
				is_group: 0,
				root_type: "Expense",
			},
		};
	});

	set_child_query("account", "posa_allowed_source_accounts", function (doc) {
		return {
			filters: {
				company: doc.company,
				is_group: 0,
				account_type: "Cash",
			},
		};
	});
};

// Compact only the current form, never change metadata, dependencies or stored values.
const reset_pos_settings_view = (frm) => {
    for (const wrapper of frm.posa_collapsed_controls || []) {
        wrapper.removeClass("d-none");
    }
    frm.posa_collapsed_controls = [];
};

const add_pos_settings_actions = (frm) => {
    reset_pos_settings_view(frm);
    const token = (frm.posa_settings_request || 0) + 1;
    frm.posa_settings_request = token;
    if (!frappe.boot?.posa_manage_settings || frm.is_new() || frm.doc.disabled) return;
    const name = frm.doc.name;
    const group = __("POS Awesome");
    frm.add_custom_button(__("Settings Center"), () => {
        if (frm.is_dirty()) {
            frappe.msgprint(__("Save your POS Profile changes before opening Settings Center."));
            return;
        }
        window.open("/desk/posapp/settings?profile=" + encodeURIComponent(name), "_blank", "noopener");
    }, group);
    const hide = __("Hide migrated settings");
    const show = __("Show migrated settings");
    const revision = frm.doc.modified;
    const collapse = async (automatic = false) => {
        if (frm.is_dirty()) {
            frappe.msgprint(__("Save changes before hiding settings."));
            return;
        }
        const result = await frappe.call({
            silent: automatic,
            freeze: false,
            method: "posawesome.posawesome.api.settings.get_settings",
            args: { pos_profile: name, company: frm.doc.company },
        });
        if (frm.posa_settings_request !== token || frm.doc.name !== name || frm.doc.modified !== revision ||
            frm.is_dirty() || frm.posa_collapsed_controls.length) return;
        const compact = new Set();
        const hideWrapper = (wrapper) => {
            if (!wrapper?.length || wrapper.hasClass("d-none")) return;
            wrapper.addClass("d-none");
            frm.posa_collapsed_controls.push(wrapper);
        };
        for (const row of result.message?.settings || []) {
            if (!row.compact_on_profile) continue;
            const field = frm.fields_dict[row.field];
            if (!field?.$wrapper) continue;
            const value = frm.doc[row.field];
            // Leave incomplete mandatory fields accessible for native validation.
            if (field.df.reqd && field.df.fieldtype !== "Check" &&
                (value == null || value === "" || (Array.isArray(value) && !value.length))) continue;
            compact.add(row.field);
            hideWrapper(field.$wrapper);
        }
        // Frappe retains headings even for collapsed sections. Never hide a
        // merchant or ERPNext field inserted into one of our sections.
        for (const section of frm.layout.sections) {
            const key = section.df.fieldname;
            if (!key?.startsWith("posa_") && key !== "pos_awesome_payments") continue;
            if (section.fields_list.every((field) => compact.has(field.df.fieldname))) {
                hideWrapper(section.wrapper);
            }
        }
        if (!frm.posa_collapsed_controls.length) {
            if (!automatic) frappe.show_alert(__("No migrated settings to hide."));
            return;
        }
        frm.remove_custom_button(hide, group);
        frm.add_custom_button(show, () => {
            reset_pos_settings_view(frm);
            frm.remove_custom_button(show, group);
            frm.add_custom_button(hide, () => collapse(false), group);
        }, group);
    };
    frm.add_custom_button(hide, () => collapse(false), group);
    // Keep the native form usable if the site is offline or only partially upgraded.
    if (!frm.is_dirty()) collapse(true).catch(() => { if (frm.posa_settings_request === token) reset_pos_settings_view(frm); });
};

frappe.ui.form.on("POS Profile", {
	setup: function (frm) {
		set_pos_profile_queries(frm);
		frappe.call({
			method: "posawesome.posawesome.api.utilities.get_language_options",
			callback: function (r) {
				if (!r.exc && frm.fields_dict["posa_language"]) {
					frm.fields_dict["posa_language"].df.options = r.message;
					frm.refresh_field("posa_language");
				}
			},
		});
	},
	refresh: function (frm) {
		add_pos_settings_actions(frm);
		set_pos_profile_queries(frm);
	},
});
