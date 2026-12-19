app_name = "posawesome"
app_title = "POS Awesome"
app_publisher = "defendicon"
app_description = "POS Awesome"
app_icon = "octicon octicon-file-directory"
app_color = "grey"
app_email = "defendicon@github.com"
app_license = "GPLv3"
app_url = "https://github.com/defendicon/POS-Awesome-V15"
app_source_link = "https://github.com/defendicon/POS-Awesome-V15"
source_link = "https://github.com/defendicon/POS-Awesome-V15"

# POS Awesome extends ERPNext heavily (custom fields, controller overrides,
# and many `from erpnext...` imports). Declare the hard dependency so bench
# installs/loads ERPNext first and refuses to install without it.
required_apps = ["erpnext"]
extend_bootinfo = [
    "posawesome.posawesome.settings.terminal.extend_bootinfo",
    "posawesome.posawesome.settings.access.extend_bootinfo",
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# POS assets are loaded on-demand from the POS page bootstrap so the Desk shell
# does not retain stale bundles across bench builds.
app_include_js = ["/assets/posawesome/js/settings_shortcut.js"]
app_include_css = []

# include js, css files in header of web template
# web_include_css = "/assets/posawesome/css/posawesome.css"
# web_include_js = "/assets/posawesome/js/posawesome.js"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
    "POS Profile": "posawesome/api/pos_profile.js",
    "Sales Invoice": "posawesome/api/invoice.js",
    "Company": "posawesome/api/company.js",
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Website user home page (by function)
# get_website_user_home_page = "posawesome.utils.get_home_page"

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Installation
# ------------

# before_install = "posawesome.install.before_install"
after_install = "posawesome.patches.restore_erpnext_sales_invoice_reference.execute"
before_migrate = "posawesome.patches.restore_erpnext_sales_invoice_reference.execute"
# before_uninstall = "posawesome.uninstall.before_uninstall"
after_uninstall = "posawesome.uninstall.after_uninstall"
# NOTE: these migrations are registered one-shot in patches.txt and must NOT
# also run on every `bench migrate`. Running them via after_migrate re-rewrote
# the POS Awesome workspace and POS Profile section ordering on every migrate,
# destroying any user customization. The three that previously lived only here
# (add_gift_card_pos_profile_settings, migrate_pos_supervisor_to_role,
# remove_item_barcode_posa_uom) have been moved into patches.txt.
after_migrate = ["posawesome.posawesome.settings.storage.backfill_layout"]
after_sync = [
    "posawesome.patches.ensure_payment_currency_fields.execute",
    "posawesome.patches.ensure_profile_controls.execute",
    "posawesome.patches.ensure_site_controls.execute",
    "posawesome.posawesome.settings.storage.backfill_layout",
]

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "posawesome.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
    "POS Profile": {
        "on_update": "posawesome.posawesome.settings.storage.sync_profile",
        "on_trash": "posawesome.posawesome.settings.storage.remove_profile_settings",
        "validate": "posawesome.posawesome.api.offline_cashier.validate_offline_cashier_settings",
    },
    "Item": {
        "after_insert": "posawesome.posawesome.api.item_processing.alternates.clear_alternate_item_caches",
        "on_update": "posawesome.posawesome.api.item_processing.alternates.clear_alternate_item_caches",
        "on_trash": "posawesome.posawesome.api.item_processing.alternates.clear_alternate_item_caches",
    },
    "Sales Invoice": {
        "validate": "posawesome.posawesome.api.invoice.validate",
        "before_save": "posawesome.posawesome.api.payment_currency.preserve_multi_currency_payment_amounts",
        "before_submit": "posawesome.posawesome.api.invoice.before_submit",
        "before_cancel": "posawesome.posawesome.api.invoice.before_cancel",
        "on_cancel": "posawesome.posawesome.api.invoice.on_cancel",
    },
    "POS Invoice": {
        "validate": "posawesome.posawesome.api.invoice.validate",
        "before_save": "posawesome.posawesome.api.payment_currency.preserve_multi_currency_payment_amounts",
        "before_submit": "posawesome.posawesome.api.invoice.before_submit",
        "before_cancel": "posawesome.posawesome.api.invoice.before_cancel",
        "on_cancel": "posawesome.posawesome.api.invoice.on_cancel",
    },
    "Customer": {
        "validate": "posawesome.posawesome.api.customer.validate",
        "after_insert": "posawesome.posawesome.api.customer.after_insert",
    },
    "Bin": {
        "after_insert": [
            "posawesome.posawesome.stock_realtime.publish_bin_stock_change",
            "posawesome.posawesome.api.item_fetchers.clear_stock_caches",
        ],
        "on_update": [
            "posawesome.posawesome.stock_realtime.publish_bin_stock_change",
            "posawesome.posawesome.api.item_fetchers.clear_stock_caches",
        ],
    },
    "Stock Ledger Entry": {
        "after_insert": "posawesome.posawesome.api.item_fetchers.clear_stock_caches",
        "on_cancel": "posawesome.posawesome.api.item_fetchers.clear_stock_caches",
    },
    "Serial No": {
        "after_insert": "posawesome.posawesome.api.item_fetchers.clear_stock_caches",
        "on_update": "posawesome.posawesome.api.item_fetchers.clear_stock_caches",
    },
    "Batch": {
        "after_insert": "posawesome.posawesome.api.item_fetchers.clear_stock_caches",
        "on_update": "posawesome.posawesome.api.item_fetchers.clear_stock_caches",
    },
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"posawesome.tasks.all"
# 	],
# 	"daily": [
# 		"posawesome.tasks.daily"
# 	],
# 	"hourly": [
# 		"posawesome.tasks.hourly"
# 	],
# 	"weekly": [
# 		"posawesome.tasks.weekly"
# 	]
# 	"monthly": [
# 		"posawesome.tasks.monthly"
# 	]
# }

# Testing
# -------

# before_tests = "posawesome.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "posawesome.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "posawesome.task.get_dashboard_data"
# }

# Override standard DocTypes with custom classes
override_doctype_class = {
    "POS Invoice": "posawesome.posawesome.overrides.pos_invoice.CustomPOSInvoice",
    "POS Invoice Merge Log": "posawesome.posawesome.overrides.pos_invoice_merge_log.CustomPOSInvoiceMergeLog",
}

# ERPNext v16 calls SalesInvoice.is_subcontracted() with an empty Sales Order
# filter for ordinary invoices and returns whose items are not linked to an
# order. Extend the standard Sales Invoice controller after Frappe resolves any
# concrete override so this compatibility guard composes with other apps.
extend_doctype_class = {
    "Sales Invoice": [
        "posawesome.posawesome.overrides.multi_currency_payments.MultiCurrencyPOSPaymentsMixin",
        "posawesome.posawesome.overrides.sales_invoice_subcontracting.SalesInvoiceSubcontractingGuardMixin",
    ],
}

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

fixtures = [
    {
        "doctype": "Custom Field",
        "filters": [
            [
                "name",
                "in",
                (
                    "Sales Invoice-posa_pos_opening_shift",
                    "POS Invoice-posa_pos_opening_shift",
                    "POS Profile-posa_pos_awesome_settings",
                    "POS Profile-posa_section_pricing_controls",
                    "POS Profile-posa_enable_price_list_dropdown",
                    "POS Profile-posa_allowed_selling_price_lists",
                    "POS Profile-posa_section_sales_returns",
                    "POS Profile-posa_section_sales_purchase",
                    "POS Profile-posa_section_inventory_controls",
                    "POS Profile-posa_section_print_delivery",
                    "POS Profile-posa_section_cash_movement",
                    "POS Profile-posa_allow_delete",
                    "POS Profile-posa_allow_user_to_edit_rate",
                    "POS Profile-posa_allow_user_to_edit_additional_discount",
                    "POS Profile-posa_allow_user_to_edit_item_discount",
                    "POS Profile-posa_display_items_in_stock",
                    "POS Profile-posa_allow_submissions_in_background_job",
                    "POS Profile-posa_allow_partial_payment",
                    "POS Profile-posa_offline_cache_max_age_hours",
                    "POS Profile-posa_offline_cashier_access_hours",
                    "POS Profile-posa_offline_stale_cache_action",
                    "POS Profile-posa_allow_offline_customer_credit",
                    "POS Profile-posa_allow_credit_sale",
                    "POS Profile-posa_pos_awesome_advance_settings",
                    "Batch-posa_batch_price",
                    "POS Profile-posa_max_discount_allowed",
                    "POS Profile-posa_enable_below_cost_guard",
                    "POS Profile-posa_below_cost_action",
                    "POS Profile-posa_minimum_margin_percentage",
                    "POS Profile-posa_missing_cost_action",
                    "POS Profile-posa_allow_return",
                    "POS Profile-posa_allow_item_exchange",
                    "POS Profile-posa_allow_return_without_invoice",
                    "POS Profile-posa_allow_free_batch_return",
                    "POS Profile-posa_col_1",
                    "POS Profile-create_pos_invoice_instead_of_sales_invoice",
                    "POS Invoice-posa_is_printed",
                    "Sales Invoice-posa_is_printed",
                    "Sales Invoice Reference-pos_invoice",
                    "Sales Invoice Reference-transaction_currency",
                    "Sales Invoice Reference-transaction_amount",
                    "POS Profile-posa_local_storage",
                    "POS Profile-posa_force_server_items",
                    "POS Profile-posa_cash_mode_of_payment",
                    "POS Profile-use_customer_credit",
                    "POS Profile-posa_use_gift_cards",
                    "POS Profile-posa_allow_supervisor_manage_gift_cards",
                    "Sales Invoice-gift_card_redemptions",
                    "POS Invoice-gift_card_redemptions",
                    "POS Profile-use_cashback",
                    "POS Profile-posa_hide_closing_shift",
                    "Customer-posa_discount",
                    "POS Profile-posa_apply_customer_discount",
                    "Sales Invoice-posa_offers",
                    "POS Invoice-posa_offers",
                    "Sales Invoice-posa_coupons",
                    "POS Invoice-posa_coupons",
                    "Sales Invoice Item-posa_offers",
                    "POS Invoice Item-posa_offers",
                    "Sales Invoice Item-posa_row_id",
                    "POS Invoice Item-posa_row_id",
                    "Sales Invoice Item-posa_offer_applied",
                    "POS Invoice Item-posa_offer_applied",
                    "Sales Invoice Item-posa_is_offer",
                    "POS Invoice Item-posa_is_offer",
                    "Sales Invoice Item-posa_is_replace",
                    "POS Invoice Item-posa_is_replace",
                    "POS Profile-posa_auto_set_batch",
                    "POS Profile-posa_search_serial_no",
                    "Sales Invoice-posa_additional_notes_section",
                    "POS Invoice-posa_additional_notes_section",
                    "Sales Invoice-posa_notes",
                    "Sales Invoice-posa_authorization_code",
                    "POS Invoice-posa_notes",
                    "POS Invoice-posa_authorization_code",
                    "Sales Invoice-posa_column_break_111",
                    "POS Invoice-posa_column_break_111",
                    "Sales Invoice-posa_delivery_date",
                    "POS Invoice-posa_delivery_date",
                    "Sales Invoice Item-posa_notes",
                    "POS Invoice Item-posa_notes",
                    "Sales Invoice Item-posa_delivery_date",
                    "POS Invoice Item-posa_delivery_date",
                    "Sales Order-posa_additional_notes_section",
                    "Sales Order-posa_notes",
                    "Sales Order Item-posa_notes",
                    "POS Profile-posa_allow_sales_order",
                    "POS Profile-custom_allow_select_sales_order",
                    "POS Profile-posa_create_only_sales_order",
                    "POS Profile-posa_column_break_112",
                    "POS Profile-posa_show_template_items",
                    "POS Profile-posa_hide_variants_items",
                    "Customer-posa_referral_code",
                    "POS Profile-posa_fetch_coupon",
                    "Company-posa_referral_section",
                    "Company-posa_auto_referral",
                    "Company-posa_column_break_22",
                    "Company-posa_customer_offer",
                    "Company-posa_primary_offer",
                    "Company-posa_referral_campaign",
                    "Customer-posa_referral_company",
                    "Customer-posa_referral_section",
                    "Customer-posa_birthday",
                    "Sales Order-posa_offers",
                    "Sales Order-posa_coupons",
                    "Sales Order Item-posa_row_id",
                    "POS Profile-posa_tax_inclusive",
                    "POS Profile-posa_use_percentage_discount",
                    "POS Profile-posa_allow_customer_purchase_order",
                    "POS Profile-posa_allow_purchase_order",
                    "POS Profile-posa_allow_purchase_receipt",
                    "POS Profile-posa_allow_create_purchase_items",
                    "POS Profile-posa_allow_create_purchase_suppliers",
                    "POS Profile-posa_allow_print_last_invoice",
                    "POS Profile-posa_display_additional_notes",
                    "POS Profile-posa_display_authorization_code",
                    "POS Profile-posa_allow_write_off_change",
                    "POS Profile-posa_new_line",
                    "POS Profile-posa_input_qty",
                    "POS Profile-posa_focus_cart_qty_after_item_add",
                    "POS Profile-posa_display_item_code",
                    "POS Profile-posa_allow_zero_rated_items",
                    "POS Profile-posa_allow_print_draft_invoices",
                    "POS Profile-posa_allow_select_print_format_in_payments",
                    "Address-posa_delivery_charges",
                    "Sales Invoice-posa_delivery_charges",
                    "Sales Invoice-posa_delivery_charges_rate",
                    "POS Invoice-posa_delivery_charges",
                    "POS Invoice-posa_delivery_charges_rate",
                    "POS Profile-posa_auto_set_delivery_charges",
                    "POS Profile-posa_use_delivery_charges",
                    "POS Profile-hide_expected_amount",
                    "POS Profile-posa_display_discount_percentage",
                    "POS Profile-posa_display_discount_amount",
                    "POS Profile-posa_allow_change_posting_date",
                    "POS Profile-posa_default_card_view",
                    "POS Profile-posa_default_sales_order",
                    "POS Profile-column_break_dqsba",
                    "POS Profile-posa_use_server_cache",
                    "POS Profile-posa_server_cache_duration",
                    "POS Profile-posa_fast_counter_mode",
                    "POS Profile-posa_hot_catalog_limit",
                    "POS Profile-posa_fast_counter_positive_stock_only",
                    "POS Profile-posa_allow_item_quick_edit",
                    "POS Profile-posa_ui_template",
                    "Item-retailmind_short_name",
                    "Item-retailmind_controlled_item",
                    "Item-retailmind_non_discountable",
                    "Item-retailmind_locked_for_sale",
                    "POS Profile-posa_allow_duplicate_customer_names",
                    "POS Profile-column_break_anyol",
                    "POS Profile-pose_use_limit_search",
                    "POS Profile-posa_search_batch_no",
                    "POS Profile-pos_awesome_payments",
                    "POS Profile-posa_use_pos_awesome_payments",
                    "POS Profile-posa_allow_make_new_payments",
                    "POS Profile-posa_allow_reconcile_payments",
                    "POS Profile-column_break_uolvm",
                    "POS Profile-posa_allow_mpesa_reconcile_payments",
                    "POS Profile-posa_enable_print_audit",
                    "POS Profile-posa_qz_printer_name",
                    "POS Profile-posa_enable_camera_scanning",
                    "POS Profile-posa_camera_scan_type",
                    "POS Profile-posa_language",
                    "POS Profile-posa_enable_return_validity",
                    "POS Profile-posa_return_validity_days",
                    "POS Profile-posa_enable_cash_movement",
                    "POS Profile-posa_allow_pos_expense",
                    "POS Profile-posa_allow_cash_deposit",
                    "POS Profile-posa_default_expense_account",
                    "POS Profile-posa_allowed_expense_accounts",
                    "POS Profile-posa_default_source_account",
                    "POS Profile-posa_allow_source_account_override",
                    "POS Profile-posa_allowed_source_accounts",
                    "POS Profile-posa_back_office_cash_account",
                    "POS Profile-posa_allow_cancel_submitted_cash_movement",
                    "POS Profile-posa_allow_delete_cancelled_cash_movement",
                    "POS Profile-posa_require_cash_movement_remarks",
                    "POS Profile-posa_cash_movement_max_amount",
                    "POS Profile-posa_section_awesome_dashboard",
                    "POS Profile-posa_enable_awesome_dashboard",
                    "POS Profile-posa_allow_company_dashboard_scope",
                    "POS Profile-posa_low_stock_alert_threshold",
                    "POS Settings-posa_enable_return_validity",
                    "POS Settings-posa_return_validity_days",
                    "POS Settings-posa_section_dashboard",
                    "POS Settings-posa_enable_awesome_dashboard_global",
                    "POS Settings-posa_dashboard_default_scope",
                    "POS Settings-posa_dashboard_low_stock_alert_threshold",
                    "POS Invoice-posa_return_valid_upto",
                    "Sales Invoice-posa_return_valid_upto",
                    "Sales Invoice-posa_cashier",
                    "POS Invoice-posa_cashier",
                    "Sales Invoice-posa_below_cost_override",
                    "Sales Invoice-posa_below_cost_override_by",
                    "Sales Invoice-posa_below_cost_override_reason",
                    "Sales Invoice-posa_below_cost_override_details",
                    "POS Invoice-posa_below_cost_override",
                    "POS Invoice-posa_below_cost_override_by",
                    "POS Invoice-posa_below_cost_override_reason",
                    "POS Invoice-posa_below_cost_override_details",
                    "User-posa_pos_pin",
                ),
            ]
        ],
    },
    {
        "doctype": "Role",
        "filters": [["name", "in", ("POS Awesome Supervisor", "POS Awesome Settings Manager")]],
    },
    {
        "doctype": "Property Setter",
        "filters": [
            [
                "name",
                "in",
                (
                    "Sales Invoice-posa_pos_opening_shift-no_copy",
                    "POS Invoice-posa_pos_opening_shift-no_copy",
                    "Sales Invoice Reference-sales_invoice-reqd",
                    "Sales Invoice-update_outstanding_for_self-default",
                    # Keep POS Closing Shift rows identical to the former POS Awesome
                    # copy of this doctype now that ERPNext v16 owns it.
                    "Sales Invoice Reference-posting_date-fetch_from",
                    "Sales Invoice Reference-customer-fetch_from",
                    "Sales Invoice Reference-customer-in_list_view",
                    "Sales Invoice Reference-grand_total-fetch_from",
                    "Sales Invoice Reference-is_return-fetch_from",
                    "Sales Invoice Reference-return_against-fetch_from",
                ),
            ]
        ],
    },
    {
        "doctype": "Custom Field",
        "filters": [
            [
                "name",
                "in",
                [
                    "POS Profile-posa_allow_multi_currency",
                    "POS Profile-posa_decimal_precision",
                    "POS Profile-posa_enable_multi_currency_payments",
                    "POS Profile-posa_allowed_currencies",
                    "POS Profile-posa_allow_payment_currency_selection",
                    "POS Profile-posa_allow_manual_payment_exchange_rate",
                    "POS Profile-posa_default_payment_currency",
                    "POS Profile-posa_enable_multi_currency_change",
                    "POS Payment Method-posa_default_payment_currency",
                    "Sales Invoice Payment-posa_payment_currency",
                    "Sales Invoice Payment-posa_original_amount",
                    "Sales Invoice Payment-posa_exchange_rate",
                    "Sales Invoice Payment-posa_company_exchange_rate",
                    "Sales Invoice Payment-posa_rate_date",
                    "Sales Invoice Payment-posa_rate_source",
                    "Sales Invoice Payment-posa_account_currency",
                    "Sales Invoice Payment-posa_account_amount",
                    "Payment Entry-posa_payment_currency",
                    "Payment Entry-posa_original_amount",
                    "Payment Entry-posa_invoice_currency",
                    "Payment Entry-posa_exchange_rate",
                    "Payment Entry-posa_company_exchange_rate",
                    "Payment Entry-posa_rate_date",
                    "Payment Entry-posa_rate_source",
                    "Payment Entry-posa_account_currency",
                    "Payment Entry-posa_account_amount",
                    "Sales Invoice-posa_change_returns",
                    "Sales Invoice-posa_change_returned",
                    "Sales Invoice-posa_remaining_change",
                    "POS Invoice-posa_change_returns",
                    "POS Invoice-posa_change_returned",
                    "POS Invoice-posa_remaining_change",
                ],
            ]
        ],
    },
]

# Permissions for Custom DocTypes
# --------------------------------
permissions = []
