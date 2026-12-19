"""Reviewed controls that stay on ERPNext's POS Profile, outside the linked mirror."""

from decimal import Decimal

from frappe import _

from posawesome.posawesome.api.selling_price_lists import get_manual_selling_price_list_filters
from posawesome.posawesome.settings.tables import filters_for, writable

PREFIX = "native__"
CHECKS = frozenset(
    {
        "auto_add_item_to_cart",
        "hide_images",
        "allow_discount_change",
        "allow_rate_change",
        "disable_rounded_total",
        "ignore_pricing_rule",
        "allow_partial_payment",
        "set_grand_total_to_default_mop",
        "hide_unavailable_items",
        "validate_stock_on_save",
        "print_receipt_on_order_complete",
    }
)
SELECTS = {
    "action_on_new_invoice": (
        "Always Ask",
        "Save Changes and Load New Invoice",
        "Discard Changes and Load New Invoice",
    ),
    "apply_discount_on": ("Grand Total", "Net Total"),
}
LINKS = {
    "selling_price_list": "Price List",
    "tax_category": "Tax Category",
    "taxes_and_charges": "Sales Taxes and Charges Template",
    "letter_head": "Letter Head",
    "print_format": "Print Format",
    "select_print_heading": "Print Heading",
    "tc_name": "Terms and Conditions",
    "warehouse": "Warehouse",
    "cost_center": "Cost Center",
    "write_off_cost_center": "Cost Center",
    "account_for_change_amount": "Account",
    "write_off_account": "Account",
    "income_account": "Account",
    "expense_account": "Account",
}
TYPES = {
    **dict.fromkeys(CHECKS, "Check"),
    **dict.fromkeys(SELECTS, "Select"),
    **dict.fromkeys(LINKS, "Link"),
    "write_off_limit": "Currency",
}
CLOSED_ONLY = {
    "warehouse",
    "write_off_limit",
    *(k for k, v in LINKS.items() if v in ("Account", "Cost Center")),
}


def link_filters(key, profile):
    if key == "selling_price_list":
        return get_manual_selling_price_list_filters(profile)
    if key == "print_format":
        return filters_for(profile, key, "Print Format")
    if key == "tc_name":
        return {"selling": 1, "disabled": 0}
    if key == "select_print_heading":
        return {"docstatus": ["!=", 2]}
    if key in ("tax_category", "letter_head"):
        return {"disabled": 0}
    if key == "taxes_and_charges":
        return {"company": profile.company, "disabled": 0, "docstatus": ["!=", 2]}
    filters = {"company": profile.company, "is_group": 0, "disabled": 0}
    if key == "account_for_change_amount":
        filters["account_type"] = ["in", ["Cash", "Bank"]]
    elif key == "income_account":
        filters["account_type"] = "Income Account"
    elif key in ("expense_account", "write_off_account"):
        filters["report_type"] = "Profit and Loss"
    return filters


def expose_native(profile, row, can_write, open_shift, permitted_names):
    key = row["field"]
    df = profile.meta.get_field(key)
    # Keep native controls distinct from similarly named POS Awesome flags.
    row["field"] = PREFIX + key
    row["label"] = _("ERPNext") + " · " + row["label"]
    if key not in can_write:
        row["reason"] = _("You need write permission for this POS Profile field.")
        return
    dependency = "update_stock" if key == "warehouse" else None
    if (
        df.fieldtype != TYPES[key]
        or not writable(df)
        or (df.depends_on or None) != dependency
        or df.mandatory_depends_on
        or (key in LINKS and df.options != LINKS[key])
        or (key in SELECTS and tuple((df.options or "").splitlines()) != SELECTS[key])
    ):
        row["reason"] = _("This field has different rules on this site. Use the POS Profile form.")
        return
    if key in CLOSED_ONLY and open_shift:
        row["reason"] = _("Close all shifts for this setup before changing stock or accounting defaults.")
        return
    if dependency and not profile.get(dependency):
        row["reason"] = _("This setup does not update stock.")
        return
    if key in LINKS:
        choices = permitted_names(LINKS[key], link_filters(key, profile))
        if not choices or (row["value"] and row["value"] not in choices):
            row["reason"] = _(
                "No matching records are available or the current value is outside your allowed choices."
            )
            return
        row.update(choices=choices, required=bool(df.reqd))
    row["read_only"] = False


def valid_native(row, value):
    key = row["field"].removeprefix(PREFIX)
    if key in CHECKS:
        return type(value) is int and value in (0, 1)
    if key in SELECTS:
        return value in SELECTS[key]
    if key in LINKS:
        return isinstance(value, str) and (
            value in row.get("choices", []) or (not value and not row["required"])
        )
    return (
        key == "write_off_limit"
        and type(value) in (int, float)
        and 0 <= value < 1e12
        and Decimal(str(value)).as_tuple().exponent >= -9
    )
