"""Project trusted profile values onto authorized, request-local POS profiles."""

from decimal import Decimal

import frappe

from posawesome.posawesome.api.offline_cashier import ACCESS_HOURS_FIELD, MAX_ACCESS_HOURS

DOCTYPE = "POS Awesome Profile Settings"
LAYOUT_FLAGS = frozenset(
    {
        "posa_display_item_code",
        "posa_display_discount_percentage",
        "posa_display_discount_amount",
        "posa_display_additional_notes",
        "posa_focus_cart_qty_after_item_add",
        "posa_default_card_view",
        "posa_input_qty",
        "posa_new_line",
    }
)


PRINT_FLAGS = frozenset(
    {
        "posa_allow_print_last_invoice",
        "posa_show_custom_name_marker_on_print",
        "posa_allow_select_print_format_in_payments",
        "posa_open_print_in_new_tab",
        "posa_allow_print_draft_invoices",
    }
)
CATALOG_FIELDS = frozenset(
    {
        "posa_fast_counter_mode",
        "posa_hot_catalog_limit",
        "posa_fast_counter_positive_stock_only",
        "posa_force_server_items",
        "posa_use_server_cache",
        "posa_server_cache_duration",
        "pose_use_limit_search",
        "posa_search_limit",
        "posa_force_reload_items",
        "posa_smart_reload_mode",
    }
)
STOCK_FIELDS = frozenset(
    {
        "posa_allow_item_quick_edit",
        "posa_auto_set_batch",
        "posa_block_sale_beyond_available_qty",
        "posa_camera_scan_type",
        "posa_display_items_in_stock",
        "posa_enable_camera_scanning",
        "posa_hide_variants_items",
        "posa_search_batch_no",
        "posa_search_serial_no",
        "posa_show_template_items",
    }
)
CUSTOMER_FIELDS = frozenset(
    {
        "posa_allow_credit_sale",
        "posa_allow_customer_purchase_order",
        "posa_allow_duplicate_customer_names",
        "posa_fetch_coupon",
        "posa_show_customer_balance",
        "posa_allow_partial_payment",
    }
)
PAYMENT_FIELDS = frozenset(
    {
        "posa_allow_make_new_payments",
        "posa_allow_manual_payment_exchange_rate",
        "posa_allow_mpesa_reconcile_payments",
        "posa_allow_multi_currency",
        "posa_allow_payment_currency_selection",
        "posa_allow_reconcile_payments",
        "posa_allow_write_off_change",
        "posa_cash_mode_of_payment",
        "posa_default_payment_currency",
        "posa_enable_multi_currency_change",
        "posa_enable_multi_currency_payments",
        "posa_use_pos_awesome_payments",
    }
)
TEXT_FIELDS = {"posa_brand_name", "posa_brand_short_name", "posa_qz_printer_name"}
DYNAMIC_FIELDS = {"posa_brand_logo": "Attach Image", "posa_language": "Select"}
LINK_FIELDS = {
    "posa_default_country": "Country",
    "posa_back_office_cash_account": "Account",
    "posa_default_expense_account": "Account",
    "posa_default_source_account": "Account",
    "posa_gift_card_liability_account": "Account",
    "posa_default_payment_currency": "Currency",
    "posa_cash_mode_of_payment": "Mode of Payment",
}
SPECIAL_DEPENDENCIES = {
    "posa_brand_logo": "eval:doc.posa_enable_custom_branding",
    "posa_brand_name": "eval:doc.posa_enable_custom_branding",
    "posa_brand_short_name": "eval:doc.posa_enable_custom_branding",
    "posa_back_office_cash_account": "eval:doc.posa_enable_cash_movement==1 && doc.posa_allow_cash_deposit==1",
    "posa_default_expense_account": "eval:doc.posa_enable_cash_movement==1 && doc.posa_allow_pos_expense==1",
}
EXPRESSION_DEPENDENCIES = {
    "posa_allow_cancel_submitted_cash_movement": "posa_enable_cash_movement",
    "posa_allow_cash_deposit": "posa_enable_cash_movement",
    "posa_allow_delete_cancelled_cash_movement": "posa_enable_cash_movement",
    "posa_allow_pos_expense": "posa_enable_cash_movement",
    "posa_allow_source_account_override": "posa_enable_cash_movement",
    "posa_cash_movement_max_amount": "posa_enable_cash_movement",
    "posa_default_source_account": "posa_enable_cash_movement",
    "posa_require_cash_movement_remarks": "posa_enable_cash_movement",
    "posa_auto_open_customer_display": "posa_enable_customer_display",
    "posa_allow_supervisor_manage_gift_cards": "posa_use_gift_cards",
    "posa_gift_card_liability_account": "posa_use_gift_cards",
    "posa_allow_company_dashboard_scope": "posa_enable_awesome_dashboard",
    "posa_low_stock_alert_threshold": "posa_enable_awesome_dashboard",
    "posa_below_cost_action": "posa_enable_below_cost_guard",
    "posa_missing_cost_action": "posa_enable_below_cost_guard",
    "posa_minimum_margin_percentage": "posa_enable_below_cost_guard",
    "posa_enable_multi_currency_payments": "posa_allow_multi_currency",
    "posa_allow_payment_currency_selection": "posa_enable_multi_currency_payments",
    "posa_allow_manual_payment_exchange_rate": "posa_enable_multi_currency_payments",
    "posa_default_payment_currency": "posa_enable_multi_currency_payments",
    "posa_enable_multi_currency_change": "posa_enable_multi_currency_payments",
}
OFFLINE_FIELDS = frozenset(
    {
        "posa_allow_delete",
        "posa_allow_delete_offline_invoice",
        "posa_allow_offline_customer_credit",
        "posa_allow_offline_sale_without_stock_verification",
        "posa_allow_submissions_in_background_job",
        "posa_local_storage",
        "posa_offline_cache_max_age_hours",
        "posa_offline_cashier_access_hours",
        "posa_offline_stale_cache_action",
    }
)
RETURN_FIELDS = frozenset(
    {
        "custom_allow_create_quotation",
        "custom_allow_select_sales_order",
        "posa_allow_free_batch_return",
        "posa_allow_item_exchange",
        "posa_allow_return",
        "posa_allow_return_without_invoice",
        "posa_allow_sales_order",
        "posa_create_only_sales_order",
        "posa_default_sales_order",
        "posa_enable_return_validity",
        "posa_return_validity_days",
    }
)
SALES_FIELDS = frozenset(
    {
        "posa_allow_change_posting_date",
        "posa_allow_line_item_name_override",
        "posa_allow_price_list_rate_change",
        "posa_allow_user_to_edit_additional_discount",
        "posa_allow_user_to_edit_item_discount",
        "posa_allow_user_to_edit_rate",
        "posa_allow_zero_rated_items",
        "posa_apply_customer_discount",
        "posa_below_cost_action",
        "posa_display_authorization_code",
        "posa_enable_below_cost_guard",
        "posa_enable_price_list_dropdown",
        "posa_force_price_from_customer_price_list",
        "posa_max_discount_allowed",
        "posa_minimum_margin_percentage",
        "posa_missing_cost_action",
        "posa_tax_inclusive",
        "posa_use_percentage_discount",
    }
)
DECIMAL_FIELDS = {
    "posa_cash_movement_max_amount": "Currency",
    "posa_offline_cache_max_age_hours": "Float",
    "posa_max_discount_allowed": "Float",
    "posa_minimum_margin_percentage": "Percent",
}
SCAN_TYPE = "posa_camera_scan_type"
SCAN_OPTIONS = ("QR Code", "Barcode", "Both")
SELECT_OPTIONS = {
    "posa_ui_template": ("Classic", "POS Awesome Counter Grid", "POS Awesome Retail"),
    "posa_decimal_precision": ("0", "1", "2", "3", "4", "5"),
    "posa_offline_stale_cache_action": ("Warn", "Block"),
    SCAN_TYPE: SCAN_OPTIONS,
    "posa_below_cost_action": ("Block", "POS Supervisor Override", "Warning Only"),
    "posa_missing_cost_action": ("Allow", "Block"),
}
INTEGER_FIELDS = {
    "posa_raw_print_width",
    "posa_low_stock_alert_threshold",
    ACCESS_HOURS_FIELD,
    "posa_return_validity_days",
    "posa_hot_catalog_limit",
    "posa_search_limit",
    "posa_server_cache_duration",
}
DEPENDENCIES = {
    **EXPRESSION_DEPENDENCIES,
    "posa_brand_logo": "posa_enable_custom_branding",
    "posa_brand_name": "posa_enable_custom_branding",
    "posa_brand_short_name": "posa_enable_custom_branding",
    "posa_back_office_cash_account": "posa_allow_cash_deposit",
    "posa_default_expense_account": "posa_allow_pos_expense",
    "posa_allow_create_purchase_items": "posa_allow_purchase_order",
    "posa_allow_create_purchase_suppliers": "posa_allow_purchase_order",
    "posa_allow_purchase_receipt": "posa_allow_purchase_order",
    "posa_use_percentage_discount": "posa_allow_user_to_edit_additional_discount",
    "posa_allow_make_new_payments": "posa_use_pos_awesome_payments",
    "posa_allow_reconcile_payments": "posa_use_pos_awesome_payments",
    "posa_allow_mpesa_reconcile_payments": "posa_use_pos_awesome_payments",
    "posa_allow_credit_sale": "posa_allow_partial_payment",
    SCAN_TYPE: "posa_enable_camera_scanning",
    "posa_hide_variants_items": "posa_show_template_items",
    "posa_hot_catalog_limit": "posa_fast_counter_mode",
    "posa_fast_counter_positive_stock_only": "posa_fast_counter_mode",
    "posa_search_limit": "pose_use_limit_search",
    "posa_server_cache_duration": "posa_use_server_cache",
}
GENERAL_FIELDS = frozenset(
    {
        "posa_brand_logo",
        "posa_brand_name",
        "posa_brand_short_name",
        "posa_default_country",
        "posa_enable_custom_branding",
        "posa_language",
        "posa_ui_template",
    }
)
PRECISION_FIELDS = frozenset(
    {
        "posa_decimal_precision",
    }
)
CASH_FIELDS = frozenset(
    {
        "posa_allow_cancel_submitted_cash_movement",
        "posa_allow_cash_deposit",
        "posa_allow_delete_cancelled_cash_movement",
        "posa_allow_pos_expense",
        "posa_allow_source_account_override",
        "posa_back_office_cash_account",
        "posa_cash_movement_max_amount",
        "posa_default_expense_account",
        "posa_default_source_account",
        "posa_enable_cash_movement",
        "posa_require_cash_movement_remarks",
    }
)
PURCHASING_FIELDS = frozenset(
    {
        "posa_allow_create_purchase_items",
        "posa_allow_create_purchase_suppliers",
        "posa_allow_purchase_order",
        "posa_allow_purchase_receipt",
        "posa_auto_set_delivery_charges",
        "posa_use_delivery_charges",
    }
)
PRINTER_FIELDS = frozenset(
    {
        "posa_auto_open_customer_display",
        "posa_enable_customer_display",
        "posa_enable_print_audit",
        "posa_qz_printer_name",
        "posa_raw_print_width",
        "posa_raw_printing",
        "posa_silent_print",
    }
)
STAFF_FIELDS = frozenset(
    {
        "posa_hide_closing_shift",
    }
)
GIFTCARDS_FIELDS = frozenset(
    {
        "posa_allow_supervisor_manage_gift_cards",
        "posa_gift_card_liability_account",
        "posa_use_gift_cards",
    }
)
REPORTS_FIELDS = frozenset(
    {
        "posa_allow_company_dashboard_scope",
        "posa_enable_awesome_dashboard",
        "posa_low_stock_alert_threshold",
    }
)

INVOICE_MODE = "create_pos_invoice_instead_of_sales_invoice"
LEGACY_SWITCHES = frozenset({"hide_expected_amount", "use_customer_credit", "use_cashback", INVOICE_MODE})

MIGRATED_GROUPS = {
    "legacy_switches_migrated": LEGACY_SWITCHES,
    "printing_migrated": PRINT_FLAGS,
    "catalog_migrated": CATALOG_FIELDS,
    "stock_migrated": STOCK_FIELDS,
    "customers_migrated": CUSTOMER_FIELDS,
    "payments_migrated": PAYMENT_FIELDS,
    "sales_migrated": SALES_FIELDS,
    "returns_migrated": RETURN_FIELDS,
    "offline_migrated": OFFLINE_FIELDS,
    "general_migrated": GENERAL_FIELDS,
    "precision_migrated": PRECISION_FIELDS,
    "cash_migrated": CASH_FIELDS,
    "purchasing_migrated": PURCHASING_FIELDS,
    "printer_migrated": PRINTER_FIELDS,
    "staff_migrated": STAFF_FIELDS,
    "giftcards_migrated": GIFTCARDS_FIELDS,
    "reports_migrated": REPORTS_FIELDS,
}
PROFILE_FLAGS = LAYOUT_FLAGS.union(*MIGRATED_GROUPS.values())


def field_type(key):
    if key in TEXT_FIELDS:
        return "Data"
    if key in DYNAMIC_FIELDS:
        return DYNAMIC_FIELDS[key]
    if key in LINK_FIELDS:
        return "Link"
    if key in SELECT_OPTIONS:
        return "Select"
    if key in DECIMAL_FIELDS:
        return DECIMAL_FIELDS[key]
    return "Int" if key in INTEGER_FIELDS else "Check"


def compatible_field(key, df):
    if df.fieldtype != field_type(key) or df.is_virtual:
        return False
    if key in LINK_FIELDS:
        return df.options == LINK_FIELDS[key]
    return key not in SELECT_OPTIONS or tuple((df.options or "").splitlines()) == SELECT_OPTIONS[key]


def valid_value(key, value):
    if key in LINK_FIELDS or key in TEXT_FIELDS or key in DYNAMIC_FIELDS:
        return value is None or isinstance(value, str)
    if key in SELECT_OPTIONS:
        return isinstance(value, str) and value in SELECT_OPTIONS[key]
    if key in DECIMAL_FIELDS:
        # Preserve historical values on reads. New edits must fit decimal(21,9).
        return type(value) in (float, int) and -(10**12) < value < 10**12
    if key == ACCESS_HOURS_FIELD:
        return type(value) is int and 1 <= value <= MAX_ACCESS_HOURS
    if key in INTEGER_FIELDS:
        return type(value) is int and 0 <= value <= 2147483647
    return type(value) in (int, bool) and value in (0, 1)


def valid_edit(key, value):
    if not valid_value(key, value):
        return False
    if key in TEXT_FIELDS or key in DYNAMIC_FIELDS:
        return (
            isinstance(value, str)
            and len(value) <= 140
            and all(c.isprintable() and c not in "<>" for c in value)
        )
    if key in DECIMAL_FIELDS:
        return (
            value >= 0
            and (key != "posa_max_discount_allowed" or value <= 100)
            and Decimal(str(value)).as_tuple().exponent >= -9
        )
    return type(value) is int or key in SELECT_OPTIONS or key in LINK_FIELDS


def available_groups(meta):
    yield None, LAYOUT_FLAGS
    for marker, fields in MIGRATED_GROUPS.items():
        if all(meta.has_field(key) for key in fields | {marker}):
            yield marker, fields


def stored_switches(profile):
    """Use each complete migrated group independently. Ignore zero-filled columns on older rows."""
    if not profile.name or not frappe.db.exists("DocType", DOCTYPE):
        return {}
    groups = list(available_groups(frappe.get_meta(DOCTYPE)))
    columns = set()
    for marker, fields in groups:
        columns.update(fields)
        if marker:
            columns.add(marker)
    row = frappe.db.get_value(DOCTYPE, {"pos_profile": profile.name}, sorted(columns), as_dict=True)
    values = {}
    if not row:
        return values
    for marker, group in groups:
        if marker and row.get(marker) != 1:
            continue
        if all(
            (df := profile.meta.get_field(key))
            and compatible_field(key, df)
            and key in row
            and valid_value(key, row[key])
            for key in group
        ):
            values.update({key: int(row[key]) if field_type(key) == "Check" else row[key] for key in group})
    return values


def checkout_profile(profile):
    # Only mutate a fresh document obtained for this response. Keep Frappe's
    # Document field filtering and the original profile revision on the wire.
    values = stored_switches(profile)
    # Keep each group aligned with native server permissions and invoice validation.
    for group in MIGRATED_GROUPS.values():
        if group in (PRINT_FLAGS, CATALOG_FIELDS):
            continue
        if any(profile.get(key) != values[key] for key in group.intersection(values)):
            for key in group:
                values.pop(key, None)
    for key, value in values.items():
        profile.set(key, value)
    return profile
