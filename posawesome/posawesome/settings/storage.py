"""Keep the legacy profile and its dedicated settings record in one transaction."""

import frappe
from frappe import _

from posawesome.posawesome.settings.preflight import inspect_layout
from posawesome.posawesome.settings.runtime import DOCTYPE, PRINT_FLAGS, PROFILE_FLAGS, printing_available


def sync_profile(doc, method=None):
    previous = doc.get_doc_before_save()
    if previous and all(doc.get(key) == previous.get(key) for key in PROFILE_FLAGS):
        return
    _store_layout(doc, previous=previous)


def _store_layout(doc, *, previous=None, backfill=False):
    # A site may still be running the previous schema during an upgrade.
    if not frappe.db.exists("DocType", DOCTYPE):
        return "unavailable"
    snapshot = inspect_layout(doc)
    values = {} if snapshot["issues"] else snapshot["values"]
    printing = inspect_layout(doc, PRINT_FLAGS)
    migrate_printing = not printing["issues"] and printing_available()
    if not values and not migrate_printing:
        return "skipped"
    name = frappe.db.get_value(DOCTYPE, {"pos_profile": doc.name}, "name")
    if name:
        settings = frappe.get_doc(DOCTYPE, name)
        initialized = migrate_printing and settings.get("printing_migrated") == 1
        if initialized:
            values.update(printing["values"])
        if all(settings.get(key) == value for key, value in values.items()):
            if migrate_printing and not initialized:
                return _save(settings, printing["values"], "updated", True)
            return "unchanged"
        if backfill:
            return "conflict"
        if not previous or any(settings.get(key) != previous.get(key) for key in values):
            frappe.throw(_("Linked settings differ from the saved POS Profile. Review before saving."))
    elif not values:
        # Never create a new row with synthetic zeros for the original layout group.
        return "skipped"
    else:
        settings = frappe.new_doc(DOCTYPE)
        settings.pos_profile = doc.name

    if migrate_printing:
        values.update(printing["values"])
    return _save(settings, values, "updated" if name else "created", migrate_printing)


def _save(settings, values, status, migrate_printing):
    settings.update(values)
    if migrate_printing:
        settings.printing_migrated = 1
    settings.flags.from_profile_sync = True
    settings.save(ignore_permissions=True)
    return status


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
