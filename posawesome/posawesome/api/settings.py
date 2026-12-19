"""Settings Center API. Configuration is independent of opening shifts."""

from datetime import date
from html import escape

import frappe
from frappe import _

from posawesome.posawesome.api.pos_access import get_authorized_pos_profile
from posawesome.posawesome.settings import native
from posawesome.posawesome.settings.access import require_settings_reader
from posawesome.posawesome.settings.runtime import DYNAMIC_FIELDS, INVOICE_MODE, LINK_FIELDS, valid_edit
from posawesome.posawesome.settings.service import (
    ACCOUNT_LISTS,
    payment_choices,
    read_configuration,
)
from posawesome.posawesome.settings.tables import (
    PAYMENT_CURRENCY,
    PAYMENT_OVERRIDES,
    TABLES,
    apply_rows,
    valid_overrides,
    valid_rows,
)


@frappe.whitelist()
def authorize_terminal_maintenance(pos_profile: str):
    """Check the signed-in manager and the verified operator before local maintenance."""
    from posawesome.posawesome.api.terminal_state import get_active_terminal_cashier

    user = require_settings_reader()
    if not pos_profile or get_active_terminal_cashier(pos_profile) != user:
        frappe.throw(
            _("Sign in with your own manager account to maintain this terminal."), frappe.PermissionError
        )
    return True


@frappe.whitelist()
def get_settings_context():
    from posawesome.posawesome.api.shifts import _open_vouchers

    user = require_settings_reader()
    profiles = []
    # get_list applies Frappe's permission query conditions and user permissions.
    for row in frappe.get_list(
        "POS Profile",
        fields=["name", "company"],
        filters={"disabled": 0},
        order_by="company asc, name asc",
        limit_page_length=0,
    ):
        try:
            get_authorized_pos_profile(row.name, company=row.company)
        except frappe.PermissionError:
            continue
        profiles.append({"name": row.name, "company": row.company})
    openings = _open_vouchers(user)
    active = openings[0]["pos_profile"] if openings else None
    return {
        "profiles": profiles,
        "active_profile": active if any(p["name"] == active for p in profiles) else None,
    }


@frappe.whitelist()
def get_settings(pos_profile, company=None):
    require_settings_reader()
    profile = get_authorized_pos_profile(pos_profile, company=company)
    return read_configuration(profile)


@frappe.whitelist(methods=["POST"])
def save_layout_settings(pos_profile: str, company: str, revision: str, changes):
    """Apply one reviewed setup draft through normal document validation and permissions."""
    require_settings_reader()
    if not company or not pos_profile:
        frappe.throw(_("Select a company and selling setup."))
    profile = get_authorized_pos_profile(pos_profile, company=company)
    profile.check_permission("write")
    current = read_configuration(profile)
    if revision != current["revision"]:
        frappe.throw(_("Settings changed. Refresh settings and review your changes again."))
    if isinstance(changes, str):
        changes = frappe.parse_json(changes)
    if not isinstance(changes, dict) or not changes:
        frappe.throw(_("Select at least one profile change."))
    allowed = {
        row["field"]: row for row in current["settings"] if not row["read_only"] and row["scope"] == "setup"
    }
    audit = []
    for name, value in changes.items():
        entry = allowed.get(name)
        valid = False
        if entry:
            if name.startswith(native.PREFIX):
                valid = native.valid_native(entry, value)
            elif name == PAYMENT_OVERRIDES:
                valid = valid_overrides(entry, value)
            elif name in TABLES:
                valid = valid_rows(entry.get("columns"), value)
            elif name in LINK_FIELDS or name in DYNAMIC_FIELDS:
                valid = valid_edit(name, value) and (value == "" or value in entry.get("choices", []))
            else:
                valid = valid_edit(name, value)
        if not valid:
            frappe.throw(_("Choose an allowed value for an editable setting."))
        old = allowed[name]["value"]
        if old != value:
            audit.append(escape(f"{name}: {old} → {value}"))
    for key, table in ACCOUNT_LISTS.items():
        default = changes.get(key, profile.get(key))
        if changes.get(table) and default and default not in {r["account"] for r in changes[table]}:
            frappe.throw(_("Include the default account in the allowed list or clear the default."))
    if "posa_allowed_currencies" in changes:
        key = "posa_default_payment_currency"
        currency = changes.get(key, profile.get(key))
        proposed = [
            dict(row, value=changes["posa_allowed_currencies"])
            if row["id"] == "POS Profile.posa_allowed_currencies"
            else row
            for row in current["settings"]
        ]
        choices = payment_choices(key, proposed)
        if currency and currency not in choices:
            frappe.throw(_("Allow the default payment currency or clear the default."))
        for row in changes.get(PAYMENT_OVERRIDES, profile.get("payments")):
            if row.get(key) and row.get(key) not in choices:
                frappe.throw(_("Allow all payment method currencies or clear their overrides."))
    if "posa_allowed_selling_price_lists" in changes and "posa_allow_multi_currency" in changes:
        frappe.throw(_("Save the currency mode first, then review the available price lists."))
    if "posa_default_source_account" in changes or "posa_back_office_cash_account" in changes:
        source = changes.get("posa_default_source_account", profile.get("posa_default_source_account"))
        target = changes.get("posa_back_office_cash_account", profile.get("posa_back_office_cash_account"))
        if source and source == target:
            frappe.throw(_("Source and back office cash accounts must be different."))
    if "posa_use_gift_cards" in changes or "posa_gift_card_liability_account" in changes:
        if changes.get("posa_use_gift_cards", profile.get("posa_use_gift_cards")) and not changes.get(
            "posa_gift_card_liability_account", profile.get("posa_gift_card_liability_account")
        ):
            frappe.throw(_("Choose a liability account before enabling gift cards."))
    if "native__selling_price_list" in changes and "posa_allow_multi_currency" in changes:
        frappe.throw(_("Save the currency mode before changing the price list."))
    if INVOICE_MODE in changes and changes[INVOICE_MODE] != profile.get(INVOICE_MODE):
        if changes.get("native__print_format", profile.get("print_format")):
            frappe.throw(_("Clear the profile print format before switching invoice type."))
        if changes.get("posa_print_format_rules", profile.get("posa_print_format_rules")):
            frappe.throw(
                _(
                    "Remove existing print rules before switching invoice type. Reconfigure them for the new type."
                )
            )
        if changes[INVOICE_MODE] and changes.get(
            "posa_allow_item_exchange", profile.get("posa_allow_item_exchange")
        ):
            frappe.throw(_("Turn off item exchange before switching to POS Invoice."))
    if changes.get("posa_allow_item_exchange") and (
        changes.get(INVOICE_MODE, profile.get(INVOICE_MODE))
        or not changes.get("posa_allow_return", profile.get("posa_allow_return"))
    ):
        frappe.throw(_("Item exchange requires returns and Sales Invoice mode."))
    if changes.get("posa_return_validity_days", 0) > (date.max - date.today()).days:
        frappe.throw(_("The return window exceeds the supported calendar range."))
    credit, partial = "posa_allow_credit_sale", "posa_allow_partial_payment"
    if any(key in changes and changes[key] != profile.get(key) for key in (credit, partial)):
        if changes.get(credit, profile.get(credit)) and not changes.get(partial, profile.get(partial)):
            frappe.throw(_("Enable Allow Partial Payment or turn off Allow Credit Sale."))
    if audit:
        # Frappe checks modified again during save and rolls the whole request back on error.
        profile.update(
            {
                key.removeprefix(native.PREFIX): value
                for key, value in changes.items()
                if key not in TABLES and key != PAYMENT_OVERRIDES
            }
        )
        if PAYMENT_OVERRIDES in changes:
            for child, row in zip(profile.get("payments"), changes[PAYMENT_OVERRIDES], strict=True):
                if (child.get(PAYMENT_CURRENCY) or "") != row[PAYMENT_CURRENCY]:
                    child.set(PAYMENT_CURRENCY, row[PAYMENT_CURRENCY])
        apply_rows(profile, changes)
        profile.save()
        profile.add_comment("Comment", text=_("Settings Center") + "<br>" + "<br>".join(audit))
    return get_settings(profile.name, profile.company)


@frappe.whitelist(methods=["POST"])
def save_site_settings(pos_profile: str, company: str, revision: str, changes):
    """Review and save only the permitted POS Settings controls across companies."""
    from posawesome.posawesome.settings.site import PREFIX, can_manage, valid_site_value

    require_settings_reader()
    if not company or not pos_profile:
        frappe.throw(_("Select a company and selling setup."))
    profile = get_authorized_pos_profile(pos_profile, company=company)
    doc = frappe.get_doc("POS Settings")
    if not can_manage(doc):
        frappe.throw(_("Site settings require System Manager access."), frappe.PermissionError)
    doc.check_permission("read")
    current = read_configuration(profile)
    if revision != current["revision"]:
        frappe.throw(_("Settings changed. Refresh settings and review your changes again."))
    changes = frappe.parse_json(changes) if isinstance(changes, str) else changes
    allowed = {
        row["field"]
        for row in current["settings"]
        if row["source_doctype"] == "POS Settings" and not row["read_only"]
    }
    if not isinstance(changes, dict) or not changes or not changes.keys() <= allowed:
        frappe.throw(_("Choose editable site settings only."))
    audit = []
    for key, value in changes.items():
        name = key.removeprefix(PREFIX)
        if not valid_site_value(name, value):
            frappe.throw(_("Invalid site setting value."))
        if doc.get(name) != value:
            audit.append(escape(f"{name}: {doc.get(name)} → {value}"))
            doc.set(name, value)
    if audit:
        doc.save()
        doc.add_comment("Comment", text=_("Settings Center · all companies") + "<br>" + "<br>".join(audit))
    return get_settings(profile.name, profile.company)


@frappe.whitelist(methods=["POST"])
def save_my_settings(pos_profile: str, company: str, revision: str, changes):
    from posawesome.posawesome.settings.preferences import save_account

    require_settings_reader()
    if not company or not pos_profile:
        frappe.throw(_("Select a company and selling setup."))
    profile = get_authorized_pos_profile(pos_profile, company=company)
    current = read_configuration(profile)
    if revision != current["revision"]:
        frappe.throw(_("Settings changed. Refresh settings and review your changes again."))
    save_account(current["account"], frappe.parse_json(changes) if isinstance(changes, str) else changes)
    return get_settings(profile.name, profile.company)


@frappe.whitelist(methods=["POST"])
def save_terminal_settings(pos_profile: str, company: str, revision: str, changes):
    from posawesome.posawesome.settings.terminal import save_terminal

    require_settings_reader()
    if not company or not pos_profile:
        frappe.throw(_("Select a company and selling setup."))
    profile = get_authorized_pos_profile(pos_profile, company=company)
    profile.check_permission("write")
    current = read_configuration(profile)
    if revision != current["revision"]:
        frappe.throw(_("Settings changed. Refresh settings and review your changes again."))
    save_terminal(
        profile, current.get("device"), frappe.parse_json(changes) if isinstance(changes, str) else changes
    )
    return get_settings(profile.name, profile.company)


@frappe.whitelist(methods=["POST"])
def get_terminal_printer(pos_profile: str, company: str):
    from posawesome.posawesome.settings.terminal import opening_printer

    if not company or not pos_profile:
        return None
    return opening_printer(get_authorized_pos_profile(pos_profile, company=company))
