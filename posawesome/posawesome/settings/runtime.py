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
PROFILE_FLAGS = LAYOUT_FLAGS | PRINT_FLAGS


def printing_available():
    meta = frappe.get_meta(DOCTYPE)
    return all(meta.has_field(key) for key in PRINT_FLAGS | {"printing_migrated"})


def stored_switches(profile):
    """Use each complete migrated group independently. Old rows have zero-filled print columns."""
    if not profile.name or not frappe.db.exists("DocType", DOCTYPE):
        return {}
    groups = [LAYOUT_FLAGS]
    columns = set(LAYOUT_FLAGS)
    if printing_available():
        groups.append(PRINT_FLAGS)
        columns.update(PRINT_FLAGS | {"printing_migrated"})
    row = frappe.db.get_value(DOCTYPE, {"pos_profile": profile.name}, sorted(columns), as_dict=True)
    values = {}
    if not row:
        return values
    for group in groups:
        if group == PRINT_FLAGS and row.get("printing_migrated") != 1:
            continue
        if all(
            (df := profile.meta.get_field(key))
            and df.fieldtype == "Check"
            and not df.is_virtual
            and type(row.get(key)) in (int, bool)
            and row[key] in (0, 1)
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
