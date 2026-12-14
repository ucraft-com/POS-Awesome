"""Acceptance against a disposable installed v16 site; all fixture writes roll back."""

import json

import frappe

from posawesome.posawesome.api.settings import get_settings, get_settings_context, save_layout_settings


def run(site="pos.localhost"):
    frappe.init(site=site, sites_path=".")
    frappe.connect()
    try:
        frappe.set_user("Administrator")
        context = get_settings_context()
        assert context["profiles"], "An existing disposable POS Profile is required"
        profile = context["profiles"][0]
        doc = frappe.get_doc("POS Profile", profile["name"])
        before = frappe.as_json(doc.as_dict())
        result = get_settings(profile["name"], profile["company"])
        assert result["profile"] == profile
        assert result["read_only"] is False
        assert result["revision"] == get_settings(profile["name"], profile["company"])["revision"]
        actual = [row for row in result["settings"] if row["available"]]
        assert actual
        for row in actual:
            assert row["type"] != "Password"
            if not row["read_only"]:
                assert row["type"] == "Check" and row["category"] == "layout"
            if row["source_doctype"] == "POS Profile" and row["type"] not in {"Table", "Table MultiSelect"}:
                assert row["value"] == doc.get(row["field"])
        assert before == frappe.as_json(frappe.get_doc("POS Profile", profile["name"]).as_dict())
        try:
            get_settings(profile["name"], "__unrelated_company__")
        except frappe.PermissionError:
            pass
        else:
            raise AssertionError("Company mismatch was accepted")
        args = (profile["name"], profile["company"], result["revision"])
        flag = "posa_display_item_code"
        flags = (flag, "posa_input_qty", "posa_new_line")
        assert set(flags) <= {row["field"] for row in actual if not row["read_only"]}
        change = {name: int(not doc.get(name)) for name in flags}
        for invalid in ({**change, "company": "Other"}, {flag: 2}, {flag: "0"}, {flag: True}, {}):
            try:
                save_layout_settings(*args, invalid)
            except frappe.ValidationError:
                pass
            else:
                raise AssertionError("Invalid changes accepted")
        for name in flags:
            assert frappe.db.get_value("POS Profile", profile["name"], name) == doc.get(name)
        saved = save_layout_settings(*args, json.dumps(change))
        assert saved["revision"] != result["revision"]
        projected = {row["field"]: row["value"] for row in saved["settings"]}
        for name, value in change.items():
            assert projected[name] == frappe.db.get_value("POS Profile", profile["name"], name) == value
        try:
            save_layout_settings(*args, {flag: doc.get(flag)})
        except frappe.ValidationError:
            pass
        else:
            raise AssertionError("Stale overwrite accepted")
        frappe.db.rollback()
        for name in flags:
            assert frappe.db.get_value("POS Profile", profile["name"], name) == doc.get(name)
        # A cashier's POS Profile read permission does not grant settings access.
        username = "settings-cashier-" + frappe.generate_hash(length=8) + "@example.com"
        user = frappe.get_doc(
            {
                "doctype": "User",
                "email": username,
                "first_name": "Settings acceptance",
                "send_welcome_email": 0,
                "roles": [{"role": "Sales User"}],
            }
        ).insert(ignore_permissions=True)
        frappe.set_user(user.name)
        try:
            get_settings(profile["name"], profile["company"])
        except frappe.PermissionError:
            pass
        else:
            raise AssertionError("Cashier received manager configuration")
        try:
            save_layout_settings(*args, change)
        except frappe.PermissionError:
            pass
        else:
            raise AssertionError("Cashier saved configuration")
        frappe.set_user("Guest")
        try:
            get_settings_context()
        except frappe.PermissionError:
            pass
        else:
            raise AssertionError("Guest read was accepted")
        print(
            json.dumps(
                {
                    "result": "passed",
                    "current_fields": len(actual),
                    "checks": [
                        "installed metadata",
                        "exact existing values",
                        "validated save and rollback",
                        "stale revision rejected",
                        "invalid changes rejected",
                        "company isolation",
                        "guest denied",
                        "cashier denied",
                    ],
                }
            )
        )
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__ == "__main__":
    run()
