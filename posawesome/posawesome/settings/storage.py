"""Stage layout storage without changing the source used by checkout and offline clients."""

import frappe
from frappe import _

from posawesome.posawesome.settings.preflight import inspect_layout
from posawesome.posawesome.settings.service import LAYOUT_FLAGS

DOCTYPE = "POS Awesome Profile Settings"


def sync_profile(doc, method=None):
    previous = doc.get_doc_before_save()
    if previous and all(doc.get(key) == previous.get(key) for key in LAYOUT_FLAGS):
        return
    _store_layout(doc, previous=previous)


def _store_layout(doc, *, previous=None, backfill=False):
    # A site may still be running the previous schema during an upgrade.
    if not frappe.db.exists("DocType", DOCTYPE):
        return "unavailable"
    snapshot = inspect_layout(doc)
    if snapshot["issues"]:
        return "skipped"
    values = snapshot["values"]
    name = frappe.db.get_value(DOCTYPE, {"pos_profile": doc.name}, "name")
    if name:
        settings = frappe.get_doc(DOCTYPE, name)
        if all(settings.get(key) == value for key, value in values.items()):
            return "unchanged"
        if backfill:
            return "conflict"
        if not previous or any(settings.get(key) != previous.get(key) for key in values):
            frappe.throw(_("Layout settings differ from the saved POS Profile. Review before saving."))
    else:
        settings = frappe.new_doc(DOCTYPE)
        settings.pos_profile = doc.name

    settings.update(values)
    settings.flags.from_profile_sync = True
    settings.save(ignore_permissions=True)
    return "updated" if name else "created"


def remove_profile_settings(doc, method=None):
    if frappe.db.exists("DocType", DOCTYPE):
        name = frappe.db.get_value(DOCTYPE, {"pos_profile": doc.name}, "name")
        if name:
            frappe.delete_doc(DOCTYPE, name, ignore_permissions=True)


def backfill_layout():
    """Run after fixtures are synced. Existing records are never reset by migration."""
    report = {}
    for name in frappe.get_all("POS Profile", pluck="name", order_by="name asc"):
        profile = frappe.get_doc("POS Profile", name, for_update=True)
        status = _store_layout(profile, backfill=True)
        report.setdefault(status, []).append(name)
    for status in ("conflict", "skipped", "unavailable"):
        if report.get(status):
            frappe.logger("posawesome").warning("Layout backfill %s: %s", status, report[status])
    return report
