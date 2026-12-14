"""Keep the legacy profile and its dedicated settings record in one transaction."""

import frappe
from frappe import _

from posawesome.posawesome.settings.preflight import inspect_layout
from posawesome.posawesome.settings.runtime import DOCTYPE, PROFILE_FLAGS, available_groups


def sync_profile(doc, method=None):
    previous = doc.get_doc_before_save()
    if previous and all(doc.get(key) == previous.get(key) for key in PROFILE_FLAGS):
        return
    _store_layout(doc, previous=previous)


def _store_layout(doc, *, previous=None, backfill=False):
    # A site may still be running the previous schema during an upgrade.
    if not frappe.db.exists("DocType", DOCTYPE):
        return "unavailable"
    groups = {}
    for marker, fields in available_groups(frappe.get_meta(DOCTYPE)):
        snapshot = inspect_layout(doc, fields)
        if not snapshot["issues"]:
            groups[marker] = snapshot["values"]
    if not groups:
        return "skipped"
    name = frappe.db.get_value(DOCTYPE, {"pos_profile": doc.name}, "name")
    if name:
        settings = frappe.get_doc(DOCTYPE, name)
        existing = {
            key: value
            for marker, values in groups.items()
            if not marker or settings.get(marker) == 1
            for key, value in values.items()
        }
        if any(settings.get(key) != value for key, value in existing.items()):
            if backfill:
                return "conflict"
            if not previous or any(settings.get(key) != previous.get(key) for key in existing):
                frappe.throw(_("Linked settings differ from the saved POS Profile. Review before saving."))
        elif all(not marker or settings.get(marker) == 1 for marker in groups):
            return "unchanged"
    elif None not in groups:
        # The original layout has no migration marker. Never synthesize its values.
        return "skipped"
    else:
        settings = frappe.new_doc(DOCTYPE)
        settings.pos_profile = doc.name

    for marker, values in groups.items():
        settings.update(values)
        if marker:
            settings.set(marker, 1)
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
