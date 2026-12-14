"""Acceptance against a disposable installed v16 site; all fixture writes roll back."""

import json

import frappe

from posawesome.posawesome.api.settings import get_settings, get_settings_context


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
        assert result["read_only"] is True
        assert result["revision"] == get_settings(profile["name"], profile["company"])["revision"]
        actual = [row for row in result["settings"] if row["available"]]
        assert actual
        for row in actual:
            assert row["type"] != "Password"
            assert row["read_only"] is True
            if row["source_doctype"] == "POS Profile" and row["type"] not in {"Table", "Table MultiSelect"}:
                assert row["value"] == doc.get(row["field"])
        assert before == frappe.as_json(frappe.get_doc("POS Profile", profile["name"]).as_dict())
        try:
            get_settings(profile["name"], "__unrelated_company__")
        except frappe.PermissionError:
            pass
        else:
            raise AssertionError("Company mismatch was accepted")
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
                        "stable revision",
                        "read only",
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
