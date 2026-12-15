"""Build the source-backed Settings Center design inventory; never connects to a site."""

import argparse
import ast
import csv
import io
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/settings-center"
LAYOUT_TYPES = {"Section Break", "Column Break", "Tab Break", "HTML", "Heading", "Button"}
GROUPS = {
    "general": """posa_ui_template posa_enable_custom_branding posa_brand_name posa_brand_short_name posa_brand_logo posa_language posa_default_country""",
    "layout": """posa_focus_cart_qty_after_item_add posa_default_card_view posa_display_item_code posa_display_discount_percentage posa_display_discount_amount posa_decimal_precision posa_new_line posa_input_qty posa_display_additional_notes""",
    "sales": """posa_force_price_from_customer_price_list posa_allow_user_to_edit_rate posa_allow_user_to_edit_additional_discount posa_use_percentage_discount posa_max_discount_allowed posa_allow_user_to_edit_item_discount posa_apply_customer_discount posa_allow_zero_rated_items posa_allow_change_posting_date posa_allow_price_list_rate_change posa_tax_inclusive posa_allow_line_item_name_override create_pos_invoice_instead_of_sales_invoice posa_display_authorization_code posa_enable_price_list_dropdown posa_allowed_selling_price_lists posa_enable_below_cost_guard posa_below_cost_action posa_minimum_margin_percentage posa_missing_cost_action""",
    "returns": """posa_default_sales_order posa_allow_return posa_allow_sales_order custom_allow_select_sales_order custom_allow_create_quotation posa_create_only_sales_order posa_allow_return_without_invoice posa_allow_free_batch_return posa_enable_return_validity posa_return_validity_days posa_allow_item_exchange""",
    "customers": """posa_show_customer_balance posa_allow_credit_sale posa_allow_customer_purchase_order posa_allow_duplicate_customer_names posa_fetch_coupon""",
    "payments": """posa_cash_mode_of_payment posa_allow_partial_payment use_cashback use_customer_credit posa_allow_write_off_change posa_use_pos_awesome_payments posa_allow_make_new_payments posa_allow_reconcile_payments posa_allow_mpesa_reconcile_payments posa_allow_multi_currency posa_enable_multi_currency_payments posa_allowed_currencies posa_allow_payment_currency_selection posa_allow_manual_payment_exchange_rate posa_default_payment_currency posa_enable_multi_currency_change""",
    "cash": """posa_enable_cash_movement posa_allow_pos_expense posa_allow_cash_deposit posa_default_expense_account posa_back_office_cash_account posa_allow_cancel_submitted_cash_movement posa_allow_delete_cancelled_cash_movement posa_require_cash_movement_remarks posa_cash_movement_max_amount posa_allowed_expense_accounts posa_default_source_account posa_allow_source_account_override posa_allowed_source_accounts""",
    "stock": """posa_enable_camera_scanning posa_camera_scan_type posa_display_items_in_stock posa_auto_set_batch posa_show_template_items posa_hide_variants_items posa_search_serial_no posa_search_batch_no posa_block_sale_beyond_available_qty posa_allow_item_quick_edit""",
    "catalog": """posa_fast_counter_mode posa_hot_catalog_limit posa_fast_counter_positive_stock_only posa_force_server_items posa_use_server_cache posa_server_cache_duration pose_use_limit_search posa_search_limit posa_force_reload_items posa_smart_reload_mode""",
    "offline": """posa_allow_delete posa_allow_submissions_in_background_job posa_local_storage posa_allow_delete_offline_invoice posa_allow_offline_sale_without_stock_verification posa_offline_cache_max_age_hours posa_offline_cashier_access_hours posa_offline_stale_cache_action posa_allow_offline_customer_credit""",
    "purchasing": """posa_allow_purchase_order posa_allow_purchase_receipt posa_allow_create_purchase_items posa_allow_create_purchase_suppliers posa_use_delivery_charges posa_auto_set_delivery_charges""",
    "printing": """posa_allow_select_print_format_in_payments posa_allow_print_last_invoice posa_allow_print_draft_invoices posa_enable_print_audit posa_silent_print posa_qz_printer_name posa_raw_printing posa_raw_print_width posa_show_custom_name_marker_on_print posa_open_print_in_new_tab posa_print_format_rules posa_enable_customer_display posa_auto_open_customer_display""",
    "staff": """posa_hide_closing_shift posa_sales_persons hide_expected_amount""",
    "giftcards": """posa_use_gift_cards posa_allow_supervisor_manage_gift_cards posa_gift_card_liability_account""",
    "reports": """posa_enable_awesome_dashboard posa_allow_company_dashboard_scope posa_low_stock_alert_threshold posa_enable_awesome_dashboard_global posa_dashboard_default_scope posa_dashboard_low_stock_alert_threshold""",
}
CATEGORIES = {
    "general": "General & Branding",
    "layout": "Layout & Appearance",
    "sales": "Sales & Pricing",
    "returns": "Returns & Orders",
    "customers": "Customers & Credit",
    "payments": "Payments & Currency",
    "cash": "Cash Management",
    "stock": "Stock & Barcode",
    "catalog": "Catalog & Performance",
    "offline": "Offline & Recovery",
    "purchasing": "Purchasing & Delivery",
    "printing": "Printing & Displays",
    "staff": "Staff & Shifts",
    "giftcards": "Gift Cards",
    "reports": "Reports & Dashboard",
    "accounting": "Accounting & Taxes",
    "tools": "Tools & Diagnostics",
}
FIELD_GROUP = {field: group for group, fields in GROUPS.items() for field in fields.split()}
PATCH_TARGETS = {
    "add_customer_display_settings.py": "POS Profile",
    "add_dashboard_settings.py": "POS Profile",
    "add_dashboard_global_settings.py": "POS Settings",
    "add_pos_cash_movement_settings.py": "POS Profile",
}


def literal_fields(path):
    """Read literal field definitions, not executable patch code."""
    for node in ast.walk(ast.parse(path.read_text())):
        if not isinstance(node, ast.Dict):
            continue
        try:
            data = ast.literal_eval(node)
        except (ValueError, TypeError, SyntaxError):
            continue
        if isinstance(data, dict) and isinstance(data.get("fieldname"), str) and data.get("fieldtype"):
            yield data


def inputs_from_erp(path):
    doc = json.loads(path.read_text())
    return [row for row in doc["fields"] if row["fieldtype"] not in LAYOUT_TYPES]


def build(snapshot):
    declarations = {}
    layout = []
    fixture = json.loads((ROOT / "posawesome/fixtures/custom_field.json").read_text())
    for data in fixture:
        if data.get("dt") not in {"POS Profile", "POS Settings"}:
            continue
        key = (data["dt"], data["fieldname"])
        declarations[key] = (data.copy(), ["posawesome/fixtures/custom_field.json"])
    for file, dt in PATCH_TARGETS.items():
        path = ROOT / "posawesome/patches" / file
        for data in literal_fields(path):
            key = (dt, data["fieldname"])
            if key in declarations:
                declarations[key][1].append(str(path.relative_to(ROOT)))
            else:
                declarations[key] = (data, [str(path.relative_to(ROOT))])
    path = ROOT / "posawesome/patches/add_per_payment_multi_currency_fields.py"
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "FIELDS_BY_DOCTYPE" for t in node.targets
        ):
            for dt in ("POS Profile", "POS Payment Method"):
                for data in ast.literal_eval(node.value)[dt]:
                    declarations[(dt, data["fieldname"])] = (data, [str(path.relative_to(ROOT))])
    scale = ROOT / "posawesome/posawesome/doctype/scale_barcode_settings/scale_barcode_settings.json"
    for data in inputs_from_erp(scale):
        declarations[("Scale Barcode Settings", data["fieldname"])] = (data, [str(scale.relative_to(ROOT))])
    rows = []
    for (dt, field), (data, sources) in declarations.items():
        if data["fieldtype"] in LAYOUT_TYPES:
            layout.append({"doctype": dt, "field": field, "type": data["fieldtype"], "sources": sources})
            continue
        group = "stock" if dt == "Scale Barcode Settings" else FIELD_GROUP.get(field)
        if not group:
            raise ValueError(f"Setting requires an explicit category decision: {dt}.{field}")
        scope = "app" if dt in {"POS Settings", "Scale Barcode Settings"} else "setup"
        target = "POS Awesome Profile Settings" if scope == "setup" else "POS Awesome Settings"
        decision = "Move exact value after compatibility adapters are verified"
        if dt == "Scale Barcode Settings":
            target, decision = (
                dt,
                "Keep separate rule records; choose a rule before editing its fields (not one site-wide scalar)",
            )
        row = {
            "id": f"{dt}.{field}",
            "field": field,
            "label": (data.get("label") or field).strip(),
            "type": data["fieldtype"],
            "category": group,
            "scope": scope,
            "source_doctype": dt,
            "source_kind": "App rule DocType" if dt == "Scale Barcode Settings" else "Custom Field",
            "source_files": sources,
            "declared_default": data.get("default"),
            "default_declared": "default" in data and data["default"] is not None,
            "options": data.get("options") or "",
            "description": data.get("description") or "",
            "depends_on": data.get("depends_on") or "",
            "read_only": bool(data.get("read_only")),
            "target_storage": target,
            "migration": decision,
            "edit_capability": "manage_pos_settings",
            "apply_policy": "next_sale",
            "status": "proposed",
            "risk": "business_policy",
        }
        if dt == "POS Payment Method":
            row["target_storage"] = (
                "POS Awesome Profile Settings: currency defaults keyed by canonical payment method"
            )
            row["migration"] = (
                "Preserve native payment rows and method identity; move only the app currency default. Invoice tender currency fields are transaction data and excluded."
            )
        if group in {"general", "layout", "printing", "reports"}:
            row["apply_policy"] = "after_save" if group in {"general", "layout"} else "next_operation"
        if group in {"stock", "catalog", "offline"}:
            row["apply_policy"] = "refresh_prerequisites_when_idle"
        if field in {"posa_qz_printer_name", "posa_raw_print_width", "posa_auto_open_customer_display"}:
            row["terminal_override"] = True
            row["migration"] = (
                "Preserve profile default. Verified terminal override applies only to the online QZ printer name."
            )
            row["target_storage"] += " + optional Terminal Settings override"
        if group in {"payments", "cash", "giftcards"}:
            row["risk"] = "financial_policy"
        if field in {"posa_language", "posa_ui_template", "posa_default_card_view"}:
            row["description"] += (
                " Existing setup default remains separate from personal layout/language preferences."
            )
        if not row["description"]:
            row["description"] = (
                f"Applies to {'all setups on this site' if scope == 'app' else 'the selected selling setup'}. Existing business validation remains authoritative."
            )
        rows.append(row)
    for entry in snapshot["fields"]:
        data = entry["metadata"]
        dt, field = entry["doctype"], data["fieldname"]
        group = entry["category"]
        rows.append(
            {
                "id": f"{dt}.{field}",
                "field": field,
                "label": data.get("label") or field,
                "type": data["fieldtype"],
                "category": group,
                "scope": entry["scope"],
                "source_doctype": dt,
                "source_kind": "ERPNext native",
                "source_files": [entry["source"]],
                "upstream_url": entry["url"],
                "declared_default": data.get("default"),
                "default_declared": "default" in data and data["default"] is not None,
                "options": data.get("options") or "",
                "description": data.get("description")
                or "Managed in ERPNext; the Settings Center must use its native permissions and document validation.",
                "depends_on": data.get("depends_on") or "",
                "read_only": bool(data.get("read_only")) or field == "company",
                "target_storage": dt,
                "migration": "Keep original owner; central UI delegates reads and validated saves",
                "edit_capability": "native_document_write",
                "apply_policy": "next_sale",
                "risk": "financial_policy" if group in {"accounting", "payments"} else "business_policy",
                "status": "proposed",
            }
        )
    prefs = [
        (
            "theme",
            "Theme",
            "Select",
            "System\nLight\nDark",
            "personal",
            "layout",
            "frontend/src/posapp/components/Navbar.vue",
        ),
        (
            "language",
            "My language",
            "Select",
            "English\nUrdu\nArabic",
            "personal",
            "general",
            "frontend/src/posapp/components/navbar/NavbarMenu.vue",
        ),
        (
            "invoice_cards",
            "Invoice card arrangement",
            "Table",
            "",
            "personal",
            "layout",
            "frontend/src/posapp/utils/invoiceCardLayout.ts",
        ),
        (
            "action_buttons",
            "Sale action button arrangement",
            "Table",
            "",
            "personal",
            "layout",
            "frontend/src/posapp/utils/buttonLayout.ts",
        ),
        (
            "item_columns",
            "Item table columns and widths",
            "Table",
            "",
            "personal",
            "layout",
            "frontend/src/posapp/composables/core/workspaceCustomization.ts",
        ),
        (
            "selector_view",
            "Catalog view preference",
            "Select",
            "List\nCard",
            "personal",
            "layout",
            "frontend/src/posapp/utils/itemSelectorSettings.ts",
        ),
        (
            "selected_printer",
            "Printer for this terminal",
            "Data",
            "",
            "terminal",
            "printing",
            "frontend/src/posapp/plugins/print.ts",
        ),
        (
            "keyboard_shortcuts",
            "Keyboard shortcuts",
            "Table",
            "",
            "personal",
            "layout",
            "frontend/src/posapp/components/pos/invoice/invoiceShortcuts.ts",
        ),
    ]
    for field, label, kind, options, scope, group, source in prefs:
        rows.append(
            {
                "id": f"Preference.{field}",
                "field": field,
                "label": label,
                "type": kind,
                "category": group,
                "scope": scope,
                "source_doctype": "Browser / user preferences",
                "source_kind": "Preference adapter",
                "source_files": [source],
                "declared_default": None,
                "default_declared": False,
                "options": options,
                "description": "Manage through the existing preference service. Existing browser/user/profile keys must be audited before changing their scope.",
                "depends_on": "",
                "read_only": False,
                "target_storage": "Existing scoped preference adapter",
                "migration": "Preserve current keys and isolation",
                "edit_capability": "own_preferences"
                if scope == "personal"
                else "approved_terminal_preference",
                "apply_policy": "after_save",
                "risk": "presentation",
                "status": "adapter audit required",
            }
        )
    for row in rows:
        if row["id"] == "Preference.keyboard_shortcuts":
            row.update(
                status="available in Settings Center",
                scope="terminal",
                source_kind="Browser preference",
                source_doctype="Browser",
                source_files=row["source_files"] + ["frontend/src/posapp/utils/registerShortcuts.ts"],
                target_storage="Browser localStorage (posa.register.shortcuts.v1)",
                edit_capability="approved_terminal_preference",
                description="Swap F2, F6, F7, F9 and F12 between checkout actions in this browser.",
                migration="Use default bindings until the first save. Reject duplicate keys and reserve F4 and F8.",
            )
        elif row["id"] == "Preference.selected_printer":
            row.update(
                status="available with verified client certificate",
                source_doctype="POS Awesome Terminal",
                source_kind="Verified terminal preference",
                source_files=[
                    "posawesome/posawesome/settings/terminal.py",
                    "frontend/src/posapp/services/qzTray.ts",
                ],
                description="Register a terminal name, printer and enabled state for this company and setup.",
                edit_capability="system_manager_with_profile_write",
                target_storage="POS Awesome Terminal",
                migration="Keep profile and browser defaults. Look up enabled registrations for automatic online QZ jobs.",
            )
        elif row["id"] == "Preference.language":
            row.update(
                source_doctype="User.language through existing language service",
                source_kind="User preference",
                target_storage="User.language",
                migration="Keep existing authorized language service and reload gate",
            )
    tools = [
        ("safe_refresh", "Safe Refresh"),
        ("refresh_data", "Refresh offline data"),
        ("rebuild_data", "Rebuild offline data"),
        ("clear_cache", "Clear cache"),
        ("diagnostics", "Offline diagnostics"),
        ("cashier_pin", "Manage my cashier PIN"),
        ("test_print", "Printer connection and test print"),
        ("open_display", "Open customer display"),
    ]
    for field, label in tools:
        rows.append(
            {
                "id": f"Action.{field}",
                "field": field,
                "label": label,
                "type": "Action",
                "category": "tools",
                "scope": "personal" if field == "cashier_pin" else "terminal",
                "source_doctype": "Existing action",
                "source_kind": "Operation",
                "source_files": ["frontend/src/posapp/components/Navbar.vue"],
                "declared_default": None,
                "default_declared": False,
                "options": "",
                "description": "Separate operation; does not enter the settings save payload. Keep existing authorization, persistence and confirmation flow.",
                "depends_on": "",
                "read_only": True,
                "target_storage": "No settings value",
                "migration": "Link existing workflow; never persist action as a setting",
                "edit_capability": "existing_action_authorization",
                "apply_policy": "explicit_action",
                "risk": "operation",
                "status": "proposed",
            }
        )
    overlaps = {
        "rate_editing": ["POS Profile.allow_rate_change", "POS Profile.posa_allow_user_to_edit_rate"],
        "discount_editing": [
            "POS Profile.allow_discount_change",
            "POS Profile.posa_allow_user_to_edit_item_discount",
        ],
        "unavailable_item_visibility": [
            "POS Profile.hide_unavailable_items",
            "POS Profile.posa_display_items_in_stock",
        ],
        "partial_payment": ["POS Profile.allow_partial_payment", "POS Profile.posa_allow_partial_payment"],
        "return_validity": [
            "POS Settings.posa_enable_return_validity",
            "POS Settings.posa_return_validity_days",
            "POS Profile.posa_enable_return_validity",
            "POS Profile.posa_return_validity_days",
        ],
        "invoice_document_type": [
            "POS Settings.invoice_type",
            "POS Profile.create_pos_invoice_instead_of_sales_invoice",
        ],
    }
    for row in rows:
        field = row["field"]
        section = CATEGORIES[row["category"]] + " controls"
        if row["category"] == "sales":
            if "discount" in field:
                section = "Discounts"
            elif any(key in field for key in ("below_cost", "minimum_margin", "missing_cost")):
                section = "Cost protection"
            elif "price" in field or "edit_rate" in field:
                section = "Price lists & rates"
            else:
                section = "Invoice options"
        row["ui_section"] = section
        row["logical_group"] = next((group for group, ids in overlaps.items() if row["id"] in ids), "")
        if row["logical_group"]:
            row["migration"] += (
                "; effective precedence/semantics must be traced before exposing a consolidated editor"
            )
    files = [
        p
        for root in (ROOT / "frontend/src/posapp", ROOT / "posawesome/posawesome")
        for p in root.rglob("*")
        if p.suffix in {".py", ".ts", ".vue", ".js"} and not p.name.startswith("test")
    ]
    files.sort(key=lambda path: path.as_posix())
    text = [(str(p.relative_to(ROOT)), p.read_text(errors="replace")) for p in files]
    for row in rows:
        consumers = [path for path, content in text if row["field"] in content]
        row["consumer_file_count"] = len(consumers)
        row["consumer_examples"] = consumers[:4]
        row["consumer_audit"] = (
            "Static references only; dynamic metadata/child tables and live customizations require runtime inventory"
        )
    rows.sort(key=lambda row: (list(CATEGORIES).index(row["category"]), row["scope"], row["id"]))
    return {
        "design_status": "Design inventory including implemented settings and proposed capabilities",
        "base_revision": "35f9f121",
        "categories": CATEGORIES,
        "policy_overlaps_requiring_consumer_trace": overlaps,
        "erpnext_snapshot": snapshot["revision"],
        "settings": rows,
        "legacy_layout_fields": layout,
        "counts": {
            "entries": len(rows),
            "by_scope": dict(Counter(row["scope"] for row in rows)),
            "fixture_profile_custom_fields": sum(row.get("dt") == "POS Profile" for row in fixture),
            "fixture_profile_inputs": sum(
                row.get("dt") == "POS Profile" and row.get("fieldtype") not in LAYOUT_TYPES for row in fixture
            ),
            "profile_custom_inputs_including_patches": sum(
                row["source_doctype"] == "POS Profile" and row["source_kind"] == "Custom Field"
                for row in rows
            ),
        },
    }


def outputs(data):
    encoded = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    buf = io.StringIO()
    columns = [
        "id",
        "label",
        "type",
        "category",
        "scope",
        "source_doctype",
        "source_kind",
        "declared_default",
        "default_declared",
        "options",
        "target_storage",
        "migration",
        "edit_capability",
        "apply_policy",
        "risk",
        "status",
        "source_files",
        "consumer_examples",
        "consumer_file_count",
        "depends_on",
        "logical_group",
        "ui_section",
    ]
    writer = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for row in data["settings"]:
        writer.writerow(
            {key: "; ".join(row[key]) if isinstance(row[key], list) else row[key] for key in columns}
        )
    lines = [
        "# Settings field map",
        "",
        "Generated design inventory. No site values are read and no migration is run.",
        "",
        f"Counts: `{json.dumps(data['counts'])}`",
        "",
        "Defaults below are declarations, not merchant values. Blank/undefined is not an instruction to reset a live value.",
        "",
    ]
    for key, label in CATEGORIES.items():
        lines += [
            f"## {label}",
            "",
            "| Existing field / source | Label | Type | Scope | Proposed owner |",
            "| --- | --- | --- | --- | --- |",
        ]
        for row in data["settings"]:
            if row["category"] == key:
                lines.append(
                    f"| `{row['id']}` | {row['label'].replace('|', '/')} | {row['type']} | {row['scope']} | {row['target_storage']} |"
                )
        lines.append("")
    registry = {
        "schema_version": 1,
        "categories": CATEGORIES,
        "fields": [
            {
                key: row[key]
                for key in (
                    "id",
                    "field",
                    "category",
                    "scope",
                    "source_doctype",
                    "logical_group",
                    "ui_section",
                )
            }
            for row in data["settings"]
            if row["source_kind"] in {"ERPNext native", "Custom Field", "App rule DocType"}
        ],
    }
    return {
        "../../posawesome/posawesome/settings/registry.json": json.dumps(registry, indent=2) + "\n",
        "settings-map.json": encoded,
        "settings-map.csv": buf.getvalue(),
        "settings-map.md": "\n".join(lines),
        "prototype.html": (OUT / "prototype.template.html")
        .read_text()
        .replace("__SETTINGS_INVENTORY__", encoded.replace("<", "\\u003c")),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = build(json.loads((OUT / "erpnext-core-snapshot.json").read_text()))
    for file, content in outputs(data).items():
        path = OUT / file
        if args.check:
            if not path.exists() or path.read_text() != content:
                raise SystemExit(f"Out of date: {path.relative_to(ROOT)}")
        else:
            path.write_text(content)
    print(json.dumps(data["counts"], indent=2))


if __name__ == "__main__":
    main()
