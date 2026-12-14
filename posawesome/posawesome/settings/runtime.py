"""Project trusted layout values onto authorized, request-local POS profiles."""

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


def stored_layout(profile):
    """Return a complete switch group or use the native profile during rollout."""
    if not profile.name or not frappe.db.exists("DocType", DOCTYPE):
        return {}
    if any(
        not (df := profile.meta.get_field(key)) or df.fieldtype != "Check" or df.is_virtual
        for key in LAYOUT_FLAGS
    ):
        return {}
    row = frappe.db.get_value(DOCTYPE, {"pos_profile": profile.name}, sorted(LAYOUT_FLAGS), as_dict=True)
    if not row or any(
        type(row.get(key)) not in (int, bool) or row[key] not in (0, 1) for key in LAYOUT_FLAGS
    ):
        return {}
    return {key: int(row[key]) for key in LAYOUT_FLAGS}


def checkout_profile(profile):
    # Only mutate a fresh document obtained for this response. Keep Frappe's
    # Document field filtering and the original profile revision on the wire.
    for key, value in stored_layout(profile).items():
        profile.set(key, value)
    return profile
