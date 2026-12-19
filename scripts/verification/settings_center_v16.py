"""Acceptance against a disposable installed v16 site; all fixture writes roll back."""

import json
from unittest.mock import patch

import frappe

from posawesome.posawesome.api.offline_sync.bootstrap import sync_bootstrap_config
from posawesome.posawesome.api.settings import (
    get_settings,
    get_settings_context,
    get_terminal_printer,
    save_layout_settings,
    save_my_settings,
    save_site_settings,
    save_terminal_settings,
)
from posawesome.posawesome.api.shifts import update_opening_shift_data
from posawesome.posawesome.settings.runtime import (
    CATALOG_FIELDS,
    DYNAMIC_FIELDS,
    INTEGER_FIELDS,
    INVOICE_MODE,
    LAYOUT_FLAGS,
    LINK_FIELDS,
    MIGRATED_GROUPS,
    PRINT_FLAGS,
    PROFILE_FLAGS,
    SCAN_TYPE,
    field_type,
)
from posawesome.posawesome.settings.storage import DOCTYPE, backfill_layout
from posawesome.posawesome.settings.tables import PAYMENT_CURRENCY, PAYMENT_OVERRIDES, TABLES


def verify_profile_lifecycle(doc):
    clone = frappe.copy_doc(doc)
    clone.name = "Settings test " + frappe.generate_hash(length=8)
    clone.disabled = 1
    clone.set("applicable_for_users", [])
    clone.insert()
    link = {"pos_profile": clone.name}
    assert frappe.db.count(DOCTYPE, link) == 1
    assert clone.name in backfill_layout()["unchanged"]
    clone.posa_input_qty = int(not clone.posa_input_qty)
    clone.save()
    assert frappe.db.get_value(DOCTYPE, link, "posa_input_qty") == clone.posa_input_qty
    assert frappe.db.get_value(DOCTYPE, {"pos_profile": doc.name}, "posa_input_qty") == doc.posa_input_qty
    frappe.delete_doc("POS Profile", clone.name)
    assert not frappe.db.exists(DOCTYPE, link)
    frappe.db.rollback()


def verify_readers(doc, expected, *, conflict=False):
    data = {}
    update_opening_shift_data(data, doc.name)
    assert data["pos_profile"].posa_input_qty == expected
    assert data["pos_profile"].warehouse == doc.warehouse
    response = sync_bootstrap_config({"name": doc.name, "posa_input_qty": 1 - expected})
    layout = response["changes"][0]["data"]["layout"]
    assert set(layout) == LAYOUT_FLAGS
    assert layout["posa_input_qty"] == expected
    settings = get_settings(doc.name, doc.company)
    entry = next(row for row in settings["settings"] if row["field"] == "posa_input_qty")
    assert entry["value"] == expected
    assert entry["read_only"] == conflict
    assert frappe.db.get_value("POS Profile", doc.name, "posa_input_qty") == doc.posa_input_qty


def verify_backfill(doc):
    link = {"pos_profile": doc.name}
    assert frappe.db.count(DOCTYPE, link) == 1
    name = frappe.db.get_value(DOCTYPE, link, "name")
    record = frappe.get_doc(DOCTYPE, name)
    assert all(record.get(marker) == 1 for marker in MIGRATED_GROUPS)
    assert all(record.get(key) == doc.get(key) for key in PROFILE_FLAGS)
    assert doc.name in backfill_layout()["unchanged"]
    assert frappe.db.get_value(DOCTYPE, name, "modified") == record.modified
    try:
        record.save()
    except frappe.ValidationError:
        pass
    else:
        raise AssertionError("Direct settings save accepted")
    frappe.db.set_value(DOCTYPE, name, {**dict.fromkeys(CATALOG_FIELDS, 0), "catalog_migrated": 0})
    frappe.db.set_value("POS Profile", doc.name, {"posa_hot_catalog_limit": 4321, "posa_search_limit": 0})
    opening = {}
    update_opening_shift_data(opening, doc.name)
    assert opening["pos_profile"].posa_hot_catalog_limit == 4321
    assert doc.name in backfill_layout()["updated"]
    assert doc.name in backfill_layout()["unchanged"]
    linked = frappe.get_doc(DOCTYPE, name)
    assert (
        linked.catalog_migrated == 1
        and linked.posa_hot_catalog_limit == 4321
        and linked.posa_search_limit == 0
    )
    frappe.db.rollback()
    frappe.db.set_value(DOCTYPE, name, {"stock_migrated": 0, SCAN_TYPE: "Barcode"})
    frappe.db.set_value("POS Profile", doc.name, SCAN_TYPE, "QR Code")
    assert doc.name in backfill_layout()["updated"]
    assert doc.name in backfill_layout()["unchanged"]
    assert frappe.db.get_value(DOCTYPE, name, SCAN_TYPE) == "QR Code"
    policy = "posa_block_sale_beyond_available_qty"
    frappe.db.set_value(DOCTYPE, name, policy, int(not doc.get(policy)))
    assert doc.name in backfill_layout()["conflict"]
    assert all(
        row["read_only"] for row in get_settings(doc.name, doc.company)["settings"] if row["scope"] == "setup"
    )
    opening = {}
    update_opening_shift_data(opening, doc.name)
    assert opening["pos_profile"].get(policy) == doc.get(policy)
    frappe.db.rollback()
    # A legacy credit-only configuration must survive migration without enabling partial payments.
    credit, partial = "posa_allow_credit_sale", "posa_allow_partial_payment"
    frappe.db.set_value(DOCTYPE, name, {"customers_migrated": 0, credit: 0})
    frappe.db.set_value("POS Profile", doc.name, {credit: 1, partial: 0})
    assert doc.name in backfill_layout()["updated"]
    assert doc.name in backfill_layout()["unchanged"]
    assert frappe.db.get_value(DOCTYPE, name, [credit, partial]) == (1, 0)
    frappe.db.set_value(DOCTYPE, name, credit, 0)
    assert all(
        row["read_only"] for row in get_settings(doc.name, doc.company)["settings"] if row["scope"] == "setup"
    )
    opening = {}
    update_opening_shift_data(opening, doc.name)
    assert opening["pos_profile"].get(credit) == 1
    frappe.db.rollback()
    feature = "posa_allow_manual_payment_exchange_rate"
    frappe.db.set_value(DOCTYPE, name, {"payments_migrated": 0, feature: 0})
    frappe.db.set_value("POS Profile", doc.name, feature, 1)
    assert doc.name in backfill_layout()["updated"]
    assert doc.name in backfill_layout()["unchanged"]
    assert frappe.db.get_value(DOCTYPE, name, feature) == 1
    frappe.db.set_value(DOCTYPE, name, feature, 0)
    assert all(
        row["read_only"] for row in get_settings(doc.name, doc.company)["settings"] if row["scope"] == "setup"
    )
    opening = {}
    update_opening_shift_data(opening, doc.name)
    assert opening["pos_profile"].get(feature) == 1
    frappe.db.rollback()
    margin = "posa_minimum_margin_percentage"
    frappe.db.set_value(DOCTYPE, name, {"sales_migrated": 0, margin: 0})
    frappe.db.set_value("POS Profile", doc.name, margin, 12.375)
    assert doc.name in backfill_layout()["updated"]
    assert doc.name in backfill_layout()["unchanged"]
    assert frappe.db.get_value(DOCTYPE, name, margin) == 12.375
    frappe.db.set_value(DOCTYPE, name, margin, 0)
    assert all(
        row["read_only"] for row in get_settings(doc.name, doc.company)["settings"] if row["scope"] == "setup"
    )
    opening = {}
    update_opening_shift_data(opening, doc.name)
    assert opening["pos_profile"].get(margin) == 12.375
    frappe.db.rollback()
    days = "posa_return_validity_days"
    frappe.db.set_value(DOCTYPE, name, {"returns_migrated": 0, days: 30})
    frappe.db.set_value("POS Profile", doc.name, {days: 0, "posa_enable_return_validity": 1})
    assert doc.name in backfill_layout()["updated"]
    assert doc.name in backfill_layout()["unchanged"]
    assert frappe.db.get_value(DOCTYPE, name, days) == 0
    frappe.db.set_value(DOCTYPE, name, days, 10)
    assert all(
        row["read_only"] for row in get_settings(doc.name, doc.company)["settings"] if row["scope"] == "setup"
    )
    opening = {}
    update_opening_shift_data(opening, doc.name)
    assert opening["pos_profile"].get(days) == 0
    frappe.db.rollback()
    frappe.db.set_value("POS Profile", doc.name, "create_pos_invoice_instead_of_sales_invoice", 1)
    config = get_settings(doc.name, doc.company)
    assert next(row for row in config["settings"] if row["field"] == "posa_allow_item_exchange")["read_only"]
    frappe.db.rollback()
    age = "posa_offline_cache_max_age_hours"
    credit_policy = "posa_allow_offline_customer_credit"
    frappe.db.set_value(DOCTYPE, name, {"offline_migrated": 0, age: 24, credit_policy: 1})
    frappe.db.set_value("POS Profile", doc.name, {age: 0, credit_policy: 0})
    assert doc.name in backfill_layout()["updated"]
    assert doc.name in backfill_layout()["unchanged"]
    assert frappe.db.get_value(DOCTYPE, name, [age, credit_policy]) == (0, 0)
    frappe.db.set_value(DOCTYPE, name, credit_policy, 1)
    assert all(
        row["read_only"] for row in get_settings(doc.name, doc.company)["settings"] if row["scope"] == "setup"
    )
    opening = {}
    update_opening_shift_data(opening, doc.name)
    assert opening["pos_profile"].get(credit_policy) == 0
    frappe.db.rollback()
    # Simulate an upgrade from eight fields, including an explicit zero and an enabled print flag.
    frappe.db.set_value(DOCTYPE, name, {**dict.fromkeys(PRINT_FLAGS, 0), "printing_migrated": 0})
    desired = {**dict.fromkeys(PRINT_FLAGS, 0), "posa_open_print_in_new_tab": 1}
    frappe.db.set_value("POS Profile", doc.name, desired.copy())
    assert doc.name in backfill_layout()["updated"]
    assert doc.name in backfill_layout()["unchanged"]
    assert frappe.db.get_value(DOCTYPE, name, "printing_migrated") == 1
    assert dict(frappe.db.get_value(DOCTYPE, name, sorted(PRINT_FLAGS), as_dict=True)) == desired
    frappe.db.set_value(DOCTYPE, name, "posa_open_print_in_new_tab", 0)
    assert doc.name in backfill_layout()["conflict"]
    opening = {}
    update_opening_shift_data(opening, doc.name)
    assert opening["pos_profile"].posa_open_print_in_new_tab == 0
    assert all(
        row["read_only"] for row in get_settings(doc.name, doc.company)["settings"] if row["scope"] == "setup"
    )
    frappe.db.rollback()
    # Simulate schema drift and an unmigrated site in this rollback-only transaction.
    key = "posa_input_qty"
    changed = int(not doc.get(key))
    frappe.db.set_value(DOCTYPE, name, key, changed)
    assert doc.name in backfill_layout()["conflict"]
    assert frappe.db.get_value(DOCTYPE, name, key) == changed
    verify_readers(doc, changed, conflict=True)
    frappe.db.delete(DOCTYPE, link)
    verify_readers(doc, doc.get(key))
    assert not frappe.db.exists(DOCTYPE, link)
    assert doc.name in backfill_layout()["created"]
    assert doc.name in backfill_layout()["unchanged"]
    assert frappe.db.count(DOCTYPE, link) == 1
    frappe.db.rollback()
    return name


def verify_terminal(doc):
    args = doc.name, doc.company
    with patch("posawesome.posawesome.settings.terminal.binding_for", return_value="a" * 64):
        first = get_settings(*args)
        changes = {"device__label": "Front", "device__enabled": 1, "device__printer": "Printer One"}
        saved = save_terminal_settings(*args, first["revision"], changes)
        assert get_terminal_printer(*args) == "Printer One"
        assert saved["device"]["label"] == "Front"
        with patch("posawesome.posawesome.settings.terminal.binding_for", return_value="b" * 64):
            assert not get_terminal_printer(*args)
        try:
            save_terminal_settings(*args, first["revision"], {"device__enabled": 0})
        except frappe.ValidationError:
            pass
        else:
            raise AssertionError("Stale registration accepted")
        save_terminal_settings(*args, saved["revision"], {"device__enabled": 0})
        assert not get_terminal_printer(*args)
    frappe.db.rollback()


def run(site="pos.localhost"):
    frappe.init(site=site, sites_path=".")
    frappe.connect()
    try:
        frappe.set_user("Administrator")
        context = get_settings_context()
        assert context["profiles"], "An existing disposable POS Profile is required"
        profile = context["profiles"][0]
        doc = frappe.get_doc("POS Profile", profile["name"])
        verify_profile_lifecycle(doc)
        storage_name = verify_backfill(doc)
        verify_terminal(doc)
        first = get_settings(doc.name, doc.company)
        args = (doc.name, doc.company, first["revision"])
        for bad in (
            {"user": "Guest"},
            {"my__language": "fictional-lang"},
            {"my__theme": "invalid"},
            {"my__theme": "Light", "posa_input_qty": 1},
        ):
            try:
                save_my_settings(*args, bad)
            except frappe.ValidationError:
                pass
            else:
                raise AssertionError("Invalid account draft accepted")
        theme = "Dark" if first["account"]["theme"] != "Dark" else "Light"
        mine = save_my_settings(*args, {"my__theme": theme, "my__language": "en"})
        assert mine["account"]["theme"] == theme and mine["account"]["user"] == frappe.session.user
        assert mine["revision"] != first["revision"]
        frappe.db.rollback()
        assert get_settings(doc.name, doc.company)["account"] == first["account"]
        site_change = {
            "site__posa_return_validity_days": 9,
            "site__posa_enable_return_validity": 1,
            "site__posa_enable_awesome_dashboard_global": 0,
            "site__posa_dashboard_default_scope": "Current Profile",
            "site__posa_dashboard_low_stock_alert_threshold": 17,
        }
        for method, bad in (
            (save_layout_settings, site_change),
            (save_site_settings, {"posa_return_validity_days": 2}),
            (save_site_settings, {"site__invoice_type": "POS Invoice"}),
            (save_site_settings, {"site__posa_dashboard_low_stock_alert_threshold": 0}),
            (save_site_settings, {"site__posa_enable_return_validity": True}),
        ):
            try:
                method(*args, bad)
            except frappe.ValidationError:
                pass
            else:
                raise AssertionError("Invalid site draft accepted")
        site_result = save_site_settings(*args, site_change)
        assert all(
            frappe.db.get_single_value("POS Settings", key.removeprefix("site__"), cache=False) == value
            for key, value in site_change.items()
        )
        assert site_result["revision"] != first["revision"]
        from posawesome.posawesome.api import dashboard
        from posawesome.posawesome.api.invoice_processing.utils import _get_return_validity_settings

        assert _get_return_validity_settings() == (1, 9)
        with (
            patch.object(
                dashboard,
                "_get_authorized_dashboard_profile",
                return_value=(doc.as_dict(), frappe.session.user),
            ),
            patch.object(
                dashboard,
                "_get_company_profiles",
                return_value=[
                    dict(
                        name=doc.name,
                        company=doc.company,
                        warehouse=doc.warehouse,
                        posa_enable_awesome_dashboard=1,
                        posa_low_stock_alert_threshold=0,
                    )
                ],
            ),
        ):
            report = dashboard.get_dashboard_data(pos_profile=doc.name)
            assert report["enabled"] is False and report["disabled_reason"] == "site_disabled"
            assert report["scope"] == "current"
            assert report["inventory_insights"]["low_stock_threshold"] == 17
        assert frappe.db.get_value("POS Profile", doc.name, "modified") == doc.modified
        try:
            save_site_settings(*args, site_change)
        except frappe.ValidationError:
            pass
        else:
            raise AssertionError("Stale global write accepted")
        frappe.db.rollback()
        frappe.clear_document_cache("POS Settings", "POS Settings")
        if not frappe.db.exists("Sales Person", {"is_group": 0, "enabled": 1}):
            frappe.get_doc(
                {
                    "doctype": "Sales Person",
                    "sales_person_name": "Settings " + frappe.generate_hash(length=8),
                    "parent_sales_person": frappe.db.get_value("Sales Person", {"is_group": 1}, "name"),
                    "enabled": 1,
                }
            ).insert()
        before = frappe.as_json(doc.as_dict())
        result = get_settings(profile["name"], profile["company"])
        assert result["profile"] == profile
        assert result["read_only"] is False
        assert result["revision"] == get_settings(profile["name"], profile["company"])["revision"]
        actual = [row for row in result["settings"] if row["available"]]
        assert actual
        for row in actual:
            assert row["type"] != "Password"
            if row["source_doctype"] == "POS Settings":
                assert row["read_only"] == (row["field"] not in site_change)
                continue
            if row["field"].startswith("native__"):
                assert row["value"] == doc.get(row["field"].removeprefix("native__"))
                continue
            if row["field"] in TABLES or row["field"] == PAYMENT_OVERRIDES:
                assert row["type"] == "Table"
                continue
            if not row["read_only"]:
                assert row["type"] == field_type(row["field"]) and row["category"] in {
                    "layout",
                    "printing",
                    "catalog",
                    "stock",
                    "customers",
                    "payments",
                    "sales",
                    "returns",
                    "offline",
                    "general",
                    "cash",
                    "purchasing",
                    "giftcards",
                    "reports",
                    "staff",
                }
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
        flags = sorted(PROFILE_FLAGS - LINK_FIELDS.keys() - DYNAMIC_FIELDS.keys() - {INVOICE_MODE})
        if doc.create_pos_invoice_instead_of_sales_invoice:
            flags.remove("posa_allow_item_exchange")
        global_days = frappe.db.get_single_value("POS Settings", "posa_return_validity_days")
        assert site_change.keys() <= {row["field"] for row in actual if not row["read_only"]}
        assert set(flags) <= {row["field"] for row in actual if not row["read_only"]}
        change = {name: int(not doc.get(name)) for name in flags}
        change.update(dict.fromkeys(INTEGER_FIELDS, 123))
        change.update(
            posa_brand_name="Test & Co",
            posa_brand_short_name="Demo",
            posa_qz_printer_name="Receipt 01",
            posa_ui_template="POS Awesome Counter Grid",
            posa_decimal_precision="3",
            posa_raw_print_width=42,
            posa_cash_movement_max_amount=125.75,
            posa_low_stock_alert_threshold=10,
            posa_offline_stale_cache_action="Block",
            posa_offline_cache_max_age_hours=2.5,
            posa_below_cost_action="POS Supervisor Override",
            posa_missing_cost_action="Block",
            posa_minimum_margin_percentage=125.25,
            posa_max_discount_allowed=12.375,
        )
        change[SCAN_TYPE] = "Barcode" if doc.get(SCAN_TYPE) != "Barcode" else "Both"
        change["posa_allow_credit_sale"] = change["posa_allow_partial_payment"] = 1
        for row in actual:
            if (
                row["field"] in (LINK_FIELDS.keys() | DYNAMIC_FIELDS.keys())
                and not row["read_only"]
                and row["field"] != "posa_back_office_cash_account"
            ):
                change[row["field"]] = row["choices"][0]
        if not change.get("posa_gift_card_liability_account"):
            change["posa_use_gift_cards"] = 0
        change["posa_allow_return"] = 1
        if "posa_allow_item_exchange" in change:
            change["posa_allow_item_exchange"] = 1
        for invalid in (
            {"posa_brand_name": "<b>"},
            {"posa_qz_printer_name": "a" * 141},
            {"posa_cash_movement_max_amount": -1},
            {"posa_decimal_precision": "6"},
            {"posa_ui_template": "unknown"},
            {"posa_brand_logo": "https://example.com/a.png"},
            {"posa_language": "xx-test"},
            {"posa_default_source_account": "unknown"},
            {"posa_use_gift_cards": 1, "posa_gift_card_liability_account": ""},
            {"posa_offline_cashier_access_hours": 0},
            {"posa_offline_cashier_access_hours": 169},
            {"posa_offline_stale_cache_action": "Ignore"},
            {"posa_offline_cache_max_age_hours": -1},
            {"clear_cache": 1},
            {"posa_allow_return": 0, "posa_allow_item_exchange": 1},
            {"posa_return_validity_days": -1},
            {"posa_return_validity_days": 2147483647},
            {INVOICE_MODE: 1, "posa_allow_item_exchange": 1},
            {"posa_max_discount_allowed": 101},
            {"posa_minimum_margin_percentage": -1},
            {"posa_below_cost_action": "Allow"},
            {"posa_missing_cost_action": "Warning Only"},
            {"allow_rate_change": 1},
            {"native__allow_rate_change": "1"},
            {"native__company": "Other"},
            {"native__selling_price_list": "Unknown"},
            {"native__action_on_new_invoice": "Unknown"},
            {"posa_allowed_selling_price_lists": [{"price_list": "Unknown"}]},
            {"posa_default_payment_currency": "INVALID"},
            {"posa_cash_mode_of_payment": "Unknown payment"},
            {"payments": []},
            {"posa_allowed_currencies": [{"currency": "USD", "name": "forged"}]},
            {"posa_allowed_source_accounts": [{"account": "Other company"}]},
            {"allow_partial_payment": 1},
            {"customer": "Other"},
            {"customer_groups": []},
            {SCAN_TYPE: "Other"},
            {SCAN_TYPE: 1},
            {"update_stock": 0},
            {"allow_negative_stock": 1},
            {"posa_search_limit": -1},
            {"posa_hot_catalog_limit": 1.5},
            {"posa_server_cache_duration": 2147483648},
            {**change, "company": "Other"},
            {flag: 2},
            {flag: "0"},
            {flag: True},
            {},
        ):
            try:
                save_layout_settings(*args, invalid)
            except frappe.ValidationError:
                pass
            else:
                raise AssertionError("Invalid changes accepted")
        for name in flags:
            assert frappe.db.get_value(DOCTYPE, storage_name, name) == doc.get(name)
            assert frappe.db.get_value("POS Profile", profile["name"], name) == doc.get(name)
        native_edits = {
            "native__hide_images": int(not doc.hide_images),
            "native__apply_discount_on": "Net Total" if doc.apply_discount_on != "Net Total" else "Grand Total",
        }
        saved = save_layout_settings(*args, json.dumps({**change, **native_edits}))
        for name, value in native_edits.items():
            assert frappe.db.get_value("POS Profile", doc.name, name.removeprefix("native__")) == value
        assert saved["revision"] != result["revision"]
        assert (
            frappe.db.get_single_value("POS Settings", "posa_return_validity_days", cache=False)
            == global_days
        )
        projected = {row["field"]: row["value"] for row in saved["settings"] if not row["read_only"]}
        for name, value in change.items():
            assert frappe.db.get_value(DOCTYPE, storage_name, name) == value
            assert projected[name] == frappe.db.get_value("POS Profile", profile["name"], name) == value
        try:
            save_layout_settings(
                profile["name"], profile["company"], saved["revision"], {"posa_allow_partial_payment": 0}
            )
        except frappe.ValidationError:
            pass
        else:
            raise AssertionError("Credit sales left enabled without partial payment")
        try:
            save_layout_settings(*args, {flag: doc.get(flag)})
        except frappe.ValidationError:
            pass
        else:
            raise AssertionError("Stale overwrite accepted")
        lists = {
            row["field"]: [
                {col["field"]: col["choices"][0] if col["type"] == "Link" else 1 for col in row["columns"]}
            ]
            for row in saved["settings"]
            if row.get("columns") and not row.get("fixed_rows")
        }
        assert lists.keys() == TABLES.keys(), lists.keys()
        currencies = "posa_allowed_currencies"
        if change.get("posa_default_payment_currency"):
            lists[currencies][0]["currency"] = change["posa_default_payment_currency"]

        def save_lists(snapshot, values):
            return save_layout_settings(
                profile["name"], profile["company"], snapshot["revision"], json.dumps(values)
            )

        def payment_ids():
            return [
                (child.name, child.mode_of_payment, child.default, child.allow_in_returns)
                for child in frappe.get_doc("POS Profile", profile["name"]).payments
            ]

        ids = payment_ids()
        override = next(row for row in saved["settings"] if row["field"] == PAYMENT_OVERRIDES)
        original = override["value"]
        currency = override["columns"][1]["choices"][0]
        for forged in (
            [],
            [dict(original[0], mode_of_payment="Other"), *original[1:]],
            [dict(original[0], default=1), *original[1:]],
            [dict(original[0], posa_default_payment_currency="invalid"), *original[1:]],
        ):
            try:
                save_lists(saved, {PAYMENT_OVERRIDES: forged})
            except frappe.ValidationError:
                pass
            else:
                raise AssertionError("Invalid payment override accepted")
        saved = save_lists(
            saved,
            {PAYMENT_OVERRIDES: [dict(row, posa_default_payment_currency=currency) for row in original]},
        )
        assert all(
            row.get(PAYMENT_CURRENCY) == currency
            for row in frappe.get_doc("POS Profile", profile["name"]).payments
        )
        assert payment_ids() == ids
        saved = save_lists(
            saved, {PAYMENT_OVERRIDES: [dict(row, posa_default_payment_currency="") for row in original]}
        )
        assert all(
            not row.get(PAYMENT_CURRENCY) for row in frappe.get_doc("POS Profile", profile["name"]).payments
        )
        assert payment_ids() == ids
        for invalid in (
            lists[currencies] * 2,
            [dict(lists[currencies][0], name="forged")],
            [dict(lists[currencies][0], allow_for_change=2)],
        ):
            try:
                save_lists(saved, {currencies: invalid})
            except frappe.ValidationError:
                pass
            else:
                raise AssertionError("Invalid child row accepted")
        updated = save_lists(saved, lists)
        for row in updated["settings"]:
            if row["field"] in lists:
                assert row["value"] == lists[row["field"]], row["field"]

        def currency_id():
            return frappe.get_doc("POS Profile", profile["name"]).get(currencies)[0].name

        original_id = currency_id()
        updated = save_lists(updated, {currencies: [dict(lists[currencies][0], allow_for_change=0)]})
        assert original_id == currency_id()
        empty = save_lists(updated, {name: [] for name in lists})
        assert all(row["value"] == [] for row in empty["settings"] if row["field"] in lists)
        with patch("posawesome.posawesome.settings.service.has_open_shift", return_value=True):
            locked = get_settings(profile["name"], profile["company"])
            assert next(row for row in locked["settings"] if row["field"] == "native__warehouse")["read_only"]
            assert next(row for row in locked["settings"] if row["field"] == INVOICE_MODE)["read_only"]
            try:
                save_lists(locked, {INVOICE_MODE: 1})
            except frappe.ValidationError:
                pass
            else:
                raise AssertionError("Invoice type changed during open shift")
        with patch("posawesome.posawesome.settings.service.has_open_shift", return_value=False):
            unlocked = get_settings(profile["name"], profile["company"])
            assert not next(row for row in unlocked["settings"] if row["field"] == "native__warehouse")["read_only"]
            switch = {INVOICE_MODE: int(not doc.get(INVOICE_MODE))}
            if switch[INVOICE_MODE]:
                switch["posa_allow_item_exchange"] = 0
            save_lists(unlocked, switch)
            assert frappe.db.get_value(DOCTYPE, storage_name, INVOICE_MODE) == switch[INVOICE_MODE]
        frappe.db.rollback()
        assert frappe.db.get_value(DOCTYPE, storage_name, INVOICE_MODE) == doc.get(INVOICE_MODE)
        for name in flags:
            assert frappe.db.get_value(DOCTYPE, storage_name, name) == doc.get(name)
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
        # Preserve native profile rights while testing the independent settings role.
        for allowed in (False, True):
            frappe.set_user("Administrator")
            roles = [{"role": "Accounts Manager"}]
            if allowed:
                roles.append({"role": "POS Awesome Settings Manager"})
            manager = frappe.get_doc(
                {
                    "doctype": "User",
                    "email": "settings-manager-" + frappe.generate_hash(length=8) + "@example.com",
                    "first_name": "Settings manager acceptance",
                    "send_welcome_email": 0,
                    "roles": roles,
                }
            ).insert(ignore_permissions=True)
            frappe.set_user(manager.name)
            try:
                available = get_settings_context()["profiles"]
            except frappe.PermissionError:
                if allowed:
                    raise
            else:
                assert allowed, "Accounts Manager alone received configuration"
                assert profile in available
                assert get_settings(profile["name"], profile["company"])["settings"]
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
                        "idempotent layout migration and conflict preservation",
                        "disabled profile lifecycle and isolation",
                        "terminal isolation and disable",
                        "dual save and rollback",
                        "checkout and offline layout precedence and legacy fallback",
                        "stale revision rejected",
                        "invalid changes rejected",
                        "site policy isolation and rollback",
                        "six profile lists, row identity and clearing",
                        "payment currency overrides preserve native method rows",
                        "invoice type and simulated shift lock",
                        "company isolation",
                        "guest denied",
                        "cashier denied",
                        "dedicated settings manager role",
                    ],
                }
            )
        )
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__ == "__main__":
    run()
