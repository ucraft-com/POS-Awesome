"""Project trusted profile values onto authorized, request-local POS profiles."""

import frappe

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
INTEGER_FIELDS = {"posa_hot_catalog_limit", "posa_search_limit", "posa_server_cache_duration"}
DEPENDENCIES = {
    "posa_hot_catalog_limit": "posa_fast_counter_mode",
    "posa_fast_counter_positive_stock_only": "posa_fast_counter_mode",
    "posa_search_limit": "pose_use_limit_search",
    "posa_server_cache_duration": "posa_use_server_cache",
}
PROFILE_FLAGS = LAYOUT_FLAGS | PRINT_FLAGS | CATALOG_FIELDS


def field_type(key):
    return "Int" if key in INTEGER_FIELDS else "Check"


def valid_value(key, value):
    if key in INTEGER_FIELDS:
        return type(value) is int and 0 <= value <= 2147483647
    return type(value) in (int, bool) and value in (0, 1)


def available_groups(meta):
    yield None, LAYOUT_FLAGS
    for marker, fields in (("printing_migrated", PRINT_FLAGS), ("catalog_migrated", CATALOG_FIELDS)):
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
            and df.fieldtype == field_type(key)
            and not df.is_virtual
            and valid_value(key, row.get(key))
            for key in group
        ):
            values.update({key: int(row[key]) for key in group})
    return values


def checkout_profile(profile):
    # Only mutate a fresh document obtained for this response. Keep Frappe's
    # Document field filtering and the original profile revision on the wire.
    for key, value in stored_switches(profile).items():
        profile.set(key, value)
    return profile
